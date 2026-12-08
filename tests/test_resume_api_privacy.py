
import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from resume_guardrails import extract_safe_resume_profile
from llm_handler import (
    generate_recommendations,
    EmployerAnalysis,
    EmployerRecommendations,
)


# STEP 1: Synthetic resume containing fake personal information
fake_resume = """
Test Student
Email: privacy-test-123@example.com
Phone: 303-555-0123

Education
B.S. Mechanical Engineering

Skills
Python, SolidWorks

Interests
Robotics
"""

# STEP 2: Simulate PDF text extraction
fake_page = MagicMock()
fake_page.extract_text.return_value = fake_resume

fake_pdf = MagicMock()
fake_pdf.pages = [fake_page]

with patch("resume_guardrails.pdfplumber.open") as mock_pdf:
    mock_pdf.return_value.__enter__.return_value = fake_pdf

    profile = extract_safe_resume_profile(
        b"%PDF-1.7 synthetic test"
    )


# STEP 3: Create a fake LLM response
fake_analysis = EmployerRecommendations(
    recommendations=[
        EmployerAnalysis(
            company_name="Example Robotics",
            fit_level="possible",
            fit_reasons=["Related engineering field"],
            skill_gaps=[],
            recruiter_questions=[
                "What technical skills are most useful?",
                "What projects do new engineers work on?"
            ]
        )
    ]
)

fake_response = SimpleNamespace(
    output_parsed=fake_analysis
)


# STEP 4: Mock retrieval, the API, and usage logging
with (
    patch(
        "llm_handler.CareerAssistantRetriever.search_companies",
        return_value=[
            {
                "company_name": "Example Robotics",
                "industry": "Engineering",
                "location": "Colorado",
                "website": "https://example.com"
            }
        ]
    ),
    patch(
        "llm_handler.client.responses.parse",
        return_value=fake_response
    ) as mock_api,
    patch("llm_handler.save_usage")
):
    generate_recommendations(
        student_major=profile["suggested_major"],
        skills=profile["detected_skills"],
        interests=["Robotics"],
        limit=1
    )

    # Capture what would have been sent to OpenAI
    mock_api.assert_called_once()
    request = mock_api.call_args.kwargs
    payload = json.loads(request["input"])


# STEP 5: Verify permitted information
assert payload["student"]["major"] == "Mechanical Engineering"
assert "Python" in payload["student"]["skills"]
assert "SolidWorks" in payload["student"]["skills"]

print("PASS: Relevant profile information included")


# STEP 6: Verify personal details were not transmitted
serialized_payload = json.dumps(payload)

private_data = [
    "Test Student",
    "privacy-test-123@example.com",
    "303-555-0123",
]

for item in private_data:
    assert item not in serialized_payload, (
        f"Private information found in API payload: {item}"
    )

print("PASS: Synthetic personal information excluded")


# STEP 7: Verify the API configuration
assert request["store"] is False

print("PASS: API request uses store=False")
print("PASS: No real OpenAI API call made")
