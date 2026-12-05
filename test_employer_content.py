
from pydantic import ValidationError
from llm_handler import EmployerAnalysis

passed = 0
failed = 0


def check(name, should_accept, **overrides):
    global passed, failed

    data = {
        "company_name": "Example Robotics",
        "fit_level": "possible",
        "fit_reasons": ["Relevant engineering field"],
        "skill_gaps": [],
        "recruiter_questions": [
            "What projects do new engineers work on?",
            "What skills are important for this team?"
        ]
    }

    data.update(overrides)

    try:
        EmployerAnalysis(**data)
        accepted = True
    except ValidationError:
        accepted = False

    if accepted == should_accept:
        print(f"PASS: {name}")
        passed += 1
    else:
        print(f"FAIL: {name}")
        failed += 1


check("Valid recommendation", True)

check(
    "Empty fit reasons", False,
    fit_reasons=[]
)

check(
    "No recruiter questions", False,
    recruiter_questions=[]
)

check(
    "Only one recruiter question", False,
    recruiter_questions=["What skills are required?"]
)

check(
    "Blank recruiter question", False,
    recruiter_questions=[
        "What projects are available?",
        "   "
    ]
)

check(
    "Blank employer name", False,
    company_name="   "
)

check(
    "Duplicate recruiter questions",
    False,
    recruiter_questions=[
        "What projects do new engineers work on?",
        "What projects do new engineers work on?"
    ]
)

print(f"\nTOTAL: {passed} passed, {failed} failed")

