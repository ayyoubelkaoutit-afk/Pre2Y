"""
Class Imbalance & SMOTE Resampling Service for Pre2Y
====================================================
Handles imbalanced classification datasets using imbalanced-learn:
- SMOTE (Synthetic Minority Over-sampling Technique)
- RandomOverSampler
- RandomUnderSampler

Strictly reserved for supervised classification tasks (non-numeric target or <= 10 classes).
Enforces data readiness checks (zero NaNs, all explanatory features numeric).
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE, RandomOverSampler
from imblearn.under_sampling import RandomUnderSampler


class ImbalanceService:
    @staticmethod
    def _check_classification_target(
        df: pd.DataFrame,
        task_type: str,
        target_col: Optional[str],
    ) -> Optional[str]:
        """Return an error string if dataset is not eligible for class imbalance handling."""
        if df is None or df.empty:
            return "Aucun jeu de données actif."
        if task_type != "supervised" or not target_col or target_col not in df.columns:
            return "Le rééquilibrage de classes nécessite le mode Apprentissage Supervisé avec une variable cible définie."
        s_target = df[target_col]
        is_cat_target = (not pd.api.types.is_numeric_dtype(s_target)) or (int(s_target.nunique(dropna=True)) <= 10)
        if not is_cat_target:
            return f"La variable cible '{target_col}' correspond à une régression continue ; SMOTE s'applique uniquement à la classification."
        if int(s_target.nunique(dropna=True)) < 2:
            return f"La variable cible '{target_col}' doit contenir au moins 2 classes distinctes."
        if s_target.isna().any():
            return f"La variable cible '{target_col}' contient des valeurs manquantes. Imputez ou supprimez-les d'abord dans 'Valeurs Manquantes'."
        return None

    @staticmethod
    def _compute_distribution(s_target: pd.Series) -> List[Dict[str, Any]]:
        counts = s_target.value_counts()
        total = len(s_target)
        return [
            {
                "class_label": str(cls),
                "count": int(cnt),
                "percentage": round(float(cnt / total * 100), 2) if total > 0 else 0.0,
            }
            for cls, cnt in counts.items()
        ]

    @staticmethod
    def analyze(
        df: pd.DataFrame,
        task_type: str,
        target_col: Optional[str],
    ) -> Dict[str, Any]:
        """Analyze target class balance, preprocessing readiness, and recommend resampling strategy."""
        err = ImbalanceService._check_classification_target(df, task_type, target_col)
        if err:
            return {"error": err}

        s_target = df[target_col]
        distribution = ImbalanceService._compute_distribution(s_target)
        counts = [d["count"] for d in distribution]
        max_c = max(counts)
        min_c = min(counts)
        imbalance_ratio = round(float(max_c / min_c), 2) if min_c > 0 else 1.0
        is_imbalanced = imbalance_ratio >= 1.5

        # Readiness checks (blockers before SMOTE / resampling can execute)
        blockers: List[Dict[str, str]] = []
        total_missing = int(df.isna().sum().sum())
        if total_missing > 0:
            missing_cols = [c for c in df.columns if df[c].isna().any()]
            blockers.append({
                "type": "missing_values",
                "target_tab": "missing",
                "message": f"{total_missing} valeur(s) manquante(s) détectée(s) ({', '.join(missing_cols[:4])}{'...' if len(missing_cols) > 4 else ''}). Veuillez d'abord les traiter dans l'onglet Valeurs Manquantes.",
            })

        feature_cols = [c for c in df.columns if c != target_col]
        non_num_cols = [c for c in feature_cols if not pd.api.types.is_numeric_dtype(df[c])]
        if non_num_cols:
            blockers.append({
                "type": "non_numeric_features",
                "target_tab": "encoding",
                "message": f"{len(non_num_cols)} variable(s) non numérique(s) restante(s) ({', '.join(non_num_cols[:4])}{'...' if len(non_num_cols) > 4 else ''}). Veuillez d'abord les encoder ou les supprimer dans l'onglet Encodage Catégoriel.",
            })

        if len(feature_cols) == 0:
            blockers.append({
                "type": "no_features",
                "target_tab": "upload",
                "message": "Aucune variable explicative disponible dans la matrice.",
            })

        # Recommendation
        if not is_imbalanced:
            recommended_method = "none"
            justification = (
                f"Les classes sont globalement équilibrées (ratio {imbalance_ratio}:1 < 1.5:1). "
                "Aucun rééquilibrage artificiel n'est nécessaire."
            )
        elif min_c < 2:
            recommended_method = "RandomOverSampler"
            justification = (
                f"Déséquilibre détecté (ratio {imbalance_ratio}:1), mais la classe minoritaire ne compte que {min_c} observation(s). "
                "RandomOverSampler est recommandé car SMOTE requiert au moins 2 observations par classe."
            )
        elif len(df) > 25000 and min_c >= 500:
            recommended_method = "RandomUnderSampler"
            justification = (
                f"Fort volume de données ({len(df)} lignes) avec déséquilibre {imbalance_ratio}:1. "
                "RandomUnderSampler rééquilibre rapidement la matrice en réduisant la classe majoritaire."
            )
        else:
            rec_k = min(5, min_c - 1)
            recommended_method = "SMOTE"
            justification = (
                f"Déséquilibre significatif détecté (ratio {imbalance_ratio}:1, classe minoritaire = {min_c}). "
                f"SMOTE (k={rec_k}) génère des exemples synthétiques par interpolation sans dupliquer exactement les lignes."
            )

        return {
            "target_column": target_col,
            "total_rows": int(len(df)),
            "classes_count": int(len(distribution)),
            "distribution": distribution,
            "imbalance_ratio": imbalance_ratio,
            "is_imbalanced": is_imbalanced,
            "min_class_count": int(min_c),
            "max_class_count": int(max_c),
            "is_ready": len(blockers) == 0,
            "blockers": blockers,
            "recommended_method": recommended_method,
            "recommended_k_neighbors": min(5, max(1, min_c - 1)),
            "justification": justification,
        }

    @staticmethod
    def _build_sampler(
        method: str,
        sampling_strategy: Any,
        k_neighbors: int,
        min_class_count: int,
    ) -> Tuple[Any, str, Optional[str]]:
        m = method.strip()
        m_lower = m.lower()

        # Normalize sampling_strategy
        strat: Any = "auto"
        if sampling_strategy not in (None, "", "auto"):
            try:
                val = float(sampling_strategy)
                if 0.0 < val <= 1.0:
                    strat = val
                else:
                    return None, "", "sampling_strategy numérique doit être compris dans l'intervalle ]0, 1] ou égal à 'auto'."
            except (ValueError, TypeError):
                strat = str(sampling_strategy)

        if m_lower == "smote":
            if min_class_count < 2:
                return None, "", f"SMOTE impossible : la classe minoritaire doit contenir au moins 2 observations (actuellement {min_class_count})."
            if k_neighbors < 1 or k_neighbors >= min_class_count:
                return None, "", (
                    f"Paramètre k_neighbors={k_neighbors} invalide : il doit être strictement inférieur "
                    f"à l'effectif de la plus petite classe ({min_class_count})."
                )
            sampler = SMOTE(sampling_strategy=strat, k_neighbors=k_neighbors, random_state=42)
            label = f"SMOTE (k={k_neighbors}, stratégie={strat})"
        elif m_lower in ("randomoversampler", "random_over"):
            sampler = RandomOverSampler(sampling_strategy=strat, random_state=42)
            label = f"RandomOverSampler (stratégie={strat})"
        elif m_lower in ("randomundersampler", "random_under"):
            sampler = RandomUnderSampler(sampling_strategy=strat, random_state=42)
            label = f"RandomUnderSampler (stratégie={strat})"
        else:
            return None, "", f"Méthode de rééquilibrage inconnue : '{method}'."

        return sampler, label, None

    @staticmethod
    def _execute_resampling(
        df: pd.DataFrame,
        task_type: str,
        target_col: Optional[str],
        method: str,
        sampling_strategy: Any = "auto",
        k_neighbors: int = 5,
    ) -> Tuple[Optional[pd.DataFrame], str, Optional[str]]:
        analysis = ImbalanceService.analyze(df, task_type, target_col)
        if "error" in analysis:
            return None, "", analysis["error"]

        if not analysis["is_ready"]:
            return None, "", analysis["blockers"][0]["message"]

        sampler, label, err = ImbalanceService._build_sampler(
            method=method,
            sampling_strategy=sampling_strategy,
            k_neighbors=k_neighbors,
            min_class_count=analysis["min_class_count"],
        )
        if err:
            return None, "", err

        feature_cols = [c for c in df.columns if c != target_col]
        X = df[feature_cols]
        y = df[target_col]

        try:
            X_res, y_res = sampler.fit_resample(X, y)
        except Exception as exc:
            return None, "", f"Échec du rééquilibrage ({label}) : {str(exc)}"

        df_out = pd.DataFrame(X_res, columns=feature_cols)
        df_out[target_col] = pd.Series(y_res).values
        # Preserve original column order
        df_out = df_out[list(df.columns)]
        df_out.reset_index(drop=True, inplace=True)

        desc = f"Rééquilibrage {label} appliqué sur '{target_col}' ({len(df)} → {len(df_out)} lignes)"
        return df_out, desc, None

    @staticmethod
    def preview_resampling(
        df: pd.DataFrame,
        task_type: str,
        target_col: Optional[str],
        method: str,
        sampling_strategy: Any = "auto",
        k_neighbors: int = 5,
    ) -> Dict[str, Any]:
        """Simulate class resampling without mutating active DataFrame."""
        df_out, desc, err = ImbalanceService._execute_resampling(
            df=df,
            task_type=task_type,
            target_col=target_col,
            method=method,
            sampling_strategy=sampling_strategy,
            k_neighbors=k_neighbors,
        )
        if err:
            return {"error": err}

        dist_before = ImbalanceService._compute_distribution(df[target_col])
        dist_after = ImbalanceService._compute_distribution(df_out[target_col])

        min_b = min(d["count"] for d in dist_before)
        max_b = max(d["count"] for d in dist_before)
        min_a = min(d["count"] for d in dist_after)
        max_a = max(d["count"] for d in dist_after)

        preview_cols = [target_col] + [c for c in df.columns if c != target_col][:4]
        sample_before = df[preview_cols].head(5).replace({np.nan: None}).to_dict(orient="records")
        sample_after = df_out[preview_cols].tail(5).replace({np.nan: None}).to_dict(orient="records")

        for row in sample_after:
            for k, v in list(row.items()):
                if isinstance(v, float):
                    row[k] = round(v, 4)

        return {
            "method": method,
            "rows_before": int(len(df)),
            "rows_after": int(len(df_out)),
            "row_delta": int(len(df_out) - len(df)),
            "affected_rows": abs(int(len(df_out) - len(df))),
            "distribution_before": dist_before,
            "distribution_after": dist_after,
            "stats_before": {
                "count": int(len(df)),
                "min": int(min_b),
                "max": int(max_b),
                "ratio": round(float(max_b / min_b), 2) if min_b > 0 else 1.0,
            },
            "stats_after": {
                "count": int(len(df_out)),
                "min": int(min_a),
                "max": int(max_a),
                "ratio": round(float(max_a / min_a), 2) if min_a > 0 else 1.0,
            },
            "sample_before": sample_before,
            "sample_after": sample_after,
            "imputed_value_str": desc,
        }

    @staticmethod
    def apply_resampling(
        df: pd.DataFrame,
        task_type: str,
        target_col: Optional[str],
        method: str,
        sampling_strategy: Any = "auto",
        k_neighbors: int = 5,
    ) -> Tuple[Optional[pd.DataFrame], str, Optional[str]]:
        """Apply resampling and return (new_df, description, error)."""
        return ImbalanceService._execute_resampling(
            df=df,
            task_type=task_type,
            target_col=target_col,
            method=method,
            sampling_strategy=sampling_strategy,
            k_neighbors=k_neighbors,
        )
