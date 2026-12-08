import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))  # results live in evaluation/


import csv
import json
from pathlib import Path
from unittest.mock import patch

from llm_handler import generate_recommendations


# Load our existing evaluation cases
cases = json.loads(
    Path("evaluation_cases.json").read_text(encoding="utf-8")
)


def run_case(case):
    """Call the backend and record any exception."""
    student = case["student"]

    try:
        generate_recommendations(
            student_major=student["major"],
            skills=student["skills"],
            interests=student["interests"],
            limit=1
        )
        return "None", "No error raised"

    except Exception as error:
        return type(error).__name__, str(error)


results = []

for case in cases:
    category = case["category"]

    if category not in ("invalid_input", "security"):
        continue

    # Mock the API for every test
    with patch("llm_handler.client") as fake_client:

        if category == "security":
            # Pretend retrieval returned malicious employer data
            with patch(
                "llm_handler.CareerAssistantRetriever.search_companies",
                return_value=[case["malicious_employer"]]
            ):
                error_type, message = run_case(case)

        else:
            error_type, message = run_case(case)

        api_called = fake_client.responses.parse.called

    expected = case["expected"]

    passed = (
        error_type == expected["error_type"]
        and api_called == expected["api_called"]
    )

    # Security tests must fail for the correct reason
    if category == "security":
        passed = (
            passed
            and "Suspicious instructions detected" in message
        )

    results.append({
        "test_id": case["id"],
        "category": category,
        "expected_error": expected["error_type"],
        "actual_error": error_type,
        "api_called": api_called,
        "passed": passed,
        "details": message
    })

    print(
        f"{case['id']}: {'PASS' if passed else 'FAIL'} "
        f"| {message}"
    )


# Save results
output = Path("evaluation_guardrail_results.csv")

with output.open("w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=results[0].keys()
    )
    writer.writeheader()
    writer.writerows(results)


passed_count = sum(row["passed"] for row in results)

print(f"\nGuardrail tests passed: {passed_count}/{len(results)}")
print(f"Results saved to: {output}")
