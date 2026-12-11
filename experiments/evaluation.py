"""Run from project root. Public synthetic fixtures only. No remote model or paid fallback."""

import csv
import json
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from backend.files import inspect_pdf, unpack
from backend.guides import extract_submission_rules, fetch_official_guideline, sha
from backend.model import ask
from backend.workflow import new_task, run
from experiments.cases import archive, fixture

LABELS = [
    "ANON",
    "STYLE",
    "CHECKLIST",
    "FUNDING",
    "ABSTRACT",
    "AUTHOR",
    "LETTER",
    "FIGURES",
    "CITATIONS",
]


def vanilla(c, files, home):
    guide = fetch_official_guideline(c["venue"])
    rules = extract_submission_rules(guide, c["stage"])
    info = inspect_pdf(home / "original/main.pdf")
    prompt = (
        "You are a submission editor. Read the project and report definite failures, not warnings or unknowns. "
        "Output issues as IDs (empty if none) and one short actionable suggestion in English. Do not report missing compiled PDFs. "
        "ANON=identity in source, text or metadata; STYLE=wrong required style package; CHECKLIST=absent paper checklist; FUNDING=missing disclosure; "
        "ABSTRACT=word limit exceeded; AUTHOR=missing or anonymous byline when names required; LETTER=missing separate letter; "
        "FIGURES=broken image references; CITATIONS=undefined bib keys. Ignore advisory items. "
        "Applicable rules and quotes: "
        + json.dumps(
            [
                (r["rule_id"], r["source_excerpt"], r["parameters"])
                for r in rules
                if r["status"] == "unchecked" and r["rule_id"] in LABELS
            ],
            ensure_ascii=False,
        )
        + "\nFiles: "
        + str(list(files))
        + "\nPDF text and metadata: "
        + str(info)
        + "\nTeX:\n"
        + files["main.tex"].decode()
    )
    schema = {
        "type": "object",
        "properties": {
            "issues": {"type": "array", "items": {"type": "string", "enum": LABELS}, "maxItems": 9},
            "suggestion": {"type": "string", "maxLength": 160},
        },
        "required": ["issues", "suggestion"],
    }
    reply, info = ask("ollama", prompt, schema, limit=180)
    return dict(
        predicted=sorted(set(reply["issues"])),
        model_call=info,
        response=reply,
        prompt_sha256=sha(prompt.encode()),
        final={},
        compiled=None,
        attempted=[],
        fixed=[],
        events=[],
    )


def execute(c, m, files):
    with tempfile.TemporaryDirectory(prefix="sg_eval_") as td:
        home = Path(td)
        blob = archive(files)
        unpack("case.zip", blob, home / "original")
        t0 = time.perf_counter()
        if m == "Vanilla LLM":
            row = vanilla(c, files, home)
        else:
            t = run(
                new_task(
                    c["id"], c["id"] + ".zip", c["venue"], c["mode"], c["stage"], c["source"], "ollama"
                ),
                home,
                rounds=1 if m == "Single-Pass" else 3,
            )
            assert t.get("model_call"), t.get("model_error")
            final = {r["rule_id"]: r["status"] for r in t["rules"]}
            pred = sorted(
                r["rule_id"] for r in t["rules"] if r["before"] == "FAIL" and r["rule_id"] in LABELS
            )
            attempted = [
                r["rule_id"]
                for r in t["rules"]
                if r["before"] == "FAIL"
                and r["rule_id"] in ("ANON", "STYLE", "BUILD", "FIGURES", "LETTER")
                and c["mode"] != "audit"
            ]
            fixed = [k for k in attempted if final[k] == "PASS"]
            logs = {p.name: p.read_text("utf8") for p in (home / "out").glob("compile-*.log")}
            row = dict(
                predicted=pred,
                model_call=t["model_call"],
                final=final,
                compiled=t["compiled"],
                attempted=attempted,
                fixed=fixed,
                events=t["events"],
                diff=t["diff"],
                rules=t["rules"],
                changes=t["changes"],
                checksums=t["checksums"],
                compile_logs=logs,
            )
        row.update(
            case=c["id"],
            method=m,
            elapsed_ms=round(1000 * (time.perf_counter() - t0), 2),
            input_sha256=sha(blob),
        )
        return row


def ratio(x, n):
    return round(x / n, 5) if n else None


