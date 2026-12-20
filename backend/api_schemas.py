from pydantic import BaseModel, Field, model_validator


class SubmittedDocument(BaseModel):

    document_id: str = Field(
        min_length=1,
        max_length=50
    )

    text: str = Field(
        min_length=1,
        max_length=1500
    )


class AnalyzeRequest(BaseModel):

    internship_id: str

    applicant_name: str = Field(
        min_length=1,
        max_length=120
    )

    submitted_documents: list[SubmittedDocument] = Field(
        max_length=5
    )

    @model_validator(mode="after")
    def validate_document_ids(self):

        ids = [
            doc.document_id
            for doc in self.submitted_documents
        ]

        if len(ids) != len(set(ids)):
            raise ValueError(
                "Duplicate document IDs"
            )

        return self