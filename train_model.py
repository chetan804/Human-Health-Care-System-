"""
train_model.py
Healthcare System - ML Model Training Script
Trains Random Forest & Gradient Boosting on patient vitals.
Selects the best model and saves it to models/ directory.
"""

import sqlite3
import json
import os
import numpy as np
from datetime import datetime

DB_PATH = "healthcare.db"
MODELS_DIR = "models"


def load_data():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("""
        SELECT pv.*, p.date_of_birth, p.gender
        FROM patient_vitals pv
        JOIN patients p ON pv.patient_id = p.patient_id
        WHERE pv.risk_category IS NOT NULL
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def build_features_from_row(row):
    dob = datetime.strptime(row["date_of_birth"], "%Y-%m-%d")
    age = datetime.now().year - dob.year
    gender_val = 1 if row["gender"] == "Male" else 0
    sys_bp = row["systolic_bp"] or 120
    dia_bp = row["diastolic_bp"] or 80
    pulse_pressure = sys_bp - dia_bp
    map_val = dia_bp + pulse_pressure / 3
    return [
        age, gender_val, sys_bp, dia_bp,
        row["heart_rate"] or 72,
        row["temperature"] or 98.4,
        row["oxygen_saturation"] or 98,
        row["respiratory_rate"] or 16,
        row["bmi"] or 24.0,
        row["blood_glucose"] or 100,
        pulse_pressure, map_val
    ]


def train():
    from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
    from sklearn.preprocessing import StandardScaler
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import accuracy_score, classification_report
    import joblib

    os.makedirs(MODELS_DIR, exist_ok=True)

    print("[train_model] Loading data from database...")
    records = load_data()
    if len(records) < 50:
        print("[train_model] ERROR: Need at least 50 vitals records. Run generate_data.py first.")
        return

    label_map = {"Low": 0, "Medium": 1, "High": 2}
    X = []
    y = []
    for r in records:
        if r["risk_category"] in label_map:
            X.append(build_features_from_row(r))
            y.append(label_map[r["risk_category"]])

    X = np.array(X)
    y = np.array(y)
    print(f"[train_model] Dataset size: {len(X)} records | Classes: {np.bincount(y)}")

    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    scaler = StandardScaler()
    X_tr_s = scaler.fit_transform(X_tr)
    X_te_s = scaler.transform(X_te)

    # Train Random Forest
    rf = RandomForestClassifier(
        n_estimators=100, max_depth=15,
        min_samples_split=10, min_samples_leaf=5,
        random_state=42, n_jobs=-1
    )
    rf.fit(X_tr_s, y_tr)
    rf_acc = accuracy_score(y_te, rf.predict(X_te_s))
    print(f"[train_model] Random Forest accuracy: {rf_acc:.4f}")

    # Train Gradient Boosting
    gb = GradientBoostingClassifier(
        n_estimators=100, learning_rate=0.1,
        max_depth=5, random_state=42
    )
    gb.fit(X_tr_s, y_tr)
    gb_acc = accuracy_score(y_te, gb.predict(X_te_s))
    print(f"[train_model] Gradient Boosting accuracy: {gb_acc:.4f}")

    # Select best
    if rf_acc >= gb_acc:
        best_model = rf
        best_acc = rf_acc
        model_type = "Random Forest"
    else:
        best_model = gb
        best_acc = gb_acc
        model_type = "Gradient Boosting"

    print(f"[train_model] Selected: {model_type} (accuracy={best_acc:.4f})")
    print("\nClassification Report:")
    print(classification_report(y_te, best_model.predict(X_te_s), target_names=["Low","Medium","High"]))

    # Save model artifacts
    joblib.dump(best_model, os.path.join(MODELS_DIR, "patient_risk_model.pkl"))
    joblib.dump(scaler, os.path.join(MODELS_DIR, "scaler.pkl"))

    metadata = {
        "model_type": model_type,
        "accuracy": round(best_acc * 100, 2),
        "training_date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "training_samples": len(X_tr),
        "test_samples": len(X_te),
        "features": [
            "age", "gender", "systolic_bp", "diastolic_bp", "heart_rate",
            "temperature", "oxygen_saturation", "respiratory_rate",
            "bmi", "blood_glucose", "pulse_pressure", "mean_arterial_pressure"
        ],
        "classes": ["Low", "Medium", "High"],
        "rf_accuracy": round(rf_acc * 100, 2),
        "gb_accuracy": round(gb_acc * 100, 2)
    }
    with open(os.path.join(MODELS_DIR, "model_metadata.json"), "w") as f:
        json.dump(metadata, f, indent=2)

    print(f"\n[train_model] Model saved to {MODELS_DIR}/")
    print(f"[train_model] Metadata saved to {MODELS_DIR}/model_metadata.json")
    return best_model, scaler, metadata


if __name__ == "__main__":
    train()
