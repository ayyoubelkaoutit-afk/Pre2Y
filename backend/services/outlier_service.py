from typing import Dict, List, Any, Optional
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.preprocessing import PowerTransformer


class OutlierService:
    @staticmethod
    def detect_outliers(
        df: pd.DataFrame,
        feature: str,
        method: str = "iqr",
        iqr_multiplier: float = 1.5,
        z_threshold: float = 3.0
    ) -> Dict[str, Any]:
        """Détecte les valeurs aberrantes d'une variable numérique par IQR ou Z-score."""
        if feature not in df.columns:
            return {"error": f"Variable {feature} introuvable"}

        s = df[feature]
        if not pd.api.types.is_numeric_dtype(s):
            return {"error": f"La variable {feature} n'est pas numérique"}

        clean_s = s.dropna()
        if len(clean_s) == 0:
            return {"error": "La variable ne contient que des valeurs manquantes"}

        total_valid = len(clean_s)
        total_rows = len(df)

        q1 = float(clean_s.quantile(0.25))
        median = float(clean_s.median())
        q3 = float(clean_s.quantile(0.75))
        iqr = q3 - q1

        iqr_lower = q1 - iqr_multiplier * iqr
        iqr_upper = q3 + iqr_multiplier * iqr

        mean = float(clean_s.mean())
        std = float(clean_s.std()) if len(clean_s) > 1 else 1e-9
        z_lower = mean - z_threshold * std
        z_upper = mean + z_threshold * std

        if method == "iqr":
            lower_bound = iqr_lower
            upper_bound = iqr_upper
            outlier_mask = (s < lower_bound) | (s > upper_bound)
        else:
            lower_bound = z_lower
            upper_bound = z_upper
            z_scores = np.abs((s - mean) / (std if std > 0 else 1.0))
            outlier_mask = z_scores > z_threshold

        outlier_count = int(outlier_mask.sum())
        outlier_pct = round(float(outlier_count / total_valid * 100), 2) if total_valid > 0 else 0.0

        outlier_values = s[outlier_mask].dropna().tolist()
        sample_outliers = sorted(outlier_values)[:30]

        in_bounds = clean_s[(clean_s >= lower_bound) & (clean_s <= upper_bound)]
        whisker_low = float(in_bounds.min()) if len(in_bounds) > 0 else float(clean_s.min())
        whisker_high = float(in_bounds.max()) if len(in_bounds) > 0 else float(clean_s.max())

        boxplot_data = {
            "min": round(float(clean_s.min()), 3),
            "whisker_low": round(whisker_low, 3),
            "q1": round(q1, 3),
            "median": round(median, 3),
            "q3": round(q3, 3),
            "whisker_high": round(whisker_high, 3),
            "max": round(float(clean_s.max()), 3),
            "lower_bound": round(lower_bound, 3),
            "upper_bound": round(upper_bound, 3)
        }

        recommendation = "keep"
        justification = "Peu ou pas d'aberrations ; conserver les observations préserve la variance naturelle des données."
        skew = float(clean_s.skew()) if len(clean_s) > 2 else 0.0

        if outlier_count > 0:
            if abs(skew) > 1.5:
                recommendation = "transform_log"
                justification = f"Forte asymétrie ({skew:.2f}) avec {outlier_count} valeurs aberrantes ({outlier_pct}%). Une transformation logarithmique/puissance stabilise la distribution sans perte d'échantillons."
            elif outlier_pct > 5.0:
                recommendation = "cap"
                justification = f"Proportion notable d'aberrations ({outlier_pct}%). L'écrêtage (Winsorisation) restreint les valeurs aux bornes [{lower_bound:.2f}, {upper_bound:.2f}] sans réduire la taille d'échantillon."
            else:
                recommendation = "remove"
                justification = f"Faible proportion d'aberrations ({outlier_pct}%). La suppression des {outlier_count} lignes aberrantes assainit le jeu de données avec une perte minimale."

        return {
            "feature": feature,
            "method": method,
            "outlier_count": outlier_count,
            "outlier_pct": outlier_pct,
            "lower_bound": round(lower_bound, 3),
            "upper_bound": round(upper_bound, 3),
            "boxplot_data": boxplot_data,
            "sample_outliers": sample_outliers,
            "recommended_treatment": recommendation,
            "justification": justification,
            "stats": {
                "mean": round(mean, 3),
                "std": round(std, 3),
                "median": round(median, 3),
                "skewness": round(skew, 3),
                "total_rows": total_rows
            }
        }

    @staticmethod
    def preview_treatment(
        df: pd.DataFrame,
        feature: str,
        treatment: str,
        method: str = "iqr",
        iqr_multiplier: float = 1.5,
        z_threshold: float = 3.0
    ) -> Dict[str, Any]:
        """Aperçu avant/après de l'impact du traitement des valeurs aberrantes."""
        if feature not in df.columns:
            return {"error": f"Variable {feature} introuvable"}

        s = df[feature]
        clean_s = s.dropna()
        if len(clean_s) == 0:
            return {"error": "La variable ne contient que des valeurs nulles"}

        if method == "iqr":
            q1 = float(clean_s.quantile(0.25))
            q3 = float(clean_s.quantile(0.75))
            iqr = q3 - q1
            lower_bound = q1 - iqr_multiplier * iqr
            upper_bound = q3 + iqr_multiplier * iqr
            outlier_mask = (s < lower_bound) | (s > upper_bound)
        else:
            mean = float(clean_s.mean())
            std = float(clean_s.std()) if len(clean_s) > 1 else 1e-9
            lower_bound = mean - z_threshold * std
            upper_bound = mean + z_threshold * std
            outlier_mask = np.abs((s - mean) / (std if std > 0 else 1.0)) > z_threshold

        outlier_count = int(outlier_mask.sum())
        df_after = df.copy()

        if treatment == "keep":
            pass
        elif treatment == "remove":
            df_after = df_after[~outlier_mask]
        elif treatment == "cap":
            df_after[feature] = df_after[feature].clip(lower=lower_bound, upper=upper_bound)
        elif treatment == "transform_log":
            min_val = clean_s.min()
            shift = (1.0 - min_val) if min_val <= 0 else 0.0
            df_after[feature] = np.log1p(df_after[feature] + shift)
        elif treatment == "transform_sqrt":
            min_val = clean_s.min()
            shift = -min_val if min_val < 0 else 0.0
            df_after[feature] = np.sqrt(df_after[feature] + shift)
        elif treatment == "transform_yeo":
            pt = PowerTransformer(method="yeo-johnson")
            valid_vals = df_after[[feature]].dropna()
            transformed = pt.fit_transform(valid_vals)
            df_after.loc[valid_vals.index, feature] = transformed.flatten()

        s_after = df_after[feature].dropna()

        stats_before = {
            "count": len(clean_s),
            "mean": round(float(clean_s.mean()), 3),
            "std": round(float(clean_s.std()), 3) if len(clean_s) > 1 else 0.0,
            "median": round(float(clean_s.median()), 3),
            "min": round(float(clean_s.min()), 3),
            "max": round(float(clean_s.max()), 3),
            "skewness": round(float(clean_s.skew()), 3) if len(clean_s) > 2 else 0.0,
            "outlier_count": outlier_count
        }

        if len(s_after) > 0:
            q1_a = float(s_after.quantile(0.25))
            q3_a = float(s_after.quantile(0.75))
            iqr_a = q3_a - q1_a
            new_outliers = int(((s_after < (q1_a - 1.5 * iqr_a)) | (s_after > (q3_a + 1.5 * iqr_a))).sum())
            stats_after = {
                "count": len(s_after),
                "mean": round(float(s_after.mean()), 3),
                "std": round(float(s_after.std()), 3) if len(s_after) > 1 else 0.0,
                "median": round(float(s_after.median()), 3),
                "min": round(float(s_after.min()), 3),
                "max": round(float(s_after.max()), 3),
                "skewness": round(float(s_after.skew()), 3) if len(s_after) > 2 else 0.0,
                "outlier_count": new_outliers
            }
        else:
            stats_after = stats_before.copy()

        return {
            "feature": feature,
            "treatment": treatment,
            "method": method,
            "affected_rows": outlier_count,
            "rows_before": len(df),
            "rows_after": len(df_after),
            "stats_before": stats_before,
            "stats_after": stats_after
        }

    @staticmethod
    def apply_treatment(
        df: pd.DataFrame,
        feature: str,
        treatment: str,
        method: str = "iqr",
        iqr_multiplier: float = 1.5,
        z_threshold: float = 3.0
    ) -> (pd.DataFrame, str):
        """Applique le traitement des aberrations et retourne le DataFrame nettoyé avec sa description."""
        if feature not in df.columns:
            return df, f"Erreur : variable {feature} introuvable"

        s = df[feature]
        clean_s = s.dropna()
        if len(clean_s) == 0:
            return df, "Aucune valeur numérique à traiter"

        if method == "iqr":
            q1 = float(clean_s.quantile(0.25))
            q3 = float(clean_s.quantile(0.75))
            iqr = q3 - q1
            lower_bound = q1 - iqr_multiplier * iqr
            upper_bound = q3 + iqr_multiplier * iqr
            outlier_mask = (s < lower_bound) | (s > upper_bound)
            bounds_str = f"[{lower_bound:.2f}, {upper_bound:.2f}]"
        else:
            mean = float(clean_s.mean())
            std = float(clean_s.std()) if len(clean_s) > 1 else 1e-9
            lower_bound = mean - z_threshold * std
            upper_bound = mean + z_threshold * std
            outlier_mask = np.abs((s - mean) / (std if std > 0 else 1.0)) > z_threshold
            bounds_str = f"[{lower_bound:.2f}, {upper_bound:.2f}] (z={z_threshold})"

        outlier_count = int(outlier_mask.sum())
        df_out = df.copy()

        if treatment == "keep":
            return df, f"Conservation de {outlier_count} valeurs aberrantes dans '{feature}' sans modification"
        elif treatment == "remove":
            df_out = df_out[~outlier_mask].reset_index(drop=True)
            desc = f"Suppression de {outlier_count} lignes aberrantes dans '{feature}' en dehors de {bounds_str}"
        elif treatment == "cap":
            df_out[feature] = df_out[feature].clip(lower=lower_bound, upper=upper_bound)
            desc = f"Écrêtage (Winsorisation) de {outlier_count} valeurs aberrantes dans '{feature}' aux bornes {bounds_str}"
        elif treatment == "transform_log":
            min_val = clean_s.min()
            shift = (1.0 - min_val) if min_val <= 0 else 0.0
            df_out[feature] = np.log1p(df_out[feature] + shift)
            desc = f"Application de la transformation Log1p à '{feature}' (décalage={shift:.2f}) pour normaliser la distribution"
        elif treatment == "transform_sqrt":
            min_val = clean_s.min()
            shift = -min_val if min_val < 0 else 0.0
            df_out[feature] = np.sqrt(df_out[feature] + shift)
            desc = f"Application de la transformation Racine Carrée à '{feature}'"
        elif treatment == "transform_yeo":
            pt = PowerTransformer(method="yeo-johnson")
            valid_vals = df_out[[feature]].dropna()
            transformed = pt.fit_transform(valid_vals)
            df_out.loc[valid_vals.index, feature] = transformed.flatten()
            desc = f"Application de la transformation Yeo-Johnson à '{feature}'"
        else:
            desc = f"Traitement inconnu : {treatment}"

        return df_out, desc
