"""Private storage and validation helpers for scholarship supporting documents."""

import os
import uuid
from werkzeug.utils import secure_filename

MAX_DOCUMENT_SIZE = 5 * 1024 * 1024  # 5 MB per document

DOCUMENT_TYPES = {
    "certificate_registration": {
        "label": "Certificate of Registration (COR)",
        "description": "Upload your current semester Certificate of Registration.",
    },
    "certificate_grades": {
        "label": "Certificate of Grades / Transcript of Records",
        "description": "Upload your latest Certificate of Grades or Transcript of Records.",
    },
    "certificate_indigency": {
        "label": "Certificate of Indigency",
        "description": "Upload a valid Certificate of Indigency.",
    },
    "proof_family_income": {
        "label": "Proof of Family Income",
        "description": "Upload a document that supports your declared annual family income.",
    },
    "certificate_residency": {
        "label": "Certificate of Residency",
        "description": "Upload a valid Certificate of Residency.",
    },
}

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}
ALLOWED_MIME_TYPES = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}


class DocumentUploadError(ValueError):
    """Raised when a submitted supporting document is not acceptable."""


def validate_document_upload(file_storage):
    """Read and validate one file without trusting its browser-supplied MIME type."""
    if file_storage is None or not file_storage.filename:
        raise DocumentUploadError("Choose a file to upload.")

    safe_name = secure_filename(file_storage.filename)[:120]
    if not safe_name:
        raise DocumentUploadError("The selected filename is not valid.")

    extension = os.path.splitext(safe_name)[1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise DocumentUploadError("Only PDF, JPG, JPEG, and PNG files are allowed.")

    data = file_storage.stream.read(MAX_DOCUMENT_SIZE + 1)
    file_storage.stream.seek(0)

    if not data:
        raise DocumentUploadError("The selected file is empty.")
    if len(data) > MAX_DOCUMENT_SIZE:
        raise DocumentUploadError("Each document must be 5 MB or smaller.")

    valid_signature = (
        (extension == ".pdf" and data.startswith(b"%PDF-"))
        or (extension in (".jpg", ".jpeg") and data.startswith(b"\xff\xd8\xff"))
        or (extension == ".png" and data.startswith(b"\x89PNG\r\n\x1a\n"))
    )
    if not valid_signature:
        raise DocumentUploadError(
            "The file content does not match its extension. Please upload a valid PDF or image."
        )

    return {
        "original_filename": safe_name,
        "mime_type": ALLOWED_MIME_TYPES[extension],
        "file_size": len(data),
        "data": data,
    }


def store_document_file(upload, upload_folder):
    """Write validated bytes to a private folder using an unguessable name."""
    os.makedirs(upload_folder, mode=0o700, exist_ok=True)
    extension = os.path.splitext(upload["original_filename"])[1].lower()
    stored_filename = f"{uuid.uuid4().hex}{extension}"
    destination = os.path.join(upload_folder, stored_filename)

    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    descriptor = os.open(destination, flags, 0o600)
    try:
        with os.fdopen(descriptor, "wb") as output:
            output.write(upload["data"])
    except Exception:
        try:
            os.remove(destination)
        except OSError:
            pass
        raise

    return stored_filename


def aggregate_document_status(documents):
    """Translate individual document states into the legacy review status."""
    by_type = {item["document_type"]: item for item in documents}
    if any(key not in by_type for key in DOCUMENT_TYPES):
        return "Incomplete"

    states = [by_type[key]["status"] for key in DOCUMENT_TYPES]
    if all(state == "Verified" for state in states):
        return "Complete"
    if any(state == "Needs Correction" for state in states):
        return "Incomplete"
    return "Not Verified"