def score():
    tasks = {c["id"]: c for c in json.loads((HERE / "test_cases.json").read_text("utf8"))}
    gold = json.loads((HERE / "ground_truth.json").read_text("utf8"))
    results = [json.loads(x) for x in (HERE / "raw_results.jsonl").read_text("utf8").splitlines()]
    rows = []
    metrics = {}
    for r in results:
        i = r["case"]
        g = gold[i]
        p = set(r["predicted"])
        y = set(g["issues"])
        isllm = r["method"] == "Vanilla LLM"
        goals = all(r["final"].get(k) == v for k, v in g["expected"].items())
        # For the text-only baseline only diagnosis can be observed. An unexecuted file task cannot qualify.
        done = (p == y and (isllm or goals)) if i.startswith("A") else (None if isllm else goals)
        rows.append(
            dict(
                method=r["method"],
                case=i,
                tp=len(p & y),
                fp=len(p - y),
                fn=len(y - p),
                detected=" ".join(sorted(p)),
                truth=" ".join(sorted(y)),
                complete=None if done is None else int(done),
                compiled=r["compiled"],
                attempted=len(r["attempted"]),
                fixed=len(r["fixed"]),
                remaining=None if isllm else sum(s == "FAIL" for s in r["final"].values()),
                elapsed_ms=r["elapsed_ms"],
                input_tokens=r["model_call"]["usage"]["input"],
                output_tokens=r["model_call"]["usage"]["output"],
                letter_needed=int("LETTER" in r["final"] and r["final"]["LETTER"] != "NOT_APPLICABLE"),
                supplied_letter=int("LETTER" in r["final"] and "letter" in tasks[i]["variants"]),
            )
        )
    for method in dict.fromkeys(x["method"] for x in rows):
        a = [x for x in rows if x["method"] == method]

        def total(k):
            return sum(x[k] or 0 for x in a)

        tp, fp, fn = map(total, ["tp", "fp", "fn"])
        ncomp = sum(x["compiled"] is not None for x in a)
        eligible = [x for x in a if x["complete"] is not None]
        metrics[method] = dict(
            n=len(a),
            tp=tp,
            fp=fp,
            fn=fn,
            precision=ratio(tp, tp + fp),
            recall=ratio(tp, tp + fn),
            f1=ratio(2 * tp, 2 * tp + fp + fn),
            completed=total("complete"),
            completion_denominator=len(eligible),
            completion_rate=ratio(total("complete"), len(eligible)),
            by_group={
                z: sum(x["complete"] for x in eligible if x["case"][0] == z)
                if any(x["case"][0] == z for x in eligible)
                else None
                for z in "ABC"
            },
            nonbuild_attempted=total("attempted") - ncomp if ncomp else None,
            nonbuild_verified=total("fixed") - total("compiled") if ncomp else None,
            attempted=total("attempted"),
            verified_repairs=total("fixed"),
            repair_rate=ratio(total("fixed"), total("attempted")),
            compiled=total("compiled") if ncomp else None,
            compile_tasks=ncomp,
            compile_rate=ratio(total("compiled"), ncomp),
            remaining_fail=total("remaining") if ncomp else None,
            letter_supplied=total("supplied_letter") if ncomp else None,
            letters_required=total("letter_needed") if ncomp else None,
            letter_presence_rate=ratio(total("supplied_letter"), total("letter_needed")),
            mean_seconds=round(total("elapsed_ms") / len(a) / 1000, 3),
            input_tokens=total("input_tokens"),
            output_tokens=total("output_tokens"),
            external_api_cny=0,
        )
    with (HERE / "results.csv").open("w", encoding="utf-8-sig", newline="") as file:
        w = csv.DictWriter(file, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (HERE / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), "utf8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    if "--score-only" not in sys.argv:
        tasks = json.loads((HERE / "test_cases.json").read_text("utf8"))
        path = HERE / "raw_results.jsonl"
        done = (
            {(x["case"], x["method"]) for x in map(json.loads, path.read_text("utf8").splitlines())}
            if "--resume" in sys.argv and path.exists()
            else set()
        )
        with path.open("a" if done else "w", encoding="utf8") as raw:
            for idx, c in enumerate(tasks):
                files = fixture(c)
                methods = ["Vanilla LLM", "Single-Pass", "SubmitGuard"]
                for m in methods[idx % 3 :] + methods[: idx % 3]:
                    if (c["id"], m) in done:
                        continue
                    row = execute(c, m, files)
                    raw.write(json.dumps(row, ensure_ascii=False) + "\n")
                    raw.flush()
                    print(c["id"], m, row["predicted"], row["compiled"], row["elapsed_ms"], flush=True)
    score()
