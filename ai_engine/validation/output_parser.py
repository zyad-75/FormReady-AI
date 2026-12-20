import json
import re

from langchain_core.output_parsers import (
    PydanticOutputParser
)

from ai_engine.validation.schemas import (
    ApplicationReport
)


parser = PydanticOutputParser(
    pydantic_object=ApplicationReport
)


def parse_application_report(response: str):

    response = response.strip()

    # Remove enclosing Markdown code block
    match = re.fullmatch(
        r"```(?:json)?\s*(.*?)\s*```",
        response,
        flags=re.DOTALL | re.IGNORECASE
    )

    if match:
        response = match.group(1).strip()

    # Reject malformed JSON before parsing
    payload = json.loads(response)

    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object")

    report = parser.parse(
        json.dumps(
            payload,
            ensure_ascii=False,
            allow_nan=False
        )
    )

    return report


if __name__ == "__main__":

    sample_response = """
    {
        "extracted_documents": [
            {
                "document_id": "DOC001",
                "document_type": "CV",
                "extracted_name": "Test Applicant"
            }
        ],
        "missing_documents": [
            "Academic Transcript"
        ],
        "inconsistencies": [],
        "is_complete": false,
        "is_consistent": true,
        "ready_to_apply": false
    }
    """

    result = parse_application_report(
        sample_response
    )

    print(result.model_dump_json(indent=2))

    print("Structured output validated successfully!")