import sqlite3
import random
from datetime import datetime, timedelta

# 1. Connect and create tables
conn = sqlite3.connect("hospital.db")
conn.row_factory = sqlite3.Row  # Access columns by name
c = conn.cursor()

# Drop tables if they exist
c.execute("DROP TABLE IF EXISTS Patient")
c.execute("DROP TABLE IF EXISTS Hospital")
c.execute("DROP TABLE IF EXISTS Diagnosis")
c.execute("DROP TABLE IF EXISTS Treatment")
c.execute("DROP TABLE IF EXISTS Billing")

# Create tables
c.execute("CREATE TABLE Hospital (id INTEGER PRIMARY KEY, name TEXT)")
c.execute("""CREATE TABLE Patient (
    id INTEGER PRIMARY KEY, 
    name TEXT, 
    dob DATE, 
    admission DATETIME, 
    discharge DATETIME, 
    hospital_id INTEGER
)""")
c.execute("""CREATE TABLE Diagnosis (
    id INTEGER PRIMARY KEY, 
    patient_id INTEGER, 
    diagnosis_name TEXT
)""")
c.execute("""CREATE TABLE Treatment (
    id INTEGER PRIMARY KEY, 
    patient_id INTEGER, 
    medicine_name TEXT, 
    dose_time DATETIME, 
    duration INTEGER
)""")
c.execute("""CREATE TABLE Billing (
    id INTEGER PRIMARY KEY, 
    patient_id INTEGER, 
    bill_amount REAL, 
    payment_mode TEXT
)""")

# 2. Insert hospitals
hospitals = [
    "City Care Hospital",
    "Apollo Clinic",
    "Sunrise Hospital",
    "Global Health Center",
    "LifeLine Medical Center"
]
for name in hospitals:
    c.execute("INSERT INTO Hospital (name) VALUES (?)", (name,))

# 3. Generate patients and data
first_names = ["John","Jane","Alice","Bob","Mike","Emma","Liam","Olivia","Noah","Sophia"]
diagnoses = ["Flu","Cold","Diabetes","Hypertension","Asthma","Pain","Allergy","Infection"]
medicines = ["Paracetamol","Ibuprofen","Amoxicillin","Metformin","Aspirin","Cetirizine","Omeprazole"]
payment_modes = ["cash","credit"]

NUM_PATIENTS = 1000  # Adjust as needed

for pid in range(1, NUM_PATIENTS + 1):
    name = random.choice(first_names)
    hospital_id = random.randint(1, 5)
    dob = datetime(1950, 1, 1) + timedelta(days=random.randint(0, 25550))
    admission = datetime.now() - timedelta(days=random.randint(0, 365*3))
    discharge = admission + timedelta(days=random.randint(1, 14))

    # Insert Patient
    c.execute("INSERT INTO Patient (name, dob, admission, discharge, hospital_id) VALUES (?, ?, ?, ?, ?)",
              (name, dob, admission, discharge, hospital_id))

    # Diagnoses
    patient_diagnoses = random.sample(diagnoses, 2)
    for diag in patient_diagnoses:
        c.execute("INSERT INTO Diagnosis (patient_id, diagnosis_name) VALUES (?, ?)", 
                  (pid, diag))

    # Treatments
    patient_medicines = random.sample(medicines, 5)
    for med in patient_medicines:
        dose_time = admission + timedelta(hours=random.randint(1, 72))
        duration = random.randint(1, 10)
        c.execute("INSERT INTO Treatment (patient_id, medicine_name, dose_time, duration) VALUES (?, ?, ?, ?)",
                  (pid, med, dose_time, duration))

    # Billing
    bill_amount = random.randint(100, 5000)
    payment_mode = random.choice(payment_modes)
    c.execute("INSERT INTO Billing (patient_id, bill_amount, payment_mode) VALUES (?, ?, ?)",
              (pid, bill_amount, payment_mode))

    # Commit every 500 patients for performance
    if pid % 500 == 0:
        conn.commit()
        print(f"{pid} patients inserted...")

conn.commit()
print("Data generation complete!")

# 4. Helper to run queries
def run_query(title, query, limit=None):
    print("\n" + "="*60)
    print(title)
    print("="*60)
    c.execute(query)
    rows = c.fetchall()

    if not rows:
        print("No data found")
        return

    headers = rows[0].keys()
    print(" | ".join(f"{h:<20}" for h in headers))
    print("-" * 25 * len(headers))

    for i, row in enumerate(rows):
        if limit and i >= limit:
            break
        print(" | ".join(f"{str(row[h]):<20}" for h in headers))

