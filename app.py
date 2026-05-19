"""
app.py - Human Health Care System
"""
import sqlite3, hashlib, json, os
from functools import wraps
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from symptom_checker import analyze_symptoms, get_all_symptoms, get_symptom_display_name, SYMPTOM_DATABASE

app = Flask(__name__)
app.secret_key = "HHCS_Healthcare_SecretKey_2024_!@#$"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=8)
DB_PATH = "healthcare.db"
MODELS_DIR = "models"
ML_MODEL = ML_SCALER = ML_METADATA = None

def load_ml_model():
    global ML_MODEL, ML_SCALER, ML_METADATA
    try:
        import joblib
        mp = os.path.join(MODELS_DIR,"patient_risk_model.pkl")
        sp = os.path.join(MODELS_DIR,"scaler.pkl")
        mep = os.path.join(MODELS_DIR,"model_metadata.json")
        if os.path.exists(mp) and os.path.exists(sp):
            ML_MODEL = joblib.load(mp); ML_SCALER = joblib.load(sp)
            with open(mep) as f: ML_METADATA = json.load(f)
    except Exception as e: print(f"[app] ML model load error: {e}")

def build_features(age,gender,sys_bp,dia_bp,hr,temp,o2,rr,bmi,gluc):
    import numpy as np
    gv=1 if str(gender).lower()=="male" else 0
    sys_bp,dia_bp=float(sys_bp),float(dia_bp)
    pp=sys_bp-dia_bp; mv=dia_bp+pp/3.0
    return np.array([[float(age),gv,sys_bp,dia_bp,float(hr),float(temp),float(o2),float(rr),float(bmi),float(gluc),pp,mv]])

def get_db():
    conn=sqlite3.connect(DB_PATH); conn.row_factory=sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL"); conn.execute("PRAGMA foreign_keys=ON")
    return conn

def migrate_db():
    conn=get_db()
    conn.executescript('''
        CREATE TABLE IF NOT EXISTS registration_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL, username TEXT UNIQUE NOT NULL, email TEXT NOT NULL,
            phone TEXT, role TEXT NOT NULL CHECK(role IN ('doctor','nurse','patient')),
            specialization TEXT, license_number TEXT, department TEXT,
            date_of_birth TEXT, gender TEXT, blood_group TEXT, address TEXT,
            emergency_contact TEXT, emergency_phone TEXT,
            status TEXT DEFAULT 'Pending' CHECK(status IN ('Pending','Approved','Rejected')),
            password TEXT NOT NULL, notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS patient_registrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER, patient_id TEXT
        );
    ''')
    for col in ['email','phone','specialization','department']:
        try: conn.execute(f"ALTER TABLE users ADD COLUMN {col} TEXT")
        except: pass
    conn.commit(); conn.close()

def login_required(f):
    @wraps(f)
    def dec(*a,**k):
        if "user_id" not in session: flash("Please log in.","warning"); return redirect(url_for("login"))
        return f(*a,**k)
    return dec

def role_required(*roles):
    def dec(f):
        @wraps(f)
        def inner(*a,**k):
            if session.get("role") not in roles: flash("Access denied.","error"); return redirect(url_for("dashboard"))
            return f(*a,**k)
        return inner
    return dec

