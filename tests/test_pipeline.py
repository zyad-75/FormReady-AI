import json

from ai_engine.pipeline import FormReadyPipeline


pipeline = FormReadyPipeline()

results = pipeline.search_internships(
    "AI Engineering Internship"
)

print("Search Results:")

for result in results:
    print(result["id"], result["title"])


report = pipeline.analyze(
    internship_id="INT001",

    applicant_name="Test Applicant",

    submitted_documents=[
        {
            "document_id": "DOC001",
            "text": (
                "Document: CV\n"
                "Full Name: Test Applicant"
            )
        },
        {
            "document_id": "DOC002",
            "text": (
                "Document: Academic Transcript\n"
                "Full Name: Different Applicant"
            )
        }
    ]
)


print("\nFinal Application Report:")

print(json.dumps(
    report,
    indent=2,
    ensure_ascii=False
))