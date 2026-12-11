import os
import numpy as np
import pandas as pd

def generate_sample_datasets():
    os.makedirs(os.path.dirname(__file__), exist_ok=True)
    np.random.seed(42)
    n = 250

    # 1. Customer Churn Dataset
    customer_ids = [f"CUST-{1000 + i}" for i in range(n)]
    age = np.random.normal(45, 15, n).astype(int)
    age = np.clip(age, 18, 95)
    # Inject 5 outliers into age
    age[0] = 135
    age[1] = 142
    age[2] = 120
    age[3] = 4
    age[4] = 6

    tenure = np.random.exponential(scale=24, size=n).astype(int)
    monthly_charges = np.random.normal(65, 25, n).round(2)
    monthly_charges = np.clip(monthly_charges, 18.0, 140.0)
    # Inject outliers into monthly_charges
    monthly_charges[10] = 350.00
    monthly_charges[11] = 420.50
    monthly_charges[12] = -45.00

    total_charges = (monthly_charges * np.maximum(tenure, 1) + np.random.normal(0, 50, n)).round(2)

    contract = np.random.choice(["Month-to-month", "One year", "Two year"], size=n, p=[0.55, 0.25, 0.20])
    internet_service = np.random.choice(["DSL", "Fiber optic", "No"], size=n, p=[0.40, 0.45, 0.15])
    payment_method = np.random.choice(["Electronic check", "Mailed check", "Bank transfer", "Credit card"], size=n)
    churn = np.random.choice(["Yes", "No"], size=n, p=[0.30, 0.70])

    df_churn = pd.DataFrame({
        "CustomerID": customer_ids,
        "Age": age,
        "Tenure": tenure.astype(float),
        "MonthlyCharges": monthly_charges,
        "TotalCharges": total_charges,
        "Contract": contract,
        "InternetService": internet_service,
        "PaymentMethod": payment_method,
        "Churn": churn
    })

    # Introduce missing values
    df_churn.loc[np.random.choice(n, size=22, replace=False), "TotalCharges"] = np.nan
    df_churn.loc[np.random.choice(n, size=15, replace=False), "Tenure"] = np.nan
    df_churn.loc[np.random.choice(n, size=18, replace=False), "InternetService"] = np.nan

    # Introduce duplicate rows (e.g. 8 duplicates)
    dup_indices = np.random.choice(n, size=8, replace=False)
    dup_rows = df_churn.iloc[dup_indices].copy()
    df_churn = pd.concat([df_churn, dup_rows], ignore_index=True)

    churn_path = os.path.join(os.path.dirname(__file__), "customer_churn.csv")
    df_churn.to_csv(churn_path, index=False)
    print(f"Generated {churn_path} with shape {df_churn.shape}")

if __name__ == "__main__":
    generate_sample_datasets()
