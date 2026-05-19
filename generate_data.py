"""
generate_data.py
Healthcare System - Database Schema Creation & Synthetic Data Generator
Creates healthcare.db with 200 patients, vitals, appointments, medical records, and users.
"""

import sqlite3
import random
import hashlib
import json
from datetime import datetime, timedelta, date

DB_PATH = "healthcare.db"

FIRST_NAMES_M = ["James","John","Robert","Michael","William","David","Richard","Joseph","Thomas","Charles",
                 "Arjun","Rohit","Vijay","Suresh","Ramesh","Kiran","Sanjay","Ravi","Ajay","Pradeep",
                 "Mohammed","Ahmed","Ali","Hassan","Ibrahim","Rajesh","Anil","Manoj","Deepak","Santosh"]
FIRST_NAMES_F = ["Mary","Patricia","Jennifer","Linda","Barbara","Elizabeth","Susan","Jessica","Sarah","Karen",
                 "Priya","Ananya","Divya","Kavya","Pooja","Lakshmi","Sunita","Meena","Renu","Geeta",
                 "Fatima","Ayesha","Zainab","Noor","Mariam","Sneha","Rekha","Usha","Asha","Shanti"]
LAST_NAMES = ["Smith","Johnson","Williams","Brown","Jones","Garcia","Miller","Davis","Wilson","Taylor",
              "Kumar","Sharma","Patel","Singh","Reddy","Rao","Nair","Pillai","Iyer","Menon",
              "Khan","Ahmed","Siddiqui","Ansari","Sheikh","Gupta","Verma","Mishra","Joshi","Pandey"]

BLOOD_GROUPS = ["A+","A-","B+","B-","AB+","AB-","O+","O-"]
CHRONIC_CONDITIONS = ["Hypertension","Type 2 Diabetes","Asthma","Hypothyroidism","Arthritis",
                      "COPD","Heart Disease","None","None","None"]
ALLERGIES = ["Penicillin","Sulfa drugs","Aspirin","Latex","None","None","None","None"]
MEDICATIONS = ["Metformin","Lisinopril","Atorvastatin","Levothyroxine","Amlodipine",
               "Omeprazole","Metoprolol","Losartan","None","None"]
CITIES = ["Hyderabad","Secunderabad","Warangal","Karimnagar","Nizamabad","Khammam","Ramagundam",
          "Nalgonda","Mancherial","Adilabad","Mumbai","Delhi","Bangalore","Chennai","Pune"]
DOCTORS = ["Dr. B. Kishore Kumar","Dr. K. Shirisha Reddy","Dr. P. Laxmi","Dr. S. Ramesh","Dr. A. Priya"]
REASONS = ["Fever and body pain","Chest pain","Routine checkup","Diabetes follow-up",
           "Hypertension review","Breathlessness","Headache","Back pain","Knee pain","Eye checkup"]
DIAGNOSES = ["Viral fever","Hypertension","Type 2 Diabetes","Upper respiratory infection",
             "Gastritis","Migraine","Osteoarthritis","Anemia","Hypothyroidism","GERD"]
TREATMENTS = ["Rest and fluids","Medication adjustment","Lifestyle modification","Physical therapy",
              "Dietary changes","Stress management","Regular monitoring","Surgical consultation"]
PRESCRIPTIONS = ["Paracetamol 500mg TDS x5 days","Metformin 500mg BD","Lisinopril 10mg OD",
                 "Omeprazole 20mg BD","Ibuprofen 400mg TDS","Cetirizine 10mg HS","Amoxicillin 500mg TDS"]


def hash_password(pwd):
    return hashlib.sha256(pwd.encode()).hexdigest()


