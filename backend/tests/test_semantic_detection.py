"""
pytest tests for semantic type detection, manual overrides and encoding recommendations.
Aligned with the 8 academic semantic variable types in Pre2Y.
Tests two datasets: customer_churn.csv and ecommerce_orders.csv.

Run:
    cd backend
    pytest tests/test_semantic_detection.py -v
"""
import os
import sys
import pytest
import pandas as pd
import numpy as np

# ── Path setup ────────────────────────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.semantic_type_detector import (
    detect_semantic_type,
    detect_all_columns,
    DETECTION_THRESHOLDS,
    SEMANTIC_TYPES,
    PREPROCESSING_RECOMMENDATIONS,
)
from services.statistics_service import StatisticsService
from services.encoding_service import EncodingService

# ── Fixtures ──────────────────────────────────────────────────────────────────
SAMPLE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sample_datasets")
CHURN_PATH  = os.path.join(SAMPLE_DIR, "customer_churn.csv")
ECOMM_PATH  = os.path.join(SAMPLE_DIR, "ecommerce_orders.csv")


@pytest.fixture(scope="module")
def churn_df():
    return pd.read_csv(CHURN_PATH)


@pytest.fixture(scope="module")
def ecomm_df():
    df = pd.read_csv(ECOMM_PATH)
    # Parse dates/times so detector also tests parsed-dtype path
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    return df


# ════════════════════════════════════════════════════════════════════════════
# 1.  SEMANTIC TYPE LABELS — 8 Academic Types & Configuration
# ════════════════════════════════════════════════════════════════════════════

class TestSemanticTypeMeta:
    def test_eight_standard_types(self):
        """Must have exactly 8 standardized academic semantic types."""
        expected = [
            "Numérique continu",
            "Numérique discret",
            "Catégorielle nominale",
            "Catégorielle ordinale",
            "Textuelle",
            "Temporelle",
            "Multimédia",
            "Identifiant",
        ]
        assert sorted(SEMANTIC_TYPES) == sorted(expected)

    def test_all_labels_have_recommendation(self):
        """Every SEMANTIC_TYPE must have a corresponding recommendation text."""
        for t in SEMANTIC_TYPES:
            assert t in PREPROCESSING_RECOMMENDATIONS, f"Missing recommendation for '{t}'"

    def test_thresholds_dict_has_required_keys(self):
        required = [
            "id_unique_ratio_min", "id_min_rows", "constant_max_unique",
            "binary_max_unique", "discrete_max_unique", "high_card_ratio_min",
            "high_card_min_unique", "ambiguous_skew_threshold", "ambiguous_missing_threshold",
            "text_avg_length_min", "text_avg_words_min", "media_extensions",
        ]
        for k in required:
            assert k in DETECTION_THRESHOLDS, f"Missing threshold key: '{k}'"

    def test_detect_semantic_type_returns_required_keys(self):
        s = pd.Series([1, 2, 3, 4, 5], name="x")
        result = detect_semantic_type(s, target_col=None, df_len=5)
        for key in ("semantic_type", "confidence", "a_verifier", "recommendation", "metrics"):
            assert key in result, f"Missing key '{key}' in detection result"

    def test_confidence_values_are_valid(self):
        for s_data, name in [
            ([1.0, 2.0, 3.0], "num"),
            (["a", "b", "a"], "cat"),
            ([True, False, True], "bool"),
        ]:
            s = pd.Series(s_data, name=name)
            r = detect_semantic_type(s, target_col=None, df_len=len(s_data))
            assert r["confidence"] in ("Haute", "Moyenne", "Basse"), f"Invalid confidence: {r['confidence']}"


# ════════════════════════════════════════════════════════════════════════════
# 2.  AUTO-DETECTION — customer_churn.csv
# ════════════════════════════════════════════════════════════════════════════

