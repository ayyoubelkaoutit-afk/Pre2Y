"""
Semantic Type Detector for Pre2Y
=================================
Classifies every DataFrame column into one of 8 academic semantic types
using ONLY measurable data properties (no column-name keyword matching).

Thresholds are centralised in DETECTION_THRESHOLDS so they can be tuned
without touching detection logic.
"""

from typing import Dict, Any, Optional
import re
import unicodedata
import pandas as pd
import numpy as np

# ---------------------------------------------------------------------------
# Centralised thresholds  ← tune here, never scatter magic numbers in logic
# ---------------------------------------------------------------------------
DETECTION_THRESHOLDS: Dict[str, Any] = {
    # Identifier
    "id_unique_ratio_min": 0.95,        # fraction of unique values to flag as ID
    "id_min_rows": 10,                  # minimum rows before cardinality check is reliable

    # Constant
    "constant_max_unique": 1,

    # Binary
    "binary_max_unique": 2,

    # Discrete numeric
    "discrete_max_unique": 20,          # integer col with <= N unique values → discrete
    "discrete_integer_required": True,  # must be integer dtype (not float)

    # High-cardinality categorical
    "high_card_ratio_min": 0.20,        # unique/total > 20 % AND at least 20 unique values
    "high_card_min_unique": 20,

    # Ambiguous (À vérifier) continuous/discrete threshold
    "ambiguous_skew_threshold": 2.0,    # |skewness| > 2 triggers Low confidence
    "ambiguous_missing_threshold": 0.30, # > 30 % missing triggers Low confidence

    # Textuelle
    "text_avg_length_min": 50,          # average string length to flag as free text
    "text_avg_words_min": 5,            # average word count to flag as free text

    # Multimedia file extensions pattern
    "media_extensions": r"\.(?:jpg|jpeg|png|gif|bmp|svg|webp|mp3|wav|flac|aac|ogg|mp4|avi|mkv|mov|wmv|pdf)$",
}

# ---------------------------------------------------------------------------
# Semantic type labels – 8 academic types (French)
# ---------------------------------------------------------------------------
SEMANTIC_TYPES = [
    "Numérique continu",
    "Numérique discret",
    "Catégorielle nominale",
    "Catégorielle ordinale",
    "Textuelle",
    "Temporelle",
    "Multimédia",
    "Identifiant",
]

# Human-readable preprocessing recommendation per semantic type
PREPROCESSING_RECOMMENDATIONS: Dict[str, str] = {
    "Numérique continu":      "Variable continue — imputation, traitement des aberrations et normalisation/standardisation.",
    "Numérique discret":      "Variable discrète — imputation par mode, pas de normalisation continue.",
    "Catégorielle nominale":  "Variable catégorielle non ordonnée — encodage One-Hot ou par fréquence recommandé.",
    "Catégorielle ordinale":  "Variable catégorielle ordonnée — encodage ordinal préservant la hiérarchie naturelle.",
    "Textuelle":              "Texte libre — vectorisation (TF-IDF, embeddings) ou suppression selon le contexte.",
    "Temporelle":             "Variable temporelle — extraction de composantes (année, mois, jour, heure…).",
    "Multimédia":             "Chemin/URL vers un fichier multimédia — suppression ou traitement spécifique.",
    "Identifiant":            "Identifiant unique — suppression recommandée (fuite de données potentielle).",
}

# Mapping for backwards compatibility with legacy labels
LEGACY_TYPE_MAP: Dict[str, str] = {
    "Catégorielle": "Catégorielle nominale",
    "Catégorielle à forte cardinalité": "Catégorielle nominale",
    "Date": "Temporelle",
    "Heure": "Temporelle",
    "Binaire": "Catégorielle nominale",
    "Constante": "Catégorielle nominale",
    "Cible": "Catégorielle nominale",
}

# ---------------------------------------------------------------------------
# Known ordinal sequences for Catégorielle ordinale auto-detection
# ---------------------------------------------------------------------------
_ORDINAL_SEQUENCES = [
    # Low / Medium / High
    ["tres faible", "faible", "moyen", "eleve", "tres eleve"],
    ["tres faible", "faible", "moyen", "fort", "tres fort"],
    ["faible", "moyen", "eleve"],
    ["faible", "moyen", "fort"],
    ["faible", "moyen", "haut"],
    ["bas", "moyen", "haut"],
    ["low", "medium", "high"],
    ["very low", "low", "medium", "high", "very high"],
    # Beginner / Intermediate / Expert
    ["debutant", "intermediaire", "avance", "expert"],
    ["debutant", "intermediaire", "confirme", "expert"],
    ["debutant", "intermediaire", "expert"],
    ["beginner", "intermediate", "advanced", "expert"],
    # Small / Medium / Large
    ["petit", "moyen", "grand"],
    ["tres petit", "petit", "moyen", "grand", "tres grand"],
    ["small", "medium", "large"],
    ["xs", "s", "m", "l", "xl", "xxl"],
    # Yes / No (ordered: No < Yes)
    ["non", "oui"],
    ["no", "yes"],
    ["faux", "vrai"],
    ["false", "true"],
    # Bad / Fair / Good / Excellent
    ["mauvais", "passable", "moyen", "bon", "tres bon", "excellent"],
    ["mauvais", "moyen", "bon", "excellent"],
    ["poor", "fair", "good", "very good", "excellent"],
    ["poor", "fair", "good", "excellent"],
]


