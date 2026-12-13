"""Create repeatable fake demo accounts and records for classroom presentation.

Run it with:   python -m scripts.seed

What it creates (all names and contacts are made up, every password is hashed):
  * 20 applicant accounts, each with one application
  * 20 coordinator (admin) accounts
  * 20 committee-member accounts
  * a full review history created through the REAL workflow functions
    (claim -> committee evaluation -> coordinator decision), so the audit trail,
    activity log and final-decision tables hold genuine, consistent records
  * 20 committee conflict-of-interest declarations
  * 20 pipeline run logs

seed() can be run again safely: it skips anything that already exists.
seed_if_empty() is what the web app calls at start-up on hosts with no permanent disk.
"""
import os
import database as db
from document_storage import DOCUMENT_TYPES, store_document_file

PASSWORD = "DemoPass123!"
MIN_PER_ROLE = 20

NAMES = ["Alex Santos", "Jamie Cruz", "Taylor Reyes", "Morgan Garcia", "Casey Flores",
         "Riley Mendoza", "Jordan Lim", "Avery Ramos", "Cameron Dizon", "Skyler Torres",
         "Drew Castillo", "Parker Aquino", "Robin Bautista", "Quinn Navarro", "Reese Villanueva",
         "Kendall Rivera", "Emerson Gonzales", "Finley Mercado", "Hayden Valdez", "Dakota Perez"]
COMMITTEE_NAMES = ["Dr. Lia Manalo", "Prof. Noel Pascual", "Dr. Iris Soriano", "Prof. Ben Cabrera",
                   "Dr. Mara Dumlao", "Prof. Rey Tolentino", "Dr. Ana Salonga", "Prof. Gil Hernandez",
                   "Dr. Cora Estrada", "Prof. Ian Padilla", "Dr. Joy Macaraeg", "Prof. Luis Sison",
                   "Dr. Nina Layug", "Prof. Omar Galang", "Dr. Pia Lacson", "Prof. Raul Yumul",
                   "Dr. Tess Guevarra", "Prof. Vic Banaga", "Dr. Wen Nepomuceno", "Prof. Zeke Punsalan"]
COURSES = ["BS Information Technology", "BS Computer Science", "BS Accountancy", "BS Education"]

# Which seeded applicants the coordinator Returns for re-evaluation or Rejects.
# Everyone else is Approved. Returned applications go back to the committee queue.
# Of those, RE_EVALUATED get a second evaluation from a different committee member, so
# the coordinator queue has applications waiting; the rest stay in the committee queue.
# The live demo therefore always has work waiting for BOTH a committee member and a coordinator.
RETURNED = {3, 9, 14}
RE_EVALUATED = {3, 9}
REJECTED = {5, 10, 15, 20}


def _demo_pdf(label):
    """Build a small, readable PDF clearly marked as synthetic demo evidence."""
    safe_label = label.encode("ascii", "replace").decode("ascii")
    safe_label = safe_label.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    lines = [
        "DAYEW ISKO - DEMONSTRATION DOCUMENT",
        "SYNTHETIC SAMPLE ONLY - NOT AN OFFICIAL RECORD",
        safe_label,
        "Do not use this sample as scholarship evidence.",
    ]
    commands = ["BT /F1 15 Tf 50 740 Td"]
    for index, line in enumerate(lines):
        if index:
            commands.append("0 -28 Td")
        commands.append(f"({line}) Tj")
    commands.append("ET")
    stream = ("\n".join(commands) + "\n").encode("ascii")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n"
        + stream + b"endstream",
    ]
    output = bytearray(b"%PDF-1.4\n%DAYEW-DEMO\n")
    offsets = [0]
    for number, body in enumerate(objects, 1):
        offsets.append(len(output))
        output.extend(f"{number} 0 obj\n".encode("ascii"))
        output.extend(body)
        output.extend(b"\nendobj\n")
    xref_offset = len(output)
    output.extend(b"xref\n0 6\n0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.extend(
        b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n"
        + str(xref_offset).encode("ascii") + b"\n%%EOF\n"
    )
    return bytes(output)


def _demo_upload_folder():
    configured = os.environ.get("UPLOAD_FOLDER", "").strip()
    if configured:
        return os.path.abspath(configured)
    return os.path.join(os.path.dirname(os.path.dirname(__file__)), "instance", "private_uploads")


