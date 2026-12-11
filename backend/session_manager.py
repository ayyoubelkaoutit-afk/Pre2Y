import copy
from datetime import datetime
from typing import Dict, List, Optional, Any
import numpy as np
import pandas as pd


class SessionData:
    def __init__(self, session_id: str):
        self.session_id: str = session_id
        self.filename: str = ""
        self.original_df: Optional[pd.DataFrame] = None
        self.current_df: Optional[pd.DataFrame] = None
        self.task_type: str = "supervised"  # "supervised" or "unsupervised"
        self.target_column: Optional[str] = None
        
        # History stack: list of step dictionaries
        self.history: List[Dict[str, Any]] = []
        # Redo stack for undo/redo
        self.redo_stack: List[Dict[str, Any]] = []
        
        # Recommendations log per feature and category
        # Key: f"{feature}_{category}" -> recommendation details
        self.recommendations: Dict[str, Dict[str, Any]] = {}
        
        # Initial statistics per column (captured upon upload)
        self.initial_column_stats: Dict[str, Any] = {}
        self.initial_shape: tuple = (0, 0)
        self.uploaded_at: Optional[str] = None

        # Manual semantic-type overrides set by the user: {col_name: semantic_type_label}
        self.semantic_overrides: Dict[str, str] = {}

    def initialize(self, df: pd.DataFrame, filename: str):
        self.filename = filename
        self.original_df = df.copy()
        self.current_df = df.copy()
        self.initial_shape = df.shape
        self.uploaded_at = datetime.now().isoformat()
        self.history = []
        self.redo_stack = []
        self.recommendations = {}
        self.task_type = "supervised"
        self.target_column = None
        self.semantic_overrides = {}  # reset manual corrections on new upload

        # Compute baseline statistics for each initial column
        self.initial_column_stats = self._compute_feature_snapshots(self.original_df)

    def _compute_feature_snapshots(self, df: pd.DataFrame) -> Dict[str, Any]:
        snapshots = {}
        for col in df.columns:
            s = df[col]
            missing_count = int(s.isna().sum())
            missing_pct = round(float(missing_count / len(df) * 100), 2) if len(df) > 0 else 0.0
            
            is_num = pd.api.types.is_numeric_dtype(s)
            stat = {
                "name": col,
                "dtype": str(s.dtype),
                "is_numeric": is_num,
                "missing_count": missing_count,
                "missing_pct": missing_pct,
                "unique_count": int(s.nunique(dropna=True)),
                "total_count": int(len(s))
            }
            if is_num:
                clean_s = s.dropna()
                if len(clean_s) > 0:
                    q1 = float(clean_s.quantile(0.25))
                    q3 = float(clean_s.quantile(0.75))
                    iqr = q3 - q1
                    lower_bound = q1 - 1.5 * iqr
                    upper_bound = q3 + 1.5 * iqr
                    outliers_count = int(((clean_s < lower_bound) | (clean_s > upper_bound)).sum())
                    
                    stat.update({
                        "mean": float(clean_s.mean()),
                        "std": float(clean_s.std()) if len(clean_s) > 1 else 0.0,
                        "median": float(clean_s.median()),
                        "min": float(clean_s.min()),
                        "max": float(clean_s.max()),
                        "skewness": float(clean_s.skew()) if len(clean_s) > 2 else 0.0,
                        "outlier_count_iqr": outliers_count,
                        "outlier_pct_iqr": round(float(outliers_count / len(clean_s) * 100), 2)
                    })
                else:
                    stat.update({
                        "mean": None, "std": None, "median": None, "min": None,
                        "max": None, "skewness": None, "outlier_count_iqr": 0, "outlier_pct_iqr": 0.0
                    })
            else:
                top_mode = s.mode()
                stat.update({
                    "top_value": str(top_mode[0]) if len(top_mode) > 0 else None,
                    "top_freq": int((s == top_mode[0]).sum()) if len(top_mode) > 0 else 0
                })
            snapshots[col] = stat
        return snapshots

    def record_recommendation(self, feature: str, category: str, recommended_method: str, justification: str):
        key = f"{feature}_{category}"
        if key not in self.recommendations:
            self.recommendations[key] = {
                "feature": feature,
                "category": category,
                "recommended_method": recommended_method,
                "justification": justification,
                "status": "pending",  # "pending", "applied", "rejected"
                "applied_method": None,
                "applied_at": None
            }

    def update_recommendation_status(self, feature: str, category: str, status: str, applied_method: Optional[str] = None):
        key = f"{feature}_{category}"
        if key in self.recommendations:
            self.recommendations[key]["status"] = status
            self.recommendations[key]["applied_method"] = applied_method
            if status == "applied":
                self.recommendations[key]["applied_at"] = datetime.now().isoformat()
        else:
            self.recommendations[key] = {
                "feature": feature,
                "category": category,
                "recommended_method": "Unknown",
                "justification": "Direct user action",
                "status": status,
                "applied_method": applied_method,
                "applied_at": datetime.now().isoformat() if status == "applied" else None
            }

    def apply_transformation(
        self,
        action: str,
        feature: Any,
        method: str,
        parameters: Dict[str, Any],
        description: str,
        new_df: pd.DataFrame
    ) -> Dict[str, Any]:
        """Apply a new transformation, update current_df, add to history, clear redo stack."""
        before_stats = {
            "rows": int(len(self.current_df)),
            "cols": int(len(self.current_df.columns)),
            "missing_total": int(self.current_df.isna().sum().sum()),
        }
        after_stats = {
            "rows": int(len(new_df)),
            "cols": int(len(new_df.columns)),
            "missing_total": int(new_df.isna().sum().sum()),
        }

        step_id = len(self.history) + 1
        step_record = {
            "step_id": step_id,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "action": action,
            "feature": feature if isinstance(feature, list) else [feature] if feature else [],
            "method": method,
            "parameters": parameters,
            "description": description,
            "stats_before": before_stats,
            "stats_after": after_stats,
            "df_snapshot": new_df.copy()
        }

        self.history.append(step_record)
        self.current_df = new_df.copy()
        self.redo_stack.clear()

        # Update recommendation status if applicable
        if feature and not isinstance(feature, list):
            cat_map = {
                "Missing Value Imputation": "missing",
                "Imputation de valeurs manquantes": "missing",
                "Outlier Handling": "outlier",
                "Traitement des valeurs aberrantes": "outlier",
                "Categorical Encoding": "encoding",
                "Encodage catégoriel": "encoding"
            }
            cat = cat_map.get(action)
            if cat:
                self.update_recommendation_status(feature, cat, "applied", method)

        return {k: v for k, v in step_record.items() if k != "df_snapshot"}

    def undo(self) -> Optional[Dict[str, Any]]:
        """Undo last transformation."""
        if not self.history:
            return None
        last_step = self.history.pop()
        self.redo_stack.append(last_step)
        
        if self.history:
            self.current_df = self.history[-1]["df_snapshot"].copy()
        else:
            self.current_df = self.original_df.copy()

        # Revert recommendation status
        for feat in last_step.get("feature", []):
            cat_map = {
                "Missing Value Imputation": "missing",
                "Imputation de valeurs manquantes": "missing",
                "Outlier Handling": "outlier",
                "Traitement des valeurs aberrantes": "outlier",
                "Categorical Encoding": "encoding",
                "Encodage catégoriel": "encoding"
            }
            cat = cat_map.get(last_step.get("action"))
            if cat:
                self.update_recommendation_status(feat, cat, "rejected", None)

        return {k: v for k, v in last_step.items() if k != "df_snapshot"}

    def redo(self) -> Optional[Dict[str, Any]]:
        """Redo previously undone transformation."""
        if not self.redo_stack:
            return None
        next_step = self.redo_stack.pop()
        self.history.append(next_step)
        self.current_df = next_step["df_snapshot"].copy()
        
        for feat in next_step.get("feature", []):
            cat_map = {
                "Missing Value Imputation": "missing",
                "Imputation de valeurs manquantes": "missing",
                "Outlier Handling": "outlier",
                "Traitement des valeurs aberrantes": "outlier",
                "Categorical Encoding": "encoding",
                "Encodage catégoriel": "encoding"
            }
            cat = cat_map.get(next_step.get("action"))
            if cat:
                self.update_recommendation_status(feat, cat, "applied", next_step.get("method"))

        return {k: v for k, v in next_step.items() if k != "df_snapshot"}

    def reset(self):
        """Reset dataset to original uploaded state."""
        if self.original_df is not None:
            self.current_df = self.original_df.copy()
            self.history = []
            self.redo_stack = []
            for k in self.recommendations:
                self.recommendations[k]["status"] = "pending"
                self.recommendations[k]["applied_method"] = None


class SessionManager:
    def __init__(self):
        self._sessions: Dict[str, SessionData] = {}

    def get_session(self, session_id: str = "default") -> SessionData:
        if session_id not in self._sessions:
            self._sessions[session_id] = SessionData(session_id)
        return self._sessions[session_id]


session_manager = SessionManager()
