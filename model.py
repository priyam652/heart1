import sqlite3
import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import LabelEncoder

DB_NAME = "heart_data.db"

# ---------------------------
# Load patient data from DB
# ---------------------------
def load_data():
    conn = sqlite3.connect(DB_NAME)
    df = pd.read_sql_query("SELECT age, bp, chol, max_hr, ecg, risk FROM predictions", conn)
    conn.close()
    return df

# ---------------------------
# Train ML model (Logistic Regression if ≥2 classes)
# ---------------------------
def train_model():
    df = load_data()
    if df.empty:
        return None, None, None

    # Encode categorical features
    ecg_encoder = LabelEncoder()
    df["ecg"] = ecg_encoder.fit_transform(df["ecg"])

    risk_encoder = LabelEncoder()
    df["risk"] = risk_encoder.fit_transform(df["risk"])

    X = df[["age", "bp", "chol", "max_hr", "ecg"]]
    y = df["risk"]

    # Guard: need at least 2 classes
    if len(np.unique(y)) < 2:
        return None, df, risk_encoder

    model = LogisticRegression(max_iter=1000)
    model.fit(X, y)
    return model, df, risk_encoder

# ---------------------------
# Predict Risk (Hybrid: ML if possible, else rules)
# ---------------------------
def predict_risk(age, bp, chol, max_hr, ecg):
    model, df, risk_encoder = train_model()

    if model:
        ecg_val = 1 if ecg == "Abnormal" else 0
        X_new = [[age, bp, chol, max_hr, ecg_val]]
        pred = model.predict(X_new)[0]
        risk_label = risk_encoder.inverse_transform([pred])[0]

        disease = "Possible Cardiac Issue" if risk_label in ["High Risk", "Moderate Risk"] else "General Risk"
        return {"risk": risk_label, "disease": disease, "score": int(pred)}

    # ---------------------------
    # Fallback: Rule-based scoring
    # ---------------------------
    score = 0
    if age > 50: score += 1
    if bp > 130: score += 1
    if chol > 200: score += 1
    if max_hr < 100: score += 1
    if ecg == "Abnormal": score += 1

    if score >= 4:
        risk = "High Risk"
        disease = "Coronary Artery Disease"
    elif score == 3:
        risk = "Moderate Risk"
        disease = "Arrhythmia"
    elif score == 2:
        risk = "Low Risk"
        disease = "Heart Hole (Congenital)"
    else:
        risk = "Very Low Risk"
        disease = "Healthy"

    return {"risk": risk, "disease": disease, "score": score}
