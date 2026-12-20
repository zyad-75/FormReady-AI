"""Score paired Kaggle model predictions without making API requests.

From the FormReady-AI root:
    python -m scripts.compare_models
"""
import hashlib
import json
import math
import random
from datetime import datetime, timezone
from pathlib import Path

from scripts.evaluate_model import score, summarize

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "fine_tuning" / "test.jsonl"
PREDICTIONS = ROOT / "results" / "formready_model_comparison.jsonl"


def read_jsonl(path):
    with path.open(encoding="utf-8-sig") as f:
        return [json.loads(line) for line in f if line.strip()]


def compare(samples, records, dataset_hash):
    expected_indices = random.Random(42).sample(range(len(samples)), 30)
    if [row["sample_index"] for row in records] != expected_indices:
        raise ValueError("Expected exactly the 30 paired samples selected with seed 42")
    if any(row["dataset_sha256"] != dataset_hash for row in records):
        raise ValueError("Test dataset hash differs from the file used on Kaggle")

    results = {}
    for name, prefix in (("base", "base"), ("fine_tuned", "fine_tuned")):
        cases = []
        for record in records:
            index = record["sample_index"]
            answer = record[f"{prefix}_response"]
            latency = record[f"{prefix}_generation_seconds"]
            if not isinstance(answer, str):
                raise ValueError(f"Expected raw text response at sample {index}")
            if not isinstance(latency, (float, int)) or not math.isfinite(latency) or latency < 0:
                raise ValueError(f"Invalid generation time at sample {index}")
            case = score(answer, samples[index]["output"])
            case["sample_index"] = index
            # Reuse the same scoring function, but label this local GPU
            # generation latency correctly in the comparison summary.
            case["api_latency_seconds"] = latency
            cases.append(case)

        metrics = summarize(cases)
        metrics["average_generation_seconds"] = metrics.pop("average_api_latency_seconds")
        results[name] = metrics

    return {
        "dataset": "data/fine_tuning/test.jsonl",
        "dataset_sha256": dataset_hash,
        "dataset_kind": "synthetic",
        "sample_count": len(records),
        "seed": 42,
        "sample_indices_zero_based": expected_indices,
        "evaluation": "Paired raw model outputs; no validation rule corrections",
        "timing": "Direct generation function wall-clock time on Kaggle, not remote API latency",
        "base": results["base"],
        "fine_tuned": results["fine_tuned"],
    }


def main():
    if not PREDICTIONS.exists():
        raise FileNotFoundError(f"Save the Kaggle predictions at: {PREDICTIONS}")

    samples = read_jsonl(DATA)
    records = read_jsonl(PREDICTIONS)
    dataset_hash = hashlib.sha256(DATA.read_bytes()).hexdigest()
    report = compare(samples, records, dataset_hash)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    dest = ROOT / "results" / f"model_comparison_summary_{stamp}.json"
    dest.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False),
                    encoding="utf-8")

    print("Evaluation complete: 30/30 paired synthetic test samples")
    print(json.dumps({
        "sample_count": report["sample_count"],
        "base": report["base"],
        "fine_tuned": report["fine_tuned"],
    }, indent=2))
    print("Saved:", dest)


if __name__ == "__main__":
    main()
