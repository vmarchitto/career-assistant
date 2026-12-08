import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))  # results live in evaluation/


import argparse
import csv
import json
from pathlib import Path

# Read terminal arguments
parser = argparse.ArgumentParser()
parser.add_argument("case_ids", nargs="+")
parser.add_argument(
    "--run",
    action="store_true",
    help="Actually call the LLM"
)
args = parser.parse_args()

# Load evaluation cases
cases = json.loads(
    Path("evaluation_cases.json").read_text(
        encoding="utf-8"
    )
)

cases_by_id = {case["id"]: case for case in cases}

if len(cases_by_id) != len(cases):
    raise SystemExit("Duplicate evaluation IDs detected.")

selected = []

# Check every requested ID before running anything
for requested_id in args.case_ids:
    case_id = requested_id.upper()
    case = cases_by_id.get(case_id)

    if case is None:
        raise SystemExit(f"Unknown test case: {case_id}")

    if case["category"] != "recommendation":
        raise SystemExit(
            f"{case_id} is not a recommendation test."
        )

    if case in selected:
        raise SystemExit(f"Duplicate selection: {case_id}")

    selected.append(case)

print(f"Selected {len(selected)} recommendation tests:")

for case in selected:
    print(f"  {case['id']}: {case['student']['major']}")

# Default behavior: preview only
if not args.run:
    print("\nPREVIEW ONLY: No API calls were made.")
    print("Add --run to execute these tests.")
    raise SystemExit(0)

# Import the backend only when actually running
from llm_handler import generate_recommendations

output_dir = Path("evaluation_outputs")
output_dir.mkdir(exist_ok=True)

results = []

for case in selected:
    case_id = case["id"]
    student = case["student"]
    expected = case["expected"]

    print(f"\nRunning {case_id}...")

    try:
        response = generate_recommendations(
            student_major=student["major"],
            skills=student["skills"],
            interests=student["interests"],
            limit=3
        )

        # Save the full response
        output_file = output_dir / f"{case_id}_response.json"

        output_file.write_text(
            response.model_dump_json(indent=2),
            encoding="utf-8"
        )

        recommendations = response.recommendations

        # Calculate question coverage
        passing_count = sum(
            len(rec.recruiter_questions)
            >= expected["min_questions_per_employer"]
            for rec in recommendations
        )

        coverage = (
            passing_count / len(recommendations)
            if recommendations else 0
        )

        count_pass = (
            len(recommendations) >= expected["min_employers"]
        )

        # The backend already verifies employer identities
        passed = count_pass and coverage == 1.0

        error = ""

    except Exception as exc:
        passed = False
        coverage = 0
        recommendations = []
        error = f"{type(exc).__name__}: {exc}"

    results.append({
        "test_id": case_id,
        "major": student["major"],
        "employer_count": len(recommendations),
        "question_coverage": round(coverage, 3),
        "automated_pass": passed,
        "manual_review": "pending" if passed else "not_ready",
        "error": error
    })

    print(
        f"{case_id}: {'PASS' if passed else 'FAIL'} "
        f"| Question coverage: {coverage:.0%}"
    )

    if error:
        print("Error:", error)

# Save combined results
batch_name = "_".join(case["id"] for case in selected)
output = Path(f"evaluation_batch_{batch_name}.csv")

with output.open("w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=results[0].keys()
    )
    writer.writeheader()
    writer.writerows(results)

passed_count = sum(row["automated_pass"] for row in results)

print(f"\nAutomated tests passed: {passed_count}/{len(results)}")
print(f"Results saved to: {output}")
print("Factual accuracy still requires manual review.")
