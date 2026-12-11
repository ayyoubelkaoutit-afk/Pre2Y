from typing import Dict, List, Any, Optional
import numpy as np
import pandas as pd
from services.semantic_type_detector import detect_all_columns
from services.profiling_service import ProfilingService


class StatisticsService:
    @staticmethod
    def get_dataset_overview(
        df: pd.DataFrame,
        target_col: Optional[str] = None,
        task_type: str = "supervised",
        semantic_overrides: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Returns comprehensive dataset summary, column classification, and memory info."""
        if df is None or df.empty:
            return {"error": "Dataset is empty or not loaded."}

        num_rows, num_cols = df.shape
        missing_total = int(df.isna().sum().sum())
        missing_pct = round(float(missing_total / (num_rows * num_cols) * 100), 2) if num_rows > 0 else 0.0
        duplicates_count = int(df.duplicated().sum())
        duplicates_pct = round(float(duplicates_count / num_rows * 100), 2) if num_rows > 0 else 0.0
        memory_usage_kb = round(float(df.memory_usage(deep=True).sum() / 1024), 2)

        column_types = {}
        numerical_cols = []
        categorical_cols = []
        datetime_cols = []
        boolean_cols = []
        identifier_cols = []

        # Keywords for datetime column name detection
        _DATE_KEYWORDS = {'date', 'heure', 'time', 'timestamp', 'datetime', 'dt', 'created_at', 'updated_at'}

        for col in df.columns:
            s = df[col]
            col_lower = col.lower().strip()

            # 1. Boolean check
            if pd.api.types.is_bool_dtype(s):
                column_types[col] = "boolean"
                boolean_cols.append(col)

            # 2. Already-parsed datetime dtype
            elif pd.api.types.is_datetime64_any_dtype(s):
                column_types[col] = "datetime"
                datetime_cols.append(col)

            # 3. Numeric columns
            elif pd.api.types.is_numeric_dtype(s):
                total = len(s)
                unique_ratio = s.nunique() / total if total > 0 else 0
                # Identifier heuristic: near-100% unique integer with an ID-like name
                is_id_named = (
                    col_lower == 'id'
                    or col_lower.endswith('_id')
                    or col_lower.endswith('id')
                    or col_lower.startswith('id_')
                )
                if is_id_named and unique_ratio > 0.90 and pd.api.types.is_integer_dtype(s):
                    column_types[col] = "identifier"
                    identifier_cols.append(col)
                else:
                    column_types[col] = "numerical"
                    numerical_cols.append(col)

            # 4. String / object columns → check for identifier or datetime by name/content
            else:
                total = len(s)
                unique_ratio = s.nunique() / total if total > 0 else 0

                # Identifier: ID-named column OR near-100% unique string
                is_id_named = (
                    col_lower == 'id'
                    or col_lower.endswith('_id')
                    or col_lower.endswith('id')
                    or col_lower.startswith('id_')
                )
                is_high_cardinality_string = unique_ratio > 0.95 and total > 10

                if is_id_named or is_high_cardinality_string:
                    column_types[col] = "identifier"
                    identifier_cols.append(col)
                else:
                    # Datetime by column name heuristic (string columns not yet parsed)
                    is_date_named = any(kw in col_lower for kw in _DATE_KEYWORDS)
                    if is_date_named:
                        column_types[col] = "datetime"
                        datetime_cols.append(col)
                    else:
                        column_types[col] = "categorical"
                        categorical_cols.append(col)

        # Target variable analysis if supervised
        target_analysis = None
        if task_type == "supervised" and target_col and target_col in df.columns:
            s_target = df[target_col]
            is_cat_target = not pd.api.types.is_numeric_dtype(s_target) or s_target.nunique() <= 10
            
            if is_cat_target:
                counts = s_target.value_counts(dropna=False).to_dict()
                total = len(s_target)
                distribution = [
                    {"label": str(k), "count": int(v), "percentage": round(float(v / total * 100), 2)}
                    for k, v in counts.items()
                ]
                imbalance_ratio = 1.0
                if len(distribution) > 1 and distribution[-1]["count"] > 0:
                    imbalance_ratio = round(distribution[0]["count"] / distribution[-1]["count"], 2)
                    
                target_analysis = {
                    "column": target_col,
                    "target_type": "classification",
                    "classes_count": int(s_target.nunique(dropna=True)),
                    "distribution": distribution,
                    "imbalance_ratio": imbalance_ratio,
                    "has_missing": bool(s_target.isna().any()),
                    "missing_count": int(s_target.isna().sum())
                }
            else:
                clean_target = s_target.dropna()
                target_analysis = {
                    "column": target_col,
                    "target_type": "regression",
                    "mean": round(float(clean_target.mean()), 3) if len(clean_target) > 0 else 0,
                    "std": round(float(clean_target.std()), 3) if len(clean_target) > 1 else 0,
                    "median": round(float(clean_target.median()), 3) if len(clean_target) > 0 else 0,
                    "min": round(float(clean_target.min()), 3) if len(clean_target) > 0 else 0,
                    "max": round(float(clean_target.max()), 3) if len(clean_target) > 0 else 0,
                    "skewness": round(float(clean_target.skew()), 3) if len(clean_target) > 2 else 0,
                    "has_missing": bool(s_target.isna().any()),
                    "missing_count": int(s_target.isna().sum())
                }

        return {
            "rows": num_rows,
            "columns": num_cols,
            "column_names": list(df.columns),
            "column_types": column_types,
            "numerical_columns": numerical_cols,
            "categorical_columns": categorical_cols,
            "datetime_columns": datetime_cols,
            "boolean_columns": boolean_cols,
            "identifier_columns": identifier_cols,
            "total_missing": missing_total,
            "missing_pct": missing_pct,
            "duplicates_count": duplicates_count,
            "duplicates_pct": duplicates_pct,
            "memory_usage_kb": memory_usage_kb,
            "task_type": task_type,
            "target_column": target_col,
            "target_analysis": target_analysis,
            "semantic_types": detect_all_columns(df, target_col=target_col, overrides=semantic_overrides),
        }

    @staticmethod
    def get_descriptive_statistics(
        df: pd.DataFrame,
        semantic_overrides: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Detailed descriptive statistics delegated to ProfilingService."""
        return ProfilingService.get_descriptive_statistics(df, semantic_overrides=semantic_overrides)

    @staticmethod
    def get_column_distribution(df: pd.DataFrame, column: str, num_bins: int = 15) -> Dict[str, Any]:
        """Generates distribution data (histogram or bar chart) for a specific column."""
        if column not in df.columns:
            return {"error": f"Column {column} not found in dataset"}

        s = df[column]
        is_num = pd.api.types.is_numeric_dtype(s)
        missing_count = int(s.isna().sum())
        total_count = int(len(s))

        if is_num:
            clean_s = s.dropna()
            if len(clean_s) == 0:
                return {
                    "column": column,
                    "type": "numerical",
                    "bins": [],
                    "missing_count": missing_count,
                    "total_count": total_count,
                    "stats": {}
                }

            # Generate histogram bins using numpy
            counts, bin_edges = np.histogram(clean_s, bins=num_bins)
            bins = []
            for i in range(len(counts)):
                bins.append({
                    "bin_start": round(float(bin_edges[i]), 3),
                    "bin_end": round(float(bin_edges[i+1]), 3),
                    "range_label": f"{round(float(bin_edges[i]), 2)} - {round(float(bin_edges[i+1]), 2)}",
                    "count": int(counts[i]),
                    "density": round(float(counts[i] / len(clean_s)), 4)
                })

            q1 = float(clean_s.quantile(0.25))
            median = float(clean_s.median())
            q3 = float(clean_s.quantile(0.75))
            iqr = q3 - q1

            stats = {
                "mean": round(float(clean_s.mean()), 3),
                "std": round(float(clean_s.std()), 3) if len(clean_s) > 1 else 0.0,
                "median": round(median, 3),
                "q1": round(q1, 3),
                "q3": round(q3, 3),
                "iqr": round(iqr, 3),
                "min": round(float(clean_s.min()), 3),
                "max": round(float(clean_s.max()), 3),
                "skewness": round(float(clean_s.skew()), 3) if len(clean_s) > 2 else 0.0
            }

            return {
                "column": column,
                "type": "numerical",
                "bins": bins,
                "missing_count": missing_count,
                "total_count": total_count,
                "stats": stats
            }
        else:
            # Categorical bar chart: top 15 categories, group remainder into "Other"
            counts = s.fillna("Missing").value_counts()
            top_counts = counts.head(15)
            other_count = int(counts.iloc[15:].sum()) if len(counts) > 15 else 0

            bars = [
                {
                    "category": str(cat),
                    "count": int(cnt),
                    "percentage": round(float(cnt / total_count * 100), 2)
                }
                for cat, cnt in top_counts.items()
            ]
            if other_count > 0:
                bars.append({
                    "category": "Other",
                    "count": other_count,
                    "percentage": round(float(other_count / total_count * 100), 2)
                })

            return {
                "column": column,
                "type": "categorical",
                "bars": bars,
                "missing_count": missing_count,
                "total_count": total_count,
                "unique_count": int(s.nunique(dropna=True))
            }

    @staticmethod
    def get_sample_rows(df: pd.DataFrame, n: int = 10) -> List[Dict[str, Any]]:
        """Returns head sample rows formatted for JSON table."""
        if df is None or df.empty:
            return []
        sample_df = df.head(n).copy()
        # Replace NaN / inf with None for valid JSON serialization
        sample_df = sample_df.replace({np.nan: None, np.inf: None, -np.inf: None})
        return sample_df.to_dict(orient="records")
