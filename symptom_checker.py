"""
symptom_checker.py
Healthcare System - Rule-Based Symptom Analysis Engine
26 symptoms across 8 body system categories.
Public access (no login required).
"""

SYMPTOM_DATABASE = {
    # Cardiovascular
    "chest_pain": {
        "display": "Chest Pain",
        "category": "Cardiovascular",
        "conditions": ["Angina", "Heart Attack", "Pericarditis", "GERD"],
        "severity": "high",
        "urgent": True,
        "recommendations": "Seek immediate medical attention if severe."
    },
    "palpitations": {
        "display": "Heart Palpitations",
        "category": "Cardiovascular",
        "conditions": ["Arrhythmia", "Anxiety", "Hyperthyroidism", "Anemia"],
        "severity": "medium",
        "urgent": False,
        "recommendations": "Avoid caffeine; consult a cardiologist."
    },
    "swollen_legs": {
        "display": "Swollen Legs / Ankles",
        "category": "Cardiovascular",
        "conditions": ["Heart Failure", "Deep Vein Thrombosis", "Kidney Disease", "Liver Cirrhosis"],
        "severity": "medium",
        "urgent": False,
        "recommendations": "Elevate legs; reduce salt intake."
    },
    # Respiratory
    "cough": {
        "display": "Persistent Cough",
        "category": "Respiratory",
        "conditions": ["Upper Respiratory Infection", "Asthma", "Bronchitis", "Tuberculosis"],
        "severity": "low",
        "urgent": False,
        "recommendations": "Stay hydrated; use cough lozenges."
    },
    "shortness_of_breath": {
        "display": "Shortness of Breath",
        "category": "Respiratory",
        "conditions": ["Asthma", "COPD", "Pneumonia", "Heart Failure", "Anemia"],
        "severity": "high",
        "urgent": True,
        "recommendations": "Rest and seek medical evaluation promptly."
    },
    "bloody_cough": {
        "display": "Coughing Blood",
        "category": "Respiratory",
        "conditions": ["Tuberculosis", "Lung Cancer", "Pulmonary Embolism", "Bronchiectasis"],
        "severity": "high",
        "urgent": True,
        "recommendations": "Emergency evaluation required immediately."
    },
    # Neurological
    "headache": {
        "display": "Severe Headache",
        "category": "Neurological",
        "conditions": ["Migraine", "Tension Headache", "Hypertension", "Meningitis"],
        "severity": "medium",
        "urgent": False,
        "recommendations": "Rest in a quiet dark room; stay hydrated."
    },
    "dizziness": {
        "display": "Dizziness / Vertigo",
        "category": "Neurological",
        "conditions": ["Vertigo", "Low Blood Pressure", "Anemia", "Inner Ear Disorder"],
        "severity": "medium",
        "urgent": False,
        "recommendations": "Sit or lie down; avoid sudden movements."
    },
    "confusion": {
        "display": "Confusion / Disorientation",
        "category": "Neurological",
        "conditions": ["Stroke", "Diabetic Emergency", "Encephalitis", "Severe Infection"],
        "severity": "high",
        "urgent": True,
        "recommendations": "Seek emergency medical care immediately."
    },
    "numbness": {
        "display": "Numbness / Tingling",
        "category": "Neurological",
        "conditions": ["Peripheral Neuropathy", "Stroke", "Vitamin B12 Deficiency", "Carpal Tunnel"],
        "severity": "medium",
        "urgent": False,
        "recommendations": "Consult a neurologist."
    },
    # Gastrointestinal
    "nausea": {
        "display": "Nausea / Vomiting",
        "category": "Gastrointestinal",
        "conditions": ["Gastritis", "Food Poisoning", "GERD", "Appendicitis"],
        "severity": "low",
        "urgent": False,
        "recommendations": "Small frequent meals; avoid spicy food."
    },
    "abdominal_pain": {
        "display": "Abdominal Pain",
        "category": "Gastrointestinal",
        "conditions": ["Appendicitis", "Gastritis", "Irritable Bowel Syndrome", "Kidney Stone"],
        "severity": "medium",
        "urgent": False,
        "recommendations": "Avoid heavy meals; consult a gastroenterologist."
    },
    "bloody_stool": {
        "display": "Blood in Stool",
        "category": "Gastrointestinal",
        "conditions": ["Colorectal Cancer", "Hemorrhoids", "Inflammatory Bowel Disease", "Peptic Ulcer"],
        "severity": "high",
        "urgent": True,
        "recommendations": "Urgent colonoscopy evaluation needed."
    },
    "diarrhea": {
        "display": "Diarrhea",
        "category": "Gastrointestinal",
        "conditions": ["Food Poisoning", "Irritable Bowel Syndrome", "Infections", "Colitis"],
        "severity": "low",
        "urgent": False,
        "recommendations": "Stay hydrated with oral rehydration salts."
    },
    # Metabolic / Systemic
    "fever": {
        "display": "Fever",
        "category": "Metabolic / Systemic",
        "conditions": ["Viral Infection", "Bacterial Infection", "Malaria", "Dengue Fever"],
        "severity": "medium",
        "urgent": False,
        "recommendations": "Rest, fluids, and antipyretics as needed."
    },
    "fatigue": {
        "display": "Fatigue / Weakness",
        "category": "Metabolic / Systemic",
        "conditions": ["Anemia", "Hypothyroidism", "Diabetes", "Depression", "Chronic Fatigue Syndrome"],
        "severity": "low",
        "urgent": False,
        "recommendations": "Adequate sleep and balanced nutrition."
    },
    "weight_loss": {
        "display": "Unexplained Weight Loss",
        "category": "Metabolic / Systemic",
        "conditions": ["Diabetes", "Hyperthyroidism", "Cancer", "Tuberculosis", "Malabsorption"],
        "severity": "high",
        "urgent": False,
        "recommendations": "Comprehensive metabolic panel and oncology screening."
    },
    "excessive_thirst": {
        "display": "Excessive Thirst",
        "category": "Metabolic / Systemic",
        "conditions": ["Type 1 Diabetes", "Type 2 Diabetes", "Diabetes Insipidus", "Hyperglycemia"],
        "severity": "medium",
        "urgent": False,
        "recommendations": "Check fasting blood glucose; consult a diabetologist."
    },
    # Musculoskeletal
    "joint_pain": {
        "display": "Joint Pain",
        "category": "Musculoskeletal",
        "conditions": ["Osteoarthritis", "Rheumatoid Arthritis", "Gout", "Lupus"],
        "severity": "medium",
        "urgent": False,
        "recommendations": "Apply ice/heat; consult a rheumatologist."
    },
    "back_pain": {
        "display": "Back Pain",
        "category": "Musculoskeletal",
        "conditions": ["Muscle Strain", "Herniated Disc", "Spondylosis", "Kidney Disease"],
        "severity": "low",
        "urgent": False,
        "recommendations": "Physiotherapy and posture correction."
    },
    "muscle_cramps": {
        "display": "Muscle Cramps",
        "category": "Musculoskeletal",
        "conditions": ["Electrolyte Imbalance", "Dehydration", "Peripheral Vascular Disease", "Hypothyroidism"],
        "severity": "low",
        "urgent": False,
        "recommendations": "Stay hydrated; check electrolyte levels."
    },
    # Dermatological
    "skin_rash": {
        "display": "Skin Rash / Hives",
        "category": "Dermatological",
        "conditions": ["Allergic Reaction", "Eczema", "Psoriasis", "Viral Exanthem"],
        "severity": "low",
        "urgent": False,
        "recommendations": "Antihistamines; avoid known allergens."
    },
    "jaundice": {
        "display": "Jaundice (Yellow Skin/Eyes)",
        "category": "Dermatological",
        "conditions": ["Hepatitis", "Liver Cirrhosis", "Bile Duct Obstruction", "Hemolytic Anemia"],
        "severity": "high",
        "urgent": True,
        "recommendations": "Urgent liver function tests and hepatology referral."
    },
    "excessive_sweating": {
        "display": "Excessive Sweating",
        "category": "Dermatological",
        "conditions": ["Hyperhidrosis", "Hyperthyroidism", "Menopause", "Anxiety", "Lymphoma"],
        "severity": "low",
        "urgent": False,
        "recommendations": "Consult a dermatologist or endocrinologist."
    },
    # Ophthalmologic / ENT
    "blurred_vision": {
        "display": "Blurred Vision",
        "category": "Ophthalmologic / ENT",
        "conditions": ["Diabetes (Retinopathy)", "Glaucoma", "Cataracts", "Hypertension", "Stroke"],
        "severity": "medium",
        "urgent": False,
        "recommendations": "Ophthalmology evaluation and blood sugar check."
    },
    "loss_of_appetite": {
        "display": "Loss of Appetite",
        "category": "Metabolic / Systemic",
        "conditions": ["Depression", "Cancer", "Hepatitis", "Chronic Infection", "Kidney Disease"],
        "severity": "medium",
        "urgent": False,
        "recommendations": "Nutritional assessment and psychological evaluation."
    },
}