# 5. Queries including admissions/discharges and occupancy
queries = {
    "1. Average Patients per Hospital (Month, Week, Year)": """
        WITH monthly AS (
            SELECT hospital_id, 
                   STRFTIME('%Y', admission) AS year,
                   STRFTIME('%m', admission) AS month,
                   COUNT(*) AS month_count
            FROM Patient
            GROUP BY hospital_id, year, month
        ),
        weekly AS (
            SELECT hospital_id, 
                   STRFTIME('%Y', admission) AS year,
                   STRFTIME('%W', admission) AS week,
                   COUNT(*) AS week_count
            FROM Patient
            GROUP BY hospital_id, year, week
        ),
        yearly AS (
            SELECT hospital_id, STRFTIME('%Y', admission) AS year, COUNT(*) AS year_count
            FROM Patient
            GROUP BY hospital_id, year
        )
        SELECT 
            m.hospital_id,
            ROUND(AVG(m.month_count),2) AS avg_patients_per_month,
            ROUND(AVG(w.week_count),2) AS avg_patients_per_week,
            ROUND(AVG(y.year_count),2) AS avg_patients_per_year
        FROM monthly m
        JOIN weekly w ON m.hospital_id = w.hospital_id
        JOIN yearly y ON m.hospital_id = y.hospital_id
        GROUP BY m.hospital_id
        ORDER BY m.hospital_id;
    """,

    "2. Daily Admission/Discharge Rates": """
        SELECT day,
               SUM(admit_count) AS admissions,
               SUM(discharge_count) AS discharges
        FROM (
            SELECT DATE(admission) AS day, 1 AS admit_count, 0 AS discharge_count
            FROM Patient
            UNION ALL
            SELECT DATE(discharge) AS day, 0 AS admit_count, 1 AS discharge_count
            FROM Patient
        )
        GROUP BY day
        ORDER BY day
        LIMIT 10;
    """,

    " Weekly Admission/Discharge Rates": """
        SELECT DATE(day, '-' || CAST(STRFTIME('%w', day) AS INT) || ' days') AS week_start,
               SUM(admissions) AS weekly_admissions,
               SUM(discharges) AS weekly_discharges
        FROM (
            SELECT day,
                   SUM(admit_count) AS admissions,
                   SUM(discharge_count) AS discharges
            FROM (
                SELECT DATE(admission) AS day, 1 AS admit_count, 0 AS discharge_count
                FROM Patient
                UNION ALL
                SELECT DATE(discharge) AS day, 0 AS admit_count, 1 AS discharge_count
                FROM Patient
            )
            GROUP BY day
        )
        GROUP BY week_start
        ORDER BY week_start
        LIMIT 10;
    """,

    " Monthly Admission/Discharge Rates": """
        SELECT DATE(day, 'start of month') AS month_start,
               SUM(admissions) AS monthly_admissions,
               SUM(discharges) AS monthly_discharges
        FROM (
            SELECT day,
                   SUM(admit_count) AS admissions,
                   SUM(discharge_count) AS discharges
            FROM (
                SELECT DATE(admission) AS day, 1 AS admit_count, 0 AS discharge_count
                FROM Patient
                UNION ALL
                SELECT DATE(discharge) AS day, 0 AS admit_count, 1 AS discharge_count
                FROM Patient
            )
            GROUP BY day
        )
        GROUP BY month_start
        ORDER BY month_start
        LIMIT 10;
    """,

    " Yearly Admission/Discharge Rates": """
        SELECT DATE(day, 'start of year') AS year_start,
               SUM(admissions) AS yearly_admissions,
               SUM(discharges) AS yearly_discharges
        FROM (
            SELECT day,
                   SUM(admit_count) AS admissions,
                   SUM(discharge_count) AS discharges
            FROM (
                SELECT DATE(admission) AS day, 1 AS admit_count, 0 AS discharge_count
                FROM Patient
                UNION ALL
                SELECT DATE(discharge) AS day, 0 AS admit_count, 1 AS discharge_count
                FROM Patient
            )
            GROUP BY day
        )
        GROUP BY year_start
        ORDER BY year_start
        LIMIT 10;
    """,

    "3. Age-wise Categorization": """
        SELECT 
            CASE 
                WHEN (strftime('%Y','now') - strftime('%Y',dob)) < 18 THEN 'Child'
                WHEN (strftime('%Y','now') - strftime('%Y',dob)) BETWEEN 18 AND 59 THEN 'Adult'
                ELSE 'Senior'
            END AS age_group,
            COUNT(*) AS patient_count
        FROM Patient
        GROUP BY age_group;
    """,

    "4. Most Consumed Medicine": """
        SELECT medicine_name, COUNT(*) AS consumption_count 
        FROM Treatment 
        GROUP BY medicine_name 
        ORDER BY consumption_count DESC 
        LIMIT 1;
    """,

    "5. Most Consumed Medicine by Diagnosis": """
        SELECT d.diagnosis_name, t.medicine_name, COUNT(*) AS medicine_count
        FROM Treatment t
        JOIN Patient p ON t.patient_id = p.id
        JOIN Diagnosis d ON p.id = d.patient_id
        GROUP BY d.diagnosis_name, t.medicine_name
        ORDER BY d.diagnosis_name, medicine_count DESC
        LIMIT 10;
    """,

    "6. Average Days of Hospitalization": """
        SELECT ROUND(AVG(julianday(discharge) - julianday(admission)),2) AS avg_days 
        FROM Patient;
    """,

    "7. Monthly Income by Payment Mode": """
        SELECT DATE(admission, 'start of month') AS month_start, 
               b.payment_mode, 
               SUM(b.bill_amount) AS total_income
        FROM Billing b
        JOIN Patient p ON b.patient_id = p.id
        GROUP BY month_start, b.payment_mode
        ORDER BY month_start, b.payment_mode
        LIMIT 10;
    """,

    " Yearly Income by Payment Mode": """
        SELECT DATE(admission, 'start of year') AS year_start, 
               b.payment_mode, 
               SUM(b.bill_amount) AS total_income
        FROM Billing b
        JOIN Patient p ON b.patient_id = p.id
        GROUP BY year_start, b.payment_mode
        ORDER BY year_start, b.payment_mode
        LIMIT 10;
    """
}


for title, query in queries.items():
    run_query(title, query)

conn.close()