class TestChurnDetection:
    """customer_churn.csv columns:
       CustomerID (string ID), Age (int), Tenure (float), MonthlyCharges (float),
       TotalCharges (float), Contract (categorical), InternetService (categorical),
       PaymentMethod (categorical), Churn (binary/target)
    """

    def test_customer_id_is_identifier(self, churn_df):
        result = detect_all_columns(churn_df, target_col=None)
        assert result["CustomerID"]["semantic_type"] == "Identifiant", (
            f"CustomerID should be Identifiant, got {result['CustomerID']['semantic_type']}"
        )

    def test_monthly_charges_is_continuous(self, churn_df):
        result = detect_all_columns(churn_df, target_col=None)
        assert result["MonthlyCharges"]["semantic_type"] == "Numérique continu"

    def test_contract_is_categorical(self, churn_df):
        result = detect_all_columns(churn_df, target_col=None)
        assert result["Contract"]["semantic_type"] in ("Catégorielle nominale", "Catégorielle ordinale")

    def test_churn_semantic_type(self, churn_df):
        result = detect_all_columns(churn_df, target_col=None)
        assert result["Churn"]["semantic_type"] in ("Catégorielle ordinale", "Catégorielle nominale")

    def test_overview_contains_semantic_types(self, churn_df):
        overview = StatisticsService.get_dataset_overview(churn_df, target_col="Churn", task_type="supervised")
        assert "semantic_types" in overview
        assert isinstance(overview["semantic_types"], dict)
        assert "CustomerID" in overview["semantic_types"]

    def test_overview_backward_compat_column_types(self, churn_df):
        """column_types must still be present (backward compat)."""
        overview = StatisticsService.get_dataset_overview(churn_df)
        assert "column_types" in overview


# ════════════════════════════════════════════════════════════════════════════
# 3.  AUTO-DETECTION — ecommerce_orders.csv
# ════════════════════════════════════════════════════════════════════════════

class TestEcommerceDetection:
    """ecommerce_orders.csv columns:
       order_id/customer_id (string IDs), order_date (parsed datetime), order_time (string time),
       product_category (categorical), quantity (int discrete), unit_price/revenue (float continuous),
       discount_pct (float, could be continuous or discrete), is_returned (binary bool string),
       payment_method (categorical), city (categorical), country_code (constant!), revenue (continuous)
    """

    def test_order_id_is_identifier(self, ecomm_df):
        result = detect_all_columns(ecomm_df, target_col=None)
        assert result["order_id"]["semantic_type"] == "Identifiant"

    def test_customer_id_is_identifier(self, ecomm_df):
        result = detect_all_columns(ecomm_df, target_col=None)
        assert result["customer_id"]["semantic_type"] == "Identifiant"

    def test_order_date_is_temporelle(self, ecomm_df):
        """order_date was parsed as datetime64 fixture — must be Temporelle."""
        result = detect_all_columns(ecomm_df, target_col=None)
        assert result["order_date"]["semantic_type"] == "Temporelle"

    def test_product_category_is_categorical(self, ecomm_df):
        result = detect_all_columns(ecomm_df, target_col=None)
        assert result["product_category"]["semantic_type"] == "Catégorielle nominale"

    def test_quantity_is_discrete(self, ecomm_df):
        result = detect_all_columns(ecomm_df, target_col=None)
        assert result["quantity"]["semantic_type"] in ("Numérique discret", "Numérique continu")

    def test_revenue_is_continuous(self, ecomm_df):
        result = detect_all_columns(ecomm_df, target_col=None)
        assert result["revenue"]["semantic_type"] == "Numérique continu"

    def test_country_code_is_constant_categorical(self, ecomm_df):
        """All rows have country_code = 'FR' → Catégorielle nominale (constant category)."""
        result = detect_all_columns(ecomm_df, target_col=None)
        assert result["country_code"]["semantic_type"] == "Catégorielle nominale"


# ════════════════════════════════════════════════════════════════════════════
# 4.  MANUAL OVERRIDES & BACKWARD COMPATIBILITY
# ════════════════════════════════════════════════════════════════════════════

