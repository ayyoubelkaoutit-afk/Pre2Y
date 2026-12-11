from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.impute import KNNImputer
from sklearn.preprocessing import StandardScaler
from services.semantic_type_detector import detect_all_columns


class ImputerModel:
    """
    Fits imputation parameters on reference/train data and transforms datasets consistently.
    Prevents data leakage by adhering to the fit/transform pattern.
    """
    def __init__(self, method: str, custom_value: Optional[str] = None, k_neighbors: int = 5):
        self.method = method
        self.custom_value = custom_value
        self.k_neighbors = k_neighbors
        self.learned_value: Any = None
        self.scaler: Optional[StandardScaler] = None
        self.knn_imputer: Optional[KNNImputer] = None
        self.knn_numeric_cols: List[str] = []

    def fit(self, df: pd.DataFrame, feature: str) -> 'ImputerModel':
        s = df[feature]
        is_num = pd.api.types.is_numeric_dtype(s)

        if self.method == "mean" and is_num:
            clean = s.dropna()
            self.learned_value = float(clean.mean()) if len(clean) > 0 else 0.0
        elif self.method == "median" and is_num:
            clean = s.dropna()
            self.learned_value = float(clean.median()) if len(clean) > 0 else 0.0
        elif self.method == "mode":
            mode_series = s.dropna().mode()
            if len(mode_series) > 0:
                self.learned_value = mode_series[0]
            else:
                self.learned_value = 0.0 if is_num else "Inconnu"
        elif self.method == "knn" and is_num:
            # Fit scaler and KNNImputer on all numeric columns
            self.knn_numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
            num_data = df[self.knn_numeric_cols].values
            self.scaler = StandardScaler()
            # Standardize numeric features so high-magnitude columns don't dominate Euclidean distance
            scaled_num = self.scaler.fit_transform(num_data)
            self.knn_imputer = KNNImputer(n_neighbors=self.k_neighbors)
            self.knn_imputer.fit(scaled_num)
        elif self.method == "unknown":
            self.learned_value = "Inconnu"
        elif self.method == "custom":
            val = self.custom_value
            if is_num:
                try:
                    val = float(self.custom_value)
                except (ValueError, TypeError):
                    val = 0.0
            self.learned_value = val
        return self

    def transform(self, df: pd.DataFrame, feature: str) -> pd.DataFrame:
        df_out = df.copy()
        s = df_out[feature]
        is_num = pd.api.types.is_numeric_dtype(s)

        if self.method in ["mean", "median", "mode", "unknown", "custom"]:
            val = self.learned_value
            if val is not None:
                df_out[feature] = s.fillna(val)
        elif self.method == "knn" and is_num:
            if self.knn_imputer is not None and self.scaler is not None and self.knn_numeric_cols:
                # Align columns
                avail_cols = [c for c in self.knn_numeric_cols if c in df_out.columns]
                if avail_cols == self.knn_numeric_cols:
                    scaled_num = self.scaler.transform(df_out[self.knn_numeric_cols].values)
                    imputed_scaled = self.knn_imputer.transform(scaled_num)
                    # Inverse-transform back to original scale
                    imputed_original = self.scaler.inverse_transform(imputed_scaled)
                    df_out[self.knn_numeric_cols] = imputed_original
                else:
                    # Fallback if columns mismatch
                    clean = s.dropna()
                    df_out[feature] = s.fillna(float(clean.median()) if len(clean) > 0 else 0.0)
        elif self.method == "drop_rows":
            df_out = df_out.dropna(subset=[feature]).reset_index(drop=True)

        return df_out


