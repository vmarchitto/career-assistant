import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))  # results live in evaluation/


import csv
import json
from pathlib import Path
from collections import Counter

cases = json.loads(
    Path("evaluation_cases.json").read_text(encoding="utf-8")
)

def load_csv(filename):
    path = Path(filename)
    if not path.exists():
        return []

    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


summary = []

# Load guardrail results
guardrails = {
    row["test_id"]: row
    for row in load_csv("evaluation_guardrail_results.csv")
}

for case in cases:
    test_id = case["id"]
    category = case["category"]
    status = "MISSING"
    source = ""

    if category in ("invalid_input", "security"):
        row = guardrails.get(test_id)

        if row is not None:
            status = (
                "PASS" if row["passed"].lower() == "true"
                else "FAIL"
            )
            source = "evaluation_guardrail_results.csv"

    elif test_id in ("E01", "E02", "E03"):
        filename = f"evaluation_{test_id}_results.csv"
        rows = load_csv(filename)

        row = next(
            (r for r in rows if r["test_id"] == test_id),
            None
        )

        if row is not None:
            status = (
                "PASS" if row["passed"].lower() == "true"
                else "FAIL"
            )
            source = filename

    elif category == "recommendation":
        filename = (
            f"evaluation_outputs/{test_id}_response.json"
        )
        path = Path(filename)

        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            recommendations = data["recommendations"]
            expected = case["expected"]

            enough_employers = (
                len(recommendations) >= expected["min_employers"]
            )

            enough_questions = all(
                len(rec["recruiter_questions"])
                >= expected["min_questions_per_employer"]
                for rec in recommendations
            )

            status = (
                "PASS" if enough_employers and enough_questions
                else "FAIL"
            )
            source = filename

    summary.append({
        "test_id": test_id,
        "category": category,
        "status": status,
        "source": source
    })

# Save consolidated results
output = Path("evaluation_summary.csv")

with output.open("w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=["test_id", "category", "status", "source"]
    )
    writer.writeheader()
    writer.writerows(summary)

# Display statistics
counts = Counter(row["status"] for row in summary)

for row in summary:
    print(f"{row['test_id']}: {row['status']}")

print("\nFINAL SUMMARY")
print("Total cases:", len(summary))
print("Passed:", counts["PASS"])
print("Failed:", counts["FAIL"])
print("Missing evidence:", counts["MISSING"])
print("Saved to:", output)
