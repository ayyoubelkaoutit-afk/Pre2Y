from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import pandas as pd


class DuplicateService:
    @staticmethod
    def detect_duplicates(df: pd.DataFrame, subset_columns: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Détecte les lignes dupliquées (sur l'ensemble ou un sous-ensemble de variables)
        ET détecte les colonnes identiques (ayant exactement les mêmes valeurs sur toutes les lignes).
        """
        if df is None or df.empty:
            return {
                "total_rows": 0,
                "total_cols": 0,
                "duplicate_count": 0,
                "duplicate_pct": 0.0,
                "redundant_count": 0,
                "subset_columns": [],
                "sample_duplicates": [],
                "duplicate_column_groups": []
            }

        cols = subset_columns if subset_columns and len(subset_columns) > 0 else None
        total_rows = len(df)
        total_cols = len(df.columns)

        # 1. Détection des lignes dupliquées
        is_dup_all = df.duplicated(subset=cols, keep=False)
        duplicate_count = int(is_dup_all.sum())
        duplicate_pct = round(float(duplicate_count / total_rows * 100), 2) if total_rows > 0 else 0.0
        redundant_count = int(df.duplicated(subset=cols, keep="first").sum())

        sample_duplicates = []
        if duplicate_count > 0:
            dup_df = df[is_dup_all]
            if cols:
                dup_df = dup_df.sort_values(by=cols)
            sample_duplicates = dup_df.head(20).replace({np.nan: None}).to_dict(orient="records")

        # 2. Détection des colonnes dupliquées (identiques valeur par valeur)
        duplicate_column_groups: List[Dict[str, Any]] = []
        checked_cols = set()
        col_list = list(df.columns)

        for i in range(len(col_list)):
            col_a = col_list[i]
            if col_a in checked_cols:
                continue

            group = [col_a]
            s_a = df[col_a]

            for j in range(i + 1, len(col_list)):
                col_b = col_list[j]
                if col_b in checked_cols:
                    continue

                s_b = df[col_b]

                # Check if identical, handling nulls properly
                # If dtypes are compatible or object:
                try:
                    # Both null or equal
                    both_null = s_a.isna() & s_b.isna()
                    equals = (s_a == s_b) | both_null
                    if equals.all():
                        group.append(col_b)
                        checked_cols.add(col_b)
                except Exception:
                    pass

            if len(group) > 1:
                checked_cols.add(col_a)
                duplicate_column_groups.append({
                    "primary_column": col_a,
                    "duplicate_columns": group[1:],
                    "all_columns": group,
                    "sample_value": str(s_a.dropna().iloc[0]) if len(s_a.dropna()) > 0 else "null"
                })

        return {
            "total_rows": total_rows,
            "total_cols": total_cols,
            "duplicate_count": duplicate_count,
            "redundant_count": redundant_count,
            "duplicate_pct": duplicate_pct,
            "subset_columns": cols if cols else list(df.columns),
            "sample_duplicates": sample_duplicates,
            "duplicate_column_groups": duplicate_column_groups
        }

    @staticmethod
    def preview_duplicate_removal(
        df: pd.DataFrame,
        subset_columns: Optional[List[str]] = None,
        strategy: str = "first"  # "first", "last", "none", "keep_all"
    ) -> Dict[str, Any]:
        """Aperçu de la déduplication sans altérer le jeu de données."""
        cols = subset_columns if subset_columns and len(subset_columns) > 0 else None
        total_rows_before = len(df)

        if strategy == "keep_all":
            return {
                "strategy": strategy,
                "rows_before": total_rows_before,
                "rows_after": total_rows_before,
                "rows_removed": 0,
                "sample_removed": []
            }

        keep_val = "first" if strategy == "first" else "last" if strategy == "last" else False
        is_dup = df.duplicated(subset=cols, keep=keep_val)
        rows_removed = int(is_dup.sum())
        rows_after = total_rows_before - rows_removed

        sample_removed = df[is_dup].head(10).replace({np.nan: None}).to_dict(orient="records")

        return {
            "strategy": strategy,
            "subset_columns": cols if cols else list(df.columns),
            "rows_before": total_rows_before,
            "rows_after": rows_after,
            "rows_removed": rows_removed,
            "pct_removed": round(float(rows_removed / total_rows_before * 100), 2) if total_rows_before > 0 else 0.0,
            "sample_removed": sample_removed
        }

    @staticmethod
    def handle_duplicates(
        df: pd.DataFrame,
        subset_columns: Optional[List[str]] = None,
        strategy: str = "first"
    ) -> Tuple[pd.DataFrame, str]:
        """Applique la déduplication de lignes selon la stratégie choisie."""
        cols = subset_columns if subset_columns and len(subset_columns) > 0 else None
        rows_before = len(df)

        if strategy == "keep_all":
            return df, "Conservation de tous les doublons (aucune ligne supprimée)"

        keep_val = "first" if strategy == "first" else "last" if strategy == "last" else False
        df_cleaned = df.drop_duplicates(subset=cols, keep=keep_val).reset_index(drop=True)
        rows_removed = rows_before - len(df_cleaned)

        strategy_labels = {
            "first": "conservation des premières occurrences",
            "last": "conservation des dernières occurrences",
            "none": "suppression de toutes les occurrences de doublons"
        }
        lbl = strategy_labels.get(strategy, strategy)
        col_desc = f"basé sur les variables {cols}" if cols else "basé sur l'ensemble des variables"
        desc = f"Suppression de {rows_removed} lignes en doublon ({lbl}) {col_desc}"

        return df_cleaned, desc

    @staticmethod
    def preview_drop_columns(df: pd.DataFrame, columns_to_drop: List[str]) -> Dict[str, Any]:
        """Aperçu de la suppression de colonnes dupliquées."""
        valid_cols = [c for c in columns_to_drop if c in df.columns]
        cols_before = len(df.columns)
        cols_after = cols_before - len(valid_cols)
        sample_before = df[valid_cols].head(8).replace({np.nan: None}).to_dict(orient="records") if valid_cols else []

        return {
            "columns_to_drop": valid_cols,
            "cols_before": cols_before,
            "cols_after": cols_after,
            "rows_before": len(df),
            "rows_after": len(df),
            "affected_rows": len(df),
            "imputed_value_str": f"Suppression de {len(valid_cols)} colonne(s) identique(s) : {', '.join(valid_cols)}",
            "sample_before": sample_before,
            "sample_after": []
        }

    @staticmethod
    def drop_duplicate_columns(df: pd.DataFrame, columns_to_drop: List[str]) -> Tuple[pd.DataFrame, str]:
        """Supprime les colonnes dupliquées sélectionnées."""
        valid_cols = [c for c in columns_to_drop if c in df.columns]
        if not valid_cols:
            return df, "Aucune colonne valide à supprimer."

        df_out = df.drop(columns=valid_cols)
        desc = f"Suppression de {len(valid_cols)} colonne(s) dupliquée(s) : {', '.join(valid_cols)}"
        return df_out, desc
