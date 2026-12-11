"""Compile a small, auditable subset of English submission guidelines."""

import hashlib
import io
import json
import os
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

BASE = Path(__file__).resolve().parents[1]
VENUES = {
    "neurips": ("NeurIPS 2025", "https://neurips.cc/Conferences/2025/CallForPapers"),
    "iclr": ("ICLR 2026", "https://iclr.cc/Conferences/2026/AuthorGuide"),
    "plosone": ("PLOS ONE", "https://journals.plos.org/plosone/s/submission-guidelines"),
    "ploscomp": (
        "PLOS Computational Biology",
        "https://journals.plos.org/ploscompbiol/s/submission-guidelines",
    ),
}
STYLES = {
    "neurips": (
        "neurips_2025",
        "https://media.neurips.cc/Conferences/NeurIPS2025/Styles.zip",
        "67a960f35da6fecb5a0ce0202fa400459f4c8bb6c294f1a3fdd82fbbd39244c2",
    ),
    "iclr": (
        "iclr2026_conference",
        "https://raw.githubusercontent.com/ICLR/Master-Template/master/iclr2026.zip",
        "a4852f68e080d6c5245057ca2039100b409e31727898aa93c03d78ddb84374a3",
    ),
}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fetch_official_template(venue):
    style, url, digest = STYLES[venue]
    cache = Path(os.getenv("SG_HOME", BASE / ".local")) / "styles" / f"{style}.sty"
    if cache.exists() and sha(cache.read_bytes()) == digest:
        return cache.read_bytes()
    raw = download(url)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entry = next(
            x for x in z.infolist() if x.filename.endswith("/" + cache.name) and x.file_size < 200000
        )
        blob = z.read(entry)
    if sha(blob) != digest:
        raise ValueError("官方样式校验值发生变化，请核对后更新")
    cache.parent.mkdir(exist_ok=True, parents=True)
    cache.write_bytes(blob)
    return blob


def download(url):
    with httpx.stream("GET", url, timeout=14, follow_redirects=False) as r:
        r.raise_for_status()
        data = bytearray()
        for block in r.iter_bytes():
            data.extend(block)
            if len(data) > 4000000:
                raise ValueError("官网响应超出限制")
    return bytes(data)


def search_venue(name=""):
    return [
        dict(id=k, name=v[0], url=v[1])
        for k, v in VENUES.items()
        if name.lower() in (k + " " + v[0]).lower()
    ]


# Narrow extractors. Match a clause before interpreting any numbers. No web text becomes executable.
PATTERNS = {
    "ANON": r"All submissions must be anonymized|all submitted papers should be anonymous",
    "STYLE": r"You must format your submission using the NeurIPS \d{4} LaTeX style file|To prepare your submission to ICLR \d{4}, please use the LaTeX style files",
    "PAGES": r"(?:main text of a submitted paper is limited to|main text should be)\s+(\d+|nine|ten) (?:content )?pages",
    "FINAL_PAGES": r"During the discussion/rebuttal phase and for the camera ready, the page limit will be increased to (\d+) pages",
    "CHECKLIST": r"authors are required to complete a paper checklist",
    "FUNDING": r"All camera-ready papers must include a funding disclosure",
    "ABSTRACT": r"(?:it must not exceed|^Not exceed)\s+(\d+) words",
    "AUTHOR": r"Enter author names on the title page of the manuscript",
    "LETTER": r"Upload a cover letter as a separate file in the online system",
    "SUMMARY": r"all authors of research articles include a (\d+)[–-](\d+) word non-technical summary",
    "REPRO": r"Authors are strongly encouraged to include a paragraph-long Reproducibility Statement",
}
EXPECTED = {
    "neurips": ["ANON", "STYLE", "PAGES", "CHECKLIST", "FUNDING"],
    "iclr": ["ANON", "STYLE", "PAGES", "FINAL_PAGES", "REPRO"],
    "plosone": ["ABSTRACT", "AUTHOR", "LETTER"],
    "ploscomp": ["ABSTRACT", "AUTHOR", "LETTER", "SUMMARY"],
}
META = {
    "ANON": ("匿名投稿与作者元数据", "check_anonymity", "anonymize"),
    "STYLE": ("会议官方样式", "inspect_latex", "switch_style"),
    "PAGES": ("初投稿正文页数", "count_pages", "author_review"),
    "FINAL_PAGES": ("讨论期与终稿正文页数", "count_pages", "author_review"),
    "CHECKLIST": ("论文检查清单", "check_required_attachments", "author_review"),
    "FUNDING": ("终稿基金披露", "inspect_latex", "author_review"),
    "ABSTRACT": ("英文摘要词数", "count_abstract_words", "author_revision"),
    "AUTHOR": ("标题页作者署名", "inspect_latex", "author_review"),
    "LETTER": ("独立投稿信", "check_required_attachments", "draft_cover_letter"),
    "SUMMARY": ("面向非专业读者的作者摘要", "count_author_summary", "author_revision"),
    "REPRO": ("建议附可复现性声明", "inspect_latex", "author_review"),
    "FIGURES": ("图像文件引用", "check_figure_references", "locate_figure"),
    "CITATIONS": ("参考文献键", "check_citations", "author_review"),
    "BUILD": ("生成并解析 PDF", "inspect_pdf", "compile_latex"),
}


