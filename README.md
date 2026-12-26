🚀 Tips Hindawi Challenge (June–July) 2026
🏆 This repository is my official submission for the Tips Hindawi Challenge (June–July) 2026.

👤 Participant
Field	Value
Full Name	Zyad Nabil Kamal
Participant ID	450
Project Name	FormReady AI — AI-Powered Application Readiness Checker
GitHub Username	@zyad-75
LinkedIn	Zyad Nabil
Challenge Batch	June–July 2026
Training Program	Large Language Models (LLMs) Program
Organization	Edrak for Ai
📖 Project Overview
FormReady AI helps students and internship applicants review their application documents before submission. It identifies missing required documents and inconsistent applicant names, then generates a structured application readiness report.

The project combines a fine-tuned Qwen2.5-1.5B-Instruct model, Retrieval-Augmented Generation (RAG), multilingual semantic search, and deterministic validation rules. Rather than relying only on an LLM response, the system retrieves relevant application requirements, extracts document information, validates the structured output, and calculates the final readiness status.

For example, if an AI Engineering Internship requires a CV, an academic transcript, and an enrollment certificate, FormReady AI can identify an absent enrollment certificate or a different applicant name on the transcript.
Demo scope: The current knowledge base and test documents are synthetic. Use fictional documents only. FormReady AI checks document completeness and consistency; it does not authenticate documents, evaluate CV quality, verify eligibility, or predict admission.

System Architecture
```mermaid
flowchart TD
    A[User] --> B[Streamlit Interface]
    B --> C[FastAPI Backend]
    C --> D[Multilingual RAG Retriever]
    D --> E[(FAISS + Internship Knowledge Base)]
    C --> F[Document Text Preparation]
    E --> G[Application Analysis Pipeline]
    F --> G
    G --> H[Fine-Tuned Qwen Model]
    H --> I[Structured JSON Output Parser]
    I --> J[Deterministic Validation Rules]
    J --> K[Application Readiness Report]
    K --> B
```
✨ Features
- Multilingual RAG: Search internship opportunities in English or Arabic and retrieve the relevant application requirements.
- Document Processing: Backend support for TXT, PDF, PNG, and JPG, including OCR for scanned documents where supported.
- Fine-Tuned LLM: Extract document types and applicant names using a QLoRA-fine-tuned Qwen model.
- Missing Document Detection: Compare detected document types against required documents.
- Name Consistency Checking: Detect differences between the applicant's expected name and the names in submitted documents.
- Structured Output: Generate and validate machine-readable JSON reports with JSON Schema, LangChain, and Pydantic.
- Readiness Report: Display document completion percentage, missing documents, name mismatches, and application status.
- Interactive Demo: Streamlit interface with three built-in fictional test scenarios and JSON export.
- Flexible Architecture: Separate FastAPI backend and local model inference service, with a Next.js frontend developed for the earlier cloud-based workflow.
🛠️ Technologies Used
Category	Technologies
Programming Language	Python, TypeScript
Large Language Model	Qwen2.5-1.5B-Instruct
Fine-Tuning	QLoRA, LoRA, PEFT, Hugging Face Transformers
Quantization	4-bit NF4 with bitsandbytes (training)
RAG & Semantic Search	LangChain, FAISS, Sentence Transformers
Embedding Model	paraphrase-multilingual-MiniLM-L12-v2
Structured Output	LM Format Enforcer, JSON Schema, Pydantic, LangChain Output Parser
Document Extraction & OCR	pypdf, Tesseract OCR, Pillow
Backend	FastAPI, Uvicorn
Frontend	Streamlit, Next.js
Inference & Training	PyTorch, CUDA, Kaggle
Version Control	Git, GitHub
⚙️ Installation
The following instructions describe the local Streamlit + FastAPI setup on Windows using PowerShell.
1. Clone the Repository
git clone https://github.com/zyad-75/FormReady-AI.git
cd FormReady-AI
2. Create a Virtual Environment and Install Dependencies
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install streamlit transformers peft accelerate lm-format-enforcer
Install a compatible PyTorch build with CUDA support for GPU inference. Install Tesseract OCR separately if using image-document extraction.
python -c "import torch; print(torch.cuda.is_available())"
3. Prepare the Knowledge Base and Model
python scripts/prepare_knowledge_base.py
Place the trained LoRA adapter in models/formready_lora_adapter/, including adapter_config.json, adapter_model.safetensors, and the associated tokenizer/prompt files if supplied. The trained model weights are stored separately and are not included in the Git repository. Access to the original adapter or an adapter reproduced using the training workflow is required for fine-tuned inference.

