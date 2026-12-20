import json

from ai_engine.model_client import ModelClient

from ai_engine.rag.retriever import (
    FormReadyRetriever,
    KB_PATH
)

from ai_engine.validation.output_parser import (
    parse_application_report
)

from ai_engine.validation.rules import (
    validate_report
)


class FormReadyPipeline:

    def __init__(self):

        self.retriever = FormReadyRetriever()

        self.model_client = ModelClient()

        with open(
            KB_PATH,
            "r",
            encoding="utf-8"
        ) as file:

            self.knowledge_base = json.load(file)

    def search_internships(self, query):

        results = self.retriever.search(
            query,
            k=3
        )

        return [
            {
                "id": doc.metadata["id"],
                "title": doc.metadata["title"],
                "content": doc.page_content,
                "source_type": doc.metadata["source_type"]
            }
            for doc in results
        ]

    def get_internship(self, internship_id):

        for record in self.knowledge_base:

            if record["id"] == internship_id:
                return record

        raise ValueError("Internship not found")

    def analyze(
        self,
        internship_id,
        applicant_name,
        submitted_documents
    ):

        internship = self.get_internship(
            internship_id
        )

        required_documents = internship[
            "required_documents"
        ]

        instruction = (
            "Analyze the submitted application documents. "
            "Extract document types and applicant names, "
            "identify missing documents and name inconsistencies. "
            "Return structured JSON."
        )

        input_data = {
            "internship": internship["title"],
            "applicant_name": applicant_name,
            "required_documents": required_documents,
            "submitted_documents": submitted_documents
        }

        raw_response = self.model_client.predict(
            instruction,
            input_data
        )

        parsed_report = parse_application_report(
            raw_response
        )

        final_report = validate_report(
            parsed_report,
            required_documents,
            applicant_name,
            submitted_documents
        )

        readiness_score = (
            (
                len(required_documents)
                - len(final_report.missing_documents)
            )
            / len(required_documents)
            * 100
            if required_documents else None
        )

        return {
            "internship": internship["title"],
            "source_type": internship["source_type"],
            "source_url": internship["source_url"],
            "document_completion_score": (
                round(readiness_score, 2)
                if readiness_score is not None
                else None
            ),
            "report": final_report.model_dump()
        }