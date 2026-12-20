from contextlib import asynccontextmanager

import requests
from fastapi import UploadFile, File

from pypdf.errors import PdfReadError

from ai_engine.extraction.document_reader import (
    DocumentReader
)
from fastapi import (
    FastAPI,
    HTTPException,
    Request,
    Query
)

from fastapi.middleware.cors import CORSMiddleware

from langchain_core.exceptions import (
    OutputParserException
)

from ai_engine.pipeline import FormReadyPipeline

from backend.api_schemas import AnalyzeRequest


@asynccontextmanager
async def lifespan(app: FastAPI):

    app.state.pipeline = FormReadyPipeline()

    print("FormReady AI Pipeline initialized!")

    yield


app = FastAPI(
    title="FormReady AI",
    description="AI-Powered Application Readiness API",
    version="1.0.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000"
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"]
)


@app.get("/")
def root():

    return {
        "project": "FormReady AI",
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/health")
def health(request: Request):

    try:

        model_status = (
            request.app.state.pipeline
            .model_client.health_check()
        )

        return {
            "backend": "healthy",
            "model": model_status
        }

    except requests.RequestException as exc:
        print("HEALTH CHECK ERROR:", type(exc).__name__, str(exc), flush=True)

        raise HTTPException(
            status_code=503,
            detail="Model service unavailable"
        )


@app.get("/internships/search")
def search_internships(
    request: Request,
    q: str = Query(min_length=2, max_length=200)
):

    return {
        "results": (
            request.app.state.pipeline
            .search_internships(q)
        )
    }


@app.get("/internships/{internship_id}")
def get_internship(
    internship_id: str,
    request: Request
):

    try:

        return (
            request.app.state.pipeline
            .get_internship(internship_id)
        )

    except ValueError:

        raise HTTPException(
            status_code=404,
            detail="Internship not found"
        )


@app.post("/analyze")
def analyze_application(
    data: AnalyzeRequest,
    request: Request
):

    pipeline = request.app.state.pipeline

    try:

        pipeline.get_internship(data.internship_id)

    except ValueError:

        raise HTTPException(
            status_code=404,
            detail="Internship not found"
        )

    try:

        return pipeline.analyze(
            internship_id=data.internship_id,
            applicant_name=data.applicant_name,
            submitted_documents=[
                doc.model_dump()
                for doc in data.submitted_documents
            ]
        )

    except (
        requests.RequestException,
        OutputParserException,
        ValueError
    ):

        raise HTTPException(
            status_code=502,
            detail="Document analysis failed. Please retry."
        )
    
@app.post("/documents/extract")
def extract_document(
    file: UploadFile = File(...)
):

    max_size = 5 * 1024 * 1024

    try:

        content = file.file.read(max_size + 1)

        if len(content) > max_size:

            raise HTTPException(
                status_code=413,
                detail="Maximum file size is 5 MB"
            )

        reader = DocumentReader()

        return reader.extract(
            filename=file.filename or "",
            content=content
        )

    except (
        ValueError,
        UnicodeDecodeError,
        PdfReadError
    ) as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    finally:

        file.file.close()