from pydantic import BaseModel, ConfigDict


class StrictModel(BaseModel):

    model_config = ConfigDict(
        strict=True,
        extra="forbid"
    )


class ExtractedDocument(StrictModel):

    document_id: str
    document_type: str
    extracted_name: str


class Inconsistency(StrictModel):

    document_id: str
    field: str
    expected: str
    found: str


class ApplicationReport(StrictModel):

    extracted_documents: list[ExtractedDocument]

    missing_documents: list[str]

    inconsistencies: list[Inconsistency]

    is_complete: bool

    is_consistent: bool

    ready_to_apply: bool