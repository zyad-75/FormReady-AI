import json
import random
from pathlib import Path

random.seed(42)

BASE_DIR = Path(__file__).resolve().parent.parent

KB_PATH = BASE_DIR / "data/knowledge_base/internships.json"
OUTPUT_DIR = BASE_DIR / "data/fine_tuning"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# Load knowledge base
with open(KB_PATH, "r", encoding="utf-8") as file:
    knowledge_base = json.load(file)


# Supported document types
DOCUMENT_TYPES = {
    "CV": "السيرة الذاتية",
    "Academic Transcript": "بيان الدرجات",
    "Enrollment Certificate": "شهادة القيد",
    "Cover Letter": "خطاب التقديم",
    "Portfolio": "ملف الأعمال",
    "Recommendation Letter": "خطاب التوصية"
}


def generate_document(document_type, name, language, style):

    title = (
        DOCUMENT_TYPES[document_type]
        if language == "ar"
        else document_type
    )

    if language == "ar":

        if style == "train":
            return f"نوع المستند: {title}\nالاسم: {name}"

        return f"{title}\nاسم صاحب المستند: {name}"

    if style == "train":
        return f"Document: {title}\nFull Name: {name}"

    return f"{title}\nApplicant Name: {name}"


def generate_sample(sample_id, split):

    internship = random.choice(knowledge_base)

    required = internship["required_documents"]

    language = random.choice(["en", "ar"])

    # Synthetic applicant name
    applicant_name = (
        f"متقدم تجريبي {sample_id}"
        if language == "ar"
        else f"Test Applicant {sample_id}"
    )

    # Randomly select submitted documents
    submitted = [
        doc for doc in required
        if random.random() > 0.25
    ]

    # Sometimes add an extra document
    if random.random() < 0.20:
        extra = [
            doc for doc in DOCUMENT_TYPES
            if doc not in required
        ]

        if extra:
            submitted.append(random.choice(extra))

    documents = []
    extracted_documents = []
    mismatches = []

    for index, document_type in enumerate(submitted):

        document_id = f"DOC{index + 1:03d}"

        document_name = applicant_name

        # Inject a name inconsistency
        if random.random() < 0.15:

            document_name = (
                f"متقدم مختلف {sample_id}"
                if language == "ar"
                else f"Different Applicant {sample_id}"
            )

            mismatches.append({
                "document_id": document_id,
                "field": "name",
                "expected": applicant_name,
                "found": document_name
            })

        document_text = generate_document(
            document_type,
            document_name,
            language,
            split
        )

        documents.append({
            "document_id": document_id,
            "text": document_text
        })

        extracted_documents.append({
            "document_id": document_id,
            "document_type": document_type,
            "extracted_name": document_name
        })

    missing = [
        doc for doc in required
        if doc not in submitted
    ]

    return {
        "instruction": (
            "Analyze the submitted application documents. "
            "Extract document types and applicant names, "
            "identify missing documents and name inconsistencies. "
            "Return structured JSON."
        ),

        "input": {
            "internship": internship["title"],
            "applicant_name": applicant_name,
            "required_documents": required,
            "submitted_documents": documents
        },

        "output": {
            "extracted_documents": extracted_documents,
            "missing_documents": missing,
            "inconsistencies": mismatches,
            "is_complete": len(missing) == 0,
            "is_consistent": len(mismatches) == 0,
            "ready_to_apply": (
                len(missing) == 0
                and len(mismatches) == 0
            )
        }
    }


def save_dataset(filename, samples):

    path = OUTPUT_DIR / filename

    with open(path, "w", encoding="utf-8") as file:

        for sample in samples:
            file.write(
                json.dumps(sample, ensure_ascii=False) + "\n"
            )

    print(f"Saved {len(samples)} samples to {filename}")


# Generate separate datasets
train = [
    generate_sample(i, "train")
    for i in range(2400)
]

validation = [
    generate_sample(i, "validation")
    for i in range(2400, 2700)
]

test = [
    generate_sample(i, "test")
    for i in range(2700, 3000)
]


# Save datasets
save_dataset("train.jsonl", train)
save_dataset("validation.jsonl", validation)
save_dataset("test.jsonl", test)


print("\nDataset generation completed successfully!")
print(f"Total samples: {len(train) + len(validation) + len(test)}")