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

# Empty keywords behave like no keywords, and order is deterministic
plain = retriever.search_companies(student_major="Biology", limit=5)
same = retriever.search_companies(student_major="Biology", limit=5, keywords=[])
assert plain == same == retriever.search_companies(student_major="Biology", limit=5)
print("PASS: Ranking is deterministic")

# With no keyword matches, prefer employers with a known size and website,
# and don't just return the alphabetically first companies
results = retriever.search_companies(student_major="Computer Science", limit=5)
assert all(c["website"] and c["company_type_size"] != "Unknown" for c in results), results
names = [c["company_name"] for c in results]
assert names != sorted(names), names
print("PASS: Ties prefer complete employer info, not alphabetical order")

# Skills ending in symbols are detected; partial words are not
assert {"C++", "C#"} <= set(extract_skills("Skills: C++, C# and Python"))
assert extract_skills("Graphics, Creoles, agreement") == []
print("PASS: Resume skill matching")

# only_companies restricts results to the given employers
allowed = {"Lockheed Martin", "Odyssey Space Research"}
results = retriever.search_companies(
    student_major="Mechanical Engineering", limit=5, keywords=["Aerospace"], only_companies=allowed
)
assert {c["company_name"] for c in results} == allowed, results
assert retriever.search_companies(student_major="Biology", limit=5, only_companies=set()) == []
print("PASS: Results limited to allowed employers")
