"""
Cross-Validation Benchmark Service for Pre2Y
============================================
Read-only evaluation step that NEVER mutates session.current_df or session.history.
Evaluates the preprocessed dataset using K-Fold or Stratified K-Fold cross-validation
with zero data leakage: any in-fold SMOTE runs strictly inside imblearn.pipeline.Pipeline
on each training fold only.
"""

from typing import Dict, List, Any, Optional
import numpy as np
import pandas as pd

from sklearn.model_selection import KFold, StratifiedKFold
from sklearn.pipeline import Pipeline as SklearnPipeline
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    r2_score,
    root_mean_squared_error,
    mean_absolute_error,
)
from imblearn.pipeline import Pipeline as ImblearnPipeline
from imblearn.over_sampling import SMOTE


class ValidationService:
    @staticmethod
    def run_benchmark(
        df: pd.DataFrame,
        task_type: str,
        target_col: Optional[str],
        cv_folds: int = 5,
        strategy: str = "stratified_kfold",
        model_type: str = "random_forest",
        apply_smote_in_fold: bool = False,
    ) -> Dict[str, Any]:
        """Run read-only cross-validation benchmark on the active DataFrame."""
        if df is None or df.empty:
            return {"error": "Aucun jeu de données actif."}
        if task_type != "supervised" or not target_col or target_col not in df.columns:
            return {"error": "La validation croisée nécessite le mode Apprentissage Supervisé avec une variable cible définie."}

        if cv_folds < 2 or cv_folds > 10:
            return {"error": "Le nombre de plis (cv_folds) doit être compris entre 2 et 10."}

        # Check NaNs
        total_missing = int(df.isna().sum().sum())
        if total_missing > 0:
            missing_cols = [c for c in df.columns if df[c].isna().any()]
            return {
                "error": (
                    f"Le jeu de données contient encore {total_missing} valeur(s) manquante(s) "
                    f"({', '.join(missing_cols[:4])}{'...' if len(missing_cols) > 4 else ''}). "
                    "Traitez-les d'abord dans l'onglet Valeurs Manquantes."
                )
            }

        feature_cols = [c for c in df.columns if c != target_col]
        if len(feature_cols) == 0:
            return {"error": "Aucune variable explicative disponible pour l'entraînement."}

        # Check unencoded non-numeric columns
        non_num_cols = [c for c in feature_cols if not pd.api.types.is_numeric_dtype(df[c])]
        if non_num_cols:
            return {
                "error": (
                    f"Variables textuelles/catégorielles non encodées détectées : "
                    f"{', '.join(non_num_cols[:4])}{'...' if len(non_num_cols) > 4 else ''}. "
                    "Encodez-les ou supprimez-les d'abord dans l'onglet Encodage Catégoriel."
                )
            }

        if len(df) < cv_folds:
            return {"error": f"Nombre d'observations insuffisant ({len(df)}) pour {cv_folds} plis de validation croisée."}

        X = df[feature_cols].astype(float)
        y_raw = df[target_col]

        # Determine problem type (classification vs regression)
        is_classification = (not pd.api.types.is_numeric_dtype(y_raw)) or (int(y_raw.nunique(dropna=True)) <= 10)
        problem_type = "classification" if is_classification else "regression"

        if not is_classification and apply_smote_in_fold:
            return {"error": "SMOTE dans les plis est uniquement applicable aux tâches de classification."}

        if is_classification:
            n_classes = int(y_raw.nunique())
            if n_classes < 2:
                return {"error": f"La variable cible '{target_col}' doit contenir au moins 2 classes distinctes."}

            le = LabelEncoder()
            y = le.fit_transform(y_raw.astype(str))
            class_counts = np.bincount(y)
            min_class_cnt = int(class_counts.min())

            if strategy == "stratified_kfold":
                if min_class_cnt < cv_folds:
                    return {
                        "error": (
                            f"La classe la plus rare ne compte que {min_class_cnt} observation(s), "
                            f"ce qui est insuffisant pour {cv_folds} plis stratifiés."
                        )
                    }
                splitter = StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=42)
            elif strategy == "kfold":
                splitter = KFold(n_splits=cv_folds, shuffle=True, random_state=42)
            else:
                return {"error": f"Stratégie de validation inconnue : '{strategy}'."}

            if apply_smote_in_fold:
                # Check approximate minimum class count inside each training fold
                min_train_cnt = int(np.floor(min_class_cnt * (cv_folds - 1) / cv_folds))
                if min_train_cnt < 2:
                    return {
                        "error": (
                            f"Impossible d'appliquer SMOTE dans chaque pli : effectif minoritaire estimé "
                            f"par pli d'entraînement ({min_train_cnt}) < 2."
                        )
                    }
        else:
            y = y_raw.astype(float).to_numpy()
            n_classes = 0
            # Regression uses KFold
            strategy = "kfold"
            splitter = KFold(n_splits=cv_folds, shuffle=True, random_state=42)

        # Build estimator factory
        m_key = model_type.lower()
        model_labels = {
            "random_forest": "Random Forest",
            "logistic_or_ridge": "Régression Logistique" if is_classification else "Régression Ridge (L2)",
            "gradient_boosting": "Gradient Boosting",
        }
        if m_key not in model_labels:
            return {"error": f"Modèle inconnu : '{model_type}'."}

        def _make_estimator():
            if is_classification:
                if m_key == "random_forest":
                    return RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
                if m_key == "logistic_or_ridge":
                    return LogisticRegression(max_iter=1000, random_state=42)
                return GradientBoostingClassifier(random_state=42)
            else:
                if m_key == "random_forest":
                    return RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
                if m_key == "logistic_or_ridge":
                    return Ridge(alpha=1.0, random_state=42)
                return GradientBoostingRegressor(random_state=42)

        folds_results: List[Dict[str, Any]] = []
        importances_accum = np.zeros(len(feature_cols), dtype=float)
        importances_count = 0

        for fold_idx, (train_idx, test_idx) in enumerate(splitter.split(X, y), start=1):
            X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
            y_train, y_test = y[train_idx], y[test_idx]

            steps = []
            if m_key == "logistic_or_ridge":
                steps.append(("scaler", StandardScaler()))

            if is_classification and apply_smote_in_fold:
                fold_counts = np.bincount(y_train)
                non_zero_counts = fold_counts[fold_counts > 0]
                if len(non_zero_counts) < 2 or non_zero_counts.min() < 2:
                    return {"error": f"Le pli #{fold_idx} ne contient pas assez d'exemples minoritaires pour exécuter SMOTE."}
                k_fold_smote = min(5, int(non_zero_counts.min()) - 1)
                steps.append(("smote", SMOTE(k_neighbors=k_fold_smote, random_state=42)))
                steps.append(("model", _make_estimator()))
                pipe = ImblearnPipeline(steps)
            else:
                steps.append(("model", _make_estimator()))
                pipe = SklearnPipeline(steps)

            pipe.fit(X_train, y_train)
            y_pred = pipe.predict(X_test)

            fold_entry: Dict[str, Any] = {
                "fold": fold_idx,
                "train_size": int(len(train_idx)),
                "test_size": int(len(test_idx)),
            }

            if is_classification:
                fold_entry["accuracy"] = round(float(accuracy_score(y_test, y_pred)), 4)
                fold_entry["f1_weighted"] = round(float(f1_score(y_test, y_pred, average="weighted", zero_division=0)), 4)
                fold_entry["precision_weighted"] = round(float(precision_score(y_test, y_pred, average="weighted", zero_division=0)), 4)
                fold_entry["recall_weighted"] = round(float(recall_score(y_test, y_pred, average="weighted", zero_division=0)), 4)
                if n_classes == 2 and hasattr(pipe, "predict_proba") and len(np.unique(y_test)) == 2:
                    y_prob = pipe.predict_proba(X_test)[:, 1]
                    fold_entry["roc_auc"] = round(float(roc_auc_score(y_test, y_prob)), 4)
            else:
                fold_entry["r2"] = round(float(r2_score(y_test, y_pred)), 4)
                fold_entry["rmse"] = round(float(root_mean_squared_error(y_test, y_pred)), 4)
                fold_entry["mae"] = round(float(mean_absolute_error(y_test, y_pred)), 4)

            folds_results.append(fold_entry)

            # Accumulate feature importances if supported by estimator
            est = pipe.named_steps["model"]
            if hasattr(est, "feature_importances_"):
                importances_accum += np.asarray(est.feature_importances_, dtype=float)
                importances_count += 1
            elif hasattr(est, "coef_"):
                coef = np.asarray(est.coef_, dtype=float)
                if coef.ndim > 1:
                    coef = np.mean(np.abs(coef), axis=0)
                else:
                    coef = np.abs(coef)
                total_c = float(coef.sum())
                if total_c > 0:
                    coef = coef / total_c
                importances_accum += coef
                importances_count += 1

        # Aggregate mean & std per metric
        metric_meta = (
            [
                ("accuracy", "Accuracy"),
                ("f1_weighted", "F1-Score (Pondéré)"),
                ("precision_weighted", "Précision (Pondérée)"),
                ("recall_weighted", "Rappel (Pondéré)"),
            ]
            if is_classification
            else [
                ("r2", "Score R²"),
                ("rmse", "RMSE"),
                ("mae", "MAE"),
            ]
        )
        if is_classification and all("roc_auc" in f for f in folds_results):
            metric_meta.append(("roc_auc", "ROC-AUC"))

        metrics_summary: Dict[str, Dict[str, Any]] = {}
        for key, label in metric_meta:
            vals = [f[key] for f in folds_results if key in f]
            if vals:
                metrics_summary[key] = {
                    "label": label,
                    "mean": round(float(np.mean(vals)), 4),
                    "std": round(float(np.std(vals)), 4),
                }

        feature_importances: List[Dict[str, Any]] = []
        if importances_count > 0:
            mean_imp = importances_accum / importances_count
            ranked = sorted(
                zip(feature_cols, mean_imp.tolist()),
                key=lambda x: x[1],
                reverse=True,
            )[:15]
            feature_importances = [
                {"feature": col, "importance": round(float(val), 4)}
                for col, val in ranked
            ]

        return {
            "task_type": problem_type,
            "target_column": target_col,
            "model_type": m_key,
            "model_label": model_labels[m_key],
            "strategy": strategy,
            "cv_folds": cv_folds,
            "apply_smote_in_fold": bool(apply_smote_in_fold and is_classification),
            "total_rows": int(len(df)),
            "total_features": int(len(feature_cols)),
            "metrics_summary": metrics_summary,
            "folds": folds_results,
            "feature_importances": feature_importances,
        }
