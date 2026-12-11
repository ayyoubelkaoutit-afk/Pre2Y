import os
import io
from typing import Optional, List, Dict, Any
from fastapi import FastAPI, UploadFile, File, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import pandas as pd

from session_manager import session_manager
from services.statistics_service import StatisticsService
from services.missing_service import MissingService
from services.duplicate_service import DuplicateService
from services.outlier_service import OutlierService
from services.correlation_service import CorrelationService
from services.encoding_service import EncodingService
from services.scaling_service import ScalingService
from services.feature_engineering_service import FeatureEngineeringService
from services.imbalance_service import ImbalanceService
from services.validation_service import ValidationService
from services.report_service import ReportService
from services.profiling_service import ProfilingService
from services.semantic_type_detector import SEMANTIC_TYPES, LEGACY_TYPE_MAP

app = FastAPI(
    title="Pre2Y API",
    description="Backend API for Pre2Y - Automated Data Preprocessing Web Application",
    version="1.0.0"
)

# Enable CORS for React frontend (Vite runs on port 5173 by default)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Pydantic Request Models ---
class LearningModeRequest(BaseModel):
    task_type: str  # "supervised" or "unsupervised"
    target_column: Optional[str] = None


class MissingPreviewRequest(BaseModel):
    feature: str
    method: str
    custom_value: Optional[str] = None
    k_neighbors: int = 5


class MissingApplyRequest(BaseModel):
    feature: str
    method: str
    custom_value: Optional[str] = None
    k_neighbors: int = 5


class DuplicateDetectRequest(BaseModel):
    subset_columns: Optional[List[str]] = None


class DuplicateActionRequest(BaseModel):
    subset_columns: Optional[List[str]] = None
    strategy: str = "first"  # "first", "last", "none", "keep_all"


class DuplicateColumnsActionRequest(BaseModel):
    columns: List[str]


class OutlierDetectRequest(BaseModel):
    feature: str
    method: str = "iqr"  # "iqr" or "zscore"
    iqr_multiplier: float = 1.5
    z_threshold: float = 3.0


class OutlierActionRequest(BaseModel):
    feature: str
    treatment: str  # "keep", "remove", "cap", "transform_log", "transform_sqrt", "transform_yeo"
    method: str = "iqr"
    iqr_multiplier: float = 1.5
    z_threshold: float = 3.0


class EncodingPreviewRequest(BaseModel):
    feature: str
    method: str  # "one_hot", "label", "frequency", "target", "drop_column"
    drop_first: bool = False


class EncodingApplyRequest(BaseModel):
    feature: str
    method: str
    drop_first: bool = False


class ScalingPreviewRequest(BaseModel):
    column: str
    method: str = "STANDARD"  # "STANDARD" | "MINMAX"


class ScalingApplyRequest(BaseModel):
    column: str
    method: str = "STANDARD"  # "STANDARD" | "MINMAX" | "RECOMMENDED"


class FeatureEngineeringRequest(BaseModel):
    operation: str  # "datetime_extract" | "numeric_interaction" | "polynomial" | "binning" | "drop_features"
    columns: List[str]
    params: Optional[Dict[str, Any]] = None


class ImbalanceActionRequest(BaseModel):
    method: str = "SMOTE"  # "SMOTE" | "RandomOverSampler" | "RandomUnderSampler"
    sampling_strategy: Any = "auto"
    k_neighbors: int = 5


class ValidationRunRequest(BaseModel):
    cv_folds: int = 5
    strategy: str = "stratified_kfold"  # "stratified_kfold" | "kfold"
    model_type: str = "random_forest"  # "random_forest" | "logistic_or_ridge" | "gradient_boosting"
    apply_smote_in_fold: bool = False


class SemanticOverrideRequest(BaseModel):
    """Body: {overrides: {col_name: semantic_type_label | null}}. null resets to auto."""
    overrides: Dict[str, Optional[str]]


# --- Endpoints ---

def _overview(session) -> dict:
    """Convenience wrapper that always passes semantic_overrides to get_dataset_overview."""
    return StatisticsService.get_dataset_overview(
        session.current_df,
        session.target_column,
        session.task_type,
        semantic_overrides=getattr(session, "semantic_overrides", {}),
    )