class TestManualOverrides:
    def test_override_is_applied(self, churn_df):
        overrides = {"Age": "Numérique discret"}
        result = detect_all_columns(churn_df, target_col=None, overrides=overrides)
        assert result["Age"]["semantic_type"] == "Numérique discret"
        assert result["Age"]["is_manual_override"] is True

    def test_auto_type_still_stored(self, churn_df):
        overrides = {"Age": "Catégorielle ordinale"}
        result = detect_all_columns(churn_df, target_col=None, overrides=overrides)
        assert result["Age"]["auto_semantic_type"] != "Catégorielle ordinale"

    def test_non_overridden_cols_unaffected(self, churn_df):
        overrides = {"Age": "Numérique discret"}
        result = detect_all_columns(churn_df, target_col=None, overrides=overrides)
        assert result["CustomerID"]["semantic_type"] == "Identifiant"
        assert result["CustomerID"]["is_manual_override"] is False

    def test_reset_override_restores_auto(self, churn_df):
        result_no_override = detect_all_columns(churn_df, target_col=None, overrides={})
        result_with_reset  = detect_all_columns(churn_df, target_col=None, overrides={"Age": None})
        assert result_with_reset["Age"]["semantic_type"] == result_no_override["Age"]["semantic_type"]

    def test_multiple_overrides(self, churn_df):
        overrides = {"Age": "Catégorielle ordinale", "Tenure": "Catégorielle nominale"}
        result = detect_all_columns(churn_df, target_col=None, overrides=overrides)
        assert result["Age"]["semantic_type"] == "Catégorielle ordinale"
        assert result["Tenure"]["semantic_type"] == "Catégorielle nominale"

    def test_legacy_type_mapping(self, churn_df):
        """Legacy overrides ('Catégorielle', 'Date', etc.) must map to the 8 standard types."""
        overrides = {"Age": "Catégorielle", "Tenure": "Date"}
        result = detect_all_columns(churn_df, target_col=None, overrides=overrides)
        assert result["Age"]["semantic_type"] == "Catégorielle nominale"
        assert result["Tenure"]["semantic_type"] == "Temporelle"

    def test_override_updates_recommendation(self, churn_df):
        overrides = {"Age": "Identifiant"}
        result = detect_all_columns(churn_df, target_col=None, overrides=overrides)
        assert result["Age"]["recommendation"] == PREPROCESSING_RECOMMENDATIONS["Identifiant"]

    def test_overrides_preserved_when_target_changes(self, churn_df):
        overrides = {"Age": "Numérique discret"}
        result_churn  = detect_all_columns(churn_df, target_col="Churn",    overrides=overrides)
        result_tenure = detect_all_columns(churn_df, target_col="Tenure",   overrides=overrides)
        assert result_churn["Age"]["semantic_type"]  == "Numérique discret"
        assert result_tenure["Age"]["semantic_type"] == "Numérique discret"


# ════════════════════════════════════════════════════════════════════════════
# 5.  ENCODING RECOMMENDATIONS
# ════════════════════════════════════════════════════════════════════════════

class TestEncodingRecommendations:
    def test_identifier_gets_drop_column(self, churn_df):
        features = EncodingService.inspect_categorical_features(churn_df, target_col="Churn")
        cid = next((f for f in features if f["feature"] == "CustomerID"), None)
        assert cid is not None, "CustomerID must appear in encoding features"
        assert cid["recommended_method"] == "drop_column"
        assert cid["available_methods"] == ["drop_column"]

    def test_categorical_col_gets_encoding(self, churn_df):
        features = EncodingService.inspect_categorical_features(churn_df, target_col="Churn")
        contract = next((f for f in features if f["feature"] == "Contract"), None)
        assert contract is not None
        assert contract["recommended_method"] in ("one_hot", "ordinal", "binary", "frequency", "target")

    def test_target_col_excluded_from_encoding(self, churn_df):
        features = EncodingService.inspect_categorical_features(churn_df, target_col="Churn")
        assert all(f["feature"] != "Churn" for f in features)

    def test_manual_override_changes_recommendation(self, churn_df):
        overrides = {"Age": "Catégorielle nominale"}
        features = EncodingService.inspect_categorical_features(
            churn_df, target_col="Churn", semantic_overrides=overrides
        )
        age_row = next((f for f in features if f["feature"] == "Age"), None)
        assert age_row is not None, "Age overridden to Catégorielle nominale must appear in encoding features"
        assert age_row["semantic_type"] == "Catégorielle nominale"

    def test_constant_column_excluded(self, ecomm_df):
        """Constant columns (<= 1 unique value) must not appear in encoding candidates."""
        features = EncodingService.inspect_categorical_features(ecomm_df, target_col=None)
        country_row = next((f for f in features if f["feature"] == "country_code"), None)
        assert country_row is None, "country_code (constant) must not appear in encoding candidates"

    def test_no_one_hot_for_identifier(self, churn_df):
        features = EncodingService.inspect_categorical_features(churn_df, target_col="Churn")
        for f in features:
            if f.get("semantic_type") == "Identifiant":
                assert "one_hot" not in f.get("available_methods", [])
                assert "frequency" not in f.get("available_methods", [])

    def test_one_hot_no_nan_columns_and_index_alignment(self):
        df = pd.DataFrame({"device": ["Android", "iOS", np.nan, "ATM", "Web"]}, index=[101, 102, 103, 104, 105])
        df_out, _ = EncodingService.apply_encoding(df, feature="device", method="one_hot")
        # Strict index preservation
        assert list(df_out.index) == [101, 102, 103, 104, 105]
        # Never create dummy_nan column
        assert not any("_nan" in c.lower() for c in df_out.columns)
        # NaN row 103 must have all 0s in device dummies
        dummy_cols = [c for c in df_out.columns if c.startswith("device_")]
        assert len(dummy_cols) == 4
        assert (df_out.loc[103, dummy_cols] == 0).all()

    def test_binary_encoding_deterministic_base2_bits(self):
        df = pd.DataFrame({"lieu": ["Casablanca", "Rabat", "Fès", "Tanger", np.nan]}, index=[10, 20, 30, 40, 50])
        df_out, _ = EncodingService.apply_encoding(df, feature="lieu", method="binary")
        assert list(df_out.index) == [10, 20, 30, 40, 50]
        bin_cols = [c for c in df_out.columns if c.startswith("lieu_bin_")]
        # 4 categories + 1 missing/unknown -> ceil(log2(5)) = 3 bits
        assert len(bin_cols) == 3
        # Row 50 (NaN) must have code 0 -> all bits 0
        assert (df_out.loc[50, bin_cols] == 0).all()

    def test_target_variable_cannot_be_encoded(self, churn_df):
        # Target column Churn should be rejected directly
        df_out, desc = EncodingService.apply_encoding(churn_df, feature="Churn", method="one_hot", target_col="Churn")
        assert "Impossible d'encoder la variable cible directement." in desc

        prev_res = EncodingService.preview_encoding(churn_df, feature="Churn", method="one_hot", target_col="Churn")
        assert "error" in prev_res
        assert "Impossible d'encoder la variable cible directement." in prev_res["error"]

    def test_numeric_binary_zero_one_excluded_from_encoding(self):
        df = pd.DataFrame({
            "is_fraud": [0, 1, 0, 1, 0, 1],
            "montant": [100.5, 200.0, 50.2, 800.0, 120.0, 450.0],
            "category": ["A", "B", "A", "C", "B", "A"]
        })
        features = EncodingService.inspect_categorical_features(df, target_col="is_fraud")
        feat_names = [f["feature"] for f in features]
        # is_fraud (numeric 0/1 target) and montant (numeric continu) must NOT appear
        assert "is_fraud" not in feat_names
        assert "montant" not in feat_names
        assert feat_names == ["category"]