MEDICATION_RECOMMENDATIONS = {
    "Migraine": ["Sumatriptan 50mg", "Ibuprofen 400mg", "Paracetamol 500mg"],
    "Hypertension": ["Amlodipine 5mg", "Lisinopril 10mg", "Losartan 50mg"],
    "Type 2 Diabetes": ["Metformin 500mg", "Glipizide 5mg"],
    "Type 1 Diabetes": ["Insulin Glargine", "Insulin Aspart"],
    "Viral Infection": ["Paracetamol 650mg", "Cetirizine 10mg", "ORS"],
    "Asthma": ["Salbutamol Inhaler", "Montelukast 10mg", "Budesonide Inhaler"],
    "GERD": ["Omeprazole 20mg", "Pantoprazole 40mg", "Antacids"],
    "Gastritis": ["Omeprazole 20mg", "Ranitidine 150mg"],
    "Anemia": ["Ferrous Sulfate 300mg", "Folic Acid 5mg", "Vitamin B12"],
    "Hypothyroidism": ["Levothyroxine 50mcg"],
    "Vertigo": ["Meclizine 25mg", "Betahistine 16mg"],
    "Rheumatoid Arthritis": ["Methotrexate 7.5mg", "Hydroxychloroquine 200mg"],
    "Osteoarthritis": ["Diclofenac 75mg", "Glucosamine 1500mg"],
    "Allergic Reaction": ["Cetirizine 10mg", "Loratadine 10mg", "Prednisolone 10mg"],
    "Dengue Fever": ["Paracetamol 650mg", "ORS", "Platelet monitoring"],
    "Upper Respiratory Infection": ["Amoxicillin 500mg", "Dextromethorphan", "Cetirizine 10mg"],
    "Heart Attack": ["Aspirin 325mg", "Clopidogrel 75mg", "Atorvastatin 40mg"],
    "Angina": ["Nitroglycerin SL", "Metoprolol 50mg", "Aspirin 75mg"],
    "Peripheral Neuropathy": ["Gabapentin 300mg", "B-complex vitamins", "Pregabalin 75mg"],
    "Depression": ["Sertraline 50mg", "Escitalopram 10mg"],
}

