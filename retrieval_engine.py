''' EXAMPLE USEAGE
if __name__ == "__main__":
    retriever = CareerAssistantRetriever()
    
    # Simulate a student query from the backend
    results = retriever.search_companies(
        student_major="Computer Science",
        target_region="colorado",
        limit=5
    )
    
    print(f"Found {len(results)} matching companies:")
    for company in results:
        print(f"- {company.get('company_name')} ({company.get('location')}) -> Website: {company.get('website')}")
'''


import hashlib
import json
import os
import re
from pathlib import Path
from itertools import zip_longest


MAJOR_ALIASES = {
    "quantitative_biosciences_and_engineering": ["biology"],
    "biochemistry": ["biology", "chemistry"],
    "qbe": ["biology"],
    "applied_mathematics_and_statistics": ["applied_mathematics"],

    "business_engineering_and_management_science": [
        "industrial_engineering",
        "data_science",
        "economics"
    ],

    "ceramic_engineering": [
        "materials_science",
        "metallurgical_materials_engineering"
    ],

    "construction_engineering": [
        "construction_management",
        "civil_engineering"
    ],

    "design_engineering": [
        "mechanical_engineering",
        "manufacturing_engineering"
    ],

    "engineering_physics": [
        "physics",
        "electrical_engineering"
    ],

    "geophysical_engineering": [
        "earth_sciences",
        "physics",
        "geological_engineering"
    ],

    "metallurgical_and_materials_engineering": [
        "metallurgical_materials_engineering",
        "materials_science"
    ],

    "petroleum_engineering": [
        "energy_systems",
        "geological_engineering",
        "chemical_engineering"
    ],

    "quantum_systems_engineering": [
        "physics",
        "electrical_engineering",
        "computer_engineering"
    ]
}




class CareerAssistantRetriever:
    def __init__(self, base_dir=None):
        # Partitions live in data/ next to this file, wherever it is run from
        base_dir = base_dir or os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "data"
        )
        self.base_dir = base_dir
        self.manifest_path = os.path.join(base_dir, "manifest.json")
        self.manifest = self._load_manifest()

    def _load_manifest(self):
        if not os.path.exists(self.manifest_path):
            raise FileNotFoundError(f"Manifest not found at {self.manifest_path}. Run your partitioning script first.")
        with open(self.manifest_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def search_companies(self, student_major=None, target_region=None, target_industry=None, limit=10, keywords=None, only_companies=None):
        """
        Retrieves matching companies based on student criteria by routing 
        directly to the appropriate partitioned JSON files.

        keywords: optional skills/interests. Companies whose industry or
        name mentions them come first, then companies with a known size
        and website; remaining ties are mixed per major (not alphabetical).

        only_companies: optional set of company names to restrict results to
        (e.g. employers attending the career fair).
        """
        candidate_companies = []
        loaded_files = set()
        
        # Route via Major partition if provided
        # Route via one or more major categories
        if student_major:
            major_key = student_major.strip().lower().replace(" ", "_")

            # Translate official majors into retrieval categories
            major_names = MAJOR_ALIASES.get(major_key, [major_key])

            major_dir = Path(self.base_dir) / "by_major"
            major_groups = []

            for major_name in major_names:
                single_file = major_dir / f"{major_name}.json"
                split_files = sorted(
                    major_dir.glob(f"{major_name}_part*.json")
                )

                files_to_load = []

                if single_file.exists():
                    files_to_load.append(single_file)

                files_to_load.extend(split_files)

                group = []

                for file_path in files_to_load:
                    with file_path.open("r", encoding="utf-8") as f:
                        group.extend(json.load(f))

                    loaded_files.add(file_path.name)

                major_groups.append(group)

            # Alternate between categories rather than
            # returning all Biology results before Chemistry
            for row in zip_longest(*major_groups):
                for company in row:
                    if company is not None:
                        candidate_companies.append(company)



        # Route via Industry partition if provided
        if target_industry:
            ind_filename = f"{target_industry.lower().replace(' ', '_')}.json"
            file_path = os.path.join(self.base_dir, "by_industry", ind_filename)
            if os.path.exists(file_path) and ind_filename not in loaded_files:
                with open(file_path, "r", encoding="utf-8") as f:
                    candidate_companies.extend(json.load(f))
                    loaded_files.add(ind_filename)

        # If no specific major or industry matched or was provided, fall back to region or load a default subset
        if not candidate_companies and target_region:
            reg_filename = f"{target_region}.json"
            file_path = os.path.join(self.base_dir, "by_region", reg_filename)
            if os.path.exists(file_path):
                with open(file_path, "r", encoding="utf-8") as f:
                    candidate_companies.extend(json.load(f))

        # Deduplicate companies by name
        seen_names = set()
        unique_companies = []
        for comp in candidate_companies:
            name = comp.get("company_name")
            if name and name not in seen_names:
                seen_names.add(name)
                if only_companies is not None and name not in only_companies:
                    continue
                # Apply secondary post-filtering if multiple criteria were passed
                if target_region and target_region.lower() not in comp.get("location", "").lower():
                    continue
                unique_companies.append(comp)

        # ponytail: plain word matching on industry + name, the only descriptive
        # fields in the data; switch to embeddings if richer company data is added
        words = keyword_words(keywords or [])
        salt = (student_major or "").strip().lower()
        unique_companies.sort(key=lambda comp: (
            -match_score(comp, words),
            -info_score(comp),
            # Stable per-major shuffle so results aren't always the "A" companies
            hashlib.md5((salt + comp.get("company_name", "")).encode()).hexdigest(),
        ))

        return unique_companies[:limit]


# Words too common to tell employers apart
STOP_WORDS = {"and", "the", "for", "with", "engineering", "engineer", "science", "design"}


def keyword_words(keywords):
    words = set()
    for keyword in keywords:
        for word in re.findall(r"[a-z0-9]+", keyword.lower()):
            if len(word) >= 3 and word not in STOP_WORDS:
                words.add(word)
    return words


def info_score(company):
    """Prefer employers we can tell students more about."""
    size = company.get("company_type_size") or "Unknown"
    return (size != "Unknown") + bool(company.get("website"))


def match_score(company, words):
    text = f"{company.get('industry', '')} {company.get('company_name', '')}".lower()
    return sum(word in text for word in words)