def _normalize_str(val: Any) -> str:
    """Strip, lowercase, and remove diacritics for fuzzy matching."""
    s = str(val).strip().lower()
    return "".join(
        c for c in unicodedata.normalize("NFD", s)
        if unicodedata.category(c) != "Mn"
    )


def _is_ordinal(s: pd.Series) -> bool:
    """Check if a string/object series matches a known ordinal sequence."""
    unique_vals = [v for v in s.dropna().unique()]
    if len(unique_vals) < 2 or len(unique_vals) > 12:
        return False
    norm_set = {_normalize_str(v) for v in unique_vals}
    for seq in _ORDINAL_SEQUENCES:
        seq_norm = [_normalize_str(x) for x in seq]
        if norm_set.issubset(set(seq_norm)):
            return True
    return False


def _is_multimedia(s: pd.Series, pattern: str) -> bool:
    """Check if values look like file paths / URLs with media extensions."""
    sample = s.dropna().head(50).astype(str)
    if sample.empty:
        return False
    match_ratio = sample.str.contains(pattern, case=False, regex=True).mean()
    return match_ratio >= 0.50


def _is_textual(s: pd.Series, avg_len_min: float, avg_words_min: float) -> bool:
    """Check if values look like free-form text (long strings, many words)."""
    sample = s.dropna().head(100).astype(str)
    if sample.empty:
        return False
    avg_len = sample.str.len().mean()
    avg_words = sample.str.split().str.len().mean()
    return avg_len >= avg_len_min or avg_words >= avg_words_min