LAB_RECOMMENDATIONS = {
    "Type 2 Diabetes": ["Fasting Blood Glucose", "HbA1c", "Lipid Profile", "Kidney Function Test"],
    "Hypertension": ["ECG", "Chest X-ray", "Kidney Function Test", "Lipid Profile"],
    "Anemia": ["CBC", "Serum Ferritin", "Vitamin B12", "Peripheral Blood Smear"],
    "Heart Attack": ["Troponin I/T", "ECG", "Echocardiogram", "Lipid Profile"],
    "Hepatitis": ["LFT", "Hepatitis B & C serology", "Ultrasound Abdomen"],
    "Viral Infection": ["CBC", "CRP", "ESR", "Dengue NS1"],
    "Hypothyroidism": ["TSH", "Free T3", "Free T4"],
    "Asthma": ["Spirometry", "Peak Flow Meter", "Chest X-ray", "IgE levels"],
    "Stroke": ["CT Brain", "MRI Brain", "Carotid Doppler", "CBC"],
    "Tuberculosis": ["Sputum AFB", "Chest X-ray", "CBNAAT", "Mantoux Test"],
    "Kidney Disease": ["Urine Routine", "Serum Creatinine", "BUN", "eGFR"],
    "Colorectal Cancer": ["Colonoscopy", "CEA", "Stool Occult Blood", "CT Abdomen"],
    "Hyperthyroidism": ["TSH", "Free T3", "Free T4", "Thyroid Scan"],
    "Gout": ["Serum Uric Acid", "Synovial Fluid Analysis", "X-ray Joints"],
    "Lupus": ["ANA", "Anti-dsDNA", "CBC", "Complement C3/C4"],
}


