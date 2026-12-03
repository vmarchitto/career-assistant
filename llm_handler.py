
import os
import time
from pydantic import BaseModel
from typing import Literal

from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables from .env
load_dotenv()

# Check that we have an API key
if not os.getenv("OPENAI_API_KEY"):
    raise RuntimeError("API key not found in .env")

# Create the client
client = OpenAI()

# Record when the request starts
start_time = time.perf_counter()

class EmployerAnalysis(BaseModel):
    fit_level: Literal["strong", "possible", "stretch"]
    fit_reasons: list[str]
    recruiter_questions: list[str]

# Send a request to the model

response = client.responses.parse(
    model="gpt-6-luna",

    instructions=(
        "You are a career assistant for Colorado School of Mines students. "
        "Analyze how well a student matches an employer. "
        "Base your assessment only on the information provided. "
        "Do not invent qualifications or company information."
    ),

    input=(
        "Student: Chemical Engineering major. "
        "Skills: Python, laboratory research, data analysis. "
        "Interests: Biotechnology.\n\n"
        "Employer: Sample Biotech Company (fictional). "
        "Industry: Biotechnology. "
        "Relevant skills: Python, laboratory techniques, "
        "bioprocess engineering.\n\n"
        "Assess the student's fit and generate recruiter questions."
    ),

    text_format=EmployerAnalysis,
    reasoning={"effort": "none"},
    max_output_tokens=400,
    store=False
)

# Calculate response time
latency = time.perf_counter() - start_time

# Display results
print("MODEL RESPONSE:")
analysis = response.output_parsed

print("\nINDIVIDUAL FIELDS:")
print("Fit level:", analysis.fit_level)
print("First reason:", analysis.fit_reasons[0])
print("First recruiter question:", analysis.recruiter_questions[0])

if analysis is None:
    raise RuntimeError("No validated output returned")

print(analysis.model_dump_json(indent=2))


print("\nAPI USAGE:")
print("Input tokens:", response.usage.input_tokens)
print("Output tokens:", response.usage.output_tokens)
print("Latency:", round(latency, 2), "seconds")
