import json
from pathlib import Path


# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Knowledge base directory
KB_DIR = BASE_DIR / "data" / "knowledge_base"

KB_DIR.mkdir(parents=True, exist_ok=True)


# Sample internship requirements
knowledge_base = [
    {
        "id": "INT001",
        "title": "AI Engineering Internship",
        "category": "Artificial Intelligence",
        "required_documents": [
            "CV",
            "Academic Transcript",
            "Enrollment Certificate"
        ],
        "requirements": [
            "Python knowledge",
            "Machine Learning fundamentals"
        ],
        "source_type": "synthetic",
        "source_url": None
    },
    {
        "id": "INT002",
        "title": "Data Science Internship",
        "category": "Data Science",
        "required_documents": [
            "CV",
            "Academic Transcript",
            "Cover Letter"
        ],
        "requirements": [
            "Python knowledge",
            "Statistics fundamentals"
        ],
        "source_type": "synthetic",
        "source_url": None
    },
    {
        "id": "INT003",
        "title": "Software Engineering Internship",
        "category": "Software Engineering",
        "required_documents": [
            "CV",
            "Portfolio",
            "Enrollment Certificate"
        ],
        "requirements": [
            "Programming fundamentals",
            "Git knowledge"
        ],
        "source_type": "synthetic",
        "source_url": None
    }
]


# Output file
output_path = KB_DIR / "internships.json"


# Save knowledge base
with open(output_path, "w", encoding="utf-8") as file:
    json.dump(
        knowledge_base,
        file,
        indent=4,
        ensure_ascii=False
    )


print("Knowledge base created successfully!")
print(f"Total internships: {len(knowledge_base)}")
print(f"Saved to: {output_path}")