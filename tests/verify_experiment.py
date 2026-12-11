"""Verify the source of each scored result and the compilation evidence without invoking a model."""

import json
import sys
from hashlib import sha256
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from experiments.cases import archive, fixture


def read(name):
    return (root / "experiments" / name).read_text("utf8")


jobs = {x["id"]: x for x in json.loads(read("test_cases.json"))}
records = [json.loads(x) for x in read("raw_results.jsonl").splitlines()]
assert len(records) == 90 and len({(r["method"], r["case"]) for r in records}) == 90
assert all(r["model_call"]["model"] == "qwen2.5:7b-c4" for r in records)
for r in records:
    case = jobs[r["case"]]
    expected = sha256(archive(fixture(case))).hexdigest()
    assert r["input_sha256"] == expected, (case["id"], "fixture differs, check library versions")
    if r["method"] == "Vanilla LLM":
        assert r["compiled"] is None and not r["events"]
        continue
    assert r["events"][-1]["tool"] == "package_submission_files"
    if r["compiled"] is not None:
        assert 1 <= len(r["compile_logs"]) <= (1 if r["method"] == "Single-Pass" else 3)
        ok = any("Output written on main.pdf" in t for t in r["compile_logs"].values())
        assert ok == r["compiled"]
    for k in r["fixed"]:
        assert r["final"][k] == "PASS"
    for file, h in r["checksums"]["original"].items():
        if file.endswith((".bib", ".png")):
            assert r["checksums"]["working"][file] == h
print(
    "Verified 90 method/task pairs, input archives, model IDs, event tails, compilation records and repair states."
)