def create_schema(conn):
    conn.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin','doctor','nurse')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS patients (
            patient_id TEXT PRIMARY KEY,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            date_of_birth TEXT NOT NULL,
            gender TEXT,
            blood_group TEXT,
            phone TEXT,
            email TEXT,
            address TEXT,
            emergency_contact TEXT,
            emergency_phone TEXT,
            medical_history TEXT,
            allergies TEXT,
            current_medications TEXT,
            admitted_date TEXT,
            status TEXT DEFAULT 'Active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT NOT NULL,
            doctor_name TEXT NOT NULL,
            appointment_date TEXT NOT NULL,
            appointment_time TEXT NOT NULL,
            reason TEXT,
            status TEXT DEFAULT 'Scheduled',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(patient_id) REFERENCES patients(patient_id)
        );

        CREATE TABLE IF NOT EXISTS medical_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT NOT NULL,
            visit_date TEXT NOT NULL,
            diagnosis TEXT,
            treatment TEXT,
            prescription TEXT,
            doctor_name TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(patient_id) REFERENCES patients(patient_id)
        );

        CREATE TABLE IF NOT EXISTS patient_vitals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT NOT NULL,
            recorded_date TEXT NOT NULL,
            systolic_bp INTEGER,
            diastolic_bp INTEGER,
            heart_rate INTEGER,
            temperature REAL,
            oxygen_saturation INTEGER,
            respiratory_rate INTEGER,
            bmi REAL,
            blood_glucose INTEGER,
            risk_score REAL,
            risk_category TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(patient_id) REFERENCES patients(patient_id)
        );
    ''')
    conn.commit()


def seed_users(conn):
    users = [
        ("admin",    hash_password("admin123"),   "Administrator",    "admin"),
        ("doctor1",  hash_password("doctor123"),  "Dr. B. Kishore Kumar", "doctor"),
        ("nurse1",   hash_password("nurse123"),   "Nurse Priya Sharma","nurse"),
    ]
    for u in users:
        conn.execute("INSERT OR IGNORE INTO users(username,password,full_name,role) VALUES(?,?,?,?)", u)
    conn.commit()


def generate_vitals(age, gender):
    """Generate age/gender-stratified vitals with clinical plausibility."""
    base_sys = 110 + age // 4 + random.randint(-15, 25)
    base_dia = 70 + age // 6 + random.randint(-10, 15)
    hr = random.randint(58, 100) + (5 if age > 60 else 0)
    temp = round(random.gauss(98.4, 0.6), 1)
    spo2 = random.randint(94, 100)
    rr = random.randint(12, 22)
    bmi = round(random.gauss(25.5 if gender == "Male" else 24.5, 4.5), 1)
    bmi = max(15.0, min(45.0, bmi))
    glucose = random.randint(75, 160) + (20 if age > 50 else 0)

    # Rule-based risk classification using clinical thresholds
    risk_points = 0
    if base_sys >= 160 or base_dia >= 100: risk_points += 3
    elif base_sys >= 140 or base_dia >= 90: risk_points += 2
    if hr > 100 or hr < 55: risk_points += 2
    if spo2 < 93: risk_points += 3
    elif spo2 < 96: risk_points += 1
    if glucose > 200: risk_points += 2
    elif glucose > 140: risk_points += 1
    if bmi > 35 or bmi < 17: risk_points += 1
    if age > 65: risk_points += 1

    if risk_points >= 5:
        cat = "High"
        score = round(random.uniform(0.70, 0.97), 3)
    elif risk_points >= 2:
        cat = "Medium"
        score = round(random.uniform(0.50, 0.74), 3)
    else:
        cat = "Low"
        score = round(random.uniform(0.70, 0.95), 3)

    return base_sys, base_dia, hr, temp, spo2, rr, bmi, glucose, score, cat


def generate_patients(conn, count=200):
    today = date.today()
    for i in range(1, count + 1):
        pid = f"P{i:05d}"
        gender = random.choice(["Male", "Female"])
        fname = random.choice(FIRST_NAMES_M if gender == "Male" else FIRST_NAMES_F)
        lname = random.choice(LAST_NAMES)
        age = random.randint(18, 80)
        dob = today - timedelta(days=age * 365 + random.randint(0, 364))
        blood = random.choice(BLOOD_GROUPS)
        phone = f"+91{random.randint(6000000000,9999999999)}"
        email = f"{fname.lower()}.{lname.lower()}{random.randint(1,99)}@example.com"
        city = random.choice(CITIES)
        address = f"{random.randint(1,999)}, {random.choice(['MG Road','Gandhi Nagar','Lake View','Hill Colony','Park Street'])}, {city}"
        ec_name = random.choice(FIRST_NAMES_M + FIRST_NAMES_F) + " " + lname
        ec_phone = f"+91{random.randint(6000000000,9999999999)}"
        med_hist = random.choice(CHRONIC_CONDITIONS)
        allergy = random.choice(ALLERGIES)
        meds = random.choice(MEDICATIONS)
        admitted = today - timedelta(days=random.randint(0, 365))
        status = random.choices(["Active","Discharged","Inactive"], weights=[75, 15, 10])[0]

        conn.execute("""
            INSERT OR IGNORE INTO patients VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,CURRENT_TIMESTAMP)
        """, (pid, fname, lname, dob.strftime("%Y-%m-%d"), gender, blood,
              phone, email, address, ec_name, ec_phone,
              med_hist, allergy, meds, admitted.strftime("%Y-%m-%d"), status))

        # Vitals: 3-8 records per patient
        for _ in range(random.randint(3, 8)):
            days_ago = random.randint(0, 180)
            rec_date = (today - timedelta(days=days_ago)).strftime("%Y-%m-%d")
            sys_bp, dia_bp, hr, temp, spo2, rr, bmi, glu, score, cat = generate_vitals(age, gender)
            conn.execute("""
                INSERT INTO patient_vitals(patient_id,recorded_date,systolic_bp,diastolic_bp,
                heart_rate,temperature,oxygen_saturation,respiratory_rate,bmi,blood_glucose,
                risk_score,risk_category) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
            """, (pid, rec_date, sys_bp, dia_bp, hr, temp, spo2, rr, bmi, glu, score, cat))

        # Appointments: 1-3 per patient
        doctor = random.choice(DOCTORS)
        for _ in range(random.randint(1, 3)):
            days_offset = random.randint(-30, 30)
            apt_date = (today + timedelta(days=days_offset)).strftime("%Y-%m-%d")
            apt_time = f"{random.randint(9,17):02d}:{random.choice(['00','15','30','45'])}"
            reason = random.choice(REASONS)
            apt_status = "Scheduled" if days_offset > 0 else random.choice(["Completed","Cancelled"])
            conn.execute("""
                INSERT INTO appointments(patient_id,doctor_name,appointment_date,appointment_time,reason,status)
                VALUES(?,?,?,?,?,?)
            """, (pid, doctor, apt_date, apt_time, reason, apt_status))

        # Medical records: 1-3 per patient
        for _ in range(random.randint(1, 3)):
            visit_date = (today - timedelta(days=random.randint(1, 365))).strftime("%Y-%m-%d")
            conn.execute("""
                INSERT INTO medical_records(patient_id,visit_date,diagnosis,treatment,prescription,doctor_name,notes)
                VALUES(?,?,?,?,?,?,?)
            """, (pid, visit_date, random.choice(DIAGNOSES), random.choice(TREATMENTS),
                  random.choice(PRESCRIPTIONS), doctor, "Patient responded well to treatment."))

    conn.commit()
    print(f"[generate_data] Created {count} patients with vitals, appointments, and medical records.")


if __name__ == "__main__":
    import sys
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    conn = sqlite3.connect(DB_PATH)
    create_schema(conn)
    seed_users(conn)
    generate_patients(conn, count)
    conn.close()
    print("[generate_data] Done. Database: healthcare.db")