@app.get("/api/health")
def health_check():
    return {"status": "ok", "app": "Pre2Y", "version": "1.0.0"}


@app.post("/api/upload")
async def upload_dataset(file: UploadFile = File(...), session_id: str = "default"):
    """Accepts CSV or Excel (.xlsx, .xls) files and initializes the preprocessing session."""
    filename = file.filename or "uploaded_dataset"
    contents = await file.read()
    
    try:
        if filename.endswith(".csv") or filename.endswith(".txt"):
            # Try comma first, then fallback to delimiter sniff
            try:
                df = pd.read_csv(io.BytesIO(contents))
                if len(df.columns) <= 1:
                    df = pd.read_csv(io.BytesIO(contents), sep=";")
            except Exception:
                df = pd.read_csv(io.BytesIO(contents), sep=None, engine="python")
        elif filename.endswith((".xlsx", ".xls")):
            df = pd.read_excel(io.BytesIO(contents))
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format. Please upload a .csv or .xlsx file.")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {str(e)}")

    if df.empty:
        raise HTTPException(status_code=400, detail="Le fichier importé ne contient aucune donnée.")

    session = session_manager.get_session(session_id)
    session.initialize(df, filename)

    # Pre-generate recommendations
    missing_info = MissingService.detect_missing_values(session.current_df)
    for feat_info in missing_info["features"]:
        if feat_info["missing_count"] > 0:
            session.record_recommendation(
                feat_info["feature"],
                "missing",
                feat_info["recommended_method"],
                feat_info["justification"]
            )

    overview = _overview(session)
    return {
        "message": f"Jeu de données '{filename}' chargé avec succès ({df.shape[0]} lignes, {df.shape[1]} colonnes).",
        "filename": filename,
        "overview": overview
    }


@app.post("/api/load-demo")
def load_demo(session_id: str = "default"):
    """Charge un jeu de données de démonstration réaliste avec valeurs manquantes, aberrantes et doublons."""
    demo_path = os.path.join(os.path.dirname(__file__), "sample_datasets", "customer_churn.csv")
    if not os.path.exists(demo_path):
        raise HTTPException(status_code=404, detail="Jeu de données de démonstration introuvable sur le serveur.")

    df = pd.read_csv(demo_path)
    session = session_manager.get_session(session_id)
    session.initialize(df, "customer_churn.csv")
    session.task_type = "supervised"
    session.target_column = "Churn"

    missing_info = MissingService.detect_missing_values(session.current_df)
    for feat_info in missing_info["features"]:
        if feat_info["missing_count"] > 0:
            session.record_recommendation(
                feat_info["feature"],
                "missing",
                feat_info["recommended_method"],
                feat_info["justification"]
            )

    overview = _overview(session)
    return {
        "message": "Jeu de données de démonstration 'customer_churn.csv' chargé avec succès.",
        "filename": "customer_churn.csv",
        "overview": overview
    }


@app.post("/api/learning-mode")
def update_learning_mode(req: LearningModeRequest, session_id: str = "default"):
    """Configure l'apprentissage supervisé ou non supervisé et définit la variable cible."""
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")

    if req.task_type == "supervised" and req.target_column:
        if req.target_column not in session.current_df.columns:
            raise HTTPException(status_code=400, detail=f"Variable cible '{req.target_column}' introuvable dans le jeu de données.")

    session.task_type = req.task_type
    session.target_column = req.target_column if req.task_type == "supervised" else None

    overview = _overview(session)
    return {"message": "Configuration d'apprentissage mise à jour avec succès.", "overview": overview}


