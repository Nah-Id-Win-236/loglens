"""Generate genuine Python tracebacks without touching external services or files."""

import argparse
import importlib
import traceback


def missing_field():
    payload = {"quantity": 2}
    return payload["user_id"]


def invalid_quantity():
    return int("unknown")


def empty_average():
    values = []
    return sum(values) / len(values)


def missing_dependency():
    return importlib.import_module("loglens_synthetic_missing_dependency_xyz")


def absent_profile():
    profile = None
    return profile.name


CASES = {
    "missing-field": missing_field,
    "invalid-quantity": invalid_quantity,
    "empty-average": empty_average,
    "missing-dependency": missing_dependency,
    "absent-profile": absent_profile,
}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--case", choices=list(CASES) + ["all"], default="all")
args = parser.parse_args()
for name, fail in CASES.items():
    if args.case not in {name, "all"}:
        continue
    print(f"INFO synthetic example: {name}")
    try:
        fail()
    except Exception:
        print(traceback.format_exc())
