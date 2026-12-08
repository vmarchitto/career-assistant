from resume_sort import extract_skills
from retrieval_engine import CareerAssistantRetriever

retriever = CareerAssistantRetriever()

# Interests should move matching employers to the front
results = retriever.search_companies(
    student_major="Mechanical Engineering", limit=3, keywords=["Robotics"]
)
assert all("robotics" in c["company_name"].lower() for c in results), results
print("PASS: Interests rank matching employers first")

results = retriever.search_companies(
    student_major="Civil Engineering", limit=3, keywords=["geotechnical"]
)
assert all(c["industry"] == "Geotechnical Engineering" for c in results), results
print("PASS: Interests match employer industry")

# Without keywords, order is unchanged
plain = retriever.search_companies(student_major="Biology", limit=5)
same = retriever.search_companies(student_major="Biology", limit=5, keywords=[])
assert plain == same
print("PASS: No keywords keeps original order")

# Skills ending in symbols are detected; partial words are not
assert {"C++", "C#"} <= set(extract_skills("Skills: C++, C# and Python"))
assert extract_skills("Graphics, Creoles, agreement") == []
print("PASS: Resume skill matching")