def detect_semantic_type(
    s: pd.Series,
    target_col: Optional[str],
    df_len: int,
    thresholds: Dict[str, Any] = DETECTION_THRESHOLDS,
) -> Dict[str, Any]:
    """
    Classify one column (Series) into an academic semantic type.

    Returns a dict with:
        semantic_type   : str  — one of SEMANTIC_TYPES
        confidence      : str  — "Haute" | "Moyenne" | "Basse"
        a_verifier      : bool — True when classification is ambiguous
        recommendation  : str  — preprocessing action sentence
        metrics         : dict — raw stats used for the decision
    """
    col_name = s.name
    n = len(s)
    n_missing = int(s.isna().sum())
    missing_ratio = n_missing / n if n > 0 else 0.0
    n_unique = int(s.nunique(dropna=True))
    unique_ratio = n_unique / n if n > 0 else 0.0
    is_num = pd.api.types.is_numeric_dtype(s)
    is_bool = pd.api.types.is_bool_dtype(s)
    is_dt   = pd.api.types.is_datetime64_any_dtype(s)
    is_int  = pd.api.types.is_integer_dtype(s) and not is_bool

    metrics = {
        "n": n,
        "n_missing": n_missing,
        "missing_ratio": round(missing_ratio, 4),
        "n_unique": n_unique,
        "unique_ratio": round(unique_ratio, 4),
        "dtype": str(s.dtype),
    }

    confidence = "Haute"
    a_verifier = False

    # -----------------------------------------------------------------------
    # 1. Parsed datetime dtype → Temporelle
    # -----------------------------------------------------------------------
    if is_dt:
        return _result("Temporelle", "Haute", False, metrics)

    # -----------------------------------------------------------------------
    # 2. Boolean dtype → Catégorielle ordinale (False < True)
    # -----------------------------------------------------------------------
    if is_bool:
        return _result("Catégorielle ordinale", "Haute", False, metrics)

    # -----------------------------------------------------------------------
    # 3. Constant — single unique non-null value (or all null)
    # -----------------------------------------------------------------------
    if n_unique <= thresholds["constant_max_unique"]:
        if is_num:
            return _result("Numérique discret", "Haute", False, metrics)
        return _result("Catégorielle nominale", "Haute", False, metrics)

    # -----------------------------------------------------------------------
    # 4. Numeric columns
    # -----------------------------------------------------------------------
    if is_num:
        # 4a. Identifier: near-unique integer (no keyword required)
        if (
            is_int
            and n >= thresholds["id_min_rows"]
            and unique_ratio >= thresholds["id_unique_ratio_min"]
        ):
            return _result("Identifiant", "Haute", False, metrics)

        # 4b. Discrete integer: integer dtype, few distinct values (includes binary 0/1)
        if (
            is_int
            and n_unique <= thresholds["discrete_max_unique"]
        ):
            return _result("Numérique discret", "Haute", False, metrics)

        # 4c. Continuous numeric (float or integer with many values)
        skewness = 0.0
        try:
            clean = s.dropna()
            if len(clean) > 2:
                skewness = float(clean.skew())
        except Exception:
            pass
        metrics["skewness"] = round(skewness, 4)

        confidence = "Haute"
        a_verifier = False
        # Downgrade confidence for highly skewed or very incomplete columns
        if (
            abs(skewness) > thresholds["ambiguous_skew_threshold"]
            or missing_ratio > thresholds["ambiguous_missing_threshold"]
        ):
            confidence = "Moyenne"
            a_verifier = True

        return _result("Numérique continu", confidence, a_verifier, metrics)

    # -----------------------------------------------------------------------
    # 5. Object / string columns
    # -----------------------------------------------------------------------

    # 5a. Try to parse as datetime (attempt on a sample for speed)
    sample = s.dropna().head(50).astype(str)
    # Filter out pure numbers or short strings that shouldn't be parsed as dates
    is_numeric_str = sample.str.match(r"^-?\d+(\.\d+)?$").all() if not sample.empty else True
    if is_numeric_str or sample.empty:
        dt_parse_ratio = 0.0
    else:
        # Check if contains standard date/time separators (-, /, :, space)
        has_dt_separators = sample.str.contains(r"[-/:T ]").mean()
        if has_dt_separators >= 0.8:
            parsed_dt = pd.to_datetime(sample, errors="coerce")
            dt_parse_ratio = parsed_dt.notna().mean()
        else:
            dt_parse_ratio = 0.0

    if dt_parse_ratio >= 0.80:
        conf = "Haute" if dt_parse_ratio >= 0.95 else "Moyenne"
        return _result("Temporelle", conf, conf == "Moyenne", metrics)

    # 5b. Identifier: near-unique string cardinality
    if (
        n >= thresholds["id_min_rows"]
        and unique_ratio >= thresholds["id_unique_ratio_min"]
    ):
        return _result("Identifiant", "Haute", False, metrics)

    # 5c. Multimedia (file paths / URLs with media extensions)
    if _is_multimedia(s, thresholds["media_extensions"]):
        return _result("Multimédia", "Haute", False, metrics)

    # 5d. Textuelle (free-form long text)
    if _is_textual(s, thresholds["text_avg_length_min"], thresholds["text_avg_words_min"]):
        return _result("Textuelle", "Haute", False, metrics)

    # 5e. Ordinal categorical (matches known ordered sequences)
    if _is_ordinal(s):
        return _result("Catégorielle ordinale", "Haute", False, metrics)

    # 5f. Standard categorical (nominale)
    confidence = "Haute"
    a_verifier = False
    if n_unique == 1:
        return _result("Catégorielle nominale", "Haute", False, metrics)
    try:
        top_freq = s.value_counts(dropna=True).iloc[0] / n
        if top_freq > 0.95:
            confidence = "Moyenne"
            a_verifier = True
    except Exception:
        pass
    return _result("Catégorielle nominale", confidence, a_verifier, metrics)


def _result(
    semantic_type: str,
    confidence: str,
    a_verifier: bool,
    metrics: Dict[str, Any],
) -> Dict[str, Any]:
    return {
        "semantic_type": semantic_type,
        "confidence": confidence,
        "a_verifier": a_verifier,
        "recommendation": PREPROCESSING_RECOMMENDATIONS[semantic_type],
        "metrics": metrics,
    }


def detect_all_columns(
    df: pd.DataFrame,
    target_col: Optional[str] = None,
    overrides: Optional[Dict[str, str]] = None,
    thresholds: Dict[str, Any] = DETECTION_THRESHOLDS,
) -> Dict[str, Dict[str, Any]]:
    """
    Run semantic detection on every column of *df*.

    Args:
        df          : the full DataFrame (not just the sample rows)
        target_col  : name of the target column, if any
        overrides   : dict of {col_name: semantic_type} set by the user manually
        thresholds  : detection thresholds (uses global defaults if omitted)

    Returns:
        dict of {col_name: detection_result}
        where each result has: semantic_type, confidence, a_verifier,
                               recommendation, metrics, is_manual_override
    """
    overrides = overrides or {}
    results: Dict[str, Dict[str, Any]] = {}

    for col in df.columns:
        auto = detect_semantic_type(df[col], target_col, len(df), thresholds)

        override_type = overrides.get(col)
        if override_type in LEGACY_TYPE_MAP:
            override_type = LEGACY_TYPE_MAP[override_type]

        if override_type in SEMANTIC_TYPES:
            result = dict(auto)
            result["semantic_type"] = override_type
            result["recommendation"] = PREPROCESSING_RECOMMENDATIONS[override_type]
            result["is_manual_override"] = True
            result["auto_semantic_type"] = auto["semantic_type"]
        else:
            result = dict(auto)
            result["is_manual_override"] = False
            result["auto_semantic_type"] = auto["semantic_type"]

        results[col] = result

    return results
