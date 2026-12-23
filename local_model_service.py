"""Run the already-trained FormReady Qwen LoRA adapter on this computer.

Implements the original Kaggle Model API contract: GET /health and authenticated
POST /predict. The service is bound only to 127.0.0.1:8001. No GPU cloud calls,
no training, and no model API credentials in source code.
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from getpass import getpass
from pathlib import Path
import json
import os
import secrets
import threading

import torch
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request
from huggingface_hub import get_token, snapshot_download
from lmformatenforcer import JsonSchemaParser
from lmformatenforcer.integrations.transformers import (
    build_transformers_prefix_allowed_tokens_fn,
    build_token_enforcer_tokenizer_data,
)
from peft import PeftModel
from pydantic import BaseModel, Field, ValidationError
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

from ai_engine.validation.schemas import ApplicationReport

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env", override=False)
BASE_MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
ADAPTER_REPO = "zyadnabil/formready-qwen-lora"
MODEL_DIR = ROOT / "models"
MAX_PROMPT_TOKENS = 8192
MAX_NEW_TOKENS = 768

DEFAULT_SYSTEM_PROMPT = """You are an application document analysis assistant.

Return only valid JSON with these keys:

extracted_documents,
missing_documents,
inconsistencies,
is_complete,
is_consistent,
ready_to_apply.

extracted_documents must contain document_id,
document_type and extracted_name.

inconsistencies must contain document_id,
field, expected and found.