@app.get("/api/overview")
def get_overview(session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        return {"loaded": False}
    overview = _overview(session)
    return {"loaded": True, "filename": session.filename, "overview": overview}


@app.get("/api/statistics")
def get_statistics(session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="No active dataset.")
    return ProfilingService.get_descriptive_statistics(
        session.current_df,
        semantic_overrides=getattr(session, "semantic_overrides", {})
    )


@app.get("/api/distribution/{column}")
def get_distribution(column: str, bins: int = 15, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="No active dataset.")
    return StatisticsService.get_column_distribution(session.current_df, column, num_bins=bins)


@app.get("/api/sample-rows")
def get_sample_rows(n: int = 12, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="No active dataset.")
    return {
        "columns": list(session.current_df.columns),
        "rows": StatisticsService.get_sample_rows(session.current_df, n=n)
    }


# --- Missing Values Endpoints ---

@app.get("/api/missing/detect")
def detect_missing(session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="No active dataset.")
    res = MissingService.detect_missing_values(
        session.current_df,
        semantic_overrides=getattr(session, "semantic_overrides", {}),
        target_col=session.target_column
    )
    # Record recommendations in session
    for f in res["features"]:
        if f["missing_count"] > 0:
            session.record_recommendation(f["feature"], "missing", f["recommended_method"], f["justification"])
    return res


@app.post("/api/missing/preview")
def preview_missing_imputation(req: MissingPreviewRequest, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="No active dataset.")
    return MissingService.preview_imputation(
        session.current_df,
        feature=req.feature,
        method=req.method,
        custom_value=req.custom_value,
        k_neighbors=req.k_neighbors
    )


@app.post("/api/missing/apply")
def apply_missing_imputation(req: MissingPreviewRequest, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="No active dataset.")

    new_df, desc = MissingService.apply_imputation(
        session.current_df,
        feature=req.feature,
        method=req.method,
        custom_value=req.custom_value,
        k_neighbors=req.k_neighbors
    )

    step_info = session.apply_transformation(
        action="Imputation de valeurs manquantes",
        feature=req.feature,
        method=req.method,
        parameters={"custom_value": req.custom_value, "k_neighbors": req.k_neighbors},
        description=desc,
        new_df=new_df
    )

    return {
        "message": desc,
        "step": step_info,
        "overview": _overview(session)
    }


# --- Duplicate Handling Endpoints ---

@app.post("/api/duplicates/detect")
def detect_duplicates(req: DuplicateDetectRequest, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="No active dataset.")
    return DuplicateService.detect_duplicates(session.current_df, subset_columns=req.subset_columns)


@app.post("/api/duplicates/preview")
def preview_duplicates(req: DuplicateActionRequest, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="No active dataset.")
    return DuplicateService.preview_duplicate_removal(
        session.current_df,
        subset_columns=req.subset_columns,
        strategy=req.strategy
    )


@app.post("/api/duplicates/apply")
def apply_duplicates(req: DuplicateActionRequest, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="No active dataset.")

    new_df, desc = DuplicateService.handle_duplicates(
        session.current_df,
        subset_columns=req.subset_columns,
        strategy=req.strategy
    )

    step_info = session.apply_transformation(
        action="Gestion des doublons",
        feature=req.subset_columns if req.subset_columns else list(session.current_df.columns),
        method=req.strategy,
        parameters={"subset_columns": req.subset_columns, "strategy": req.strategy},
        description=desc,
        new_df=new_df
    )

    return {
        "message": desc,
        "step": step_info,
        "overview": _overview(session)
    }


@app.post("/api/duplicates/columns/preview")
def preview_duplicate_columns(req: DuplicateColumnsActionRequest, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="No active dataset.")
    return DuplicateService.preview_drop_columns(session.current_df, req.columns)


@app.post("/api/duplicates/columns/apply")
def apply_drop_duplicate_columns(req: DuplicateColumnsActionRequest, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="No active dataset.")

    new_df, desc = DuplicateService.drop_duplicate_columns(session.current_df, req.columns)

    step_info = session.apply_transformation(
        action="Suppression de colonnes dupliquées",
        feature=req.columns,
        method="drop_columns",
        parameters={"columns": req.columns},
        description=desc,
        new_df=new_df
    )

    return {
        "message": desc,
        "step": step_info,
        "overview": _overview(session)
    }


# --- Outlier Endpoints ---

@app.post("/api/outliers/detect")
def detect_outliers(req: OutlierDetectRequest, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="No active dataset.")
    res = OutlierService.detect_outliers(
        session.current_df,
        feature=req.feature,
        method=req.method,
        iqr_multiplier=req.iqr_multiplier,
        z_threshold=req.z_threshold
    )
    if "error" not in res and res.get("outlier_count", 0) > 0:
        session.record_recommendation(
            req.feature,
            "outlier",
            res["recommended_treatment"],
            res["justification"]
        )
    return res


@app.post("/api/outliers/preview")
def preview_outliers(req: OutlierActionRequest, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="No active dataset.")
    return OutlierService.preview_treatment(
        session.current_df,
        feature=req.feature,
        treatment=req.treatment,
        method=req.method,
        iqr_multiplier=req.iqr_multiplier,
        z_threshold=req.z_threshold
    )


@app.post("/api/outliers/apply")
def apply_outliers(req: OutlierActionRequest, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="No active dataset.")

    new_df, desc = OutlierService.apply_treatment(
        session.current_df,
        feature=req.feature,
        treatment=req.treatment,
        method=req.method,
        iqr_multiplier=req.iqr_multiplier,
        z_threshold=req.z_threshold
    )

    step_info = session.apply_transformation(
        action="Traitement des valeurs aberrantes",
        feature=req.feature,
        method=req.treatment,
        parameters={"method": req.method, "treatment": req.treatment, "iqr_multiplier": req.iqr_multiplier, "z_threshold": req.z_threshold},
        description=desc,
        new_df=new_df
    )

    return {
        "message": desc,
        "step": step_info,
        "overview": _overview(session)
    }


# --- Correlation Endpoints ---

@app.get("/api/correlation/matrix")
def get_correlation_matrix(method: str = "pearson", session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")
    return CorrelationService.get_correlation_matrix(session.current_df, method=method)


@app.get("/api/correlation/scatter")
def get_correlation_scatter(feature_x: str, feature_y: str, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")
    return CorrelationService.get_scatter_data(
        session.current_df,
        feature_x=feature_x,
        feature_y=feature_y,
        target_column=session.target_column if session.task_type == "supervised" else None
    )


# --- Encoding Endpoints ---

@app.get("/api/encoding/features")
def inspect_categorical_features(session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")
    features = EncodingService.inspect_categorical_features(
        session.current_df,
        target_col=session.target_column,
        semantic_overrides=getattr(session, "semantic_overrides", {}),
        task_type=session.task_type
    )
    for f in features:
        session.record_recommendation(f["feature"], "encoding", f["recommended_method"], f["justification"])
    return features


@app.post("/api/encoding/preview")
def preview_encoding(req: EncodingPreviewRequest, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")
    res = EncodingService.preview_encoding(
        session.current_df,
        feature=req.feature,
        method=req.method,
        target_col=session.target_column,
        drop_first=req.drop_first,
        semantic_overrides=getattr(session, "semantic_overrides", {})
    )
    if "error" in res:
        raise HTTPException(status_code=400, detail=res["error"])
    return res


@app.post("/api/encoding/apply")
def apply_encoding(req: EncodingApplyRequest, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")

    new_df, desc = EncodingService.apply_encoding(
        session.current_df,
        feature=req.feature,
        method=req.method,
        target_col=session.target_column,
        drop_first=req.drop_first,
        semantic_overrides=getattr(session, "semantic_overrides", {})
    )
    if desc.startswith("Erreur") or desc.startswith("Impossible"):
        raise HTTPException(status_code=400, detail=desc)

    step_info = session.apply_transformation(
        action="Encodage catégoriel",
        feature=req.feature,
        method=req.method,
        parameters={"drop_first": req.drop_first},
        description=desc,
        new_df=new_df
    )

    return {
        "message": desc,
        "step": step_info,
        "overview": _overview(session)
    }


# --- Scaling Endpoints (Mise à l'échelle) ---

@app.get("/api/scaling/analysis")
def get_scaling_analysis(session_id: str = "default"):
    """
    Analyse les variables numériques et retourne les recommandations de mise à l'échelle
    (StandardScaler Z-Score ou MinMaxScaler [0, 1]).
    """
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")

    analysis = ScalingService.get_scaling_analysis(
        session.current_df,
        target_col=session.target_column,
        semantic_overrides=getattr(session, "semantic_overrides", {})
    )

    for item in analysis:
        session.record_recommendation(
            item["column"],
            "scaling",
            item["recommended_method"],
            item["justification"]
        )

    return analysis


@app.post("/api/scaling/preview")
def preview_scaling(req: ScalingPreviewRequest, session_id: str = "default"):
    """
    Prévisualise l'impact de la standardisation ou normalisation sans modifier le DataFrame.
    """
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")

    res = ScalingService.preview_scaling(
        session.current_df,
        column=req.column,
        method=req.method
    )
    if "error" in res:
        raise HTTPException(status_code=400, detail=res["error"])
    return res


@app.post("/api/scaling/apply")
def apply_scaling(req: ScalingApplyRequest, session_id: str = "default"):
    """
    Applique la standardisation ou normalisation sur une colonne ou en lot (bulk).
    """
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")

    if req.column == "ALL":
        # Bulk application of scaling across all eligible columns
        analysis = ScalingService.get_scaling_analysis(
            session.current_df,
            target_col=session.target_column,
            semantic_overrides=getattr(session, "semantic_overrides", {})
        )
        if not analysis:
            raise HTTPException(status_code=400, detail="Aucune variable numérique éligible à la mise à l'échelle.")

        curr_df = session.current_df.copy()
        transformed_cols = []
        for item in analysis:
            col_name = item["column"]
            chosen_method = item["recommended_method"] if req.method in ("RECOMMENDED", "ALL") else req.method
            curr_df, _ = ScalingService.apply_scaling(curr_df, col_name, chosen_method)
            transformed_cols.append(f"{col_name} ({chosen_method})")

        desc = f"Mise à l'échelle appliquée en lot sur {len(transformed_cols)} variables : {', '.join(transformed_cols[:4])}{'...' if len(transformed_cols) > 4 else ''}"
        step_info = session.apply_transformation(
            action="Mise à l'échelle",
            feature=[item["column"] for item in analysis],
            method=req.method,
            parameters={"columns": [item["column"] for item in analysis], "method": req.method},
            description=desc,
            new_df=curr_df
        )
        return {
            "message": desc,
            "step": step_info,
            "overview": _overview(session)
        }
    else:
        new_df, desc = ScalingService.apply_scaling(
            session.current_df,
            column=req.column,
            method=req.method
        )
        if desc.startswith("Erreur"):
            raise HTTPException(status_code=400, detail=desc)

        step_info = session.apply_transformation(
            action="Mise à l'échelle",
            feature=req.column,
            method=req.method,
            parameters={"column": req.column, "method": req.method},
            description=desc,
            new_df=new_df
        )
        return {
            "message": desc,
            "step": step_info,
            "overview": _overview(session)
        }


# --- Feature Engineering Endpoints ---

@app.get("/api/feature-engineering/suggestions")
def get_feature_engineering_suggestions(session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")
    return FeatureEngineeringService.get_suggestions(
        session.current_df,
        target_col=session.target_column,
        semantic_overrides=getattr(session, "semantic_overrides", {}),
    )


@app.post("/api/feature-engineering/preview")
def preview_feature_engineering(req: FeatureEngineeringRequest, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")
    res = FeatureEngineeringService.preview_operation(
        session.current_df,
        operation=req.operation,
        columns=req.columns,
        params=req.params,
        target_col=session.target_column,
    )
    if "error" in res:
        raise HTTPException(status_code=400, detail=res["error"])
    return res


@app.post("/api/feature-engineering/apply")
def apply_feature_engineering(req: FeatureEngineeringRequest, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")
    new_df, desc, err = FeatureEngineeringService.apply_operation(
        session.current_df,
        operation=req.operation,
        columns=req.columns,
        params=req.params,
        target_col=session.target_column,
    )
    if err or new_df is None:
        raise HTTPException(status_code=400, detail=err or "Erreur lors de l'ingénierie de caractéristiques.")

    step_info = session.apply_transformation(
        action="Ingénierie de caractéristiques",
        feature=req.columns,
        method=req.operation,
        parameters={"columns": req.columns, "params": req.params or {}},
        description=desc,
        new_df=new_df,
    )
    return {
        "message": desc,
        "step": step_info,
        "overview": _overview(session),
    }


# --- Class Imbalance / SMOTE Endpoints ---

@app.get("/api/imbalance/analyze")
def analyze_class_imbalance(session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")
    res = ImbalanceService.analyze(
        session.current_df,
        task_type=session.task_type,
        target_col=session.target_column,
    )
    if "error" in res:
        raise HTTPException(status_code=400, detail=res["error"])
    return res


@app.post("/api/imbalance/preview")
def preview_class_imbalance(req: ImbalanceActionRequest, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")
    res = ImbalanceService.preview_resampling(
        session.current_df,
        task_type=session.task_type,
        target_col=session.target_column,
        method=req.method,
        sampling_strategy=req.sampling_strategy,
        k_neighbors=req.k_neighbors,
    )
    if "error" in res:
        raise HTTPException(status_code=400, detail=res["error"])
    return res


@app.post("/api/imbalance/apply")
def apply_class_imbalance(req: ImbalanceActionRequest, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")
    new_df, desc, err = ImbalanceService.apply_resampling(
        session.current_df,
        task_type=session.task_type,
        target_col=session.target_column,
        method=req.method,
        sampling_strategy=req.sampling_strategy,
        k_neighbors=req.k_neighbors,
    )
    if err or new_df is None:
        raise HTTPException(status_code=400, detail=err or "Erreur lors du rééquilibrage des classes.")

    step_info = session.apply_transformation(
        action="Rééquilibrage des classes",
        feature=session.target_column,
        method=req.method,
        parameters={"sampling_strategy": req.sampling_strategy, "k_neighbors": req.k_neighbors},
        description=desc,
        new_df=new_df,
    )
    return {
        "message": desc,
        "step": step_info,
        "overview": _overview(session),
    }


# --- Cross-Validation Benchmark Endpoint (Read-Only) ---

@app.post("/api/validation/run")
def run_cross_validation_benchmark(req: ValidationRunRequest, session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")
    res = ValidationService.run_benchmark(
        session.current_df,
        task_type=session.task_type,
        target_col=session.target_column,
        cv_folds=req.cv_folds,
        strategy=req.strategy,
        model_type=req.model_type,
        apply_smote_in_fold=req.apply_smote_in_fold,
    )
    if "error" in res:
        raise HTTPException(status_code=400, detail=res["error"])
    return res


# --- Semantic Type Override Endpoint ---

@app.post("/api/column-types/override")
def override_semantic_types(req: SemanticOverrideRequest, session_id: str = "default"):
    """
    Accept manual semantic-type corrections from the user.
    Body: { "overrides": { "ColName": "Numérique continu" | null } }
    - A null value removes the manual override and restores auto-detection.
    - Corrections are preserved across target changes and preprocessing steps.
    - Re-runs overview with the updated overrides so recommendations refresh.
    """
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")

    valid_cols = set(session.current_df.columns)

    for col, sem_type in req.overrides.items():
        if col not in valid_cols:
            raise HTTPException(status_code=400, detail=f"Colonne '{col}' introuvable dans le jeu de données.")
        if sem_type is None:
            # Reset to auto
            session.semantic_overrides.pop(col, None)
        else:
            if sem_type in LEGACY_TYPE_MAP:
                sem_type = LEGACY_TYPE_MAP[sem_type]
            if sem_type not in SEMANTIC_TYPES:
                raise HTTPException(
                    status_code=400,
                    detail=f"Type sémantique '{sem_type}' invalide. Valeurs acceptées : {SEMANTIC_TYPES}"
                )
            session.semantic_overrides[col] = sem_type

            # Coerce DataFrame dtype if overridden to numeric
            if sem_type in ["Numérique continu", "Numérique discret"]:
                s = session.current_df[col]
                if not pd.api.types.is_numeric_dtype(s):
                    converted = pd.to_numeric(
                        s.astype(str).str.replace(',', '.').str.strip(),
                        errors='coerce'
                    )
                    # If conversion succeeds on non-empty values
                    if converted.notna().sum() > 0 or s.isna().all():
                        session.current_df[col] = converted

    return {
        "message": f"{len(req.overrides)} correction(s) enregistrée(s).",
        "overrides": dict(session.semantic_overrides),
        "overview": _overview(session),
    }


@app.get("/api/column-types/semantic")
def get_semantic_types(session_id: str = "default"):
    """
    Returns the semantic type detection results for all columns,
    including manual overrides and confidence levels.
    """
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")
    return _overview(session).get("semantic_types", {})


# --- History, Undo, Redo, Reset Endpoints ---

@app.get("/api/history")
def get_history(session_id: str = "default"):
    session = session_manager.get_session(session_id)
    history_cleaned = [
        {k: v for k, v in step.items() if k != "df_snapshot"}
        for step in session.history
    ]
    return {
        "history": history_cleaned,
        "can_undo": len(session.history) > 0,
        "can_redo": len(session.redo_stack) > 0,
        "total_steps": len(session.history)
    }


@app.post("/api/history/undo")
def undo_transformation(session_id: str = "default"):
    session = session_manager.get_session(session_id)
    step = session.undo()
    if not step:
        raise HTTPException(status_code=400, detail="Aucune transformation à annuler.")
    return {
        "message": f"Transformation annulée : {step['action']} ({step['method']})",
        "undone_step": step,
        "overview": _overview(session)
    }


@app.post("/api/history/redo")
def redo_transformation(session_id: str = "default"):
    session = session_manager.get_session(session_id)
    step = session.redo()
    if not step:
        raise HTTPException(status_code=400, detail="Aucune transformation à rétablir.")
    return {
        "message": f"Transformation rétablie : {step['action']} ({step['method']})",
        "redone_step": step,
        "overview": _overview(session)
    }


@app.post("/api/history/reset")
def reset_dataset(session_id: str = "default"):
    session = session_manager.get_session(session_id)
    if session.original_df is None:
        raise HTTPException(status_code=400, detail="Aucun jeu de données actif.")
    session.reset()
    return {
        "message": "Jeu de données réinitialisé avec succès à son état d'origine.",
        "overview": _overview(session)
    }


# --- Export Endpoints ---

@app.get("/api/export/csv")
def export_csv(session_id: str = "default"):
    """Exports the current transformed dataset as CSV file."""
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="No active dataset.")

    csv_data = session.current_df.to_csv(index=False)
    base_name = os.path.splitext(session.filename or "dataset")[0]
    export_filename = f"{base_name}_preprocessed.csv"

    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={export_filename}"}
    )


@app.get("/api/export/excel")
def export_excel_report(session_id: str = "default"):
    """Generates and streams the comprehensive multi-sheet Excel report (.xlsx)."""
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="No active dataset.")

    excel_stream = ReportService.generate_excel_report(session)
    base_name = os.path.splitext(session.filename or "dataset")[0]
    export_filename = f"{base_name}_Pre2Y_Preprocessing_Report.xlsx"

    return StreamingResponse(
        excel_stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={export_filename}"}
    )


@app.get("/api/export/pdf")
def export_pdf_report(session_id: str = "default"):
    """Generates and streams the comprehensive Pre2Y audit report as PDF (.pdf)."""
    session = session_manager.get_session(session_id)
    if session.current_df is None:
        raise HTTPException(status_code=400, detail="No active dataset.")

    pdf_stream = ReportService.generate_pdf_report(session)
    export_filename = "Pre2Y_Audit_Report.pdf"

    return StreamingResponse(
        pdf_stream,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={export_filename}"}
    )


# --- Serve Built Frontend (SPA Support) ---
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

frontend_dist = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "dist")
if os.path.exists(frontend_dist):
    app.mount("/assets", StaticFiles(directory=os.path.join(frontend_dist, "assets")), name="assets")

    @app.get("/")
    def serve_root():
        index_file = os.path.join(frontend_dist, "index.html")
        if os.path.exists(index_file):
            return FileResponse(index_file)
        return {"status": "ok", "app": "Pre2Y", "version": "1.0.0"}

    @app.get("/{full_path:path}")
    def serve_frontend(full_path: str):
        if full_path.startswith("api"):
            raise HTTPException(status_code=404, detail="API endpoint not found")
        index_file = os.path.join(frontend_dist, "index.html")
        if os.path.exists(index_file):
            return FileResponse(index_file)
        raise HTTPException(status_code=404, detail="Frontend build index.html not found")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
