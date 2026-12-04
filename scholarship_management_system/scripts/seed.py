"""Create repeatable fake demo accounts and records for classroom presentation."""
import database as db

PASSWORD = "DemoPass123!"
NAMES = ["Alex Santos", "Jamie Cruz", "Taylor Reyes", "Morgan Garcia", "Casey Flores",
         "Riley Mendoza", "Jordan Lim", "Avery Ramos", "Cameron Dizon", "Skyler Torres",
         "Drew Castillo", "Parker Aquino", "Robin Bautista", "Quinn Navarro", "Reese Villanueva",
         "Kendall Rivera", "Emerson Gonzales", "Finley Mercado", "Hayden Valdez", "Dakota Perez"]
COURSES = ["BS Information Technology", "BS Computer Science", "BS Accountancy", "BS Education"]

def seed():
    db.init_db()
    db.save_settings({"scholarship_type":"standard", "max_gwa":2.0, "max_income":250000.0,
                      "required_residency":"Pampanga", "academic_weight":60.0, "financial_weight":40.0})
    for i, name in enumerate(NAMES, 1):
        email = f"demo.applicant{i:02d}@example.test"
        user = db.get_user_by_email(email)
        if user is None:
            user_id = db.create_user(name, email, PASSWORD, "applicant")
        else:
            user_id = user["id"]
        if db.get_application_by_user(user_id) is None:
            db.save_application(user_id, {"full_name":name, "email":email,
                "contact_number":f"0917000{i:04d}", "address":f"Barangay {i}, Angeles City, Pampanga",
                "course":COURSES[(i-1)%len(COURSES)], "year_level":f"{((i-1)%4)+1}{['st','nd','rd','th'][((i-1)%4)]} Year",
                "gwa":round(1.25 + ((i-1)%8)*0.1, 2), "annual_income":50000 + i*7500})
    for i in range(1, 21):
        email = f"demo.admin{i:02d}@example.test"
        if db.get_user_by_email(email) is None:
            db.create_user(f"Demo Coordinator {i}", email, PASSWORD, "admin")
    # Audit records are inserted once for each seeded application.
    for row in db.get_all_applications():
        if not db.get_audit_logs(row["id"]):
            admin = db.get_user_by_email("demo.admin01@example.test")
            db.record_decision(row["id"], "For Review", admin["id"], admin["full_name"],
                               "Sample review record for demonstration.")
    # The run-log table is also populated with repeatable demo runs.
    from pipeline.run import run_pipeline
    existing_runs = db.run_query("SELECT COUNT(*) AS total FROM pipeline_runs", fetch="one")["total"]
    while existing_runs < 20:
        run_pipeline()
        existing_runs += 1
    print("Seed complete: 20 applicant accounts, 20 admin accounts, 20 applications, 20 audit entries, 20 pipeline runs.")
    print("Demo password for all seeded accounts:", PASSWORD)

if __name__ == "__main__":
    seed()
