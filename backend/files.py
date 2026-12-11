"""Bounded file import, deterministic inspection, conservative source patches."""

import io
import os
import re
import shutil
import stat
import subprocess
import tempfile
import threading
import zipfile
from pathlib import Path

import pymupdf as pdf
from docx import Document

from .guides import STYLES, sha

MAX = 20 * 1024**2
ALLOWED = {
    ".tex",
    ".bib",
    ".bst",
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".cls",
    ".sty",
    ".txt",
    ".docx",
    ".eps",
    ".csv",
    ".bbl",
    ".tikz",
    ".svg",
    ".md",
    ".dat",
    ".tsv",
    ".xlsx",
    ".def",
    ".clo",
    ".tif",
    ".tiff",
}


def unpack(name, blob, folder):
    folder.mkdir(parents=True, exist_ok=True)
    if len(blob) > MAX or not blob:
        raise ValueError("文件为空或大于 20 MiB")
    if name.lower().endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            items = z.infolist()
            if len(items) > 250 or sum(i.file_size for i in items) > 50 * 1024**2:
                raise ValueError("解压文件超过 250 项或 50 MiB")
            seen = set()
            for i in items:
                n = i.filename.replace("\\", "/")
                if i.is_dir():
                    continue
                if any(
                    p in ("", "..", ".")
                    or p.rstrip(". ") != p
                    or re.search(r'[<>:"|?*\x00-\x1f]', p)
                    or re.match(r"(?i)^(con|prn|aux|nul|lpt\d|com\d)(\.|$)", p)
                    for p in n.split("/")
                ) or stat.S_ISLNK(i.external_attr >> 16):
                    raise ValueError("压缩包包含不安全路径或符号链接")
                if n.casefold() in seen or len(n) > 174:
                    raise ValueError("压缩包有重名或超长路径")
                seen.add(n.casefold())
                p = folder / n
                if p.suffix.lower() not in ALLOWED or "__MACOSX" in p.parts:
                    continue
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(z.read(i))
    elif Path(name).suffix.lower() in (".tex", ".pdf"):
        (folder / ("main" + Path(name).suffix.lower())).write_bytes(blob)
    else:
        raise ValueError("仅支持 ZIP、TeX 或 PDF")
    return locate(folder)


def locate(folder):
    files = sorted(
        (p for p in folder.rglob("*") if p.is_file()),
        key=lambda p: (p.name.lower() != "main.tex", len(p.parts), str(p)),
    )
    for p in files:
        if p.suffix.lower() == ".tex" and b"\\documentclass" in p.read_bytes():
            return p
    return next((p for p in files if p.suffix.lower() == ".pdf"), None)


def decode(p):
    return p.read_text(encoding="utf-8-sig") if p and p.suffix.lower() == ".tex" else ""


def clean(tex):
    return re.sub(r"(?<!\\)%[^\n]*", "", tex)


def field(tex, name):
    m = re.search(r"\\" + name + r"\s*\{((?:[^{}]|\{[^{}]*\})*)\}", tex)
    return m.group(1).strip() if m else ""


def wordcount(s):
    return len(re.findall(r"[A-Za-z0-9]+(?:['-][A-Za-z0-9]+)*", re.sub(r"\\[a-zA-Z]+", " ", s)))


def abstract(tex):
    m = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", tex, re.S)
    return m.group(1).strip() if m else ""


def inspect_pdf(path):
    if not path or not path.is_file():
        return {}
    with pdf.open(path) as doc:
        if doc.needs_pass or not doc.page_count or doc.page_count > 240:
            return {}
        pages = [p.get_text()[:30000] for p in doc]
        return dict(
            pages=len(pages),
            text="\n".join(pages),
            author=(doc.metadata.get("author") or "").strip(),
            name=path.name,
        )


def body_hash(tex):
    return sha(tex.partition(r"\begin{document}")[2].encode())