def _ensure_demo_application_documents(applicant_ids):
    """Create explicitly-labelled synthetic PDFs for the built-in demo accounts."""
    for applicant_id in applicant_ids:
        application = db.get_application_by_user(applicant_id)
        if application is None:
            continue

        existing = {
            item["document_type"]: item
            for item in db.get_application_documents(application["id"])
        }
        for document_type, metadata in DOCUMENT_TYPES.items():
            if document_type in existing:
                continue

            label = f"DEMO APP-{application['id']} - {metadata['label']}"
            payload = _demo_pdf(label)
            original_filename = f"DEMO-APP-{application['id']}-{document_type}.pdf"
            upload = {
                "original_filename": original_filename,
                "mime_type": "application/pdf",
                "file_size": len(payload),
                "data": payload,
            }
            stored_filename = store_document_file(upload, _demo_upload_folder())
            try:
                db.upsert_application_document(
                    application_id=application["id"],
                    document_type=document_type,
                    original_filename=original_filename,
                    stored_filename=stored_filename,
                    mime_type="application/pdf",
                    file_size=len(payload),
                    actor_id=applicant_id,
                )
            except Exception:
                try:
                    os.remove(os.path.join(_demo_upload_folder(), stored_filename))
                except OSError:
                    pass
                raise


def _sync_demo_document_statuses(applicant_ids):
    """Keep synthetic demo file statuses aligned with seeded committee reviews."""
    for applicant_id in applicant_ids:
        application = db.get_application_by_user(applicant_id)
        if application is None:
            continue
        review = db.run_query("""
            SELECT document_status, committee_member_id
            FROM committee_reviews
            WHERE application_id = ? AND document_status IS NOT NULL
            ORDER BY review_cycle DESC LIMIT 1
        """, (application["id"],), fetch="one")
        if review is None:
            continue

        for document in db.get_application_documents(application["id"]):
            if not document["original_filename"].startswith("DEMO-"):
                continue
            if review["document_status"] == "Complete":
                status = "Verified"
                remark = "Synthetic demonstration file marked verified for the demo workflow."
            elif review["document_status"] == "Incomplete" and document["document_type"] == "certificate_registration":
                status = "Needs Correction"
                remark = "Synthetic demonstration file used to show the correction workflow."
            elif review["document_status"] == "Incomplete":
                status = "Verified"
                remark = "Synthetic demonstration file."
            else:
                status = "Pending Review"
                remark = ""
            db.run_query("""
                UPDATE application_documents
                SET status = ?, reviewer_id = ?, reviewer_remarks = ?, reviewed_at = ?
                WHERE id = ?
            """, (
                status,
                review["committee_member_id"] if status != "Pending Review" else None,
                remark,
                db.now_text() if status != "Pending Review" else None,
                document["id"]
            ))


def _ensure_user(name, email, role):
    """Create the account if it does not exist yet and return its id."""
    user = db.get_user_by_email(email)
    if user is not None:
        return user["id"]
    return db.create_user(name, email, PASSWORD, role)


def _seed_accounts():
    """Create the three groups of demo accounts; return their id lists."""
    applicant_ids, admin_ids, committee_ids = [], [], []
    for i, name in enumerate(NAMES, 1):
        email = f"demo.applicant{i:02d}@example.test"
        user_id = _ensure_user(name, email, "applicant")
        applicant_ids.append(user_id)
        if db.get_application_by_user(user_id) is None:
            db.save_application(user_id, {
                "full_name": name, "email": email,
                "contact_number": f"0917000{i:04d}",
                "address": f"Demo Address {i}, Lingayen, Pangasinan",
                "course": COURSES[(i - 1) % len(COURSES)],
                "year_level": f"{((i - 1) % 4) + 1}{['st', 'nd', 'rd', 'th'][((i - 1) % 4)]} Year",
                "gwa": round(1.25 + ((i - 1) % 8) * 0.1, 2),
                "annual_income": 50000 + i * 7500})
    for i in range(1, MIN_PER_ROLE + 1):
        admin_ids.append(_ensure_user(f"Demo Coordinator {i}",
                                      f"demo.admin{i:02d}@example.test", "admin"))
    for i, name in enumerate(COMMITTEE_NAMES, 1):
        committee_ids.append(_ensure_user(name, f"demo.committee{i:02d}@example.test", "committee"))
    return applicant_ids, admin_ids, committee_ids


def _seed_conflicts(applicant_ids, committee_ids):
    """Each committee member declares one conflict with an applicant they must not review."""
    for j, member_id in enumerate(committee_ids):
        applicant_id = applicant_ids[(j + 4) % len(applicant_ids)]
        db.register_committee_conflict(
            member_id, applicant_id, "Declared relationship with the applicant (demo data).")


