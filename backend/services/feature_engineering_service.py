"""
Feature Engineering Service for Pre2Y
=====================================
Provides safe, reversible feature creation and dimensionality reduction:
1. Datetime component extraction (year, month, day, dayofweek, hour)
2. Numeric ratios & interactions (ratio with zero-division guard, product, sum, difference)
3. Polynomial degree-2 features (square & cross-interaction, NaN-safe)
4. Quantile / uniform binning (qcut / cut)
5. Low-variance & high-correlation redundant feature dropping

Strictly protects target_column from modification or removal and keeps dtypes
compatible with downstream ScalingTab, EncodingTab, and CorrelationTab.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import pandas as pd

from services.semantic_type_detector import detect_all_columns


class FeatureEngineeringService:
    @staticmethod
    def _unique_col_name(df: pd.DataFrame, desired: str) -> str:
        """Ensure generated column name does not collide with existing columns."""
        if desired not in df.columns:
            return desired
        idx = 2
        while f"{desired}_{idx}" in df.columns:
            idx += 1
        return f"{desired}_{idx}"

    @staticmethod
    def _is_binary_01(s: pd.Series) -> bool:
        clean = s.dropna()
        if clean.empty:
            return False
        vals = set(clean.unique())
        return vals.issubset({0, 1, 0.0, 1.0}) and len(vals) <= 2

    @staticmethod
    def _is_eligible_numeric(
        s: pd.Series,
        col_name: str,
        target_col: Optional[str],
        sem_type: str,
    ) -> bool:
        if target_col and col_name == target_col:
            return False
        if not pd.api.types.is_numeric_dtype(s):
            return False
        if sem_type in ("Identifiant", "Temporelle", "Textuelle", "Multimédia", "Catégorielle nominale", "Catégorielle ordinale"):
            return False
        if "_bin_" in col_name or FeatureEngineeringService._is_binary_01(s):
            return False
        if s.dropna().nunique() <= 1:
            return False
        return True

    @staticmethod
    def get_suggestions(
        df: pd.DataFrame,
        target_col: Optional[str] = None,
        semantic_overrides: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Analyze active DataFrame and suggest safe feature engineering operations."""
        if df is None or df.empty:
            return {
                "suggestions": [],
                "eligible_numeric": [],
                "eligible_datetime": [],
                "eligible_all_features": [],
                "target_column": target_col,
            }

        sem_results = detect_all_columns(df, target_col=target_col, overrides=semantic_overrides)

        eligible_numeric: List[str] = []
        eligible_datetime: List[str] = []
        eligible_all_features: List[str] = []

        for col in df.columns:
            if target_col and col == target_col:
                continue
            eligible_all_features.append(col)
            s = df[col]
            sem_type = sem_results.get(col, {}).get("semantic_type", "")

            if sem_type == "Temporelle" or pd.api.types.is_datetime64_any_dtype(s):
                eligible_datetime.append(col)
            elif FeatureEngineeringService._is_eligible_numeric(s, col, target_col, sem_type):
                eligible_numeric.append(col)

        suggestions: List[Dict[str, Any]] = []

        # 1. Datetime extraction suggestions
        for dt_col in eligible_datetime:
            sample = df[dt_col].dropna().head(20).astype(str)
            has_time = bool(sample.str.contains(r":", regex=True).any()) if not sample.empty else False
            parts = ["year", "month", "day", "dayofweek", "hour"] if has_time else ["year", "month", "day", "dayofweek"]
            suggestions.append({
                "id": f"dt_{dt_col}",
                "operation": "datetime_extract",
                "title": f"Extraction temporelle : {dt_col}",
                "description": f"Extraire les composantes calendaires ({', '.join(parts)}) pour rendre la chronologie exploitable par les modèles ML.",
                "columns": [dt_col],
                "params": {"parts": parts, "drop_original": False},
                "badge": "TEMPORELLE",
            })

        # 2. Numeric ratio / interaction suggestions (top numeric pair)
        if len(eligible_numeric) >= 2:
            c1, c2 = eligible_numeric[0], eligible_numeric[1]
            # Prefer a positive-ish or high-magnitude pair if available
            suggestions.append({
                "id": f"ratio_{c1}_{c2}",
                "operation": "numeric_interaction",
                "title": f"Ratio / Interaction : {c1} ÷ {c2}",
                "description": f"Créer une variable d'interaction relative ({c1} / {c2}) avec protection automatique contre la division par zéro.",
                "columns": [c1, c2],
                "params": {"interaction_type": "ratio"},
                "badge": "INTERACTION",
            })

        # 3. Polynomial degree-2 suggestion for skewed numeric feature
        skewed_candidates = []
        for col in eligible_numeric:
            clean = df[col].dropna()
            if len(clean) > 2:
                sk = abs(float(clean.skew()))
                skewed_candidates.append((col, sk))
        skewed_candidates.sort(key=lambda x: x[1], reverse=True)

        if skewed_candidates:
            top_col, top_sk = skewed_candidates[0]
            suggestions.append({
                "id": f"poly_{top_col}",
                "operation": "polynomial",
                "title": f"Terme polynomial degré 2 : {top_col}²",
                "description": f"Capturer les relations non linéaires sur '{top_col}' (asymétrie = {top_sk:.2f}) via une composante quadratique.",
                "columns": [top_col],
                "params": {"degree": 2},
                "badge": "POLYNOMIAL",
            })

            # 4. Quantile binning suggestion on top continuous numeric feature
            if df[top_col].dropna().nunique() >= 10:
                suggestions.append({
                    "id": f"bin_{top_col}",
                    "operation": "binning",
                    "title": f"Discrétisation par quantiles : {top_col}",
                    "description": f"Découper '{top_col}' en 4 classes équilibrées (quartiles) pour modéliser des effets de seuil.",
                    "columns": [top_col],
                    "params": {"strategy": "quantile", "n_bins": 4},
                    "badge": "DISCRÉTISATION",
                })

        # 5. Low-variance & high-correlation drop suggestions
        low_var_cols = []
        for col in eligible_all_features:
            s = df[col]
            if s.dropna().nunique() <= 1:
                low_var_cols.append(col)
            elif pd.api.types.is_numeric_dtype(s) and not FeatureEngineeringService._is_binary_01(s):
                clean = s.dropna()
                if len(clean) > 1 and float(clean.var()) < 1e-4:
                    low_var_cols.append(col)

        if low_var_cols:
            suggestions.append({
                "id": "drop_low_var",
                "operation": "drop_features",
                "title": f"Suppression quasi-constantes ({len(low_var_cols)} col.)",
                "description": f"Variables à variance quasi nulle n'apportant aucun signal prédictif : {', '.join(low_var_cols[:4])}.",
                "columns": low_var_cols,
                "params": {"reason": "low_variance"},
                "badge": "NETTOYAGE",
            })

        # High correlation check among all non-target numeric columns
        all_num_non_target = [
            c for c in eligible_all_features
            if pd.api.types.is_numeric_dtype(df[c]) and df[c].dropna().nunique() > 1
        ]
        if len(all_num_non_target) >= 2:
            corr = df[all_num_non_target].corr().abs()
            high_corr_drops = []
            seen_drops = set()
            for i in range(len(all_num_non_target)):
                for j in range(i + 1, len(all_num_non_target)):
                    c1, c2 = all_num_non_target[i], all_num_non_target[j]
                    val = corr.loc[c1, c2]
                    if pd.notna(val) and float(val) >= 0.90 and c2 not in seen_drops:
                        seen_drops.add(c2)
                        high_corr_drops.append((c1, c2, round(float(val), 3)))
            if high_corr_drops:
                drop_list = [item[1] for item in high_corr_drops]
                pair_desc = ", ".join([f"{a}/{b} (r={r})" for a, b, r in high_corr_drops[:3]])
                suggestions.append({
                    "id": "drop_high_corr",
                    "operation": "drop_features",
                    "title": f"Réduction de colinéarité ({len(drop_list)} col.)",
                    "description": f"Forte redondance linéaire détectée ({pair_desc}). Supprimer les doublons d'information réduit la multicolinéarité.",
                    "columns": drop_list,
                    "params": {"reason": "high_correlation"},
                    "badge": "COLINÉARITÉ",
                })

        return {
            "suggestions": suggestions,
            "eligible_numeric": eligible_numeric,
            "eligible_datetime": eligible_datetime,
            "eligible_all_features": eligible_all_features,
            "target_column": target_col,
        }

    @staticmethod
    def _execute_operation(
        df: pd.DataFrame,
        operation: str,
        columns: List[str],
        params: Optional[Dict[str, Any]] = None,
        target_col: Optional[str] = None,
    ) -> Tuple[Optional[pd.DataFrame], List[str], List[str], str, Optional[str]]:
        """
        Execute feature engineering operation on a copy of df.
        Returns: (new_df, new_columns_added, removed_columns, description, error_msg)
        """
        params = params or {}
        if df is None or df.empty:
            return None, [], [], "", "Aucun jeu de données actif."

        if not columns or len(columns) == 0:
            return None, [], [], "", "Veuillez sélectionner au moins une colonne."

        for c in columns:
            if c not in df.columns:
                return None, [], [], "", f"Colonne '{c}' introuvable dans le jeu de données."

        # Target column protection
        if target_col and target_col in columns:
            return None, [], [], "", f"Action bloquée : la variable cible '{target_col}' ne peut être ni modifiée ni supprimée."

        df_out = df.copy()
        new_cols: List[str] = []
        removed_cols: List[str] = []
        op = operation.lower()

        if op == "datetime_extract":
            col = columns[0]
            parts = params.get("parts") or ["year", "month", "day", "dayofweek"]
            drop_original = bool(params.get("drop_original", False))

            parsed = pd.to_datetime(df_out[col], errors="coerce")
            if parsed.notna().sum() == 0:
                return None, [], [], "", f"Impossible de convertir '{col}' en format date/heure valide."

            valid_parts = {"year", "month", "day", "dayofweek", "hour"}
            chosen_parts = [p for p in parts if p in valid_parts]
            if not chosen_parts:
                return None, [], [], "", "Aucune composante temporelle valide sélectionnée."

            for part in chosen_parts:
                target_name = FeatureEngineeringService._unique_col_name(df_out, f"{col}_{part}")
                vals = getattr(parsed.dt, part)
                # Keep standard float64 if NaNs exist, else standard int64 (100% sklearn/pandas compatible)
                if vals.isna().any():
                    df_out[target_name] = vals.astype(float)
                else:
                    df_out[target_name] = vals.astype(int)
                new_cols.append(target_name)

            if drop_original:
                df_out = df_out.drop(columns=[col])
                removed_cols.append(col)

            desc = f"Extraction temporelle depuis '{col}' → {len(new_cols)} variables ({', '.join(new_cols)})"
            if drop_original:
                desc += f" et suppression de '{col}'"

        elif op == "numeric_interaction":
            if len(columns) < 2:
                return None, [], [], "", "L'interaction numérique nécessite 2 colonnes distinctes."
            c1, c2 = columns[0], columns[1]
            if not pd.api.types.is_numeric_dtype(df_out[c1]) or not pd.api.types.is_numeric_dtype(df_out[c2]):
                return None, [], [], "", f"Les deux colonnes '{c1}' et '{c2}' doivent être numériques."

            itype = (params.get("interaction_type") or "ratio").lower()
            s1 = df_out[c1].astype(float)
            s2 = df_out[c2].astype(float)

            custom_name = (params.get("new_column_name") or "").strip()
            if itype == "ratio":
                raw_name = custom_name or f"{c1}_div_{c2}"
                res = np.where((s2 == 0) | s2.isna() | s1.isna(), np.nan, s1 / s2)
                op_lbl = f"{c1} / {c2}"
            elif itype == "product":
                raw_name = custom_name or f"{c1}_mul_{c2}"
                res = s1 * s2
                op_lbl = f"{c1} × {c2}"
            elif itype == "sum":
                raw_name = custom_name or f"{c1}_add_{c2}"
                res = s1 + s2
                op_lbl = f"{c1} + {c2}"
            elif itype == "difference":
                raw_name = custom_name or f"{c1}_sub_{c2}"
                res = s1 - s2
                op_lbl = f"{c1} - {c2}"
            else:
                return None, [], [], "", f"Type d'interaction inconnu : '{itype}'."

            res_series = pd.Series(res, index=df_out.index, dtype=float).replace([np.inf, -np.inf], np.nan)
            target_name = FeatureEngineeringService._unique_col_name(df_out, raw_name)
            df_out[target_name] = res_series
            new_cols.append(target_name)
            desc = f"Création de la variable d'interaction '{target_name}' ({op_lbl})"

        elif op == "polynomial":
            selected = columns[:3]  # Cap at 3 columns to avoid combinatorial explosion
            for c in selected:
                if not pd.api.types.is_numeric_dtype(df_out[c]):
                    return None, [], [], "", f"La colonne '{c}' doit être numérique pour la transformation polynomiale."

            for c in selected:
                target_name = FeatureEngineeringService._unique_col_name(df_out, f"{c}_sq")
                vals = (df_out[c].astype(float) ** 2).replace([np.inf, -np.inf], np.nan)
                df_out[target_name] = vals
                new_cols.append(target_name)

            # Pairwise cross terms for degree 2 when multiple columns are selected
            for i in range(len(selected)):
                for j in range(i + 1, len(selected)):
                    c1, c2 = selected[i], selected[j]
                    target_name = FeatureEngineeringService._unique_col_name(df_out, f"{c1}_x_{c2}")
                    vals = (df_out[c1].astype(float) * df_out[c2].astype(float)).replace([np.inf, -np.inf], np.nan)
                    df_out[target_name] = vals
                    new_cols.append(target_name)

            desc = f"Génération de {len(new_cols)} variable(s) polynomiale(s) de degré 2 à partir de {', '.join(selected)}"

        elif op == "binning":
            col = columns[0]
            if not pd.api.types.is_numeric_dtype(df_out[col]):
                return None, [], [], "", f"La colonne '{col}' doit être numérique pour le binning."

            strategy = (params.get("strategy") or "quantile").lower()
            n_bins = int(params.get("n_bins") or 4)
            if n_bins < 2 or n_bins > 20:
                return None, [], [], "", "Le nombre d'intervalles (bins) doit être compris entre 2 et 20."

            clean = df_out[col].dropna()
            if clean.nunique() < 2:
                return None, [], [], "", f"La colonne '{col}' ne contient pas assez de valeurs distinctes pour être discrétisée."

            try:
                if strategy == "quantile":
                    binned = pd.qcut(df_out[col], q=n_bins, duplicates="drop")
                elif strategy == "uniform":
                    binned = pd.cut(df_out[col], bins=n_bins, duplicates="drop")
                else:
                    return None, [], [], "", f"Stratégie de discrétisation inconnue : '{strategy}'."
            except Exception as exc:
                return None, [], [], "", f"Impossible de discrétiser '{col}' : {str(exc)}"

            actual_bins = len(binned.cat.categories) if hasattr(binned, "cat") else n_bins
            if actual_bins < 2:
                return None, [], [], "", f"Les valeurs de '{col}' sont trop concentrées pour former au moins 2 intervalles distincts."

            labels = [f"Q{i + 1}" if strategy == "quantile" else f"Bin_{i + 1}" for i in range(actual_bins)]
            binned_labeled = binned.cat.rename_categories(labels)
            # Store as object/str with NaN preserved so EncodingTab & ProfilingService handle it seamlessly
            out_series = binned_labeled.astype(object)
            out_series[df_out[col].isna()] = np.nan

            target_name = FeatureEngineeringService._unique_col_name(df_out, f"{col}_bin")
            df_out[target_name] = out_series
            new_cols.append(target_name)
            strat_fr = "quantiles" if strategy == "quantile" else "largeur uniforme"
            desc = f"Discrétisation par {strat_fr} ({actual_bins} classes) de '{col}' → '{target_name}'"

        elif op == "drop_features":
            # Ensure we don't drop all remaining non-target columns
            remaining_after = [c for c in df_out.columns if c not in columns and c != target_col]
            if len(remaining_after) == 0:
                return None, [], [], "", "Impossible de supprimer toutes les variables explicatives du jeu de données."
            df_out = df_out.drop(columns=columns)
            removed_cols = list(columns)
            desc = f"Suppression de {len(removed_cols)} variable(s) : {', '.join(removed_cols)}"

        else:
            return None, [], [], "", f"Opération d'ingénierie inconnue : '{operation}'."

        df_out.index = df.index
        return df_out, new_cols, removed_cols, desc, None

    @staticmethod
    def preview_operation(
        df: pd.DataFrame,
        operation: str,
        columns: List[str],
        params: Optional[Dict[str, Any]] = None,
        target_col: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Preview feature engineering operation without mutating active DataFrame."""
        new_df, new_cols, removed_cols, desc, err = FeatureEngineeringService._execute_operation(
            df=df,
            operation=operation,
            columns=columns,
            params=params,
            target_col=target_col,
        )
        if err:
            return {"error": err}

        sample_before_cols = [c for c in columns if c in df.columns]
        kept_before_cols = [c for c in sample_before_cols if c in new_df.columns]
        if new_cols:
            sample_after_cols = kept_before_cols + [c for c in new_cols if c not in kept_before_cols]
        else:
            sample_after_cols = [c for c in new_df.columns[:5]]

        sample_before = (
            df[sample_before_cols]
            .head(10)
            .replace({np.nan: None, np.inf: None, -np.inf: None})
            .to_dict(orient="records")
        )
        sample_after = (
            new_df[sample_after_cols]
            .head(10)
            .replace({np.nan: None, np.inf: None, -np.inf: None})
            .to_dict(orient="records")
        )

        # Round float preview values cleanly
        for row in sample_after:
            for k, v in list(row.items()):
                if isinstance(v, float):
                    row[k] = round(v, 4)

        return {
            "operation": operation,
            "shape_before": {"rows": int(df.shape[0]), "cols": int(df.shape[1])},
            "shape_after": {"rows": int(new_df.shape[0]), "cols": int(new_df.shape[1])},
            "rows_before": int(df.shape[0]),
            "rows_after": int(new_df.shape[0]),
            "cols_before": int(df.shape[1]),
            "cols_after": int(new_df.shape[1]),
            "affected_rows": int(len(new_df)),
            "new_columns_added": new_cols,
            "removed_columns": removed_cols,
            "stats_before": {
                "count": int(df.shape[1]),
                "missing_count": int(df.isna().sum().sum()),
            },
            "stats_after": {
                "count": int(new_df.shape[1]),
                "missing_count": int(new_df.isna().sum().sum()),
            },
            "sample_before": sample_before,
            "sample_after": sample_after,
            "imputed_value_str": desc,
        }

    @staticmethod
    def apply_operation(
        df: pd.DataFrame,
        operation: str,
        columns: List[str],
        params: Optional[Dict[str, Any]] = None,
        target_col: Optional[str] = None,
    ) -> Tuple[Optional[pd.DataFrame], str, Optional[str]]:
        """Apply feature engineering operation and return (new_df, description, error)."""
        new_df, _, _, desc, err = FeatureEngineeringService._execute_operation(
            df=df,
            operation=operation,
            columns=columns,
            params=params,
            target_col=target_col,
        )
        if err:
            return None, "", err
        return new_df, desc, None