def snapshot(venue, raw, stamp=None):
    soup = BeautifulSoup(raw, "html.parser")
    lines = [
        " ".join(a.get_text(" ", strip=True).split())
        for a in soup.find_all(["li", "p", "td", "h3", "h4"])
    ]
    excerpts = []
    for i, line in enumerate(lines):
        for id in EXPECTED[venue]:
            m = re.search(PATTERNS[id], line, re.I)
            if not m:
                continue
            if id == "ABSTRACT" and line.lower().startswith("not exceed"):
                if "abstract" not in " ".join(lines[max(0, i - 10) : i]).lower():
                    continue
                val = "The Abstract should: […] " + m.group()
            elif id == "LETTER":
                val = line.split(". ", 1)[0] + ("." if ". " in line else "")
            else:
                val = m.group()
            if val not in excerpts:
                excerpts.append(val)
    return dict(
        venue=venue,
        url=VENUES[venue][1],
        retrieved_at=stamp or now(),
        sha256=sha(raw),
        excerpts=excerpts,
    )


def fetch_official_guideline(venue, refresh=False):
    path = BASE / "rules" / f"{venue}.json"
    if refresh:
        try:
            return snapshot(venue, download(VENUES[venue][1]))
        except Exception as e:
            return dict(
                venue=venue,
                url=VENUES[venue][1],
                retrieved_at=now(),
                excerpts=[],
                error=type(e).__name__,
            )
    return json.loads(path.read_text(encoding="utf8"))


def extract_submission_rules(doc, stage="initial", paper_type="research"):
    v = doc["venue"]
    rules = []
    for k in EXPECTED[v] + ["FIGURES", "CITATIONS", "BUILD"]:
        internal = k not in PATTERNS
        matches = []
        for text in doc["excerpts"] if not internal else []:
            m = re.search(PATTERNS[k], text.split("[…] ")[-1], re.I)
            if m:
                matches.append((text, m.groups()))
        stages = {
            "ANON": ["initial", "revision"],
            "FUNDING": ["final"],
            "PAGES": ["initial"],
            "FINAL_PAGES": ["revision", "final"],
            "CHECKLIST": ["initial"],
            "LETTER": ["initial", "revision"],
        }.get(k, ["initial", "revision", "final"])
        req, tool, repair = META[k]
        p = {}
        conflict = len({m[1] for m in matches}) > 1
        if matches and not conflict:
            nums = [int({"nine": "9", "ten": "10"}.get(x.lower(), x)) for x in matches[0][1]]
            if k == "ABSTRACT":
                p = {"max_words": nums[0]}
                req += f" ≤ {nums[0]}"
            if k in ("PAGES", "FINAL_PAGES"):
                p = {"max_pages": nums[0]}
                req += f" ≤ {nums[0]}"
            if k == "SUMMARY":
                p = {"min_words": nums[0], "max_words": nums[1]}
                req += f" {nums[0]}–{nums[1]} 词"
            if k == "STYLE":
                name = STYLES[v][0]
                if not any(VENUES[v][0].lower() in t.lower() for t, _ in matches):
                    conflict = True
                else:
                    p = {"style": name}
                    req += " · " + name
        if internal:
            status = "unchecked"
        elif not matches or conflict:
            status = "UNKNOWN"
        elif stage not in stages or (k == "SUMMARY" and paper_type != "research"):
            status = "NOT_APPLICABLE"
        else:
            status = "unchecked"
        rules.append(
            dict(
                rule_id=k,
                venue=v,
                category="integrity" if internal else "guideline",
                submission_stage=stages,
                manuscript_type="research" if k == "SUMMARY" else "general",
                condition=" / ".join(stages),
                requirement=req,
                mandatory=k not in ("REPRO", "SUMMARY") and not internal,
                parameters=p,
                source_url="" if internal else doc["url"],
                source_excerpt="项目内置完整性检查，不代表出版方要求"
                if internal
                else " | ".join(x[0] for x in matches),
                retrieved_at=doc["retrieved_at"],
                verification_tool=tool,
                repair_tool=repair,
                evidence=["条款冲突或未能取得适用原文"] if status == "UNKNOWN" else [],
                status=status,
            )
        )
    return rules


def compare_rule_sets(source, target, main):
    def index(rs):
        return {
            x["rule_id"]: x
            for x in rs
            if x["category"] != "integrity" and x["status"] != "NOT_APPLICABLE"
        }

    a, b = index(source), index(target)
    out = []
    for k in dict.fromkeys([*a, *b]):
        l, r = a.get(k, {}), b.get(k, {})
        kind = (
            "Unknown"
            if "UNKNOWN" in [l.get("status"), r.get("status")]
            else "Add"
            if not l
            else "Remove"
            if not r
            else "Keep"
            if all(l[x] == r[x] for x in ("parameters", "mandatory", "condition"))
            else "Modify"
        )
        out.append(
            {
                "rule_id": k,
                "kind": kind,
                "from": l.get("requirement", "未提取该条款"),
                "to": r.get("requirement", "未提取该条款"),
                "files": {
                    "LETTER": ["cover_letter.docx"],
                    "ANON": [main, "PDF metadata"],
                    "PAGES": ["PDF"],
                }.get(k, [main]),
                "action": {
                    "Keep": "保留并核验",
                    "Remove": "停止沿用该规则，保留研究文件",
                    "Unknown": "请核实原文",
                }.get(kind, r.get("repair_tool", "复核")),
                "source_url": (r or l)["source_url"],
                "previous_url": l.get("source_url", ""),
            }
        )
    return out
