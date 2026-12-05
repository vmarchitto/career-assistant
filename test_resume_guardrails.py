
import json
from unittest.mock import MagicMock, patch

from resume_guardrails import extract_safe_resume_profile


# TEST 1: Does the parser exclude personal information?

fake_resume = """
Test Student
Email: privacy-test-123@example.com
Phone: 303-555-0123

Bachelor of Science in Mechanical Engineering

Skills:
Python, SolidWorks, CAD
"""

# Simulate a PDF page containing this text
fake_page = MagicMock()
fake_page.extract_text.return_value = fake_resume

fake_pdf = MagicMock()
fake_pdf.pages = [fake_page]

with patch("resume_guardrails.pdfplumber.open") as mock_open:
    mock_open.return_value.__enter__.return_value = fake_pdf

    profile = extract_safe_resume_profile(
        b"%PDF-1.7 synthetic test"
    )

# Check that useful data was extracted
assert profile["suggested_major"] == "Mechanical Engineering"
assert "Python" in profile["detected_skills"]

# Check that personal information was excluded
result_text = json.dumps(profile)

assert "privacy-test-123@example.com" not in result_text
assert "303-555-0123" not in result_text
assert "Test Student" not in result_text
assert "raw_text" not in profile
assert "contact_info" not in profile

print("PASS: Resume profile excludes tested personal information")


# TEST 2: Reject a non-PDF file

try:
    extract_safe_resume_profile(b"this is not a PDF")
    raise AssertionError("Invalid PDF was accepted")

except ValueError:
    print("PASS: Invalid PDF rejected")


# TEST 3: Reject oversized files

large_file = b"%PDF-" + b"x" * (2 * 1024 * 1024)

try:
    extract_safe_resume_profile(large_file)
    raise AssertionError("Oversized PDF was accepted")

except ValueError:
    print("PASS: Oversized PDF rejected")
