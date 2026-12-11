"""
Scaling Service for Pre2Y
=========================
Implements academic feature scaling using scikit-learn:
1. Standardisation (StandardScaler / Z-Score): X_std = (X - mu) / sigma
2. Normalisation (Min-Max Scaling [0, 1]): X_norm = (X - min) / (max - min)

Strictly targets eligible numeric columns, preserving df.index and NaN rows safely.
Excludes target variable, identifiers, temporal, text, multimedia, and binary 0/1 columns.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler, MinMaxScaler

from services.semantic_type_detector import detect_all_columns


class ScalingService:
    @staticmethod
    def is_eligible_column(
        s: pd.Series,
        col_name: str,
        target_col: Optional[str] = None,
        sem_type: str = "",
    ) -> bool:
        """
        Détermine si une variable est éligible à la mise à l'échelle.
        Exclut la variable cible, identifiants, temporelles, et colonnes binaires (0/1).
        """
        # 1. Protection cible
        if target_col and col_name == target_col:
            return False

        # 2. Vérification type numérique
        if not pd.api.types.is_numeric_dtype(s):
            return False

        # 3. Exclusions sémantiques strictes
        if sem_type in ("Identifiant", "Temporelle", "Textuelle", "Multimédia", "Catégorielle nominale", "Catégorielle ordinale"):
            return False

        clean = s.dropna()
        n_unique = clean.nunique()

        # 4. Exclure colonnes constantes ou presque vides
        if n_unique <= 1:
            return False

        # 5. Exclure colonnes binaires indicatrices 0/1 (dummy variables ou booléens numériques)
        unique_vals = set(clean.unique())
        if unique_vals.issubset({0, 1, 0.0, 1.0}) and len(unique_vals) <= 2:
            return False

        # 6. Exclure colonnes dummy issues d'encodage One-Hot/Binary (nom se terminant par _bin_k ou indicatrice)
        if "_bin_" in col_name:
            return False

        return True

    @staticmethod
    def recommend_scaling(s: pd.Series) -> Tuple[str, str]:
        """
        Recommande la méthode de mise à l'échelle basée sur le coefficient d'asymétrie (skewness).
        - |skew| <= 0.75 : Distribution proche de la normale -> STANDARD
        - |skew| > 0.75  : Distribution asymétrique / non gaussienne -> MINMAX
        """
        clean = s.dropna()
        if len(clean) < 3:
            return "STANDARD", "Échantillon restreint — Standardisation par défaut recommandée."

        skew = float(clean.skew())
        abs_skew = abs(skew)

        if abs_skew <= 0.75:
            return (
                "STANDARD",
                f"Distribution proche de la normale (asymétrie = {skew:.2f}) — "
                "Standardisation (Z-Score) recommandée pour les modèles linéaires (Régression logistique, SVM), "
                "réseaux de neurones et PCA."
            )
        else:
            return (
                "MINMAX",
                f"Distribution asymétrique / non gaussienne (asymétrie = {skew:.2f}) — "
                "Normalisation Min-Max [0, 1] recommandée pour les modèles à distance (KNN, K-Means) "
                "et réseaux de neurones (fonctions d'activation bornées)."
            )

    @staticmethod
    def get_scaling_analysis(
        df: pd.DataFrame,
        target_col: Optional[str] = None,
        semantic_overrides: Optional[Dict[str, str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Analyse toutes les variables du DataFrame et retourne les colonnes éligibles
        avec leurs statistiques descriptives et recommandations académiques.
        """
        if df is None or df.empty:
            return []

        sem_results = detect_all_columns(df, target_col=target_col, overrides=semantic_overrides)
        analysis = []

        for col in df.columns:
            s = df[col]
            sem_info = sem_results.get(col, {})
            sem_type = sem_info.get("semantic_type", "")

            if not ScalingService.is_eligible_column(s, col, target_col=target_col, sem_type=sem_type):
                continue

            clean = s.dropna()
            mean_val = float(clean.mean()) if len(clean) > 0 else 0.0
            std_val = float(clean.std()) if len(clean) > 1 else 0.0
            min_val = float(clean.min()) if len(clean) > 0 else 0.0
            max_val = float(clean.max()) if len(clean) > 0 else 0.0
            skew_val = float(clean.skew()) if len(clean) > 2 else 0.0

            rec_method, justification = ScalingService.recommend_scaling(s)

            analysis.append({
                "column": col,
                "min": round(min_val, 3),
                "max": round(max_val, 3),
                "mean": round(mean_val, 3),
                "std": round(std_val, 3),
                "skew": round(skew_val, 3),
                "missing_count": int(s.isna().sum()),
                "unique_count": int(clean.nunique()),
                "semantic_type": sem_type or "Numérique continu",
                "recommended_method": rec_method,
                "justification": justification,
            })

        return analysis

    @staticmethod
    def preview_scaling(
        df: pd.DataFrame,
        column: str,
        method: str,
    ) -> Dict[str, Any]:
        """
        Génère un aperçu avant / après de la mise à l'échelle sans modifier le DataFrame actif.
        """
        if column not in df.columns:
            return {"error": f"Colonne '{column}' introuvable dans le jeu de données."}

        s_before = df[column]
        if not pd.api.types.is_numeric_dtype(s_before):
            return {"error": f"La colonne '{column}' n'est pas numérique."}

        clean_idx = s_before.dropna().index
        if len(clean_idx) == 0:
            return {"error": f"La colonne '{column}' ne contient aucune valeur non nulle."}

        method_upper = method.upper()
        if method_upper in ("STANDARD", "ZSCORE", "STANDARDIZATION"):
            scaler = StandardScaler()
            method_label = "Standardisation Z-Score (StandardScaler)"
        elif method_upper in ("MINMAX", "NORMALIZATION", "NORMALISATION"):
            scaler = MinMaxScaler()
            method_label = "Normalisation Min-Max [0, 1] (MinMaxScaler)"
        else:
            return {"error": f"Méthode de mise à l'échelle inconnue : '{method}'"}

        # Fit & Transform preserving indices
        transformed_vals = scaler.fit_transform(df.loc[clean_idx, [column]])
        s_after = s_before.copy()
        s_after.loc[clean_idx] = transformed_vals.flatten()

        clean_b = s_before.dropna()
        clean_a = s_after.dropna()

        stats_before = {
            "min": round(float(clean_b.min()), 3),
            "max": round(float(clean_b.max()), 3),
            "mean": round(float(clean_b.mean()), 3),
            "std": round(float(clean_b.std()), 3),
        }

        stats_after = {
            "min": round(float(clean_a.min()), 3),
            "max": round(float(clean_a.max()), 3),
            "mean": round(float(clean_a.mean()), 3),
            "std": round(float(clean_a.std()), 3),
        }

        # 5 sample rows before vs after
        sample_indices = df.head(5).index
        sample_before = df.loc[sample_indices, [column]].replace({np.nan: None}).to_dict(orient="records")
        sample_after_df = pd.DataFrame({column: s_after.loc[sample_indices]})
        sample_after = sample_after_df.replace({np.nan: None}).to_dict(orient="records")

        # Round sample values for clean display
        for row in sample_after:
            if row.get(column) is not None:
                try:
                    row[column] = round(float(row[column]), 4)
                except (ValueError, TypeError):
                    pass

        return {
            "column": column,
            "method": method_upper,
            "stats_before": stats_before,
            "stats_after": stats_after,
            "sample_before": sample_before,
            "sample_after": sample_after,
            "rows_before": len(df),
            "rows_after": len(df),
            "affected_rows": len(clean_idx),
            "imputed_value_str": f"{method_label} appliquée sur '{column}' ({len(clean_idx)} observations).",
        }

    @staticmethod
    def apply_scaling(
        df: pd.DataFrame,
        column: str,
        method: str,
    ) -> Tuple[pd.DataFrame, str]:
        """
        Applique la mise à l'échelle sur la colonne (ou toutes les colonnes éligibles)
        et retourne le DataFrame transformé avec sa description textuelle.
        """
        if column not in df.columns:
            return df, f"Erreur : colonne '{column}' introuvable."

        s = df[column]
        if not pd.api.types.is_numeric_dtype(s):
            return df, f"Erreur : la colonne '{column}' n'est pas numérique."

        clean_idx = s.dropna().index
        if len(clean_idx) == 0:
            return df, f"Aucune valeur non nulle à mettre à l'échelle dans '{column}'."

        method_upper = method.upper()
        if method_upper in ("STANDARD", "ZSCORE", "STANDARDIZATION"):
            scaler = StandardScaler()
            desc = f"Standardisation Z-Score (StandardScaler) de '{column}' (μ=0, σ=1)"
        elif method_upper in ("MINMAX", "NORMALIZATION", "NORMALISATION"):
            scaler = MinMaxScaler()
            desc = f"Normalisation Min-Max [0, 1] (MinMaxScaler) de '{column}'"
        else:
            return df, f"Erreur : méthode '{method}' non reconnue."

        transformed_vals = scaler.fit_transform(df.loc[clean_idx, [column]])
        df_out = df.copy()
        df_out.loc[clean_idx, column] = transformed_vals.flatten()
        df_out.index = df.index

        return df_out, desc
