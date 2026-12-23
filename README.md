FormReady AI

Be ready before you apply.

FormReady AI is an AI-powered internship application readiness checker that helps applicants identify missing documents and inconsistent names before submitting an application. It combines a fine-tuned Qwen language model, multilingual retrieval, structured output validation, and a FastAPI backend.

Developed as an AI engineering internship project, FormReady AI demonstrates an end-to-end workflow from dataset generation and model fine-tuning to evaluation and application deployment.

The problem

Applicants can submit incomplete application packages or overlook differences in personal details across documents. Manually checking every document against a list of requirements takes time and can lead to avoidable mistakes.

FormReady AI retrieves the requirements for a selected opportunity, analyzes the submitted document text, and produces a structured report explaining what needs attention.

This is a research and portfolio demo. The internship postings and sample documents are synthetic. Use fictional documents only. The application does not authenticate documents, verify eligibility, predict acceptance, or guarantee admission.

Features

English and Arabic semantic search for internship opportunities.

Retrieval of the relevant document requirements from a knowledge base.

Document text extraction from TXT, PDF, PNG and JPG, including OCR for scanned documents where supported.

AI-based extraction of document types and applicant names.

Identification of missing required documents and name inconsistencies.

Schema-validated JSON reports and deterministic consistency checks.

Document completion percentage and a clear readiness status.

JSON report export.

Interactive Streamlit demo with three sample scenarios.

Next.js frontend for the original web-based demo.

Local GPU inference through a separate FastAPI model service.

The local Streamlit demo defaults to fictional text inputs. File uploads are disabled by default.

System architecture

flowchart TD
    U[Applicant / demo user] --> UI[Streamlit workspace]
    UI --> API[FastAPI application backend]
    API --> RAG[Multilingual RAG retrieval]
    RAG --> KB[(Synthetic internship knowledge base)]
    RAG --> FAISS[FAISS vector search]
    API --> OCR[Document text extraction and OCR]
    API --> PROMPT[Application analysis pipeline]
    RAG --> PROMPT
    OCR --> PROMPT
    PROMPT --> MODEL[Local Qwen inference service]
    MODEL --> LORA[Fine-tuned LoRA adapter]
    MODEL --> PARSE[Structured output parsing]
    PARSE --> RULES[Deterministic validation rules]
    RULES --> REPORT[Application readiness report]
    REPORT --> UI

The Next.js frontend was built for the cloud-hosted version of the project. The local Streamlit client communicates with the FastAPI backend on port 8000; the backend calls the local model service on port 8001.

How it works

Retrieve requirements: LangChain-compatible multilingual embeddings and FAISS retrieve relevant opportunities from the knowledge base.

Prepare documents: Extract and review document text before analysis.

Generate structured output: The fine-tuned language model extracts document types and applicant names. Schema-constrained generation helps produce valid JSON.

Validate results: Pydantic and LangChain output parsing check the response structure. Deterministic rules recompute missing documents, name inconsistencies and readiness from the extracted data, and reject incomplete document-ID coverage.

Present the report: The interface displays document completion, missing requirements, inconsistencies, and extracted details.

Technology stack

Component

Technology

Base model

Qwen2.5-1.5B-Instruct

Fine-tuning

QLoRA, PEFT/LoRA, Hugging Face Transformers

Training environment

Kaggle GPU notebooks

Training quantization

4-bit NF4 with bitsandbytes

Semantic retrieval

LangChain, Sentence Transformers, FAISS

Embedding model

paraphrase-multilingual-MiniLM-L12-v2

Structured generation

LM Format Enforcer, JSON Schema

Output parsing

LangChain PydanticOutputParser, Pydantic

Document processing

pypdf, Tesseract OCR, Pillow

Backend

Python, FastAPI, Uvicorn

Local inference

PyTorch, Transformers, PEFT

Interfaces

Streamlit; Next.js / TypeScript

Version control

