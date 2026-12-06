"""
setup.py - Run this ONCE after installing the packages (Python 3.11+):

    python setup.py            -> creates the database and the administrator account
    python setup.py --demo     -> also adds 8 demo applicants (password: Demo12345)
"""
import sys
import getpass

import database as db
import scoring

DEMO_PASSWORD = "Demo12345"
DEMO_APPLICANTS = [
    ("Maria Santos", "demo1@example.com", "0917 111 2222", "Lingayen, Pangasinan", "BS Information Technology", "3rd Year", 1.25, 90000),
    ("Juan Dela Cruz", "demo2@example.com", "0917 222 3333", "Dagupan City, Pangasinan", "BS Electronics Engineering", "2nd Year", 1.50, 60000),
    ("Angelica Reyes", "demo3@example.com", "0917 333 4444", "Binmaley, Pangasinan", "BS Accountancy", "4th Year", 1.75, 180000),
    ("Mark Villanueva", "demo4@example.com", "0917 444 5555", "Labrador, Pangasinan", "BS Computer Science", "1st Year", 2.00, 240000),
    ("Joanna Bautista", "demo5@example.com", "0917 555 6666", "Mangaldan, Pangasinan", "BS Nursing", "2nd Year", 2.50, 50000),
    ("Carlo Mendoza", "demo6@example.com", "0917 666 7777", "Alaminos City, Pangasinan", "BS Civil Engineering", "3rd Year", 1.40, 70000),
    ("Patricia Lim", "demo7@example.com", "0917 777 8888", "Calasiao, Pangasinan", "BS Business Administration", "4th Year", 1.60, 400000),
    ("Rafael Garcia", "demo8@example.com", "0917 888 9999", "Arayat, Pampanga", "BS Education", "1st Year", 1.90, 120000),
]


def ask(prompt, validator):
    """Keep asking until the validator accepts the answer (exception handling)."""
    while True:
        try:
            return validator(input(prompt))
        except ValueError as error:
            print("  -> " + str(error))


def create_admin():
    print("\n--- Create the administrator account ---")
    name = ask("Admin full name: ", scoring.validate_full_name)
    email = ask("Admin email: ", scoring.validate_email)
    while True:
        password = getpass.getpass("Admin password (typing is hidden, min 8 characters): ")
        try:
            scoring.validate_password(password)
        except ValueError as error:
            print("  -> " + str(error))
            continue
        if password != getpass.getpass("Type the password again: "):
            print("  -> The passwords do not match.")
            continue
        break
    try:
        db.create_user(name, email, password, "admin")
        print("Administrator account created: " + email)
    except (db.DatabaseError, ValueError) as error:
        print("Could not create the admin account: " + str(error))


def add_demo_data():
    print("\n--- Adding demo applicants ---")
    db.save_settings({"scholarship_type": "standard", "max_gwa": 2.0, "max_income": 250000.0,
                      "required_residency": "Pangasinan", "academic_weight": 60.0, "financial_weight": 40.0})
    for name, email, phone, address, course, year, gwa, income in DEMO_APPLICANTS:
        if db.get_user_by_email(email) is not None:
            print("  skipped (already exists): " + email)
            continue
        user_id = db.create_user(name, email, DEMO_PASSWORD, "applicant")
        db.save_application(user_id, {
            "full_name": name, "email": email, "contact_number": phone, "address": address,
            "course": course, "year_level": year, "gwa": gwa, "annual_income": income})
        print("  added: " + name)
    print("Demo applicants can log in with password: " + DEMO_PASSWORD)
    print("Criteria set to: GWA 2.00 or better, income up to 250,000, residency 'Pangasinan'.")


def main():
    try:
        db.init_db()
        print("Database ready: " + db.get_db_path())
        if db.admin_exists():
            answer = input("An administrator already exists. Create another one? (y/n): ")
            if answer.strip().lower() == "y":
                create_admin()
        else:
            create_admin()
        if "--demo" in sys.argv:
            add_demo_data()
        print("\nSetup finished. Start the website with:  python app.py")
    except db.DatabaseError as error:
        print("Setup failed: " + str(error))


if __name__ == "__main__":
    main()
