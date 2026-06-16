import streamlit as st
import json
import os
from datetime import datetime

# --- DATA PERSISTENCE HELPER FUNCTIONS ---
def load_json(filename, default_value):
    if not os.path.exists(filename):
        return default_value
    with open(filename, 'r') as f:
        return json.load(f)

def save_json(filename, data):
    with open(filename, 'w') as f:
        json.dump(data, f, indent=4)

# Load configuration and databases
MEDICINES = load_json('data/medicines.json', [])
SYMPTOMS_LIST = load_json('data/symptoms.json', {}).get("symptoms", [])
patients_db = load_json('data/patients.json', {})
visits_db = load_json('data/visits.json', [])

st.set_page_config(page_title="Clinic Patient Record System", layout="wide")
st.title("🏥 Clinic Patient Record System")

# Navigation Sidebar
menu = ["Dashboard", "Patient Registration", "Record New Visit", "Patient History View"]
choice = st.sidebar.selectbox("Navigation Menu", menu)

# --- FEATURE 1: DASHBOARD ---
if choice == "Dashboard":
    st.header("📈 Clinic Insights")
    today_str = datetime.today().strftime('%Y-%m-%d')
    
    total_patients = len(patients_db)
    today_visits = sum(1 for v in visits_db if v['date'] == today_str)
    
    col1, col2 = st.columns(2)
    col1.metric("Total Registered Patients", total_patients)
    col2.metric("Visits Booked Today", today_visits)
    
    # Simple symptom analytics
    st.subheader("Recent Symptom Distribution")
    all_recent_symptoms = [sym for v in visits_db for sym in v.get('symptoms', [])]
    if all_recent_symptoms:
        from collections import Counter
        counts = Counter(all_recent_symptoms)
        st.write(dict(counts))
    else:
        st.info("No recorded symptoms yet to evaluate metrics.")

# --- FEATURE 2: PATIENT REGISTRATION ---
elif choice == "Patient Registration":
    st.header("👤 New Patient Onboarding")
    with st.form("registration_form", clear_on_submit=True):
        name = st.text_input("Full Name")
        phone = st.text_input("Phone Number (Unique Identifier)")
        age = st.number_input("Age", min_value=0, max_value=120, step=1)
        gender = st.selectbox("Gender", ["Male", "Female", "Other"])
        blood_group = st.selectbox("Blood Group", ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"])
        
        submitted = st.form_submit_button("Register Patient")
        if submitted:
            if not name or not phone:
                st.error("Error: Name and Phone Number fields are mandatory.")
            elif phone in patients_db:
                st.error(f"Error: A patient with phone number {phone} already exists!")
            else:
                patients_db[phone] = {
                    "name": name, "phone": phone, "age": age, 
                    "gender": gender, "blood_group": blood_group
                }
                save_json('data/patients.json', patients_db)
                st.success(f"Success: {name} registered successfully!")

# --- FEATURE 3: RECORD VISIT ---
elif choice == "Record New Visit":
    st.header("📝 Log Clinical Encounter")
    search_query = st.text_input("Look up Patient by Phone Number")
    
    if search_query:
        if search_query in patients_db:
            patient = patients_db[search_query]
            st.info(f"Recording visit for: **{patient['name']}** ({patient['gender']}, {patient['age']} yrs)")
            
            with st.form("visit_form", clear_on_submit=True):
                visit_date = st.date_input("Visit Date", datetime.today())
                selected_symptoms = st.multiselect("Symptoms", SYMPTOMS_LIST)
                notes = st.text_area("Clinical Notes / Free Text Symptoms")
                diagnosis = st.text_input("Diagnosis")
                
                st.subheader("Rx (Prescription)")
                med_choice = st.selectbox("Select Medicine", [m['name'] for m in MEDICINES])
                # Find matching configurations for chosen medicine dynamically
                med_obj = next((m for m in MEDICINES if m['name'] == med_choice), None)
                dosage = st.selectbox("Dosage", med_obj['dosage_options'] if med_obj else ["N/A"])
                duration = st.selectbox("Duration", med_obj['duration_options'] if med_obj else ["N/A"])
                
                save_visit = st.form_submit_button("Save Clinical Record")
                if save_visit:
                    new_encounter = {
                        "patient_phone": search_query,
                        "date": str(visit_date),
                        "symptoms": selected_symptoms,
                        "notes": notes,
                        "diagnosis": diagnosis,
                        "prescription": {"medicine": med_choice, "dosage": dosage, "duration": duration}
                    }
                    visits_db.append(new_encounter)
                    save_json('data/visits.json', visits_db)
                    st.success("Encounter logged successfully.")
        else:
            st.error("Patient Record not found. Please register the patient first.")

# --- FEATURE 4: PATIENT HISTORY VIEW ---
elif choice == "Patient History View":
    st.header("📂 Longitudinal Patient History")
    search_query = st.text_input("Enter Patient Phone Number to extract records")
    
    if search_query:
        if search_query in patients_db:
            patient = patients_db[search_query]
            st.subheader(f"Demographics for {patient['name']}")
            st.write(f"**Age:** {patient['age']} | **Gender:** {patient['gender']} | **Blood Type:** {patient['blood_group']}")
            
            # Filter and sort records chronologically descending
            history = [v for v in visits_db if v['patient_phone'] == search_query]
            history.sort(key=lambda x: x['date'], reverse=True)
            
            st.write("---")
            if not history:
                st.warning("No prior clinical interactions logged for this patient.")
            else:
                for idx, encounter in enumerate(history):
                    with st.expander(f"🗓️ Encounter on {encounter['date']}"):
                        st.write(f"**Primary Complaints:** {', '.join(encounter['symptoms'])}")
                        st.write(f"**Clinical Notes:** {encounter['notes']}")
                        st.write(f"**Diagnosis:** {encounter['diagnosis']}")
                        rx = encounter['prescription']
                        st.info(f"💊 **Rx Plan:** {rx['medicine']} ({rx['dosage']}) for {rx['duration']}")
        else:
            st.error("No demographic profile links with that identifier.")