Git, GitHub

Dataset and fine-tuning

The training data consists of synthetic internship application scenarios covering complete and incomplete submissions, matching and inconsistent applicant names, and different combinations of document types.

Split

Samples

Training

2,400

Validation

300

Test

300

Total

3,000

The training workflow uses Qwen2.5-1.5B-Instruct with parameter-efficient QLoRA fine-tuning. The experiment uses NF4 4-bit base-model quantization and LoRA adapters (rank 16, alpha 32, dropout 0.05). Training runs for one epoch. The adapter is saved separately from the base-model weights.

The project separates model training, inference, evaluation, and application logic so that the model can be reused without retraining every time the application starts.

Model evaluation

Historical Kaggle experiment comparing the base model and fine-tuned model on 30 held-out synthetic test samples:

Metric

Base model

Fine-tuned model

Strict JSON validity

0.00%

100.00%

Schema validity after normalization

93.33%

100.00%

Missing document accuracy

46.67%

100.00%

Readiness accuracy

83.33%

100.00%

Name inconsistency accuracy

56.67%

100.00%

Document extraction F1

70.83%

100.00%

Average generation time

10.29 s

14.94 s

Fine-tuning improved structured output reliability and task-specific extraction in this experiment, with higher average generation latency. These are historical results from a small synthetic evaluation subset, not a production benchmark or evidence of 100% accuracy on real application documents. Local inference performance depends on hardware and configuration.

Demo use case

Select AI Engineering Internship, which requires a CV, an academic transcript, and an enrollment certificate.

Submitted document

Extracted applicant name

CV

Test Applicant

Academic Transcript

Different Applicant

Expected result:

Document completion: 66.67% (2 of 3 required documents)

Missing document: Enrollment Certificate

Name inconsistency: Academic Transcript

Application status: Review needed

Example structured output:

{
  "extracted_documents": [
    {
      "document_id": "DOC001",
      "document_type": "CV",
      "extracted_name": "Test Applicant"
    },
    {
      "document_id": "DOC002",
      "document_type": "Academic Transcript",
      "extracted_name": "Different Applicant"
    }
  ],
  "missing_documents": ["Enrollment Certificate"],
  "inconsistencies": [
    {
      "document_id": "DOC002",
      "field": "name",
      "expected": "Test Applicant",
      "found": "Different Applicant"
    }
  ],
  "is_complete": false,
  "is_consistent": false,
  "ready_to_apply": false
}

The demo also supports all required documents with a mismatched name, and all required documents with matching names.

Repository structure

FormReady-AI/
├── ai_engine/
│   ├── extraction/          # Document reading and OCR
│   ├── rag/                 # Semantic retrieval
│   ├── validation/          # Schemas, output parser and rules
│   ├── model_client.py      # Model service client
│   └── pipeline.py         # Application analysis orchestration
├── backend/                 # FastAPI application and request schemas
├── data/                    # Synthetic knowledge base and training data
├── frontend/                # Next.js frontend
├── models/                  # Local model artifacts (weights not tracked)
├── notebooks/               # Kaggle training and inference experiments
├── results/                 # Evaluation outputs
├── scripts/                 # Dataset preparation and model evaluation
├── tests/                   # Model client and pipeline tests
├── local_model_service.py   # Local model inference API
├── streamlit_app.py         # Local interactive demo
├── requirements.txt
├── .gitignore
└── README.md

Large model weights, virtual environments, generated frontend builds, and credentials are kept outside version control. Data and notebook directories should contain only reviewed, shareable synthetic material.

Run locally

Prerequisites

Git and Python with a compatible virtual environment.

A compatible PyTorch installation. CUDA is recommended for local inference; see the official PyTorch installation guide.

The trained FormReady LoRA adapter, including adapter_config.json and adapter_model.safetensors (and its tokenizer/prompt files if supplied).

Tesseract installed and available to the document extraction code if OCR is needed.