Create a private .env file in the repository root:
MODEL_API_URL=http://127.0.0.1:8001
FORMREADY_API_KEY=REPLACE_WITH_YOUR_PRIVATE_RANDOM_KEY
FORMREADY_DEVICE=cuda
FORMREADY_ADAPTER_PATH=models/formready_lora_adapter
Use the same private API key in the model service and client. Never commit actual credentials or a private .env file.
4. Start the Local Model Service — Terminal 1
python local_model_service.py
Wait until local inference is ready at http://127.0.0.1:8001.
5. Start the Backend — Terminal 2
Open another terminal in the project root and activate the virtual environment.
.\venv\Scripts\Activate.ps1
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
API documentation: http://127.0.0.1:8000/docs
6. Start the Streamlit UI — Terminal 3
.\venv\Scripts\Activate.ps1
python -m streamlit run streamlit_app.py --server.address 127.0.0.1 --server.port 8501 --theme.base light --theme.primaryColor "#087c75"
Open http://localhost:8501 and keep all three services running.
🚀 Usage
1. Open the Streamlit application.
2. Search for an internship opportunity in English or Arabic.
3. Select the opportunity to view its required documents.
4. Enter a fictional applicant name and provide document text, or load a built-in demo.
5. Review the document text and confirm that the inputs are fictional.
6. Click Analyze application.
7. Review the application report and export the JSON result if needed.
The public-facing demo is designed for fictional text inputs. Document uploads in the local Streamlit interface are disabled by default.
Backend API
Method	Endpoint	Purpose
GET	/health	Check backend and model connectivity
GET	/internships/search	Retrieve relevant opportunities
GET	/internships/{id}	Get internship requirements
POST	/documents/extract	Extract document text
POST	/analyze	Analyze application documents
📸 Demo
Example: Missing Document and Name Mismatch
The selected AI Engineering Internship requires a CV, an academic transcript, and an enrollment certificate.
Required Document	Submitted Name	Status
CV	Test Applicant	✅ Present
Academic Transcript	Different Applicant	⚠️ Name mismatch
Enrollment Certificate	—	❌ Missing
Application Report
Metric	Result
Document Completion	66.67%
Missing Documents	Enrollment Certificate
Name Inconsistency	Academic Transcript
Ready to Apply	False
Status	Review needed
Built-in Demo Scenarios
Scenario	Expected Completion	Expected Status
Missing document + different name	66.67%	Review needed
All documents + different name	100%	Review needed
All documents + matching names	100%	Checks complete
<!-- Add your actual application screenshots or a recorded demo here after uploading them to the repository. Example:
![FormReady AI interface](assets/screenshots/interface.png)
![Application readiness report](assets/screenshots/report.png)
-->Demo access: The interactive application can be run locally using the installation instructions above. A continuously available public model-serving endpoint is not currently provided.
📈 Results
Dataset
A synthetic dataset of 3,000 application scenarios was prepared for fine-tuning and evaluation.
Split	Number of Samples
Training	2,400
Validation	300
Test	300
Total	3,000
Base Model vs. Fine-Tuned Model
Historical Kaggle evaluation on 30 held-out synthetic test samples:
Metric	Base Qwen	Fine-Tuned Qwen
Strict JSON Validity	0.00%	100.00%
Schema Validity After Normalization	93.33%	100.00%
Missing Document Accuracy	46.67%	100.00%
Readiness Accuracy	83.33%	100.00%
Name Inconsistency Accuracy	56.67%	100.00%
Document Extraction F1	70.83%	100.00%
Average Generation Time	10.29 s	14.94 s
Fine-tuning substantially improved structured output reliability and application-specific extraction in this experiment, with a trade-off in generation latency. The QLoRA workflow used 4-bit NF4 quantization and trained a separate LoRA adapter for one epoch.

The reported metrics reflect a small synthetic evaluation subset, not performance on real-world documents. Further evaluation is needed before production use.
🔮 Future Improvements
- Expand the knowledge base with verified, up-to-date internship and job requirements.
- Add CV section analysis and job-description skill matching.
- Improve OCR and multilingual document extraction.
- Detect duplicate or incorrectly classified documents.
- Evaluate the model on larger and more diverse datasets.
- Publish a reproducible trained model artifact and deploy an independently hosted public demo.
- Improve privacy protections and handling of real application documents before production use.
📚 About the Challenge
This project was developed as part of the Tips Hindawi Challenge (June–July) 2026.

Tips Hindawi is the internships department of Edrak for Ai, and the challenge encourages participants to build real-world projects, apply practical skills, and showcase their work through GitHub.

For more information about the challenge, training programs, and upcoming batches, visit the official Tips Hindawi website.
📄 License
This project is shared for educational and portfolio purposes.
