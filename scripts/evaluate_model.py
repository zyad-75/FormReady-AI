"""Evaluate the currently served FormReady model on synthetic held-out data.

Run from the project root: python -m scripts.evaluate_model --limit 30
The script measures raw model predictions, before deterministic business rules.
It does not change the model, its adapter, or the training data.
"""
import argparse
import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from ai_engine.model_client import ModelClient
from ai_engine.validation.output_parser import parse_application_report

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "fine_tuning" / "test.jsonl"
SEED = 42


def reject_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def strict_json_object(raw):
    try:
        return isinstance(json.loads(raw, parse_constant=reject_constant), dict)
    except (ValueError, TypeError):
        return False


def rows_as_set(rows, fields):
    return {tuple(row.get(field) for field in fields) for row in rows}


def score(raw, expected):
    result = {
        "strict_json": strict_json_object(raw),
        "schema_valid": False,
        "missing_exact": False,
        "readiness_correct": False,
        "inconsistencies_exact": False,
        "extraction_tp": 0,
        "extraction_fp": 0,
        "extraction_fn": 0,
    }
    doc_fields = ("document_id", "document_type", "extracted_name")
    issue_fields = ("document_id", "field", "expected", "found")
    true_docs = rows_as_set(expected["extracted_documents"], doc_fields)

    try:
        pred = parse_application_report(raw).model_dump()
    except Exception as exc:
        # Invalid model output is counted as a failed prediction, not skipped.
        result["parse_error_type"] = type(exc).__name__
        result["extraction_fn"] = len(true_docs)
        return result

    pred_docs = rows_as_set(pred["extracted_documents"], doc_fields)
    result.update({
        "schema_valid": True,
        "missing_exact": set(pred["missing_documents"]) == set(expected["missing_documents"]),
        "readiness_correct": pred["ready_to_apply"] == expected["ready_to_apply"],
        "inconsistencies_exact": rows_as_set(pred["inconsistencies"], issue_fields)
        == rows_as_set(expected["inconsistencies"], issue_fields),
        "extraction_tp": len(true_docs & pred_docs),
        "extraction_fp": len(pred_docs - true_docs),
        "extraction_fn": len(true_docs - pred_docs),
    })
    return result


def summarize(cases):
    n = len(cases)
    def pct(key):
        return round(100 * sum(case[key] for case in cases) / n, 2) if n else None

    tp = sum(case["extraction_tp"] for case in cases)
    fp = sum(case["extraction_fp"] for case in cases)
    fn = sum(case["extraction_fn"] for case in cases)
    denominator = 2 * tp + fp + fn

    return {
        "strict_json_validity_pct": pct("strict_json"),
        "schema_validity_after_normalization_pct": pct("schema_valid"),
        "missing_document_exact_match_pct": pct("missing_exact"),
        "readiness_accuracy_pct": pct("readiness_correct"),
        "name_inconsistency_exact_match_pct": pct("inconsistencies_exact"),
        "document_extraction_micro_f1_pct": round(100 * 2 * tp / denominator, 2)
        if denominator else None,
        "average_api_latency_seconds": round(sum(c["api_latency_seconds"] for c in cases) / n, 2)
        if n else None,
        "extraction_counts": {"tp": tp, "fp": fp, "fn": fn},
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=30, help="Number of held-out samples")
    args = parser.parse_args()

    with DATA.open(encoding="utf-8-sig") as f:
        samples = [json.loads(line) for line in f if line.strip()]

    if not 1 <= args.limit <= len(samples):
        parser.error(f"--limit must be between 1 and {len(samples)}")

    # Identical seed and sample count give the same evaluation subset.
    indices = random.Random(SEED).sample(range(len(samples)), args.limit)
    client = ModelClient()
    print("Health Check:", client.health_check(), flush=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    dest = ROOT / "results" / f"evaluation_finetuned_test_{stamp}.json"
    dest.parent.mkdir(exist_ok=True)
    report = {
        "model_label": "Current fine-tuned model (serving API)",
        "dataset": "data/fine_tuning/test.jsonl",
        "dataset_kind": "synthetic",
        "dataset_size": len(samples),
        "seed": SEED,
        "requested_samples": args.limit,
        "sample_indices_zero_based": indices,
        "completed_samples": 0,
        "complete": False,
        "metrics": {},
        "cases": [],
    }

    def save():
        report["completed_samples"] = len(report["cases"])
        report["metrics"] = summarize(report["cases"])
        # Atomic replacement: a stopped run retains the last saved checkpoint.
        tmp = dest.with_suffix(".tmp")
        tmp.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False),
                       encoding="utf-8")
        tmp.replace(dest)

    save()
    print(f"Evaluating {args.limit} synthetic held-out samples...", flush=True)
    try:
        for position, index in enumerate(indices, 1):
            row = samples[index]
            start = time.perf_counter()
            try:
                raw = client.predict(row["instruction"], row["input"])
            except requests.RequestException as exc:
                # Connectivity/authentication errors are not model-quality errors.
                report["interruption"] = type(exc).__name__
                print(f"API request failed at sample {position}: {type(exc).__name__}", flush=True)
                break

            elapsed = time.perf_counter() - start
            case = score(raw, row["output"])
            case["sample_index"] = index
            case["api_latency_seconds"] = round(elapsed, 4)
            report["cases"].append(case)
            save()
            print(f"[{position}/{args.limit}] schema_valid={case['schema_valid']} "
                  f"missing_correct={case['missing_exact']} "
                  f"readiness_correct={case['readiness_correct']} "
                  f"latency={elapsed:.2f}s", flush=True)
        else:
            report["complete"] = True
    except KeyboardInterrupt:
        report["interruption"] = "KeyboardInterrupt"
        print("\nEvaluation stopped; partial results saved.", flush=True)
    finally:
        save()
        print("\nEvaluation Summary:")
        print(json.dumps({
            "completed_samples": report["completed_samples"],
            "requested_samples": args.limit,
            "complete": report["complete"],
            **report["metrics"],
        }, indent=2))
        print(f"Saved results: {dest}", flush=True)

    if not report["complete"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