def _seed_review_workflow(applicant_ids, admin_ids, committee_ids):
    """Push applications through claim -> evaluation -> coordinator decision.

    Uses the same database functions as the website, so no business rule is bypassed.
    Skipped when final decisions already exist.
    """
    already = db.run_query("SELECT COUNT(*) AS total FROM final_decisions", fetch="one")["total"]
    if already >= MIN_PER_ROLE:
        return
    for i, applicant_id in enumerate(applicant_ids, 1):
        application = db.get_application_by_user(applicant_id)
        review = db.run_query(
            "SELECT id, review_status FROM committee_reviews "
            "WHERE application_id = ? AND review_cycle = 1", (application["id"],), fetch="one")
        if review is None or review["review_status"] != "Available":
            continue  # already processed by an earlier run
        reviewer_id = committee_ids[i - 1]
        admin = db.get_user_by_id(admin_ids[i - 1])
        if i in REJECTED:
            recommendation, documents = "Recommend Rejection", "Incomplete"
            remarks = "Required supporting documents are incomplete."
            decision, note = "Rejected", "Rejected: supporting documents were not completed."
        else:
            recommendation, documents = "Recommend Approval", "Complete"
            remarks = "Meets the GWA, income and residency requirements."
            decision, note = "Approved", "Approved by the scholarship coordinator."
        if i in RETURNED:
            decision, note = "Returned", "Returned for an independent second evaluation."
        if not db.claim_application(review["id"], reviewer_id):
            raise RuntimeError(f"Seed could not claim review {review['id']}.")
        db.submit_committee_review(review["id"], reviewer_id, recommendation, documents, remarks)
        db.record_decision(application["id"], decision, admin["id"], admin["full_name"], note)
        if i in RE_EVALUATED:
            second = db.run_query(
                "SELECT id FROM committee_reviews WHERE application_id = ? AND review_cycle = 2",
                (application["id"],), fetch="one")
            second_reviewer = committee_ids[(i + 9) % len(committee_ids)]
            if not db.claim_application(second["id"], second_reviewer):
                raise RuntimeError(f"Seed could not claim second review {second['id']}.")
            db.submit_committee_review(second["id"], second_reviewer, "Recommend Approval", "Complete",
                                       "Second evaluation: requirements are met and documents are complete.")


def _seed_pipeline_runs():
    from pipeline.run import run_pipeline
    runs = db.run_query("SELECT COUNT(*) AS total FROM pipeline_runs", fetch="one")["total"]
    while runs < MIN_PER_ROLE:
        run_pipeline()
        runs += 1


def seed():
    db.init_db()
    db.save_settings({"scholarship_type": "standard", "max_gwa": 2.0, "max_income": 250000.0,
                      "required_residency": "Pangasinan", "academic_weight": 60.0,
                      "financial_weight": 40.0})
    applicant_ids, admin_ids, committee_ids = _seed_accounts()
    db.initialize_committee_queue()
    _seed_conflicts(applicant_ids, committee_ids)
    _ensure_demo_application_documents(applicant_ids)
    _seed_review_workflow(applicant_ids, admin_ids, committee_ids)
    _sync_demo_document_statuses(applicant_ids)
    _seed_pipeline_runs()
    print("Seed complete: 20 applicants, 20 coordinators, 20 committee members, 20 applications,")
    print("20 coordinator decisions, committee reviews (2 waiting for the coordinator, 1 for the committee), 20 conflict declarations, 20 pipeline runs.")
    print("Demo password for all seeded accounts:", PASSWORD)


def seed_if_empty():
    """Seed only when the database lacks the demo applicants (fresh or reset host disk).

    Returns True when seeding ran. Safe to call on every start-up.
    """
    db.init_db()
    applicants = db.run_query(
        "SELECT COUNT(*) AS total FROM users WHERE role = 'applicant'", fetch="one")["total"]
    if applicants >= MIN_PER_ROLE:
        demo_applicants = db.run_query(
            "SELECT id FROM users WHERE role = 'applicant' "
            "AND email LIKE 'demo.applicant%@example.test' ORDER BY id",
            fetch="all"
        )
        applicant_ids = [item["id"] for item in demo_applicants]
        _ensure_demo_application_documents(applicant_ids)
        _sync_demo_document_statuses(applicant_ids)
        return False
    seed()
    return True


if __name__ == "__main__":
    seed()
