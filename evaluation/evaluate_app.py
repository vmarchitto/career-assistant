import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))  # results live in evaluation/


import csv
import json
from unittest.mock import patch

from llm_handler import generate_recommendations
from pathlib import Path
import sys

# Load our evaluation dataset
with open("evaluation_cases.json", "r", encoding="utf-8") as file:
    cases = json.load(file)

results = []

for case in cases:

    # For now, only run the invalid-input cases
    if case["category"] != "invalid_input":
        continue

    # Replace the real API client with a fake one
    with patch("llm_handler.client") as fake_client:

        try:
            generate_recommendations(
                student_major=case["student"]["major"],
                skills=case["student"]["skills"],
                interests=case["student"]["interests"],
                limit=3
            )

            actual_error = "None"
            details = "No error raised"

        except Exception as error:
            actual_error = type(error).__name__
            details = str(error)

        # Check if the application tried to call OpenAI
        api_called = fake_client.responses.parse.called

    # Compare actual behavior against expected behavior
    passed = (
        actual_error == case["expected"]["error_type"]
        and api_called == case["expected"]["api_called"]
    )

    results.append({
        "test_id": case["id"],
        "category": case["category"],
        "expected_error": case["expected"]["error_type"],
        "actual_error": actual_error,
        "api_called": api_called,
        "passed": passed,
        "details": details
    })

    status = "PASS" if passed else "FAIL"
    print(f"{case['id']}: {status} | {details}")


# PILOT TEST: E01 - Biology recommendations

# Choose which recommendation case to evaluate
if len(sys.argv) != 2:
    raise SystemExit(
        "Usage: python -m evaluation.evaluate_app E01"
    )

selected_id = sys.argv[1].upper()

pilot = next(
    (
        case for case in cases
        if case["id"] == selected_id
        and case["category"] == "recommendation"
    ),
    None
)

if pilot is None:
    raise SystemExit(
        f"Unknown recommendation test case: {selected_id}"
    )


try:
    result = generate_recommendations(
        student_major=pilot["student"]["major"],
        skills=pilot["student"]["skills"],
        interests=pilot["student"]["interests"],
        limit=3
    )

    recommendations = result.recommendations
    expected = pilot["expected"]

    # Save the complete LLM response for manual evaluation
    output_folder = Path("evaluation_outputs")
    output_folder.mkdir(exist_ok=True)

    output_file = output_folder / f"{pilot['id']}_response.json"

    output_file.write_text(
        result.model_dump_json(indent=2),
        encoding="utf-8"
    )

    print(f"Full recommendations saved to: {output_file}")


    # Show how many questions each employer received
    for rec in recommendations:
        print(
            f"{rec.company_name}: "
            f"{len(rec.recruiter_questions)} recruiter questions"
        )

    # Metric 1: Did we get enough employers?
    count_pass = (
        len(recommendations) >= expected["min_employers"]
    )

    # Metric 2: Does every employer have enough questions?
    min_questions = expected["min_questions_per_employer"]

    questions_passing = sum(
        len(rec.recruiter_questions) >= min_questions
        for rec in recommendations
    )

    question_coverage = (
        questions_passing / len(recommendations)
        if recommendations else 0
    )

    automated_pass = count_pass and question_coverage == 1.0

    details = (
        f"{len(recommendations)} employers; "
        f"question coverage: {question_coverage:.0%}; "
        "factual accuracy requires manual review"
    )
    actual_error = "None"

except Exception as error:
    automated_pass = False
    actual_error = type(error).__name__
    details = str(error)

results.append({
    "test_id": pilot["id"],
    "category": "recommendation",
    "expected_error": "None",
    "actual_error": actual_error,
    "api_called": "Not mocked",
    "passed": automated_pass,
    "details": details
})

print(
    pilot["id"] + ":",
    "AUTO PASS" if automated_pass else "AUTO FAIL",
    "|", details
)

# Save results
with open(
    "evaluation_app_results.csv", "w",
    newline="", encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=results[0].keys()
    )

    writer.writeheader()
    writer.writerows(results)


# Report our metric
passed_count = sum(result["passed"] for result in results)
total = len(results)

print(f"\nApplication tests passed: {passed_count}/{total}")
print("Results saved to evaluation_app_results.csv")
