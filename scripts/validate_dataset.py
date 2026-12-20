import json
from pathlib import Path
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "fine_tuning"


def load_dataset(filename):

    path = DATA_DIR / filename

    with open(path, "r", encoding="utf-8") as file:
        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]


def validate_sample(sample):

    inputs = sample["input"]
    outputs = sample["output"]

    required = set(inputs["required_documents"])

    submitted = {
        doc["document_type"]
        for doc in outputs["extracted_documents"]
    }

    expected_ids = {
        doc["document_id"]
        for doc in inputs["submitted_documents"]
    }

    extracted_ids = {
        doc["document_id"]
        for doc in outputs["extracted_documents"]
    }

    expected_missing = required - submitted

    expected_mismatches = {
        doc["document_id"]
        for doc in outputs["extracted_documents"]
        if doc["extracted_name"] != inputs["applicant_name"]
    }

    actual_mismatches = {
        item["document_id"]
        for item in outputs["inconsistencies"]
    }

    return all([
        expected_ids == extracted_ids,

        expected_missing == set(
            outputs["missing_documents"]
        ),

        expected_mismatches == actual_mismatches,

        outputs["is_complete"] == (
            len(expected_missing) == 0
        ),

        outputs["is_consistent"] == (
            len(expected_mismatches) == 0
        ),

        outputs["ready_to_apply"] == (
            len(expected_missing) == 0
            and len(expected_mismatches) == 0
        )
    ])


def analyze_dataset(dataset, split_name):

    total = len(dataset)

    valid = sum(
        validate_sample(sample)
        for sample in dataset
    )

    complete = sum(
        sample["output"]["is_complete"]
        for sample in dataset
    )

    inconsistent = sum(
        not sample["output"]["is_consistent"]
        for sample in dataset
    )

    ready = sum(
        sample["output"]["ready_to_apply"]
        for sample in dataset
    )

    return {
        "Split": split_name,
        "Total Samples": total,
        "Valid Samples": valid,
        "Invalid Samples": total - valid,
        "Complete": complete,
        "Incomplete": total - complete,
        "Inconsistent": inconsistent,
        "Ready": ready
    }


train = load_dataset("train.jsonl")
validation = load_dataset("validation.jsonl")
test = load_dataset("test.jsonl")


# Check applicant overlap between splits
def get_applicants(dataset):

    return {
        sample["input"]["applicant_name"]
        for sample in dataset
    }


train_names = get_applicants(train)
val_names = get_applicants(validation)
test_names = get_applicants(test)

assert train_names.isdisjoint(val_names)
assert train_names.isdisjoint(test_names)
assert val_names.isdisjoint(test_names)

print("Applicant overlap check: PASSED")


# Generate analysis report
results = [
    analyze_dataset(train, "Train"),
    analyze_dataset(validation, "Validation"),
    analyze_dataset(test, "Test")
]

df = pd.DataFrame(results)

print("\nDataset Analysis:")
print(df.to_string(index=False))


# Save report
results_dir = BASE_DIR / "results"
results_dir.mkdir(exist_ok=True)

df.to_csv(
    results_dir / "dataset_analysis.csv",
    index=False
)

assert df["Invalid Samples"].sum() == 0

print("\nDataset validation completed successfully!")