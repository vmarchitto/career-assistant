import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))  # results live in evaluation/


import json
from pathlib import Path
from retrieval_engine import CareerAssistantRetriever

# Load the same evaluation profiles
with open("evaluation_cases.json", "r", encoding="utf-8") as file:
    cases = json.load(file)

retriever = CareerAssistantRetriever()
results = []

for case in cases:

    # Only use valid recommendation profiles
    if case["category"] != "recommendation":
        continue

    major = case["student"]["major"]

    # Retrieve companies WITHOUT calling OpenAI
    companies = retriever.search_companies(
        student_major=major,
        limit=3
    )

    employer_names = [
        company.get("company_name")
        for company in companies
    ]

    results.append({
        "test_id": case["id"],
        "major": major,
        "employers": employer_names,
        "employer_count": len(employer_names)
    })

    print(
        f"{case['id']} | {major} | "
        f"{len(employer_names)} employers"
    )

# Save results for our baseline comparison
output = Path("baseline_results.json")

output.write_text(
    json.dumps(results, indent=2),
    encoding="utf-8"
)

print(f"\nBaseline saved to: {output}")
