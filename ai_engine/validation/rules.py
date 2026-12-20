import unicodedata

from ai_engine.validation.schemas import (
    ApplicationReport,
    Inconsistency
)


def normalize(value):

    value = unicodedata.normalize("NFKC", value)

    return " ".join(value.split()).casefold()


def validate_report(
    report,
    required_documents,
    applicant_name,
    submitted_documents
):

    expected_ids = [
        doc["document_id"]
        for doc in submitted_documents
    ]

    extracted_ids = [
        doc.document_id
        for doc in report.extracted_documents
    ]

    # Ensure all submitted documents were analyzed
    if (
        len(extracted_ids) != len(expected_ids)
        or len(set(extracted_ids)) != len(extracted_ids)
        or set(extracted_ids) != set(expected_ids)
    ):
        raise ValueError(
            "Document extraction is incomplete"
        )

    detected_types = {
        normalize(doc.document_type)
        for doc in report.extracted_documents
    }

    missing_documents = [
        doc for doc in required_documents
        if normalize(doc) not in detected_types
    ]

    inconsistencies = []

    for doc in report.extracted_documents:

        if normalize(doc.extracted_name) != normalize(
            applicant_name
        ):

            inconsistencies.append(
                Inconsistency(
                    document_id=doc.document_id,
                    field="name",
                    expected=applicant_name,
                    found=doc.extracted_name
                )
            )

    is_complete = len(missing_documents) == 0

    is_consistent = len(inconsistencies) == 0

    return ApplicationReport(
        extracted_documents=report.extracted_documents,
        missing_documents=missing_documents,
        inconsistencies=inconsistencies,
        is_complete=is_complete,
        is_consistent=is_consistent,
        ready_to_apply=is_complete and is_consistent
    )