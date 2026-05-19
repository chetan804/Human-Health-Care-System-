# Human Health Care System

An Intelligent Healthcare Management Platform with ML-powered disease risk prediction.

## Features
- **Multi-role access**: Admin, Doctor, Nurse, Patient
- **Self-registration**: Doctors, nurses, and patients can register; admin approves
- **Patient Management**: Full EHR with vitals, records, appointments
- **ML Risk Prediction**: Automated patient risk scoring (Low/Medium/High)
- **Symptom Checker**: AI-assisted symptom analysis
- **Reports & Analytics**: Charts and insights
- **Sleek UI**: Bootstrap 5, responsive design

## Setup

```bash
pip install -r requirements.txt
python app.py
```

Visit: http://localhost:5000

## First Login
An admin account is created by default (see generate_data.py seed_users).
New users register via the **Register** button on the login page — admin must approve.

## Project Structure
```
human_health_care_system/
├── app.py               # Main Flask application
├── symptom_checker.py   # Symptom analysis engine
├── generate_data.py     # DB schema + synthetic data
├── train_model.py       # ML model training
├── requirements.txt
├── models/              # Trained ML model files
└── templates/           # HTML templates
```
