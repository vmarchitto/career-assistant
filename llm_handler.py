
import os
import time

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

# Send a request to the model
response = client.responses.create(
    model="gpt-6-luna",
    instructions=(
        "You are a career assistant helping "
        "Colorado School of Mines students."
    ),
    input=(
        "A chemical engineering student is interested "
        "in biotechnology. Generate one useful "
        "question to ask a recruiter."
    ),
    reasoning={"effort": "none"},
    max_output_tokens=150,
    store=False
)

# Calculate response time
latency = time.perf_counter() - start_time

# Display results
print("MODEL RESPONSE:")
print(response.output_text)

print("\nAPI USAGE:")
print("Input tokens:", response.usage.input_tokens)
print("Output tokens:", response.usage.output_tokens)
print("Latency:", round(latency, 2), "seconds")