def analyze_symptoms(symptoms_list):
    """Analyze a list of symptom keys and return risk assessment."""
    all_conditions = {}
    severity_score = 0
    urgent_care = False
    urgency_symptoms = []

    for symptom in symptoms_list:
        data = SYMPTOM_DATABASE.get(symptom, {})
        if not data:
            continue
        for cond in data.get("conditions", []):
            all_conditions[cond] = all_conditions.get(cond, 0) + 1
        sev = data.get("severity", "low")
        severity_score += {"high": 3, "medium": 2, "low": 1}[sev]
        if data.get("urgent"):
            urgent_care = True
            urgency_symptoms.append(data["display"])

    if not all_conditions:
        return {
            "risk_level": "Low",
            "likely_conditions": [],
            "suggested_medications": [],
            "recommended_labs": [],
            "urgency": "No significant symptoms detected. Maintain regular health check-ups.",
            "urgency_symptoms": []
        }

    top_conditions = [c for c, _ in sorted(all_conditions.items(), key=lambda x: x[1], reverse=True)[:5]]

    if severity_score >= 8 or urgent_care:
        risk_level = "High"
        urgency_msg = (f"⚠️ IMMEDIATE MEDICAL ATTENTION REQUIRED. "
                       f"Urgent symptoms detected: {', '.join(urgency_symptoms)}. "
                       f"Please visit an emergency department now.")
    elif severity_score >= 4:
        risk_level = "Medium"
        urgency_msg = ("⚡ Consult a doctor within 24-48 hours. "
                       "Monitor your symptoms and seek care if they worsen.")
    else:
        risk_level = "Low"
        urgency_msg = ("✅ Symptoms appear mild. Rest and self-care may be sufficient. "
                       "Consult a doctor if symptoms persist beyond 3-5 days.")

    # Aggregate medications and labs
    medications = []
    labs = []
    for cond in top_conditions:
        medications += MEDICATION_RECOMMENDATIONS.get(cond, [])[:2]
        labs += LAB_RECOMMENDATIONS.get(cond, [])

    unique_meds = list(dict.fromkeys(medications))[:5]
    unique_labs = list(dict.fromkeys(labs))[:5]

    return {
        "risk_level": risk_level,
        "likely_conditions": top_conditions,
        "suggested_medications": unique_meds,
        "recommended_labs": unique_labs,
        "urgency": urgency_msg,
        "urgency_symptoms": urgency_symptoms,
        "severity_score": severity_score
    }


def get_all_symptoms():
    """Return all symptoms organized by category."""
    categories = {}
    for key, data in SYMPTOM_DATABASE.items():
        cat = data.get("category", "Other")
        if cat not in categories:
            categories[cat] = []
        categories[cat].append({"key": key, "display": data["display"], "severity": data["severity"]})
    return categories


def get_symptom_display_name(key):
    return SYMPTOM_DATABASE.get(key, {}).get("display", key.replace("_", " ").title())
