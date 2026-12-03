
"""Backend data layer for the Doctors' Dashboard.
Only aggregate analytics are exposed to the UI; direct patient identifiers/contact data
and doctor credentials are never selected for display.
"""
from pathlib import Path
import sqlite3
import re
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB = BASE_DIR / "hims.db"

def load_data(db_path=DEFAULT_DB):
    """Load the two source tables from SQLite."""
    db_path = Path(db_path)
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")
    with sqlite3.connect(db_path) as conn:
        patients = pd.read_sql_query('SELECT * FROM patients', conn)
        # Exclude password from the doctor table at query time.
        doctors = pd.read_sql_query(
            'SELECT doctor_id, doctor_name, department, specialty, room FROM doctors', conn
        )
    return patients, doctors

def _duration_days(value):
    if pd.isna(value):
        return np.nan
    digits = re.findall(r'\d+', str(value))
    return float(digits[0]) if digits else np.nan

def prepare_data(patients):
    df = patients.copy()
    if "created_at" in df:
        df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce")
    if "appointment_date" in df:
        df["appointment_date"] = pd.to_datetime(df["appointment_date"], errors="coerce")
    if "age" in df:
        df["age"] = pd.to_numeric(df["age"], errors="coerce")
    if "symptom_duration" in df:
        df["symptom_days"] = df["symptom_duration"].apply(_duration_days)
    if "has_insurance" in df:
        df["insurance_flag"] = (
            df["has_insurance"].astype(str).str.strip().str.lower().eq("yes").astype(int)
        )
    if "patient_id" in df:
        df = df.drop_duplicates(subset=["patient_id"], keep="first")
    return df

def filter_data(df, departments=None, states=None, date_range=None):
    out = df.copy()
    if departments:
        out = out[out["department"].isin(departments)]
    if states:
        out = out[out["state"].isin(states)]
    if date_range and len(date_range) == 2 and "created_at" in out:
        start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1]) + pd.Timedelta(days=1)
        out = out[out["created_at"].between(start, end, inclusive="left")]
    return out

def get_kpis(df, doctors):
    total = df["patient_id"].nunique() if "patient_id" in df else len(df)
    avg_age = df["age"].mean() if "age" in df and len(df) else np.nan
    insurance = df["insurance_flag"].mean() * 100 if "insurance_flag" in df and len(df) else 0
    providers = df["insurance_provider"].nunique() if "insurance_provider" in df else 0
    departments = df["department"].nunique() if "department" in df else 0
    doctor_count = df["preferred_doctor"].nunique() if "preferred_doctor" in df else doctors["doctor_id"].nunique()
    symptom_days = df["symptom_days"].mean() if "symptom_days" in df and len(df) else np.nan
    return {
        "Total patients": int(total),
        "Average age": round(float(avg_age), 1) if pd.notna(avg_age) else 0,
        "Insurance coverage": round(float(insurance), 1),
        "Insurance providers": int(providers),
        "Departments": int(departments),
        "Doctors": int(doctor_count),
        "Avg. symptom duration (days)": round(float(symptom_days), 1) if pd.notna(symptom_days) else 0,
    }

def category_counts(df, column, limit=20):
    if column not in df:
        return pd.DataFrame(columns=[column, "patients"])
    result = (df.groupby(column, dropna=False)["patient_id"].nunique()
              .sort_values(ascending=False).head(limit).reset_index(name="patients"))
    result[column] = result[column].fillna("Unknown").astype(str).str.title()
    return result

def monthly_trend(df):
    valid = df.dropna(subset=["created_at"]).copy()
    if valid.empty:
        return pd.DataFrame(columns=["month", "patients"])
    valid["month"] = valid["created_at"].dt.to_period("M").astype(str)
    return valid.groupby("month")["patient_id"].nunique().reset_index(name="patients").sort_values("month")

def daily_trend(df):
    valid = df.dropna(subset=["created_at"]).copy()
    if valid.empty:
        return pd.DataFrame(columns=["day", "patients"])
    valid["day"] = valid["created_at"].dt.day
    return valid.groupby("day")["patient_id"].nunique().reset_index(name="patients").sort_values("day")

def age_distribution(df):
    if "age" not in df or df["age"].dropna().empty:
        return pd.DataFrame(columns=["Age group", "patients"])
    bins = [0, 20, 35, 50, 65, 100]
    labels = ["0–20", "20–35", "35–50", "50–65", "65+"]
    tmp = df.assign(age_group=pd.cut(df["age"], bins=bins, labels=labels, include_lowest=True))
    return tmp.groupby("age_group", observed=False)["patient_id"].nunique().reset_index(name="patients").rename(columns={"age_group":"Age group"})

def department_allergy(df):
    if not {"department", "allergies", "patient_id"}.issubset(df.columns):
        return pd.DataFrame(columns=["department", "allergies", "patients"])
    return (df.groupby(["department", "allergies"], dropna=False)["patient_id"]
            .nunique().reset_index(name="patients").fillna("Unknown"))

def doctor_department_counts(doctors):
    if doctors.empty:
        return pd.DataFrame(columns=["department", "doctors"])
    return doctors.groupby("department")["doctor_id"].nunique().reset_index(name="doctors")

def eda_profile(df):
    """Compact EDA metrics. No identifying columns are returned."""
    numeric = df.select_dtypes(include=np.number)
    profile = pd.DataFrame({
        "column": df.columns,
        "dtype": [str(df[c].dtype) for c in df.columns],
        "missing": [int(df[c].isna().sum()) for c in df.columns],
        "missing_%": [round(float(df[c].isna().mean()*100), 2) for c in df.columns],
        "unique": [int(df[c].nunique(dropna=True)) for c in df.columns],
    })
    return profile, int(df.duplicated().sum()), numeric

def outlier_summary(df):
    rows = []
    numeric = df.select_dtypes(include=np.number)
    for col in numeric.columns:
        if col in {"insurance_flag"} or col.lower().endswith("_id"):
            continue
        s = numeric[col].dropna()
        if len(s) < 4:
            continue
        q1, q3 = s.quantile(.25), s.quantile(.75)
        iqr = q3 - q1
        low, high = q1 - 1.5*iqr, q3 + 1.5*iqr
        count = int(((s < low) | (s > high)).sum())
        rows.append({"feature": col, "outliers": count, "outlier_%": round(count/len(s)*100, 2),
                     "lower_fence": round(float(low), 2), "upper_fence": round(float(high), 2)})
    return pd.DataFrame(rows).sort_values("outliers", ascending=False) if rows else pd.DataFrame(
        columns=["feature","outliers","outlier_%","lower_fence","upper_fence"])

def correlation_matrix(df):
    numeric = df.select_dtypes(include=np.number).drop(columns=["insurance_flag"], errors="ignore")
    return numeric.corr(numeric_only=True) if numeric.shape[1] >= 2 else pd.DataFrame()
