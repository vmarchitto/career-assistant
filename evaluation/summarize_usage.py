import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))  # results live in evaluation/


import csv
from pathlib import Path
from statistics import mean

log_file = Path("usage_logs/api_usage.csv")

with log_file.open("r", encoding="utf-8") as file:
    rows = list(csv.DictReader(file))

if not rows:
    raise SystemExit("No API usage records found.")

input_tokens = sum(int(row["input_tokens"]) for row in rows)
output_tokens = sum(int(row["output_tokens"]) for row in rows)
cached_tokens = sum(int(row["cached_tokens"]) for row in rows)

latencies = [
    float(row["latency_seconds"]) for row in rows
]

costs = [
    float(row["estimated_cost_usd"]) for row in rows
]

print("\nCAREER ASSISTANT — API USAGE")
print("--------------------------------")
print("Logged successful API calls:", len(rows))
print("Total input tokens:", input_tokens)
print("Total output tokens:", output_tokens)
print("Total cached input tokens:", cached_tokens)
print("Total tokens:", input_tokens + output_tokens)

print(f"Average latency: {mean(latencies):.2f} seconds")
print(f"Total latency: {sum(latencies):.2f} seconds")

print(f"Estimated total cost: ${sum(costs):.6f}")
print(f"Estimated cost per call: ${mean(costs):.6f}")
