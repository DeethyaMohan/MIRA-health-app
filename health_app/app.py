import streamlit as st
import sqlite3
from datetime import date, datetime

def get_db():
    conn = sqlite3.connect("patients.db")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            dob         TEXT NOT NULL,
            email       TEXT NOT NULL,
            glucose     REAL NOT NULL,
            haemoglobin REAL NOT NULL,
            cholesterol REAL NOT NULL,
            remarks     TEXT
        )
    """)
    conn.commit()
    return conn

def get_ai_remark(name, glucose, haemoglobin, cholesterol):
    remarks = []

    # Glucose check
    if glucose >= 126:
        remarks.append("High glucose levels detected — possible diabetes risk.")
    elif glucose < 70:
        remarks.append("Low glucose levels detected — possible hypoglycaemia risk.")
    else:
        remarks.append("Glucose levels appear to be within normal range.")

    # Haemoglobin check
    if haemoglobin < 12:
        remarks.append("Low haemoglobin detected — possible anaemia risk.")
    elif haemoglobin > 17:
        remarks.append("High haemoglobin levels detected.")
    else:
        remarks.append("Haemoglobin levels appear normal.")

    # Cholesterol check
    if cholesterol > 200:
        remarks.append("Elevated cholesterol detected — possible cardiovascular risk.")
    else:
        remarks.append("Cholesterol levels appear within acceptable range.")

    remarks.append("Please consult a doctor for a proper diagnosis.")
    return " ".join(remarks)

def is_valid_email(email):
    return "@" in email and "." in email.split("@")[-1]

st.set_page_config(page_title="MIRA Health Predictor", page_icon="🏥", layout="wide")
st.title("🏥 MIRA — Medical Intelligence Robotic Automation")

menu = st.sidebar.radio("Menu", [
    "➕ Add Patient",
    "📋 View All Patients",
    "✏️ Edit Patient",
    "🗑️ Delete Patient"
])

conn = get_db()

if menu == "➕ Add Patient":
    st.header("Add New Patient")
    with st.form("add_form"):
        name        = st.text_input("Full Name")
        dob         = st.date_input("Date of Birth",
                        min_value=date(1900, 1, 1),
                        max_value=date.today())
        email       = st.text_input("Email Address")
        glucose     = st.number_input("Glucose (mg/dL)",     min_value=0.0, step=0.1)
        haemoglobin = st.number_input("Haemoglobin (g/dL)",  min_value=0.0, step=0.1)
        cholesterol = st.number_input("Cholesterol (mg/dL)", min_value=0.0, step=0.1)
        submitted   = st.form_submit_button("✅ Submit & Get AI Remark")

    if submitted:
        errors = []
        if not name.strip():
            errors.append("Full name is required.")
        if not is_valid_email(email):
            errors.append("Please enter a valid email address.")
        if glucose <= 0:
            errors.append("Glucose must be greater than 0.")
        if haemoglobin <= 0:
            errors.append("Haemoglobin must be greater than 0.")
        if cholesterol <= 0:
            errors.append("Cholesterol must be greater than 0.")
        if errors:
            for e in errors:
                st.error(e)
        else:
            with st.spinner("🤖 Analysing health data..."):
                remark = get_ai_remark(name, glucose, haemoglobin, cholesterol)
            conn.execute(
                """INSERT INTO patients
                   (name, dob, email, glucose, haemoglobin, cholesterol, remarks)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (name, str(dob), email, glucose, haemoglobin, cholesterol, remark)
            )
            conn.commit()
            st.success("✅ Patient added successfully!")
            st.info(f"AI Remark: {remark}")

elif menu == "📋 View All Patients":
    st.header("All Patient Records")
    rows = conn.execute("SELECT * FROM patients").fetchall()
    if rows:
        import pandas as pd
        df = pd.DataFrame(rows, columns=[
            "ID", "Name", "Date of Birth", "Email",
            "Glucose", "Haemoglobin", "Cholesterol", "Remarks"
        ])
        st.dataframe(df, use_container_width=True)
        st.caption(f"Total records: {len(rows)}")
    else:
        st.info("No patient records found. Add a patient first.")

elif menu == "✏️ Edit Patient":
    st.header("Edit Patient Record")
    rows = conn.execute("SELECT id, name FROM patients").fetchall()
    if not rows:
        st.info("No patients found to edit.")
    else:
        options = {f"{r[1]} (ID: {r[0]})": r[0] for r in rows}
        choice  = st.selectbox("Select a patient to edit", list(options.keys()))
        pid     = options[choice]
        p       = conn.execute("SELECT * FROM patients WHERE id=?", (pid,)).fetchone()
        with st.form("edit_form"):
            name        = st.text_input("Full Name",         value=p[1])
            dob         = st.date_input("Date of Birth",
                            value=datetime.strptime(p[2], "%Y-%m-%d").date())
            email       = st.text_input("Email Address",     value=p[3])
            glucose     = st.number_input("Glucose (mg/dL)",     value=float(p[4]), step=0.1)
            haemoglobin = st.number_input("Haemoglobin (g/dL)",  value=float(p[5]), step=0.1)
            cholesterol = st.number_input("Cholesterol (mg/dL)", value=float(p[6]), step=0.1)
            regenerate  = st.checkbox("🔄 Re-generate remark with new values")
            submitted   = st.form_submit_button("💾 Save Changes")
        if submitted:
            remark = p[7]
            if regenerate:
                remark = get_ai_remark(name, glucose, haemoglobin, cholesterol)
            conn.execute(
                """UPDATE patients
                   SET name=?, dob=?, email=?, glucose=?,
                       haemoglobin=?, cholesterol=?, remarks=?
                   WHERE id=?""",
                (name, str(dob), email, glucose, haemoglobin, cholesterol, remark, pid)
            )
            conn.commit()
            st.success("✅ Record updated successfully!")
            if regenerate:
                st.info(f"New Remark: {remark}")

elif menu == "🗑️ Delete Patient":
    st.header("Delete Patient Record")
    rows = conn.execute("SELECT id, name FROM patients").fetchall()
    if not rows:
        st.info("No patients found to delete.")
    else:
        options = {f"{r[1]} (ID: {r[0]})": r[0] for r in rows}
        choice  = st.selectbox("Select a patient to delete", list(options.keys()))
        pid     = options[choice]
        p       = conn.execute("SELECT * FROM patients WHERE id=?", (pid,)).fetchone()
        st.write(f"Name: {p[1]}")
        st.write(f"Email: {p[3]}")
        st.write(f"DOB: {p[2]}")
        st.warning("⚠️ This action cannot be undone.")
        if st.button("🗑️ Confirm Delete", type="primary"):
            conn.execute("DELETE FROM patients WHERE id=?", (pid,))
            conn.commit()
            st.success("✅ Patient deleted successfully.")
            st.rerun()