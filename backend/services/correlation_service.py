from typing import Dict, List, Any, Optional
import numpy as np
import pandas as pd


class CorrelationService:
    @staticmethod
    def get_correlation_matrix(df: pd.DataFrame, method: str = "pearson") -> Dict[str, Any]:
        """Calcule la matrice de corrélation (Pearson ou Spearman) et isole les paires les plus fortes."""
        num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
        if len(num_cols) < 2:
            return {
                "method": method,
                "columns": num_cols,
                "matrix": [],
                "top_positive": [],
                "top_negative": [],
                "message": "Au moins 2 variables numériques sont requises pour l'analyse de corrélation."
            }

        corr_df = df[num_cols].corr(method=method)

        matrix = []
        for col_y in num_cols:
            row = []
            for col_x in num_cols:
                val = corr_df.loc[col_y, col_x]
                row.append(round(float(val), 3) if pd.notna(val) else None)
            matrix.append(row)

        pairs = []
        for i in range(len(num_cols)):
            for j in range(i + 1, len(num_cols)):
                c1, c2 = num_cols[i], num_cols[j]
                val = corr_df.loc[c1, c2]
                if pd.notna(val):
                    val_float = round(float(val), 4)
                    pairs.append({
                        "feature1": c1,
                        "feature2": c2,
                        "correlation": val_float,
                        "abs_correlation": abs(val_float),
                        "direction": "Positive" if val_float > 0 else "Négative" if val_float < 0 else "Neutre",
                        "strength": CorrelationService._interpret_strength(val_float),
                        "explanation": CorrelationService._generate_explanation(c1, c2, val_float)
                    })

        top_positive = sorted([p for p in pairs if p["correlation"] > 0], key=lambda x: x["correlation"], reverse=True)[:8]
        top_negative = sorted([p for p in pairs if p["correlation"] < 0], key=lambda x: x["correlation"])[:8]

        return {
            "method": method,
            "columns": num_cols,
            "matrix": matrix,
            "pairs": pairs,
            "top_positive": top_positive,
            "top_negative": top_negative
        }

    @staticmethod
    def get_scatter_data(
        df: pd.DataFrame,
        feature_x: str,
        feature_y: str,
        target_column: Optional[str] = None,
        max_points: int = 800
    ) -> Dict[str, Any]:
        """Génère les points du nuage bivarié avec droite de régression linéaire."""
        if feature_x not in df.columns or feature_y not in df.columns:
            return {"error": "Variables sélectionnées introuvables dans le jeu de données."}

        cols_to_pull = [feature_x, feature_y]
        has_target = target_column and target_column in df.columns and target_column not in cols_to_pull
        if has_target:
            cols_to_pull.append(target_column)

        clean_df = df[cols_to_pull].dropna()
        if len(clean_df) == 0:
            return {"error": "Aucun point de données non nul pour les variables choisies."}

        if len(clean_df) > max_points:
            sampled_df = clean_df.sample(n=max_points, random_state=42)
        else:
            sampled_df = clean_df

        x_vals = clean_df[feature_x].values
        y_vals = clean_df[feature_y].values

        try:
            poly_fit = np.polyfit(x_vals, y_vals, 1)
            slope = float(poly_fit[0])
            intercept = float(poly_fit[1])
            x_min, x_max = float(x_vals.min()), float(x_vals.max())
            trendline = [
                {"x": round(x_min, 3), "y": round(slope * x_min + intercept, 3)},
                {"x": round(x_max, 3), "y": round(slope * x_max + intercept, 3)}
            ]
        except Exception:
            slope, intercept = 0.0, 0.0
            trendline = []

        r_val = float(clean_df[[feature_x, feature_y]].corr().iloc[0, 1])
        r2_val = round(r_val ** 2, 4) if pd.notna(r_val) else 0.0

        points = []
        for _, row in sampled_df.iterrows():
            pt = {
                "x": round(float(row[feature_x]), 3),
                "y": round(float(row[feature_y]), 3)
            }
            if has_target:
                pt["target"] = str(row[target_column])
            points.append(pt)

        return {
            "feature_x": feature_x,
            "feature_y": feature_y,
            "correlation": round(r_val, 4) if pd.notna(r_val) else 0.0,
            "r_squared": r2_val,
            "slope": round(slope, 4),
            "intercept": round(intercept, 4),
            "trendline": trendline,
            "points": points,
            "total_points": len(clean_df),
            "sampled_points": len(points),
            "target_column": target_column if has_target else None
        }

    @staticmethod
    def _interpret_strength(r: float) -> str:
        abs_r = abs(r)
        if abs_r >= 0.8:
            return "Très forte"
        elif abs_r >= 0.6:
            return "Forte"
        elif abs_r >= 0.4:
            return "Modérée"
        elif abs_r >= 0.2:
            return "Faible"
        else:
            return "Négligeable"

    @staticmethod
    def _generate_explanation(f1: str, f2: str, r: float) -> str:
        strength = CorrelationService._interpret_strength(r).lower()
        if r > 0:
            return f"Corrélation {strength} positive (r = {r:.3f}). Lorsque '{f1}' augmente, '{f2}' tend globalement à augmenter conjointement."
        elif r < 0:
            return f"Corrélation {strength} négative (r = {r:.3f}). Lorsque '{f1}' augmente, '{f2}' tend à diminuer de manière inverse."
        else:
            return f"Aucune corrélation linéaire détectée entre '{f1}' et '{f2}'."
