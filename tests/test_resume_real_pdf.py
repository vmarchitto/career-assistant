import json
from pathlib import Path
from resume_guardrails import extract_safe_resume_profile

# Read an actual PDF
pdf_bytes = Path(Path(__file__).parent / "sample_test_resume.pdf").read_bytes()

# Process it using our guardrails
profile = extract_safe_resume_profile(pdf_bytes)

print(json.dumps(profile, indent=2))

# Check extraction
assert profile["suggested_major"] == "Mechanical Engineering"
assert "Python" in profile["detected_skills"]
assert "SolidWorks" in profile["detected_skills"]

# Check privacy
output = json.dumps(profile)

assert "privacy-test-123@example.com" not in output
assert "303-555-0123" not in output
assert "Test Student" not in output
assert "raw_text" not in profile
assert "contact_info" not in profile

print("PASS: Real PDF parsed successfully")
print("PASS: Expected major and skills extracted")
print("PASS: Synthetic personal information excluded")