Use arrays for document lists.
Use booleans for status fields.
Do not include Markdown or explanations."""


def verify_adapter(path: Path) -> Path:
    path = path.resolve()
    cfg = path / "adapter_config.json"
    if not cfg.is_file() or not (path / "adapter_model.safetensors").is_file():
        raise RuntimeError("Adapter files missing. Expected adapter_config.json and adapter_model.safetensors.")
    config = json.loads(cfg.read_text(encoding="utf-8"))
    if config.get("base_model_name_or_path") != BASE_MODEL:
        raise RuntimeError(f"The selected adapter does not match {BASE_MODEL}.")
    return path


def resolve_adapter() -> Path:
    explicit = os.environ.get("FORMREADY_ADAPTER_PATH", "").strip()
    if explicit:
        return verify_adapter(Path(explicit))

    # Reuse a local adapter if one was already downloaded from Kaggle.
    matches = []
    if MODEL_DIR.exists():
        for config in MODEL_DIR.rglob("adapter_config.json"):
            try:
                matches.append(verify_adapter(config.parent))
            except (RuntimeError, ValueError, OSError):
                continue
    matches = sorted(set(matches))
    if len(matches) == 1:
        print("Using existing trained adapter:", matches[0], flush=True)
        return matches[0]
    if len(matches) > 1:
        raise RuntimeError(
            "Multiple trained adapters were found. Set FORMREADY_ADAPTER_PATH "
            "to the directory containing the correct adapter_config.json."
        )

    # If the private adapter is not on disk, download it once. Do not transmit
    # the credential to the model endpoint, display it, or save it in source.
    token = os.environ.get("FORMREADY_HF_READ_TOKEN") or get_token()
    if not token:
        token = getpass("Hugging Face READ token for your private adapter (hidden): ").strip()
    if not token:
        raise RuntimeError("A read token is required to download the private adapter.")
    print("Downloading your trained adapter from Hugging Face...", flush=True)
    path = snapshot_download(
        repo_id=ADAPTER_REPO,
        token=token,
        local_dir=MODEL_DIR / "formready_lora_adapter",
        allow_patterns=[
            "adapter_config.json", "adapter_model.safetensors",
            "tokenizer.json", "tokenizer_config.json", "chat_template.jinja",
            "special_tokens_map.json", "added_tokens.json",
            "vocab.json", "merges.txt", "system_prompt.txt",
        ],
    )
    return verify_adapter(Path(path))


class LocalModel:
    def __init__(self):
        adapter = resolve_adapter()
        prompt_file = adapter / "system_prompt.txt"
        self.system_prompt = (
            prompt_file.read_text(encoding="utf-8").strip()
            if prompt_file.is_file() else DEFAULT_SYSTEM_PROMPT
        )

        requested = os.environ.get("FORMREADY_DEVICE", "auto").strip().lower()
        if requested not in {"auto", "cpu", "cuda"}:
            raise RuntimeError("FORMREADY_DEVICE must be auto, cpu, or cuda.")
        if requested == "cuda" and not torch.cuda.is_available():
            raise RuntimeError("CUDA is not available in the installed PyTorch build.")
        use_cuda = requested != "cpu" and torch.cuda.is_available()
        self.device = "cuda:0" if use_cuda else "cpu"

        if (adapter / "tokenizer_config.json").is_file() and (adapter / "tokenizer.json").is_file():
            self.tokenizer = AutoTokenizer.from_pretrained(str(adapter), trust_remote_code=False)
        else:
            self.tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, token=False, trust_remote_code=False)

        kwargs = {"low_cpu_mem_usage": True, "trust_remote_code": False, "token": False}
        if use_cuda:
            gpu_name = torch.cuda.get_device_name(0)
            free_bytes, total_bytes = torch.cuda.mem_get_info(0)
            print(f"GPU: {gpu_name} | free VRAM: {free_bytes / 2**30:.2f} GiB", flush=True)
            if not torch.cuda.is_bf16_supported():
                raise RuntimeError(
                    "BF16 is unavailable on this GPU/PyTorch build. "
                    "Check CUDA support, or use FORMREADY_DEVICE=cpu."
                )
            # For small GPUs use the same NF4 quantization as training,
            # with BF16 compute to avoid FP16 overflow.
            if free_bytes < 6 * 2**30:
                try:
                    import bitsandbytes  # noqa: F401
                except ImportError as exc:
                    raise RuntimeError(
                        "Small CUDA GPU detected. Install bitsandbytes in this environment, "
                        "or set FORMREADY_DEVICE=cpu."
                    ) from exc
                kwargs["quantization_config"] = BitsAndBytesConfig(
                    load_in_4bit=True,
                    bnb_4bit_quant_type="nf4",
                    bnb_4bit_compute_dtype=torch.bfloat16,
                    bnb_4bit_use_double_quant=True,
                )
                kwargs["device_map"] = {"": 0}
                self.precision = "NF4 4-bit (BF16 compute)"
            else:
                kwargs["dtype"] = torch.bfloat16
                kwargs["device_map"] = {"": 0}
                self.precision = "BF16"
        else:
            # FP32 on CPU favors broad compatibility. It needs substantial RAM
            # and is slower than GPU generation; avoid presenting it as fast GPU.
            kwargs["dtype"] = torch.float32
            kwargs["device_map"] = {"": "cpu"}
            self.precision = "FP32"
            print("CUDA unavailable or CPU selected; loading model on CPU.", flush=True)

        print(f"Loading {BASE_MODEL} ({self.precision})...", flush=True)
        base = AutoModelForCausalLM.from_pretrained(
            BASE_MODEL,
            use_kernels=False,
            attn_implementation="sdpa",
            **kwargs,
        )
        self.model = PeftModel.from_pretrained(base, str(adapter), is_trainable=False)
        self.model.eval()
        self.model.config.use_cache = True
        self.tokenizer_data = build_token_enforcer_tokenizer_data(self.tokenizer)
        self.schema = ApplicationReport.model_json_schema()
        self.lock = threading.Lock()
        print("Fine-tuned adapter loaded. No training performed.", flush=True)
        print(f"Local inference ready: {self.device}, {self.precision}", flush=True)

    def predict(self, instruction: str, input_data: dict) -> str:
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": instruction + "\n" + json.dumps(input_data, ensure_ascii=False)},
        ]
        prompt = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True,
        )
        inputs = self.tokenizer(prompt, return_tensors="pt", add_special_tokens=False)
        if inputs["input_ids"].shape[1] > MAX_PROMPT_TOKENS:
            raise ValueError("Input is too long")
        inputs = inputs.to(self.device)
        # Restrict generation to the existing Pydantic JSON schema. Never
        # substitute a canned demo response or manufacture missing data.
        constraint = build_transformers_prefix_allowed_tokens_fn(
            self.tokenizer_data, JsonSchemaParser(self.schema),
        )
        pad_id = self.tokenizer.pad_token_id
        if pad_id is None:
            pad_id = self.tokenizer.eos_token_id

        with torch.inference_mode():
            # Diagnose numerical instability before constrained generation.
            # Keep only the last position's logits to avoid a large allocation.
            logits = self.model(
                **inputs, use_cache=False, logits_to_keep=1
            ).logits
            finite = bool(torch.isfinite(logits).all().item())
            del logits
            print(f"Pre-generation logits finite: {finite}", flush=True)
            if not finite:
                raise RuntimeError("Non-finite model logits")

            outputs = self.model.generate(
                **inputs, do_sample=False, max_new_tokens=MAX_NEW_TOKENS,
                prefix_allowed_tokens_fn=constraint,
                pad_token_id=pad_id,
            )
        response = self.tokenizer.decode(
            outputs[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True,
        )
        # Return a complete validated JSON report as text, matching the
        # original ModelClient contract.
        report = ApplicationReport.model_validate_json(response)
        return report.model_dump_json()


class PredictionRequest(BaseModel):
    instruction: str = Field(min_length=1, max_length=1200)
    input: dict


@asynccontextmanager
async def lifespan(app: FastAPI):
    api_key = os.environ.get("FORMREADY_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "FORMREADY_API_KEY is missing from the project's .env. "
            "Set the same private key used by the existing ModelClient."
        )
    app.state.api_key = api_key
    app.state.model = LocalModel()
    yield


app = FastAPI(title="FormReady Local Model API", version="1.0", lifespan=lifespan)


@app.get("/health")
def health(request: Request):
    model = request.app.state.model
    return {
        "status": "healthy",
        "model": "FormReady AI Qwen Fine-Tuned",
        "hosting": "Local computer",
        "device": model.device,
        "precision": model.precision,
    }


@app.post("/predict")
def predict(payload: PredictionRequest, request: Request, x_api_key: str = Header(default="")):
    if not secrets.compare_digest(x_api_key.encode(), request.app.state.api_key.encode()):
        raise HTTPException(status_code=401, detail="Invalid API key")
    if len(payload.model_dump_json()) > 16000:
        raise HTTPException(status_code=413, detail="Input too large")
    model: LocalModel = request.app.state.model
    if not model.lock.acquire(blocking=False):
        raise HTTPException(status_code=503, detail="Model busy")
    try:
        print("Starting local model generation...", flush=True)
        response = model.predict(payload.instruction, payload.input)
        print("Local model generation and schema validation complete.", flush=True)
        return {"response": response}
    except (ValueError, ValidationError):
        print("Local model returned invalid or incomplete structured output.", flush=True)
        raise HTTPException(status_code=422, detail="Model could not validate the application report") from None
    except Exception as exc:
        # Only exception type; do not log inputs, tokens or private documents.
        print("Local inference failed:", type(exc).__name__, flush=True)
        raise HTTPException(status_code=500, detail="Local model inference failed") from None
    finally:
        model.lock.release()


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001, log_level="info")
