from typing import Dict, Any, Optional
import numpy as np
import pandas as pd


class ProfilingService:
    """
    Service for generating descriptive statistics and data profiling (describe()).
    Respects active DataFrame dtypes as well as semantic_overrides so columns
    overridden to 'Numérique continu' or 'Numérique discret' are seamlessly
    profiled under NUMERICAL statistics.
    """

    @staticmethod
    def get_descriptive_statistics(
        df: pd.DataFrame,
        semantic_overrides: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Detailed descriptive statistics for numerical and categorical features.
        Columns marked as 'Numérique continu' or 'Numérique discret' via semantic_overrides
        or pandas numeric dtypes are placed in the 'numerical' section.
        """
        if df is None or df.empty:
            return {"numerical": {}, "categorical": {}}

        overrides = semantic_overrides or {}

        numerical_cols = []
        categorical_cols = []

        for col in df.columns:
            sem_type = overrides.get(col)
            is_num_dtype = pd.api.types.is_numeric_dtype(df[col])

            if sem_type in ["Numérique continu", "Numérique discret"] or (is_num_dtype and sem_type not in ["Catégorielle nominale", "Catégorielle ordinale", "Identifiant", "Temporelle", "Textuelle", "Multimédia"]):
                numerical_cols.append(col)
            else:
                categorical_cols.append(col)

        # 1. Numerical statistics via describe() and extra metrics
        num_stats = {}
        for col in numerical_cols:
            s_raw = df[col]
            # Ensure series is numeric
            if pd.api.types.is_numeric_dtype(s_raw):
                s_num = s_raw
            else:
                s_num = pd.to_numeric(
                    s_raw.astype(str).str.replace(',', '.').str.strip(),
                    errors='coerce'
                )

            s_clean = s_num.dropna()
            missing_count = int(s_raw.isna().sum())
            missing_pct = round(float(missing_count / len(df) * 100), 2) if len(df) > 0 else 0.0

            if len(s_clean) > 0:
                desc = s_clean.describe().to_dict()
                col_stat = {k: round(float(v), 3) if pd.notna(v) else None for k, v in desc.items()}
                col_stat["skewness"] = round(float(s_clean.skew()), 3) if len(s_clean) > 2 else 0.0
                col_stat["kurtosis"] = round(float(s_clean.kurt()), 3) if len(s_clean) > 3 else 0.0
                col_stat["variance"] = round(float(s_clean.var()), 3) if len(s_clean) > 1 else 0.0
                col_stat["unique_count"] = int(s_clean.nunique(dropna=True))
            else:
                col_stat = {
                    "count": 0, "mean": None, "std": None, "min": None,
                    "25%": None, "50%": None, "75%": None, "max": None,
                    "skewness": 0.0, "kurtosis": 0.0, "variance": 0.0, "unique_count": 0
                }

            col_stat["missing_count"] = missing_count
            col_stat["missing_pct"] = missing_pct
            num_stats[col] = col_stat

        # 2. Categorical statistics via describe()
        cat_stats = {}
        for col in categorical_cols:
            s = df[col]
            missing_count = int(s.isna().sum())
            missing_pct = round(float(missing_count / len(df) * 100), 2) if len(df) > 0 else 0.0
            unique_count = int(s.nunique(dropna=True))

            s_str = s.dropna().astype(str)
            if len(s_str) > 0:
                desc_series = s_str.describe().to_dict()
                cat_stat = {k: v for k, v in desc_series.items()}
                top_values = s.value_counts(dropna=False).head(5).to_dict()
                cat_stat["top_5"] = [
                    {"value": str(k), "count": int(v), "pct": round(float(v / len(df) * 100), 1)}
                    for k, v in top_values.items()
                ]
            else:
                cat_stat = {"count": 0, "unique": 0, "top": None, "freq": None, "top_5": []}

            cat_stat["missing_count"] = missing_count
            cat_stat["missing_pct"] = missing_pct
            cat_stat["unique_count"] = unique_count
            cat_stats[col] = cat_stat

        return {
            "numerical": num_stats,
            "categorical": cat_stats
        }
