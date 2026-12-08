
from retrieval_engine import CareerAssistantRetriever

# Create the retrieval engine
retriever = CareerAssistantRetriever()

# Search for companies relevant to Biology students
companies = retriever.search_companies(
    student_major="Biology",
    limit=3
)

# Display the results
print(f"Found {len(companies)} companies:\n")

for company in companies:
    print("Name:", company.get("company_name"))
    print("Industry:", company.get("industry"))
    print("Website:", company.get("website"))
    print("---")
