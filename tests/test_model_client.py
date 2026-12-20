from ai_engine.model_client import ModelClient

from ai_engine.validation.output_parser import (
    parse_application_report
)


client = ModelClient()

print("Health Check:")

print(client.health_check())


instruction = """
Analyze the submitted application documents.
Extract document types and applicant names,
identify missing documents and name inconsistencies.
Return structured JSON.
"""


input_data = {
    "internship": "AI Engineering Internship",

    "applicant_name": "Test Applicant",

    "required_documents": [
        "CV",
        "Academic Transcript",
        "Enrollment Certificate"
    ],

    "submitted_documents": [
        {
            "document_id": "DOC001",
            "text": (
                "Document: CV\n"
                "Full Name: Test Applicant"
            )
        }
    ]
}


print("\nSending request to Kaggle Model...")

response = client.predict(
    instruction,
    input_data
)

report = parse_application_report(response)

print("\nFinal Report:")

print(report.model_dump_json(indent=2))