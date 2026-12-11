import asyncio
import io
import os
import sys
import numpy as np
import pandas as pd
import httpx

# Ensure backend directory is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from main import app
from services.encoding_service import EncodingService

async def run_pipeline_test():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        print("1. Testing Health Check & Frontend Root...")
        r_health = await client.get("/api/health")
        assert r_health.status_code == 200, f"Health check failed: {r_health.text}"
        print("   -> OK Health:", r_health.json())

        r_root = await client.get("/")
        assert r_root.status_code == 200
        print(f"   -> OK Root response status: {r_root.status_code}")

        print("2. Loading Demo Dataset...")
        r = await client.post("/api/load-demo")
        assert r.status_code == 200, f"Load demo failed: {r.text}"
        data = r.json()
        print(f"   -> Loaded demo: {data['overview']['rows']} rows, {data['overview']['columns']} cols.")

        print("3. Updating Learning Mode...")
        r = await client.post("/api/learning-mode", json={"task_type": "supervised", "target_column": "Churn"})
        assert r.status_code == 200
        target_info = r.json()["overview"]["target_analysis"]
        print(f"   -> Target: {target_info['column']} ({target_info['target_type']})")

        print("4. Testing Statistics & Distributions...")
        r_stats = await client.get("/api/statistics")
        assert r_stats.status_code == 200
        r_dist = await client.get("/api/distribution/MonthlyCharges")
        assert r_dist.status_code == 200
        print(f"   -> Distribution bins for MonthlyCharges: {len(r_dist.json()['bins'])} bins.")

        print("5. Testing Missing Values...")
        r_miss = await client.get("/api/missing/detect")
        assert r_miss.status_code == 200
        miss_features = r_miss.json()["features"]
        has_missing = [f for f in miss_features if f["missing_count"] > 0]
        print(f"   -> Features with missing values: {[f['feature'] for f in has_missing]}")

        # Preview imputation for TotalCharges
        r_prev = await client.post("/api/missing/preview", json={"feature": "TotalCharges", "method": "median"})
        assert r_prev.status_code == 200
        print(f"   -> Imputation preview: {r_prev.json()['imputed_value_str']}")

        # Apply imputation
        r_apply_miss = await client.post("/api/missing/apply", json={"feature": "TotalCharges", "method": "median"})
        assert r_apply_miss.status_code == 200
        print(f"   -> Imputed: {r_apply_miss.json()['message']}")

        print("6. Testing Duplicates...")
        r_dup = await client.post("/api/duplicates/detect", json={})
        assert r_dup.status_code == 200
        dup_count = r_dup.json()["duplicate_count"]
        print(f"   -> Duplicates detected: {dup_count}")

        r_dup_apply = await client.post("/api/duplicates/apply", json={"strategy": "first"})
        assert r_dup_apply.status_code == 200
        print(f"   -> {r_dup_apply.json()['message']}")

        print("7. Testing Outliers...")
        r_out = await client.post("/api/outliers/detect", json={"feature": "Age", "method": "iqr", "iqr_multiplier": 1.5})
        assert r_out.status_code == 200
        print(f"   -> Outliers in Age: {r_out.json()['outlier_count']} ({r_out.json()['recommended_treatment']})")

        r_out_prev = await client.post("/api/outliers/preview", json={"feature": "Age", "treatment": "cap", "method": "iqr"})
        assert r_out_prev.status_code == 200

        r_out_apply = await client.post("/api/outliers/apply", json={"feature": "Age", "treatment": "cap", "method": "iqr"})
        assert r_out_apply.status_code == 200
        print(f"   -> {r_out_apply.json()['message']}")

        print("8. Testing Correlation Matrix & Scatter Plot...")
        r_corr = await client.get("/api/correlation/matrix?method=pearson")
        assert r_corr.status_code == 200
        print(f"   -> Matrix columns: {r_corr.json()['columns']}")

        r_scatter = await client.get("/api/correlation/scatter?feature_x=Age&feature_y=MonthlyCharges")
        assert r_scatter.status_code == 200
        print(f"   -> Scatter points: {len(r_scatter.json()['points'])}, r = {r_scatter.json()['correlation']}")

        print("9. Testing Encoding...")
        r_enc_feat = await client.get("/api/encoding/features")
        assert r_enc_feat.status_code == 200
        feat_names = [f['feature'] for f in r_enc_feat.json()]
        print(f"   -> Categorical features found: {feat_names}")
        # Verify target column is strictly excluded from encoding candidates
        assert "Churn" not in feat_names, "Target variable 'Churn' must be excluded from encoding features"

        # Verify target encoding attempt is blocked via API
        r_target_prev = await client.post("/api/encoding/preview", json={"feature": "Churn", "method": "one_hot"})
        assert r_target_prev.status_code == 400
        assert "Impossible d'encoder la variable cible directement." in r_target_prev.json()["detail"]

        r_target_apply = await client.post("/api/encoding/apply", json={"feature": "Churn", "method": "one_hot"})
        assert r_target_apply.status_code == 400
        assert "Impossible d'encoder la variable cible directement." in r_target_apply.json()["detail"]
        print("   -> Target variable encoding cleanly blocked with 400 error.")

        # Verify numeric column cannot be encoded
        r_num_apply = await client.post("/api/encoding/apply", json={"feature": "Age", "method": "one_hot"})
        assert r_num_apply.status_code == 400
        assert "valeurs numériques" in r_num_apply.json()["detail"]
        print("   -> Numeric column encoding cleanly rejected with 400 error.")

        r_enc_apply = await client.post("/api/encoding/apply", json={"feature": "Contract", "method": "one_hot", "drop_first": False})
        assert r_enc_apply.status_code == 200
        print(f"   -> {r_enc_apply.json()['message']}")

        # Test preview for other encoding methods
        r_prev_ord = await client.post("/api/encoding/preview", json={"feature": "InternetService", "method": "ordinal"})
        assert r_prev_ord.status_code == 200
        r_prev_bin = await client.post("/api/encoding/preview", json={"feature": "PaymentMethod", "method": "binary"})
        assert r_prev_bin.status_code == 200
        r_prev_freq = await client.post("/api/encoding/preview", json={"feature": "PaymentMethod", "method": "frequency"})
        assert r_prev_freq.status_code == 200
        r_prev_tgt = await client.post("/api/encoding/preview", json={"feature": "InternetService", "method": "target"})
        assert r_prev_tgt.status_code == 200
        print("   -> Preview tested for ordinal, binary, frequency, target methods.")

        print("9.5. Testing Feature Scaling (Mise à l'échelle)...")
        r_scale_analysis = await client.get("/api/scaling/analysis")
        assert r_scale_analysis.status_code == 200
        scale_cols = [c["column"] for c in r_scale_analysis.json()]
        print(f"   -> Eligible scaling columns: {scale_cols}")
        assert "Churn" not in scale_cols, "Target 'Churn' must NOT be in eligible scaling columns"
        assert len(scale_cols) > 0

        # Preview scaling
        r_scale_prev = await client.post("/api/scaling/preview", json={"column": scale_cols[0], "method": "STANDARD"})
        assert r_scale_prev.status_code == 200
        assert "stats_before" in r_scale_prev.json()
        assert "stats_after" in r_scale_prev.json()
        print(f"   -> Scaling preview for {scale_cols[0]} (STANDARD) succeeded.")

        # Apply scaling
        r_scale_apply = await client.post("/api/scaling/apply", json={"column": scale_cols[0], "method": "STANDARD"})
        assert r_scale_apply.status_code == 200
        print(f"   -> Scaling applied: {r_scale_apply.json()['message']}")

        # Unit verification for One-Hot NaN handling and Binary base-2 bit splitting
        df_nan_test = pd.DataFrame({"city": ["Paris", "Lyon", np.nan, "Marseille", "Paris"]}, index=[10, 20, 30, 40, 50])
        df_encoded, _ = EncodingService.apply_encoding(df_nan_test, feature="city", method="one_hot")
        assert list(df_encoded.index) == [10, 20, 30, 40, 50], "Index alignment must be strictly preserved"
        assert not any("_nan" in col.lower() for col in df_encoded.columns), "One-Hot must NEVER produce a _nan dummy column"
        assert df_encoded.loc[30, "city_Paris"] == 0 and df_encoded.loc[30, "city_Lyon"] == 0, "NaN rows should have 0 across dummy columns"

        # Binary encoding verification
        df_bin_test = pd.DataFrame({"lieu": ["Fès", "Tanger", "Casablanca", "Rabat", "Fès", np.nan]}, index=[1, 2, 3, 4, 5, 6])
        df_bin_out, _ = EncodingService.apply_encoding(df_bin_test, feature="lieu", method="binary")
        assert list(df_bin_out.index) == [1, 2, 3, 4, 5, 6], "Binary encoding index alignment must be strictly preserved"
        bin_cols = [c for c in df_bin_out.columns if c.startswith("lieu_bin_")]
        assert len(bin_cols) == 3, f"4 categories + 1 missing requires ceil(log2(5)) = 3 bits, got {len(bin_cols)}"
        # Row 6 (NaN) must have all bits = 0
        assert (df_bin_out.loc[6, bin_cols] == 0).all(), "NaN row must have all bits = 0 in binary encoding"
        print("   -> Unit verification for One-Hot NaN protection & Binary encoding passed.")

        print("10. Testing History, Undo & Redo...")
        r_hist = await client.get("/api/history")
        assert r_hist.status_code == 200
        assert r_hist.json()["total_steps"] >= 4
        print(f"   -> History total steps: {r_hist.json()['total_steps']}")

        r_undo = await client.post("/api/history/undo")
        assert r_undo.status_code == 200
        print(f"   -> Undo: {r_undo.json()['message']}")

        r_redo = await client.post("/api/history/redo")
        assert r_redo.status_code == 200
        print(f"   -> Redo: {r_redo.json()['message']}")

        print("11. Testing CSV Export...")
        r_csv = await client.get("/api/export/csv")
        assert r_csv.status_code == 200
        assert len(r_csv.text) > 0
        print(f"   -> Export CSV size: {len(r_csv.text)} bytes")

        print("12. Testing Excel Report Generation...")
        r_excel = await client.get("/api/export/excel")
        assert r_excel.status_code == 200
        excel_bytes = r_excel.content
        assert len(excel_bytes) > 1000
        print(f"   -> Excel report generated successfully ({len(excel_bytes)} bytes)!")

        # Verify Excel sheets
        excel_file = io.BytesIO(excel_bytes)
        xl = pd.ExcelFile(excel_file)
        print(f"   -> Generated Sheets: {xl.sheet_names}")
        assert "Synthese" in xl.sheet_names

        print("13. Testing PDF Report Generation...")
        r_pdf = await client.get("/api/export/pdf")
        assert r_pdf.status_code == 200
        pdf_bytes = r_pdf.content
        assert len(pdf_bytes) > 1000
        assert pdf_bytes.startswith(b"%PDF")
        assert r_pdf.headers.get("content-type") == "application/pdf"
        assert "Pre2Y_Audit_Report.pdf" in r_pdf.headers.get("content-disposition", "")
        print(f"   -> PDF report generated successfully ({len(pdf_bytes)} bytes, starts with %PDF)!")

        print("\nALL BACKEND UNIT AND INTEGRATION TESTS PASSED SUCCESSFULLY! [OK]\n")

if __name__ == "__main__":
    asyncio.run(run_pipeline_test())