@app.route("/login",methods=["GET","POST"])
def login():
    if "user_id" in session: return redirect(url_for("dashboard"))
    if request.method=="POST":
        u=request.form.get("username","").strip(); p=request.form.get("password","").strip()
        h=hashlib.sha256(p.encode()).hexdigest()
        conn=get_db(); user=conn.execute("SELECT * FROM users WHERE username=? AND password=?",(u,h)).fetchone(); conn.close()
        if user:
            session.permanent=True
            session.update({"user_id":user["id"],"username":user["username"],"full_name":user["full_name"],"role":user["role"]})
            flash(f"Welcome back, {user['full_name']}!","success"); return redirect(url_for("dashboard"))
        flash("Invalid username or password.","error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    name=session.get("full_name",""); session.clear()
    flash(f"Goodbye, {name}! You have been logged out.","info"); return redirect(url_for("login"))

@app.route("/register",methods=["GET","POST"])
def register():
    if "user_id" in session: return redirect(url_for("dashboard"))
    if request.method=="POST":
        role=request.form.get("role","").strip(); username=request.form.get("username","").strip()
        password=request.form.get("password","").strip(); confirm=request.form.get("confirm_password","").strip()
        full_name=request.form.get("full_name","").strip(); email=request.form.get("email","").strip()
        if not all([role,username,password,full_name,email]):
            flash("Please fill in all required fields.","error"); return render_template("register.html")
        if password!=confirm: flash("Passwords do not match.","error"); return render_template("register.html")
        if len(password)<6: flash("Password must be at least 6 characters.","error"); return render_template("register.html")
        conn=get_db()
        if conn.execute("SELECT 1 FROM users WHERE username=?",(username,)).fetchone():
            flash("Username already taken.","error"); conn.close(); return render_template("register.html")
        if conn.execute("SELECT 1 FROM registration_requests WHERE username=? AND status='Pending'",(username,)).fetchone():
            flash("A pending request with this username already exists.","warning"); conn.close(); return render_template("register.html")
        h=hashlib.sha256(password.encode()).hexdigest()
        try:
            conn.execute("""INSERT INTO registration_requests
                (full_name,username,email,phone,role,specialization,license_number,department,
                 date_of_birth,gender,blood_group,address,emergency_contact,emergency_phone,password,notes)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",(
                full_name,username,email,
                request.form.get("phone",""),role,
                request.form.get("specialization",""),request.form.get("license_number",""),
                request.form.get("department",""),request.form.get("date_of_birth",""),
                request.form.get("gender",""),request.form.get("blood_group",""),
                request.form.get("address",""),request.form.get("emergency_contact",""),
                request.form.get("emergency_phone",""),h,request.form.get("notes","")))
            conn.commit(); conn.close()
            flash("Registration submitted! An admin will review your request.","success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError: conn.close(); flash("Registration failed. Username may already exist.","error")
    return render_template("register.html")

@app.route("/registrations",methods=["GET","POST"])
@login_required
@role_required("admin")
def manage_registrations():
    conn=get_db()
    if request.method=="POST":
        action=request.form.get("action"); req_id=request.form.get("req_id")
        req=conn.execute("SELECT * FROM registration_requests WHERE id=?",(req_id,)).fetchone()
        if req:
            if action=="approve":
                try:
                    conn.execute("INSERT INTO users(username,password,full_name,role,email,phone,specialization,department) VALUES(?,?,?,?,?,?,?,?)",
                        (req["username"],req["password"],req["full_name"],req["role"],req["email"],req["phone"],req["specialization"],req["department"]))
                    if req["role"]=="patient":
                        uid=conn.execute("SELECT id FROM users WHERE username=?",(req["username"],)).fetchone()["id"]
                        cnt=conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0]+1
                        pid=f"P{cnt:05d}"
                        while conn.execute("SELECT 1 FROM patients WHERE patient_id=?",(pid,)).fetchone(): cnt+=1; pid=f"P{cnt:05d}"
                        dob=req["date_of_birth"] or datetime.now().strftime("%Y-%m-%d")
                        np2=req["full_name"].split(" ",1); fn=np2[0]; ln=np2[1] if len(np2)>1 else ""
                        conn.execute("INSERT INTO patients(patient_id,first_name,last_name,date_of_birth,gender,blood_group,phone,email,address,emergency_contact,emergency_phone,admitted_date,status) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (pid,fn,ln,dob,req["gender"],req["blood_group"],req["phone"],req["email"],req["address"],req["emergency_contact"],req["emergency_phone"],datetime.now().strftime("%Y-%m-%d"),"Active"))
                        conn.execute("INSERT INTO patient_registrations(user_id,patient_id) VALUES(?,?)",(uid,pid))
                    conn.execute("UPDATE registration_requests SET status='Approved' WHERE id=?",(req_id,))
                    conn.commit(); flash(f"Approved: {req['full_name']} ({req['role']}).","success")
                except sqlite3.IntegrityError: flash("Approval failed: username conflict.","error")
            elif action=="reject":
                conn.execute("UPDATE registration_requests SET status='Rejected' WHERE id=?",(req_id,))
                conn.commit(); flash(f"Rejected: {req['full_name']}.","info")
    pending=conn.execute("SELECT * FROM registration_requests WHERE status='Pending' ORDER BY created_at DESC").fetchall()
    all_reqs=conn.execute("SELECT * FROM registration_requests ORDER BY created_at DESC LIMIT 50").fetchall()
    conn.close()
    return render_template("registrations.html",pending=pending,all_requests=all_reqs)

@app.route("/"); @app.route("/dashboard")
@login_required
def dashboard():
    conn=get_db(); today=datetime.now().strftime("%Y-%m-%d")
    tp=conn.execute("SELECT COUNT(*) FROM patients WHERE status='Active'").fetchone()[0]
    ta=conn.execute("SELECT COUNT(*) FROM appointments WHERE appointment_date=? AND status='Scheduled'",(today,)).fetchone()[0]
    ua=conn.execute("SELECT COUNT(*) FROM appointments WHERE appointment_date>? AND status='Scheduled'",(today,)).fetchone()[0]
    pr=conn.execute("SELECT COUNT(*) FROM registration_requests WHERE status='Pending'").fetchone()[0] if session.get("role")=="admin" else 0
    t30=(datetime.now()-timedelta(days=30)).strftime("%Y-%m-%d")
    rd=conn.execute("SELECT risk_category,COUNT(*) as cnt FROM patient_vitals WHERE recorded_date>=? AND risk_category IS NOT NULL GROUP BY risk_category",(t30,)).fetchall()
    rp=conn.execute("SELECT patient_id,first_name,last_name,gender,blood_group,status,admitted_date FROM patients ORDER BY created_at DESC LIMIT 5").fetchall()
    ul=conn.execute("SELECT a.*,p.first_name,p.last_name FROM appointments a JOIN patients p ON a.patient_id=p.patient_id WHERE a.appointment_date>=? AND a.status='Scheduled' ORDER BY a.appointment_date,a.appointment_time LIMIT 5",(today,)).fetchall()
    conn.close()
    return render_template("dashboard.html",total_patients=tp,today_appts=ta,upcoming_appts=ua,risk_dist={r["risk_category"]:r["cnt"] for r in rd},recent_patients=rp,upcoming_list=ul,ml_meta=ML_METADATA,model_loaded=ML_MODEL is not None,pending_regs=pr)

@app.route("/patients")
@login_required
def patients():
    s=request.args.get("q","").strip(); sf=request.args.get("status","All")
    conn=get_db()
    q="SELECT * FROM patients WHERE (first_name LIKE ? OR last_name LIKE ? OR patient_id LIKE ?)"
    p=[f"%{s}%"]*3
    if sf!="All": q+=" AND status=?"; p.append(sf)
    q+=" ORDER BY created_at DESC"
    pl=conn.execute(q,p).fetchall(); conn.close()
    return render_template("patients.html",patient_list=pl,search=s,status_filter=sf,total=len(pl))

@app.route("/add_patient",methods=["GET","POST"])
@login_required
@role_required("admin","doctor")
def add_patient():
    if request.method=="POST":
        conn=get_db(); cnt=conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0]+1
        pid=f"P{cnt:05d}"
        while conn.execute("SELECT 1 FROM patients WHERE patient_id=?",(pid,)).fetchone(): cnt+=1; pid=f"P{cnt:05d}"
        conn.execute("INSERT INTO patients(patient_id,first_name,last_name,date_of_birth,gender,blood_group,phone,email,address,emergency_contact,emergency_phone,medical_history,allergies,current_medications,admitted_date,status) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(pid,request.form.get("first_name","").strip(),request.form.get("last_name","").strip(),request.form.get("date_of_birth"),request.form.get("gender"),request.form.get("blood_group"),request.form.get("phone"),request.form.get("email"),request.form.get("address"),request.form.get("emergency_contact"),request.form.get("emergency_phone"),request.form.get("medical_history"),request.form.get("allergies"),request.form.get("current_medications"),datetime.now().strftime("%Y-%m-%d"),request.form.get("status","Active")))
        conn.commit(); conn.close()
        flash(f"Patient {pid} registered!","success"); return redirect(url_for("patient_detail",patient_id=pid))
    return render_template("add_patient.html")

@app.route("/patient/<patient_id>",methods=["GET","POST"])
@login_required
def patient_detail(patient_id):
    conn=get_db(); patient=conn.execute("SELECT * FROM patients WHERE patient_id=?",(patient_id,)).fetchone()
    if not patient: flash("Patient not found.","error"); conn.close(); return redirect(url_for("patients"))
    if request.method=="POST":
        action=request.form.get("action")
        if action=="update_status" and session.get("role") in ("admin","doctor"):
            conn.execute("UPDATE patients SET status=? WHERE patient_id=?",(request.form.get("status"),patient_id)); conn.commit(); flash("Status updated.","success")
        elif action=="add_record" and session.get("role") in ("admin","doctor"):
            conn.execute("INSERT INTO medical_records(patient_id,visit_date,diagnosis,treatment,prescription,doctor_name,notes) VALUES(?,?,?,?,?,?,?)",(patient_id,request.form.get("visit_date",datetime.now().strftime("%Y-%m-%d")),request.form.get("diagnosis"),request.form.get("treatment"),request.form.get("prescription"),session.get("full_name"),request.form.get("notes"))); conn.commit(); flash("Record added.","success")
        elif action=="schedule_appointment":
            conn.execute("INSERT INTO appointments(patient_id,doctor_name,appointment_date,appointment_time,reason,status) VALUES(?,?,?,?,?,?)",(patient_id,request.form.get("doctor_name",session.get("full_name")),request.form.get("appointment_date"),request.form.get("appointment_time"),request.form.get("reason"),"Scheduled")); conn.commit(); flash("Appointment scheduled.","success")
        conn.close(); return redirect(url_for("patient_detail",patient_id=patient_id))
    apps=conn.execute("SELECT * FROM appointments WHERE patient_id=? ORDER BY appointment_date DESC",(patient_id,)).fetchall()
    meds=conn.execute("SELECT * FROM medical_records WHERE patient_id=? ORDER BY visit_date DESC",(patient_id,)).fetchall()
    vits=conn.execute("SELECT * FROM patient_vitals WHERE patient_id=? ORDER BY recorded_date DESC LIMIT 10",(patient_id,)).fetchall()
    dob=datetime.strptime(patient["date_of_birth"],"%Y-%m-%d"); age=(datetime.now()-dob).days//365
    conn.close()
    return render_template("patient_detail.html",patient=patient,age=age,appointments=apps,medical_records=meds,vitals=vits,today=datetime.now().strftime("%Y-%m-%d"))

@app.route("/add_vitals/<patient_id>",methods=["POST"])
@login_required
def add_vitals(patient_id):
    try:
        sbp=int(request.form.get("systolic_bp",120)); dbp=int(request.form.get("diastolic_bp",80))
        hr=int(request.form.get("heart_rate",72)); temp=float(request.form.get("temperature",98.4))
        o2=int(request.form.get("oxygen_saturation",98)); rr=int(request.form.get("respiratory_rate",16))
        bmi=float(request.form.get("bmi",24.0)); gluc=int(request.form.get("blood_glucose",100))
        rs=rc=None
        if ML_MODEL is not None:
            conn=get_db(); pt=conn.execute("SELECT date_of_birth,gender FROM patients WHERE patient_id=?",(patient_id,)).fetchone(); conn.close()
            if pt:
                dob=datetime.strptime(pt["date_of_birth"],"%Y-%m-%d"); age=datetime.now().year-dob.year
                fs=ML_SCALER.transform(build_features(age,pt["gender"],sbp,dbp,hr,temp,o2,rr,bmi,gluc))
                pred=ML_MODEL.predict(fs)[0]; proba=ML_MODEL.predict_proba(fs)[0]
                rc=["Low","Medium","High"][pred]; rs=round(float(proba[pred]),3)
        conn=get_db()
        conn.execute("INSERT INTO patient_vitals(patient_id,recorded_date,systolic_bp,diastolic_bp,heart_rate,temperature,oxygen_saturation,respiratory_rate,bmi,blood_glucose,risk_score,risk_category) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",(patient_id,datetime.now().strftime("%Y-%m-%d"),sbp,dbp,hr,temp,o2,rr,bmi,gluc,rs,rc))
        conn.commit(); conn.close()
        msg=f"Vitals recorded.{' ML Risk: '+rc+f' ({rs:.1%})' if rc else ''}"
        flash(msg,"success" if rc!="High" else "warning")
    except Exception as e: flash(f"Error: {e}","error")
    return redirect(url_for("patient_detail",patient_id=patient_id))

@app.route("/predict_risk",methods=["GET","POST"])
@login_required
@role_required("admin","doctor")
def predict_risk():
    pred=None
    if request.method=="POST" and ML_MODEL is not None:
        try:
            fs=ML_SCALER.transform(build_features(int(request.form["age"]),request.form["gender"],int(request.form["systolic_bp"]),int(request.form["diastolic_bp"]),int(request.form["heart_rate"]),float(request.form["temperature"]),int(request.form["oxygen_saturation"]),int(request.form["respiratory_rate"]),float(request.form["bmi"]),int(request.form["blood_glucose"])))
            p=ML_MODEL.predict(fs)[0]; pr=ML_MODEL.predict_proba(fs)[0]
            lbls=["Low Risk","Medium Risk","High Risk"]
            pred={"predicted_risk":lbls[p],"risk_index":int(p),"probabilities":{l:round(float(pr[i])*100,2) for i,l in enumerate(lbls)},"form_data":dict(request.form)}
        except Exception as e: flash(f"Prediction error: {e}","error")
    return render_template("predict_risk.html",prediction=pred,model_available=ML_MODEL is not None,ml_meta=ML_METADATA)

@app.route("/symptom_checker",methods=["GET","POST"])
def symptom_checker():
    result=None; ss=[]; pi={}
    if request.method=="POST":
        ss=request.form.getlist("symptoms"); pi={"name":request.form.get("patient_name",""),"age":request.form.get("patient_age",""),"gender":request.form.get("patient_gender","")}
        if ss: result=analyze_symptoms(ss)
        else: flash("Select at least one symptom.","warning")
    return render_template("symptom_checker.html",symptom_categories=get_all_symptoms(),result=result,selected_symptoms=ss,patient_info=pi,get_display_name=get_symptom_display_name)

@app.route("/reports")
@login_required
@role_required("admin","doctor")
def reports():
    conn=get_db()
    gd=conn.execute("SELECT gender,COUNT(*) as cnt FROM patients GROUP BY gender").fetchall()
    bd=conn.execute("SELECT blood_group,COUNT(*) as cnt FROM patients GROUP BY blood_group ORDER BY cnt DESC").fetchall()
    rd=conn.execute("SELECT risk_category,COUNT(*) as cnt FROM patient_vitals WHERE risk_category IS NOT NULL GROUP BY risk_category").fetchall()
    ad=conn.execute("SELECT status,COUNT(*) as cnt FROM appointments GROUP BY status").fetchall()
    md=conn.execute("SELECT substr(recorded_date,1,7) as month,COUNT(*) as cnt FROM patient_vitals WHERE recorded_date>=date('now','-6 months') GROUP BY month ORDER BY month").fetchall()
    conn.close()
    return render_template("reports.html",gender_data=[dict(r) for r in gd],blood_data=[dict(r) for r in bd],risk_data=[dict(r) for r in rd],appt_data=[dict(r) for r in ad],monthly_data=[dict(r) for r in md])

@app.route("/users",methods=["GET","POST"])
@login_required
@role_required("admin")
def manage_users():
    conn=get_db()
    if request.method=="POST":
        action=request.form.get("action")
        if action=="add_user":
            u=request.form.get("username","").strip(); p=request.form.get("password","").strip()
            fn=request.form.get("full_name","").strip(); r=request.form.get("role","nurse")
            if u and p:
                try: conn.execute("INSERT INTO users(username,password,full_name,role) VALUES(?,?,?,?)",(u,hashlib.sha256(p.encode()).hexdigest(),fn,r)); conn.commit(); flash(f"User '{u}' created.","success")
                except sqlite3.IntegrityError: flash(f"Username '{u}' exists.","error")
        elif action=="delete_user":
            uid=request.form.get("user_id")
            if str(uid)!=str(session.get("user_id")): conn.execute("DELETE FROM users WHERE id=?",(uid,)); conn.commit(); flash("User deleted.","info")
            else: flash("Cannot delete your own account.","error")
        conn.close(); return redirect(url_for("manage_users"))
    users=conn.execute("SELECT id,username,full_name,role,created_at FROM users ORDER BY role,username").fetchall()
    conn.close(); return render_template("users.html",users=users)

@app.route("/train_model",methods=["GET","POST"])
@login_required
@role_required("admin")
def train_model_route():
    if request.method=="POST":
        try:
            import train_model as tm; result=tm.train()
            if result: load_ml_model(); flash(f"Model trained! Accuracy: {ML_METADATA['accuracy']}%","success")
            else: flash("Training failed.","error")
        except Exception as e: flash(f"Error: {e}","error")
        return redirect(url_for("dashboard"))
    return render_template("train_model.html",ml_meta=ML_METADATA,model_loaded=ML_MODEL is not None)

@app.route("/appointments")
@login_required
def appointments():
    conn=get_db(); today=datetime.now().strftime("%Y-%m-%d")
    sf=request.args.get("status","All"); df=request.args.get("date","")
    q="SELECT a.*,p.first_name,p.last_name FROM appointments a JOIN patients p ON a.patient_id=p.patient_id WHERE 1=1"
    p=[]
    if sf!="All": q+=" AND a.status=?"; p.append(sf)
    if df: q+=" AND a.appointment_date=?"; p.append(df)
    q+=" ORDER BY a.appointment_date DESC,a.appointment_time DESC"
    apps=conn.execute(q,p).fetchall(); conn.close()
    return render_template("appointments.html",appointments=apps,today=today,status_filter=sf,date_filter=df)

@app.route("/update_appointment/<int:appt_id>",methods=["POST"])
@login_required
def update_appointment(appt_id):
    ns=request.form.get("status"); conn=get_db()
    conn.execute("UPDATE appointments SET status=? WHERE id=?",(ns,appt_id)); conn.commit(); conn.close()
    flash(f"Appointment updated to {ns}.","success"); return redirect(request.referrer or url_for("appointments"))

@app.route("/profile",methods=["GET","POST"])
@login_required
def profile():
    conn=get_db()
    if request.method=="POST":
        fn=request.form.get("full_name","").strip(); np2=request.form.get("new_password","").strip(); cp=request.form.get("current_password","").strip()
        hc=hashlib.sha256(cp.encode()).hexdigest()
        user=conn.execute("SELECT * FROM users WHERE id=? AND password=?",(session["user_id"],hc)).fetchone()
        if user:
            ups=["full_name=?"]; vs=[fn]
            if np2: ups.append("password=?"); vs.append(hashlib.sha256(np2.encode()).hexdigest())
            vs.append(session["user_id"]); conn.execute(f"UPDATE users SET {', '.join(ups)} WHERE id=?",vs); conn.commit()
            session["full_name"]=fn; flash("Profile updated.","success")
        else: flash("Current password incorrect.","error")
        conn.close(); return redirect(url_for("profile"))
    user=conn.execute("SELECT * FROM users WHERE id=?",(session["user_id"],)).fetchone(); conn.close()
    return render_template("profile.html",user=user)

@app.route("/api/patient_search")
@login_required
def api_patient_search():
    q=request.args.get("q","").strip(); conn=get_db()
    rows=conn.execute("SELECT patient_id,first_name,last_name,gender,blood_group FROM patients WHERE (first_name LIKE ? OR last_name LIKE ? OR patient_id LIKE ?) AND status='Active' LIMIT 10",(f"%{q}%",f"%{q}%",f"%{q}%")).fetchall()
    conn.close(); return jsonify([dict(r) for r in rows])

@app.route("/api/dashboard_stats")
@login_required
def api_dashboard_stats():
    conn=get_db(); today=datetime.now().strftime("%Y-%m-%d")
    s={"total_patients":conn.execute("SELECT COUNT(*) FROM patients WHERE status='Active'").fetchone()[0],"today_appointments":conn.execute("SELECT COUNT(*) FROM appointments WHERE appointment_date=? AND status='Scheduled'",(today,)).fetchone()[0],"upcoming_appointments":conn.execute("SELECT COUNT(*) FROM appointments WHERE appointment_date>? AND status='Scheduled'",(today,)).fetchone()[0],"model_loaded":ML_MODEL is not None,"model_accuracy":ML_METADATA.get("accuracy") if ML_METADATA else None}
    conn.close(); return jsonify(s)

@app.errorhandler(404)
def not_found(e): return render_template("error.html",code=404,message="Page not found."),404

@app.errorhandler(500)
def server_error(e): return render_template("error.html",code=500,message="Internal server error."),500

if __name__=="__main__":
    if not os.path.exists(DB_PATH):
        import generate_data as gd; conn=sqlite3.connect(DB_PATH)
        gd.create_schema(conn); gd.seed_users(conn); gd.generate_patients(conn,200); conn.close()
    migrate_db(); load_ml_model()
    if ML_MODEL is None:
        import train_model as tm; tm.train(); load_ml_model()
    print("\n"+"="*60+"\n  Human Health Care System\n  URL: http://localhost:5000\n"+"="*60+"\n")
    app.run(debug=True,port=5000,host="0.0.0.0")