def inspect_latex(main, folder, target_pdf=None, discard=False):
    tex = clean(decode(main))
    root = main.parent
    path = target_pdf or main.with_suffix(".pdf")
    if main.suffix.lower() == ".pdf":
        path = main
    doc = {} if discard else inspect_pdf(path)
    data = abstract(tex)
    if not data and doc:
        m = re.search(
            r"(?ims)^\s*abstract\s*\n(.*?)(?=^\s*(?:1\.?\s+)?(?:introduction|keywords)\b)", doc["text"]
        )
        if m:
            data = m.group(1)
    paths = [p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()]
    figs = []
    mapping = {}
    for item in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^{}]+)\}", tex):
        acceptable = (
            [item] if Path(item).suffix else [item + ext for ext in (".pdf", ".png", ".jpg", ".jpeg")]
        )
        rel = main.relative_to(folder).parent
        if not any((rel / v).as_posix() in paths for v in acceptable):
            figs.append(item)
            hits = [
                p
                for p in paths
                if Path(p).name in [Path(v).name for v in acceptable]
                and (rel == Path(".") or Path(p).is_relative_to(rel))
            ]
            if len(hits) == 1:
                mapping[item] = Path(hits[0]).relative_to(rel).as_posix()
    cites = {
        key.strip()
        for group in re.findall(r"\\cite\w*(?:\[[^\]]*\])*\{([^}]+)\}", tex)
        for key in group.split(",")
    }
    keys = set(re.findall(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}", tex))
    for p in folder.rglob("*.bib"):
        keys.update(re.findall(r"@\w+\s*\{\s*([^\s,]+)", p.read_text("utf8", errors="replace")))
    styles = {
        name: sha((root / (name + ".sty")).read_bytes())
        for name, _, _ in STYLES.values()
        if (root / (name + ".sty")).is_file()
    }
    return dict(
        tex=tex,
        doc=doc,
        styles=styles,
        abstract=data,
        words=wordcount(data),
        author=field(tex, "author"),
        title=field(tex, "title"),
        files=paths,
        figs=figs,
        mapping=mapping,
        missing=sorted(cites - keys),
        name=main.name,
    )


def audit(rules, f, stage, prior_author=""):
    t, d = f["tex"], f["doc"]
    a = f["author"]
    anon = a.lower() in (
        "",
        "anonymous",
        "anonymous authors",
        "anonymous author(s)",
        "anonymous submission",
    )
    for r in rules:
        if r["status"] != "unchecked":
            continue
        k = r["rule_id"]
        p = r["parameters"]
        e = []
        status = "UNKNOWN"
        if k == "ANON":
            bad = []
            for i, line in enumerate(t.splitlines(), 1):
                if (not anon and re.search(r"\\author\s*\{", line)) or re.search(
                    r"pdfauthor\s*=\s*\{[^}]+\}|\\iclrfinalcopy|\\usepackage\[[^\]]*(?:final|preprint)",
                    line,
                ):
                    bad.append(f"{f['name']}:{i} · 署名、非匿名选项或作者元数据")
            if d.get("author"):
                bad.append("PDF Metadata · Author 非空")
            if (
                prior_author
                and len(prior_author) > 3
                and "anonymous" not in prior_author.lower()
                and prior_author in d.get("text", "")
            ):
                bad.append("PDF 正文仍含原作者字符串")
            if re.search(r"[\w.+-]+@[\w.-]+\.\w+", d.get("text", "") + "\n" + t):
                bad.append("检出邮箱，请作者检查正文及脚注")
            if re.search(r"(?i)\\(?:section\*?\{acknowledg|thanks\{)|\\begin\{ack", t):
                bad.append("致谢或脚注待人工复核")
            status = (
                "FAIL"
                if bad
                else "PASS"
                if d and d.get("text", "").strip() and t and anon and a
                else "UNKNOWN"
            )
            e = bad or [
                "受检字段无可识别署名，仍需核对自引、图像与补充文件"
                if status == "PASS"
                else "需要可解析 PDF 和明确匿名字段进行联合核验"
            ]
        elif k == "STYLE":
            if t:
                use = re.search(r"\\usepackage(?:\[[^\]]*\])?\{[^}]*\b" + p["style"] + r"\b[^}]*\}", t)
                status = "PASS" if use else "FAIL"
                e = [f"{f['name']} · " + (use.group() if use else "未声明 " + p["style"])]
                actual = f["styles"].get(p["style"])
                if actual and actual != STYLES[r["venue"]][2]:
                    status = "UNKNOWN"
                    e.append("同名样式与核定版本不符，需作者复核")
                elif use:
                    e.append("样式文件哈希一致" if actual else "仅确认样式声明，尚未核对样式文件")
        elif k in ("PAGES", "FINAL_PAGES"):
            if d:
                status = "PASS" if d["pages"] <= p["max_pages"] else "NEEDS_AUTHOR_CONFIRMATION"
                e = [
                    f"PDF 共 {d['pages']} 页，正文上限 {p['max_pages']} 页。总页数超出时须剔除参考文献和附录后核对。"
                ]
        elif k == "ABSTRACT":
            if f["words"]:
                status = "PASS" if f["words"] <= p["max_words"] else "FAIL"
                e = [f"{f['name']} · 英文摘要约 {f['words']} 词，上限 {p['max_words']}"]
        elif k == "AUTHOR":
            if t:
                status = "FAIL" if anon else "PASS"
                e = ["作者字段缺失或匿名" if anon else "源码中有署名，请比对标题页和系统顺序"]
        elif k == "LETTER":
            letters = [
                x
                for x in f["files"]
                if re.search(r"(?i)(cover[ _-]?letter|投稿信).*\.(docx|pdf|tex|txt)$", Path(x).name)
            ]
            status = "NEEDS_AUTHOR_CONFIRMATION" if letters else "FAIL"
            e = letters or ["文件清单中未发现单独的投稿信"]
        elif k == "SUMMARY":
            m = re.search(r"(?is)\\section\*?\{author summary\}(.*?)(?=\\section|\\end\{document\})", t)
            n = wordcount(m.group(1)) if m else 0
            status = (
                ("NEEDS_AUTHOR_CONFIRMATION" if p["min_words"] <= n <= p["max_words"] else "WARNING")
                if t
                else "UNKNOWN"
            )
            e = [f"作者摘要段落检出 {n} 词，需本人审核"]
        elif k in ("CHECKLIST", "REPRO", "FUNDING"):
            match = re.search(
                {
                    "CHECKLIST": "checklist",
                    "REPRO": "reproducibility statement",
                    "FUNDING": "funding|financial support",
                }[k],
                t + "\n" + d.get("text", ""),
                re.I,
            )
            if match:
                status = "NEEDS_AUTHOR_CONFIRMATION"
                e = ["发现相关段落，真实性和完整性须作者确认"]
            elif t or d.get("text", "").strip():
                status = "FAIL" if r["mandatory"] else "WARNING"
                e = ["未检出该标题或关键词，需作者核实并补充"]
        elif k in ("FIGURES", "CITATIONS"):
            missing = f["figs" if k == "FIGURES" else "missing"]
            status = ("FAIL" if missing else "PASS") if t else "NOT_APPLICABLE"
            e = ["未找到 · " + s for s in missing] or [
                "主文件的直接引用未发现缺失项" if t else "仅提供 PDF"
            ]
        elif k == "BUILD":
            status = "PASS" if d else "FAIL" if t else "UNKNOWN"
            e = [f"{d['name']} · {d['pages']} 页 · 已重新打开" if d else "未发现可解析的对应 PDF"]
        r.update(status=status, evidence=e or ["证据不足，无法判定"])
    return rules


def edit_latex(tex, f, rules, venue, stage):
    active = {x["rule_id"] for x in rules if x["status"] == "FAIL"}
    changes = {}
    pre, sep, body = tex.partition(r"\begin{document}")
    if not sep:
        return tex, changes
    if "STYLE" in active and re.search(r"\\documentclass(?:\[[^\]]*\])?\{article\}", pre):
        if not re.search(r"\\usepackage(?:\[[^\]]*\])?\{[^}]*(?:neurips|iclr)[^}]*,", pre):
            pre = re.sub(
                r"(?m)^[ \t]*\\usepackage(?:\[[^\]]*\])?\{(?:neurips_2025|iclr2026_conference)\}[ \t]*\n?",
                "",
                pre,
            )
            pre = re.sub(r"(?m)^\\iclrfinalcopy\s*", "", pre)
            pkg = (
                r"\usepackage"
                + ("[final]" if venue == "neurips" and stage == "final" else "")
                + "{"
                + STYLES[venue][0]
                + "}\n"
            )
            if venue == "iclr" and stage == "final":
                pkg += r"\iclrfinalcopy" + "\n"
            pre = re.sub(
                r"(\\documentclass(?:\[[^\]]*\])?\{article\})",
                lambda m: m.group() + "\n" + pkg,
                pre,
                count=1,
            )
            changes["STYLE"] = "应用 " + STYLES[venue][0] + " 官方样式"
    if "ANON" in active:
        old = pre
        pre = re.sub(r"\\author\s*\{(?:[^{}]|\{[^{}]*\})*\}", lambda _: r"\author{Anonymous}", pre)
        pre = re.sub(r"pdfauthor\s*=\s*\{[^{}]*\}", "pdfauthor={}", pre)
        pre = re.sub(
            r"\\usepackage\[(?:final|preprint)\]\{neurips_2025\}",
            lambda _: r"\usepackage{neurips_2025}",
            pre,
        )
        pre = pre.replace(r"\iclrfinalcopy", "")
        if old != pre:
            changes["ANON"] = "在副本中隐藏署名并清理显式 PDF 作者字段"
    if "FIGURES" in active:
        for src, dst in f["mapping"].items():
            if not re.fullmatch(r"[\w./ -]+", dst):
                continue
            body = re.sub(
                r"(\\includegraphics(?:\[[^\]]*\])?\{)" + re.escape(src) + r"\}",
                lambda m: m[1] + dst + "}",
                body,
            )
            changes["FIGURES"] = "按唯一同名资源修正路径"
    return pre + sep + body, changes


def analyze_compile_log(log, tex):
    if "Undefined control sequence" not in log and "undefined." not in log:
        return None
    for marker, pkg in [
        (r"\text{", "amsmath"),
        (r"\mathbb{", "amssymb"),
        (r"\includegraphics", "graphicx"),
        (r"\toprule", "booktabs"),
        (r"\url{", "url"),
    ]:
        if marker in tex and marker.rstrip("{") in log and "{" + pkg + "}" not in tex:
            return pkg
    return None


def generate_cover_letter(title, venue, path):
    d = Document()
    d.add_heading("Cover letter · DRAFT", 0)
    for line in [
        "Dear Editors of " + venue + ",",
        "Please consider “" + (title or "[confirm title]") + "” for review.",
        "[Author: state the research question, significance and fit for the journal.]",
        "[Confirm the authors, required declarations and contact information before sending.]",
        "Sincerely,",
        "[Corresponding author]",
    ]:
        d.add_paragraph(line)
    d.save(path)


def generate_highlights(text):
    return "DRAFT · Verify each extract before use\n" + "\n".join(
        "• " + s.strip() for s in re.split(r"(?<=[.!?])\s+", text)[:5] if s.strip()
    )


compile_lock = threading.Lock()


def compile_latex(main, folder, out):
    if main.suffix.lower() != ".tex":
        return False, "无可编译源文件"
    with compile_lock, tempfile.TemporaryDirectory(prefix="sg_") as td:
        d = Path(td)
        work = d / "work"
        shutil.copytree(main.parent, work)
        if not re.fullmatch(r"[\w .-]+\.tex", main.name) or main.name.startswith("-"):
            return False, "主文件名无法安全编译"
        (work / main.with_suffix(".pdf").name).unlink(missing_ok=True)
        args = [
            "-no-shell-escape",
            "-interaction=nonstopmode",
            "-halt-on-error",
            "-file-line-error",
            main.name,
        ]
        if os.name == "nt":
            from .winbox import run

            code = run(work, args, 24)
        elif os.getenv("SG_SPOOL"):
            import secrets
            import time

            job = Path(os.environ["SG_SPOOL"]) / secrets.token_hex(16)
            try:
                shutil.copytree(work, job / "input")
                (job / "pending").write_text(main.name, encoding="utf8")
                (job / "pending").rename(job / "ready")
                deadline = time.monotonic() + 35
                while not (job / "done").exists():
                    if time.monotonic() > deadline:
                        raise TimeoutError("隔离编译队列超时")
                    time.sleep(0.15)
                log = (job / "transcript").read_text("utf8")
                result = job / "result.pdf"
                if result.is_file() and not result.is_symlink() and inspect_pdf(result):
                    shutil.copyfile(result, out)
                    return True, log
                return False, log
            finally:
                shutil.rmtree(job, ignore_errors=True)
        elif os.getenv("SG_TEX_WORKER") == "1" and os.getuid() != 0:
            # Container launched with no network, read-only root, and no application secrets.
            p = subprocess.run(
                ["pdflatex", *args],
                cwd=work,
                env={
                    "PATH": "/usr/bin:/bin",
                    "HOME": str(work),
                    "openin_any": "p",
                    "openout_any": "p",
                    "MKTEXPK": "0",
                },
                capture_output=True,
                timeout=24,
            )
            code = p.returncode
            (work / "process.txt").write_bytes(p.stdout + p.stderr)
        else:
            return False, "未配置隔离编译器，已跳过"
        log = "\n".join(
            p.read_text("utf8", errors="replace")[-40000:]
            for p in [work / "process.txt", work / main.with_suffix(".log").name]
            if p.is_file()
        )
        result = work / main.with_suffix(".pdf").name
        if code == 0 and result.exists() and inspect_pdf(result):
            shutil.copyfile(result, out)
            return True, log
        return False, log or f"pdfLaTeX exit {code}"