Internet access for the initial download of base-model and embedding weights.

The trained adapter is stored separately. Access to any private model repository must be authorized. If the original adapter is unavailable, use the training notebook and synthetic dataset workflow to regenerate an adapter. A fresh Git clone alone does not include the trained weights.

1. Clone and prepare the environment

git clone https://github.com/zyad-75/FormReady-AI.git
cd FormReady-AI
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install streamlit transformers peft accelerate lm-format-enforcer

Install the CUDA-compatible PyTorch build appropriate to your system if necessary, and verify GPU availability:

python -c "import torch; print(torch.cuda.is_available())"

If using the optional 4-bit local inference mode, install a compatible bitsandbytes build. Use the dependency versions from the working environment or training notebook if resolution or CUDA compatibility issues occur.

2. Prepare the knowledge base and model

python scripts/prepare_knowledge_base.py

Place the trained adapter in a local directory, for example:

models/formready_lora_adapter/
├── adapter_config.json
├── adapter_model.safetensors
└── ... tokenizer and prompt files

Create a private .env file in the project root. Example configuration (replace the placeholder with your own private random key):

MODEL_API_URL=http://127.0.0.1:8001
FORMREADY_API_KEY=REPLACE_WITH_YOUR_PRIVATE_RANDOM_KEY
FORMREADY_DEVICE=cuda
FORMREADY_ADAPTER_PATH=models/formready_lora_adapter

The model service and client must use the same API key. Do not commit the actual .env file or any access token.

3. Start the model service

In a terminal with the activated environment, from the repository root:

python local_model_service.py

Wait until the service finishes loading the model and reports that local inference is ready. It listens on 127.0.0.1:8001.

4. Start the FastAPI backend

Open a second terminal in the repository root and activate the same environment:

python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

Swagger documentation: http://127.0.0.1:8000/docs

5. Start Streamlit

Open a third terminal in the repository root and activate the environment:

python -m streamlit run streamlit_app.py --server.address 127.0.0.1 --server.port 8501 --theme.base light --theme.primaryColor "#087c75"

Open http://127.0.0.1:8501, choose a demo scenario, load the fictional documents, confirm the text review, and select Analyze application.

Keep all three services running while testing.

Health checks

Invoke-RestMethod http://127.0.0.1:8001/health
Invoke-RestMethod http://127.0.0.1:8000/health

Backend API

Method

Endpoint

Purpose

GET

/health

Backend and model connectivity

GET

/internships/search?q=...

Semantic internship search

GET

/internships/{id}

Opportunity requirements

POST

/documents/extract

Extract document text

POST

/analyze

Produce an application readiness report

The separate model service provides GET /health and an authenticated POST /predict endpoint.

Reproduce the experiments

The scripts/ and notebooks/ directories contain the dataset preparation, validation, fine-tuning and evaluation workflows. Generate the synthetic data with the dataset generation script and use the notebook to train the adapter. Evaluate against held-out test data rather than training examples.

The application can be tested with the three fictional scenarios, and the API endpoints can be inspected using Swagger UI.

Deployment and limitations

The project has been implemented with a Next.js web interface and cloud model-serving experiments, as well as a locally hosted Streamlit/FastAPI workflow. Local GPU inference avoids dependence on remote inference quotas.

A continuously available public demo is not currently guaranteed. A local tunnel only works while the host computer, model service, backend, Streamlit application and tunnel are running. A GitHub source repository is not itself a running model server.

The knowledge base contains three synthetic internship opportunities. The model's behavior on real, noisy, multilingual, or previously unseen documents requires further evaluation. Name comparisons do not establish a person's identity. This demo should not receive real personal documents.

Potential next steps include expanding the knowledge base with verified postings, evaluating on a larger and more diverse held-out dataset, publishing a reproducible model artifact, and setting up persistent hosted inference.

Author

Zyad — AI Engineering Internship Project

GitHub: zyad-75