# ════════════════════════════════════════════════════════════════════════════
# 6.  EDGE CASES & NEW ACADEMIC TYPES
# ════════════════════════════════════════════════════════════════════════════

class TestEdgeCases:
    def test_all_null_column(self):
        s = pd.Series([None, None, None], name="empty")
        r = detect_semantic_type(s, target_col=None, df_len=3)
        assert r["semantic_type"] in SEMANTIC_TYPES

    def test_single_row_no_crash(self):
        s = pd.Series([42.0], name="x")
        r = detect_semantic_type(s, target_col=None, df_len=1)
        assert r["semantic_type"] in SEMANTIC_TYPES

    def test_binary_string_column_ordinal(self):
        s = pd.Series(["Oui", "Non", "Oui", "Non", "Oui"], name="flag")
        r = detect_semantic_type(s, target_col=None, df_len=5)
        # "Non", "Oui" is recognized as an ordinal sequence
        assert r["semantic_type"] == "Catégorielle ordinale"

    def test_integer_binary_discrete(self):
        s = pd.Series([0, 1, 1, 0, 1], name="flag")
        r = detect_semantic_type(s, target_col=None, df_len=5)
        assert r["semantic_type"] == "Numérique discret"

    def test_multimedia_detection(self):
        s = pd.Series([
            "/images/profile_101.jpg",
            "/images/profile_102.png",
            "/images/profile_103.jpeg",
            "/images/profile_104.webp",
        ], name="avatar_path")
        r = detect_semantic_type(s, target_col=None, df_len=4)
        assert r["semantic_type"] == "Multimédia"

    def test_textual_detection(self):
        s = pd.Series([
            "Ce client a manifesté son mécontentement suite à des retards répétés de livraison du colis.",
            "Très satisfait du service client et de la réactivité des équipes support lors de l'incident.",
            "Demande de résiliation de contrat en attente de vérification administrative des justificatifs fournis.",
        ], name="customer_comments")
        r = detect_semantic_type(s, target_col=None, df_len=3)
        assert r["semantic_type"] == "Textuelle"

    def test_high_skew_flags_a_verifier(self):
        rng = np.random.default_rng(42)
        vals = rng.exponential(scale=1.0, size=200)
        s = pd.Series(vals, name="skewed_col")
        r = detect_semantic_type(s, target_col=None, df_len=200)
        if abs(float(s.skew())) > DETECTION_THRESHOLDS["ambiguous_skew_threshold"]:
            assert r["a_verifier"] is True

    def test_invalid_override_does_not_crash_detection(self, churn_df=None):
        df = pd.DataFrame({"x": [1, 2, 3]})
        overrides = {"x": "TypeInexistant"}
        result = detect_all_columns(df, target_col=None, overrides=overrides)
        assert result["x"]["is_manual_override"] is False