class MissingService:
    @staticmethod
    def detect_missing_values(
        df: pd.DataFrame,
        semantic_overrides: Optional[Dict[str, str]] = None,
        target_col: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Détecte les valeurs manquantes sur toutes les variables et génère des recommandations
        contextuelles et justifiées basées sur les types sémantiques.
        """
        if df is None or df.empty:
            return {"features": [], "total_missing_cells": 0, "rows_with_missing": 0}

        total_rows = len(df)
        features_info = []
        total_missing_cells = 0
        rows_with_missing = int(df.isna().any(axis=1).sum())

        # Resolve semantic types
        sem_types_map = detect_all_columns(df, target_col=target_col, overrides=semantic_overrides)

        for col in df.columns:
            s = df[col]
            missing_count = int(s.isna().sum())
            missing_pct = round(float(missing_count / total_rows * 100), 2)
            is_raw_num = pd.api.types.is_numeric_dtype(s)
            total_missing_cells += missing_count

            sem_info = sem_types_map.get(col, {})
            sem_type = sem_info.get("semantic_type", "Catégorielle nominale" if not is_raw_num else "Numérique continu")

            recommendation = "None"
            justification = "Aucune valeur manquante détectée."
            valid_methods = []

            # Check if semantic type is numeric (even if stored as string/object)
            is_semantic_numeric = sem_type in ["Numérique continu", "Numérique discret"] or is_raw_num

            if missing_count > 0:
                clean_s = s.dropna()

                if sem_type in ["Identifiant"]:
                    valid_methods = ["drop_rows", "unknown", "custom"]
                    recommendation = "drop_rows"
                    justification = (
                        f"Variable identifiant ({missing_count} valeurs manquantes). "
                        f"La suppression des lignes est préconisée car imputer un identifiant unique est méthodologiquement invalide."
                    )
                elif sem_type in ["Temporelle"]:
                    valid_methods = ["drop_rows", "mode", "unknown", "custom"]
                    recommendation = "drop_rows" if missing_pct > 15 else "mode"
                    if recommendation == "drop_rows":
                        justification = (
                            f"Variable temporelle avec {missing_pct}% de valeurs manquantes. "
                            f"Suppression des lignes recommandée pour éviter de fausser l'ordonnancement temporel."
                        )
                    else:
                        justification = (
                            f"Variable temporelle avec faible taux d'absence ({missing_pct}%). "
                            f"Le mode permet de préserver les observations."
                        )
                elif is_semantic_numeric:
                    valid_methods = ["median", "mean", "mode", "knn", "drop_rows"]

                    # Attempt numeric conversion if stored as string
                    numeric_clean = pd.to_numeric(clean_s, errors="coerce").dropna()
                    if len(numeric_clean) > 0:
                        skew = float(numeric_clean.skew()) if len(numeric_clean) > 2 else 0.0
                        q1 = float(numeric_clean.quantile(0.25))
                        q3 = float(numeric_clean.quantile(0.75))
                        iqr = q3 - q1
                        outliers_cnt = int(((numeric_clean < (q1 - 1.5 * iqr)) | (numeric_clean > (q3 + 1.5 * iqr))).sum())
                        outliers_ratio = outliers_cnt / len(numeric_clean)

                        if missing_pct > 60:
                            recommendation = "median"
                            justification = (
                                f"Taux élevé d'absence ({missing_pct}%). Médiane recommandée pour limiter la déformation de l'écart-type ; "
                                f"envisagez de supprimer la variable si non informative."
                            )
                        elif abs(skew) > 1.0 or outliers_ratio > 0.05:
                            recommendation = "median"
                            justification = (
                                f"Distribution asymétrique (asymétrie = {skew:.2f}) avec {outliers_cnt} valeurs aberrantes ({outliers_ratio*100:.1f}%). "
                                f"La médiane est robuste aux valeurs extrêmes."
                            )
                        elif sem_type == "Numérique discret" or (numeric_clean.nunique() <= 10 and (numeric_clean % 1 == 0).all()):
                            recommendation = "mode"
                            justification = (
                                f"Variable numérique discrète ({numeric_clean.nunique()} modalités). "
                                f"Le mode préserve le caractère entier/discret des observations sans introduire de décimales."
                            )
                        else:
                            recommendation = "mean"
                            justification = (
                                f"Distribution quasi-symétrique (asymétrie = {skew:.2f}). "
                                f"La moyenne préserve l'espérance mathématique de la variable continue."
                            )
                    else:
                        recommendation = "drop_rows"
                        justification = f"Colonne numérique non convertible ({missing_count} valeurs manquantes)."
                elif sem_type in ("Catégorielle ordinale",):
                    valid_methods = ["mode", "unknown", "custom", "drop_rows"]
                    recommendation = "mode"
                    justification = f"Variable catégorielle ordinale ({clean_s.nunique()} classes). Le mode préserve la structure ordonnée."
                else:
                    # Categorical / High-cardinality categorical
                    valid_methods = ["mode", "unknown", "custom", "drop_rows"]
                    if missing_pct > 25:
                        recommendation = "unknown"
                        justification = (
                            f"Taux d'absence élevé ({missing_pct}%). "
                            f"L'imputation par la catégorie 'Inconnu' préserve l'information d'absence sans biaiser les proportions des modalités réelles."
                        )
                    else:
                        mode_vals = clean_s.mode()
                        if len(mode_vals) > 0:
                            top_val = mode_vals[0]
                            top_pct = round(float((clean_s == top_val).sum() / max(len(clean_s), 1) * 100), 1)
                            # Only call it "dominant" if it actually represents >= 15% of data
                            if top_pct >= 15.0:
                                recommendation = "mode"
                                justification = (
                                    f"Le mode '{top_val}' représente {top_pct}% des observations. "
                                    f"L'imputation par le mode respecte le maximum de vraisemblance empirique."
                                )
                            else:
                                recommendation = "unknown"
                                justification = (
                                    f"Le mode le plus fréquent n'atteint que {top_pct}% (< 15%). "
                                    f"La modalité n'étant pas dominante, la catégorie 'Inconnu' est recommandée pour éviter d'introduire un biais artificiel."
                                )
                        else:
                            recommendation = "unknown"
                            justification = "Aucune modalité observable. La catégorie 'Inconnu' évite tout biais catégoriel."

            features_info.append({
                "feature": col,
                "is_numeric": is_raw_num or is_semantic_numeric,
                "semantic_type": sem_type,
                "missing_count": missing_count,
                "missing_pct": missing_pct,
                "recommended_method": recommendation,
                "justification": justification,
                "available_methods": valid_methods,
                "status": "pending" if missing_count > 0 else "clean"
            })

        return {
            "features": features_info,
            "total_missing_cells": total_missing_cells,
            "rows_with_missing": rows_with_missing,
            "total_rows": total_rows,
            "total_cols": len(df.columns)
        }

    @staticmethod
    def preview_imputation(
        df: pd.DataFrame,
        feature: str,
        method: str,
        custom_value: Optional[str] = None,
        k_neighbors: int = 5
    ) -> Dict[str, Any]:
        """Aperçu avant/après de l'imputation sans modifier le jeu de données, utilisant ImputerModel."""
        if feature not in df.columns:
            return {"error": f"Variable {feature} introuvable"}

        s = df[feature]
        missing_mask = s.isna()
        missing_count = int(missing_mask.sum())

        if missing_count == 0:
            return {"message": "Aucune valeur manquante dans cette variable.", "affected_rows": 0}

        is_num = pd.api.types.is_numeric_dtype(s)
        stats_before = {}
        if is_num:
            clean_s = s.dropna()
            stats_before = {
                "mean": round(float(clean_s.mean()), 3) if len(clean_s) > 0 else None,
                "std": round(float(clean_s.std()), 3) if len(clean_s) > 1 else None,
                "median": round(float(clean_s.median()), 3) if len(clean_s) > 0 else None,
                "missing_count": missing_count
            }
        else:
            stats_before = {
                "unique_count": int(s.nunique(dropna=True)),
                "missing_count": missing_count
            }

        # Apply fit and transform
        model = ImputerModel(method=method, custom_value=custom_value, k_neighbors=k_neighbors)
        model.fit(df, feature)
        df_copy = model.transform(df, feature)

        imputed_value_str = ""
        if method == "mean" and is_num:
            imputed_value_str = f"Moyenne : {round(model.learned_value, 3)}"
        elif method == "median" and is_num:
            imputed_value_str = f"Médiane : {round(model.learned_value, 3)}"
        elif method == "mode":
            imputed_value_str = f"Mode : {model.learned_value}"
        elif method == "knn" and is_num:
            imputed_value_str = f"Imputation KNN normalisée (k={k_neighbors})"
        elif method == "unknown":
            imputed_value_str = "Constante : 'Inconnu'"
        elif method == "custom":
            imputed_value_str = f"Valeur personnalisée : '{model.learned_value}'"
        elif method == "drop_rows":
            imputed_value_str = "Suppression des lignes contenant des valeurs manquantes"

        stats_after = {}
        s_after = df_copy[feature] if feature in df_copy.columns else pd.Series(dtype=float)
        if is_num:
            stats_after = {
                "mean": round(float(s_after.mean()), 3) if len(s_after) > 0 else None,
                "std": round(float(s_after.std()), 3) if len(s_after) > 1 else None,
                "median": round(float(s_after.median()), 3) if len(s_after) > 0 else None,
                "missing_count": int(s_after.isna().sum()) if len(s_after) > 0 else 0
            }
        else:
            stats_after = {
                "unique_count": int(s_after.nunique(dropna=True)) if len(s_after) > 0 else 0,
                "missing_count": int(s_after.isna().sum()) if len(s_after) > 0 else 0
            }

        missing_indices = df[missing_mask].index[:10].tolist()
        sample_before = df.loc[missing_indices].replace({np.nan: None}).to_dict(orient="records")
        # For drop_rows, these indices may not exist in df_copy
        avail_indices = [idx for idx in missing_indices if idx in df_copy.index]
        if avail_indices:
            sample_after = df_copy.loc[avail_indices].replace({np.nan: None}).to_dict(orient="records")
        else:
            sample_after = []

        return {
            "feature": feature,
            "method": method,
            "imputed_value_str": imputed_value_str,
            "affected_rows": missing_count,
            "stats_before": stats_before,
            "stats_after": stats_after,
            "sample_before": sample_before,
            "sample_after": sample_after,
            "rows_before": len(df),
            "rows_after": len(df_copy)
        }

    @staticmethod
    def apply_imputation(
        df: pd.DataFrame,
        feature: str,
        method: str,
        custom_value: Optional[str] = None,
        k_neighbors: int = 5
    ) -> Tuple[pd.DataFrame, str]:
        """Applique l'imputation sur la variable et retourne le DataFrame transformé avec sa description en français."""
        if feature not in df.columns:
            return df, f"Erreur : variable {feature} introuvable"

        s = df[feature]
        missing_count = int(s.isna().sum())
        is_num = pd.api.types.is_numeric_dtype(s)

        if missing_count == 0:
            return df, f"Aucune valeur manquante dans '{feature}'"

        model = ImputerModel(method=method, custom_value=custom_value, k_neighbors=k_neighbors)
        model.fit(df, feature)
        df_out = model.transform(df, feature)

        desc = ""
        if method == "mean" and is_num:
            desc = f"Imputation de {missing_count} valeurs manquantes dans '{feature}' par la Moyenne ({model.learned_value:.3f})"
        elif method == "median" and is_num:
            desc = f"Imputation de {missing_count} valeurs manquantes dans '{feature}' par la Médiane ({model.learned_value:.3f})"
        elif method == "mode":
            desc = f"Imputation de {missing_count} valeurs manquantes dans '{feature}' par le Mode ('{model.learned_value}')"
        elif method == "knn" and is_num:
            desc = f"Imputation de {missing_count} valeurs manquantes dans '{feature}' par KNN normalisé (k={k_neighbors})"
        elif method == "unknown":
            desc = f"Imputation de {missing_count} valeurs manquantes dans '{feature}' par la catégorie 'Inconnu'"
        elif method == "custom":
            desc = f"Imputation de {missing_count} valeurs manquantes dans '{feature}' par la valeur personnalisée ('{model.learned_value}')"
        elif method == "drop_rows":
            rows_dropped = len(df) - len(df_out)
            desc = f"Suppression de {rows_dropped} lignes contenant des valeurs manquantes dans '{feature}'"
        else:
            desc = f"Méthode d'imputation inconnue : {method}"

        return df_out, desc
