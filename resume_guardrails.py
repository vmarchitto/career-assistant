from io import BytesIO

import pdfplumber

from resume_sort import extract_skills
import re


MAX_FILE_SIZE = 2 * 1024 * 1024  # 2 MB
MAX_PAGES = 5
MAX_TEXT_LENGTH = 20000


MINES_MAJORS = [
    "Applied Mathematics and Statistics",
    "Biochemistry",
    "Business Engineering and Management Science",
    "Ceramic Engineering",
    "Chemical Engineering",
    "Chemistry",
    "Civil Engineering",
    "Computer Science",
    "Construction Engineering",
    "Design Engineering",
    "Electrical Engineering",
    "Engineering Physics",
    "Environmental Engineering",
    "Geological Engineering",
    "Geophysical Engineering",
    "Mechanical Engineering",
    "Metallurgical and Materials Engineering",
    "Mining Engineering",
    "Petroleum Engineering",
    "Quantitative Biosciences and Engineering",
    "Quantum Systems Engineering",
]


def detect_mines_major(text):
    """Identify an explicitly stated major in academic resume text."""

    
    lines = [line.strip() for line in text.splitlines()]
    academic_lines = []
    in_education = False

    # Sections that mark the end of education information
    section_pattern = re.compile(
        r"^(skills|technical skills|experience|work experience|"
        r"professional experience|research experience|projects|"
        r"certifications|interests|awards|publications)\s*(?::|$)",
        re.IGNORECASE
    )

    for line in lines:
        lower = line.lower().rstrip(":")

        # Start reading the education section
        if lower in ("education", "academic background"):
            in_education = True
            continue

        # Stop reading education when another section begins
        if section_pattern.match(line):
            in_education = False
            continue

        # Collect education lines, or explicitly labeled degrees
        if in_education or re.search(
            r"\b(major|degree|bachelor|master)\b"
            r"|\b[BM]\.S\.",
            line,
            re.IGNORECASE
        ):
            academic_lines.append(line)


    matches = set()

    for line in academic_lines:
        for major in MINES_MAJORS:
            pattern = r"(?<!\w)" + re.escape(major) + r"(?!\w)"

            if re.search(pattern, line, re.IGNORECASE):
                matches.add(major)

        if re.search(r"\bQBE\b", line, re.IGNORECASE):
            matches.add("Quantitative Biosciences and Engineering")

    # Don't guess if no major or multiple majors were found.
    if len(matches) != 1:
        return None

    return matches.pop()



def read_resume_text(pdf_bytes):
    """
    Validate an uploaded PDF and return its text.

    Reads in memory only; never saves the PDF to disk.
    """

    # Check that we received file bytes
    if not isinstance(pdf_bytes, bytes):
        raise ValueError("Resume must be provided as PDF bytes.")

    # Reject empty or oversized files
    if not pdf_bytes:
        raise ValueError("Resume file is empty.")

    if len(pdf_bytes) > MAX_FILE_SIZE:
        raise ValueError("Resume exceeds the 2 MB size limit.")

    # Basic PDF format check
    if not pdf_bytes.startswith(b"%PDF-"):
        raise ValueError("Uploaded file is not a valid PDF.")

    try:
        with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:

            if not 1 <= len(pdf.pages) <= MAX_PAGES:
                raise ValueError(
                    "Resume must contain between 1 and 5 pages."
                )

            text_parts = []

            for page in pdf.pages:
                page_text = page.extract_text() or ""
                text_parts.append(page_text)

                # Bound the amount of extracted data
                if sum(map(len, text_parts)) > MAX_TEXT_LENGTH:
                    raise ValueError(
                        "Resume contains too much text."
                    )

            text = "\n".join(text_parts).strip()

    except ValueError:
        raise

    except Exception:
        raise ValueError(
            "Unable to read this PDF. Please use a text-based PDF."
        ) from None

    if not text:
        raise ValueError(
            "No readable text found. Please use a text-based PDF."
        )

    return text


EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}")
URL = re.compile(r"(?:https?://|www\.)\S+|\b(?:linkedin|github)\.com/\S*", re.IGNORECASE)
STREET = re.compile(r"^\s*\d+\s+\w+(?:\s+\w+)*\s+(?:st|street|ave|avenue|rd|road|dr|drive|blvd|ln|lane|way|ct|court)\b.*$",
                    re.IGNORECASE | re.MULTILINE)


def redact_contact_info(text):
    """
    Remove the name line and contact details before text leaves this machine.

    ponytail: assumes the name is the first line (true for almost every resume);
    a resume that starts with something else would leak the name.
    """
    lines = text.strip().splitlines()
    name = lines[0].strip() if lines else ""
    text = "\n".join(lines[1:])
    if len(name) > 2:  # also drop the name wherever it repeats (headers, footers)
        text = re.sub(re.escape(name), "[removed]", text, flags=re.IGNORECASE)
    for pattern in (EMAIL, URL, PHONE, STREET):
        text = pattern.sub("[removed]", text)
    return text


def extract_safe_resume_profile(pdf_bytes):
    """
    Extract candidate skills and major from a PDF.

    Does not return raw resume text or contact details.
    Does not save the uploaded PDF to disk.
    """

    text = read_resume_text(pdf_bytes)

    # Reuse existing local extraction functions
    skills = extract_skills(text)
    major = detect_mines_major(text)

    # The existing parser uses a generic fallback
    # when it cannot identify a specific major.
    if major == "General Engineering":
        major = None

    # Return only candidate profile fields.
    # Student must review and confirm these values.
    return {
        "suggested_major": major,
        "detected_skills": skills
    }
