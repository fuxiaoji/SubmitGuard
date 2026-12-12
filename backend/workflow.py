"""State transitions are committed after actual tool completion. No synthetic timers."""

import copy
import difflib
import io
import json
import os
import re
import shutil
import tarfile
import time
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

from .files import (
    analyze_compile_log,
    audit,
    body_hash,
    compile_latex,
    decode,
    edit_latex,
    generate_cover_letter,
    generate_highlights,
    inspect_latex,
    locate,
)
from .guides import (
    BASE,
    STYLES,
    VENUES,
    compare_rule_sets,
    extract_submission_rules,
    fetch_official_guideline,
    fetch_official_template,
    now,
    sha,
)
from .model import plan

DEPS = {
    "environ": "2efd7043a5a2ec8d495bd7575408b118ba737b9303259cffa74572d28b0da608",
    "trimspaces": "8e9907a5787d119339d60775c68d4a42e84f0b3993acf567600440dd161c52f8",
}


def dependency(k):
    p = Path(os.getenv("SG_HOME", BASE / ".local")) / "styles" / (k + ".sty")
    if p.is_file() and sha(p.read_bytes()) == DEPS[k]:
        return p.read_bytes()
    p.parent.mkdir(exist_ok=True, parents=True)
    for host in ("https://mirrors.ctan.org", "https://mirrors.tuna.tsinghua.edu.cn/CTAN"):
        try:
            res = httpx.get(
                host + "/systems/texlive/tlnet/archive/" + k + ".tar.xz",
                follow_redirects=True,
                timeout=12,
            )
            res.raise_for_status()
            with tarfile.open(fileobj=io.BytesIO(res.content), mode="r:xz") as f:
                blob = f.extractfile("tex/latex/" + k + "/" + k + ".sty").read(100000)
                if sha(blob) == DEPS[k]:
                    p.write_bytes(blob)
                    return blob
        except (httpx.HTTPError, tarfile.TarError, KeyError):
            pass
    raise RuntimeError("无法验证 TeX 依赖 " + k)


def write(p, obj):
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8")


def dump(root):
    return {
        p.relative_to(root).as_posix(): sha(p.read_bytes())
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def plan_migration(rules, mode):
    steps = []
    if mode != "audit":
        steps = [
            r["repair_tool"]
            for r in rules
            if r["status"] == "FAIL"
            and r["repair_tool"] not in ("author_review", "author_revision", "compile_latex")
        ]
        steps += ["compile_latex"]
    steps += ["verify_modified_files", "generate_manifest", "package_submission_files"]
    return [dict(id=i + 1, tool=s, after=[i] if i else []) for i, s in enumerate(steps)]


def run(t, home, save=lambda t: None, key="", rounds=3):
    start = time.perf_counter()

    def event(phase, tool, msg, status="OK", since=None, **extra):
        t.update(phase=phase)
        ms = round((time.perf_counter() - (since or start)) * 1000, 2)
        ended = datetime.now(timezone.utc)
        t["events"].append(
            dict(
                task_id=t["id"],
                phase=phase,
                tool=tool,
                message=msg,
                status=status,
                at=ended.isoformat(timespec="milliseconds"),
                ms=ms,
                started_at=(ended - timedelta(milliseconds=ms)).isoformat(timespec="milliseconds"),
                input=extra.pop("input", t["venue"]),
                outputs=extra.pop("outputs", []),
                **extra,
            )
        )
        save(t)

    src = home / "original"
    folder = home / "working"
    out = home / "out"
    out.mkdir(exist_ok=True)
    v, stage, mode = t["venue"], t["stage"], t["mode"]
    original = dump(src)
    shutil.copytree(src, folder)
    main = locate(folder)
    if not main:
        raise ValueError("未找到带 documentclass 的 TeX 主文件或 PDF")
    tex = decode(main)
    rel = main.relative_to(folder).as_posix()
    t["main"] = rel
    event("INIT", "inspect_archive", f"已建立独立副本 · {len(original)} 个文件 · {rel}", input=t["name"])
    tick = time.perf_counter()
    doc = fetch_official_guideline(v, t.get("refresh", False))
    t["guideline"] = doc
    event(
        "RESEARCH",
        "fetch_official_guideline",
        (
            "官网读取失败，相关规则按未知处理"
            if doc.get("error")
            else ("已在线读取" if t.get("refresh") else "已读取官网快照")
            + f" · {VENUES[v][0]} · {len(doc['excerpts'])} 条摘录"
        ),
        "WARNING" if doc.get("error") else "OK",
        tick,
        input=doc["url"],
    )
    tick = time.perf_counter()
    base = extract_submission_rules(doc, stage, t.get("paper_type", "research"))
    event(
        "COMPILE_RULES",
        "extract_submission_rules",
        f"{len(base) - 3} 条投稿规则 · 3 项文件检查",
        since=tick,
    )
    if t.get("provider", "offline") != "offline":
        tick = time.perf_counter()
        try:
            info = plan(t["provider"], doc, base, key)
            t["model_call"] = info
            order = info["order"]
            base.sort(key=lambda r: order.index(r["rule_id"]) if r["rule_id"] in order else len(order))
            event(
                "COMPILE_RULES",
                "model_plan",
                info["model"] + " · " + info["focus"],
                since=tick,
                usage=info["usage"],
                order=order,
            )
        except Exception as e:
            t["model_error"] = type(e).__name__
            event(
                "COMPILE_RULES",
                "model_plan",
                "模型不可用，继续按本地规则检查 · " + type(e).__name__,
                "WARNING",
                tick,
            )
    if t.get("priority"):
        applicable = {r["rule_id"] for r in base if r["status"] == "unchecked"}
        priority = [k for k in t["priority"] if k in applicable]
        base.sort(key=lambda r: priority.index(r["rule_id"]) if r["rule_id"] in priority else len(priority))
        event("COMPILE_RULES", "task_priority", "优先核验：" + ("、".join(priority) or "当前目标无对应条款"))
    if mode == "migrate":
        tick = time.perf_counter()
        old = fetch_official_guideline(t["source"], t.get("refresh", False))
        t["changes"] = compare_rule_sets(
            extract_submission_rules(old, stage, t.get("paper_type", "research")), base, rel
        )
        event(
            "COMPILE_RULES",
            "compare_rule_sets",
            f"{VENUES[t['source']][0]} → {VENUES[v][0]} · {len(t['changes'])} 项差分",
            since=tick,
        )
    tick = time.perf_counter()
    f = inspect_latex(main, folder)
    before = copy.deepcopy(base)
    t["rules"] = before
    event(
        "AUDIT",
        "inspect_latex" if tex else "inspect_pdf",
        f"{rel} · 摘要 {f['words']} 词 · "
        + (str(f["doc"]["pages"]) + " 页" if f["doc"] else "无对应 PDF"),
        since=tick,
    )
    for r in before:
        tick = time.perf_counter()
        audit([r], f, stage, f["author"])
        event(
            "AUDIT",
            r["verification_tool"],
            r["requirement"] + " · " + r["evidence"][0] if r["evidence"] else r["requirement"],
            r["status"],
            tick,
            input=rel,
        )
    tick = time.perf_counter()
    t["plan"] = plan_migration(before, mode)
    event("PLAN", "plan_migration", " → ".join(o["tool"] for o in t["plan"]), since=tick)
    actions = {}
    pdfout = out / "manuscript.pdf"
    changed = tex
    compiled = None
    build_warnings = []
    blocked = any(f["styles"].get(k) not in (None, digest) for k, _, digest in STYLES.values())
    if mode != "audit" and tex:
        tick = time.perf_counter()
        changed, actions = edit_latex(tex, f, before, v, stage)
        if v in STYLES and any(
            x["rule_id"] == "STYLE" and x["status"] not in ("UNKNOWN", "NOT_APPLICABLE") for x in before
        ):
            try:
                style = STYLES[v][0] + ".sty"
                stylepath = main.parent / style
                data = fetch_official_template(v)
                if stylepath.exists() and sha(stylepath.read_bytes()) != sha(data):
                    raise ValueError("同名样式不同，请作者复核")
                stylepath.write_bytes(data)
                if v == "neurips":
                    for dep in DEPS:
                        dst = main.parent / (dep + ".sty")
                        if not dst.exists():
                            dst.write_bytes(dependency(dep))
                        if sha(dst.read_bytes()) != DEPS[dep]:
                            raise ValueError("宏包校验值不符")
                event(
                    "EXECUTE",
                    "fetch_official_template",
                    style + " · SHA-256 已核对",
                    since=tick,
                    outputs=[style],
                )
            except Exception as e:
                blocked = True
                event(
                    "EXECUTE",
                    "fetch_official_template",
                    "样式获取或核验失败 · " + type(e).__name__,
                    "WARNING",
                    tick,
                )
        tick = time.perf_counter()
        if changed != tex:
            main.write_text(changed, encoding="utf8")
        event(
            "EXECUTE",
            "edit_latex",
            "；".join(actions.values()) or "无需修改可安全处理的源码字段",
            since=tick,
            outputs=[rel],
        )
        if any(r["rule_id"] == "LETTER" and r["status"] == "FAIL" for r in before):
            tick = time.perf_counter()
            letter = folder / "cover_letter_DRAFT.docx"
            generate_cover_letter(f["title"], VENUES[v][0], letter)
            shutil.copyfile(letter, out / letter.name)
            actions["LETTER"] = "仅生成草稿，正式投稿信需作者确认"
            event(
                "EXECUTE", "generate_cover_letter", actions["LETTER"], since=tick, outputs=[letter.name]
            )
        if f["abstract"]:
            tick = time.perf_counter()
            (out / "highlights_DRAFT.txt").write_text(
                generate_highlights(f["abstract"]), encoding="utf8"
            )
            event(
                "EXECUTE",
                "generate_highlights",
                "从原摘要摘录候选要点 · 可选草稿",
                since=tick,
                outputs=["highlights_DRAFT.txt"],
            )
        if blocked:
            compiled = False
            event(
                "VERIFY",
                "verify_template",
                "模板或依赖未通过校验，已停止编译，请核对文件来源",
                "WARNING",
                time.perf_counter(),
            )
        for i in range(1, 1 + (0 if blocked else rounds)):
            tick = time.perf_counter()
            try:
                compiled, log = compile_latex(main, folder, pdfout)
            except Exception as e:
                compiled = False
                log = "编译器不可用 · " + type(e).__name__ + " " + str(e)[:170]
            path = out / f"compile-{i}.log"
            path.write_text(log, encoding="utf8")
            clue = next(
                (
                    s.strip()
                    for s in log.splitlines()
                    if any(
                        e in s
                        for e in (
                            "Undefined control sequence",
                            "LaTeX Error",
                            "Fatal error",
                            "Emergency stop",
                        )
                    )
                ),
                log[:100],
            )
            event(
                "EXECUTE",
                "compile_latex",
                f"第 {i} 轮 · " + ("PDF 生成成功" if compiled else clue),
                "OK" if compiled else "FAIL",
                tick,
                outputs=[path.name] + ([pdfout.name] if compiled else []),
            )
            if compiled:
                if re.search(
                    r"Rerun to get|Please \(re\)run|undefined references|Citation .* undefined|There were undefined citations",
                    log,
                    re.I,
                ):
                    build_warnings.append(
                        "已生成 PDF，日志提示需重跑或核对引用、书签。请在完整的 TeX 环境中定稿。"
                    )
                    event(
                        "VERIFY",
                        "analyze_compile_log",
                        build_warnings[-1],
                        "WARNING",
                        time.perf_counter(),
                    )
                actions["BUILD"] = f"第 {i} 轮生成 PDF 并重新解析"
                break
            tick = time.perf_counter()
            pkg = analyze_compile_log(log, changed)
            if not pkg or i >= rounds:
                event(
                    "VERIFY",
                    "analyze_compile_log",
                    "轮次已用完或无可靠补丁，保留日志供人工处理",
                    "WARNING",
                    tick,
                )
                break
            changed = changed.replace(
                r"\begin{document}", r"\usepackage{" + pkg + "}\n" + r"\begin{document}", 1
            )
            main.write_text(changed, encoding="utf8")
            event(
                "REPLAN",
                "analyze_compile_log",
                "根据未定义命令补入 " + pkg + "，重新编译",
                since=tick,
                outputs=[rel],
            )
        if main.with_suffix(".pdf").is_file():
            main.with_suffix(".pdf").unlink()
        if compiled:
            shutil.copyfile(pdfout, main.with_suffix(".pdf"))
    elif f["doc"]:
        shutil.copyfile(main.with_suffix(".pdf") if tex else main, pdfout)
    tick = time.perf_counter()
    afterdata = inspect_latex(main, folder, pdfout if pdfout.exists() else None, compiled is False)
    final = audit(copy.deepcopy(base), afterdata, stage, f["author"])
    for r, b in zip(final, before):
        if r["rule_id"] == "BUILD":
            r["evidence"].extend(build_warnings)
        if blocked and r["rule_id"] == "STYLE":
            r.update(status="UNKNOWN", evidence=["模板或依赖未通过完整性校验，未编译"])
        r.update(before=b["status"], prior_evidence=b["evidence"], action=actions.get(r["rule_id"], ""))
    if original != dump(src):
        raise RuntimeError("原稿校验和改变，停止交付")
    if tex:

        def protected(x):
            return re.sub(
                r"(\\includegraphics(?:\[[^\]]*\])?\{)[^}]+}",
                r"\1}",
                x.partition(r"\begin{document}")[2],
            )

        if protected(tex) != protected(changed):
            raise RuntimeError("正文保护校验失败")
        (out / "main.tex").write_text(changed, encoding="utf8")
    t["compiled"] = compiled
    t["rules"] = final
    t["diff"] = "".join(
        difflib.unified_diff(
            tex.splitlines(True), changed.splitlines(True), "original/" + rel, "working/" + rel
        )
    )
    t["checksums"] = {
        "original": original,
        "working": dump(folder),
        "body_before": body_hash(tex),
        "body_after": body_hash(changed),
    }
    event(
        "VERIFY",
        "verify_modified_files",
        "原始文件哈希一致 · 已核验正文与文件引用" + (" · 已重读 PDF" if afterdata["doc"] else ""),
        since=tick,
    )
    for x in t["changes"]:
        r = next((r for r in final if r["rule_id"] == x["rule_id"]), None)
        if r:
            x["action"] = (r["action"] or x["action"]) + " · " + r["status"]
    counts = {
        s: sum(r["status"] == s for r in final)
        for s in ("PASS", "FAIL", "UNKNOWN", "WARNING", "NEEDS_AUTHOR_CONFIRMATION", "NOT_APPLICABLE")
    }
    t["summary"] = (
        f"通过 {counts['PASS']} 项，未通过 {counts['FAIL']} 项，未知 {counts['UNKNOWN']} 项。建议与待确认事项共 {counts['WARNING'] + counts['NEEDS_AUTHOR_CONFIRMATION']} 项。"
    )
    tick = time.perf_counter()
    (out / "changes.diff").write_text(t["diff"], encoding="utf8")
    (out / "review.txt").write_text(
        t["summary"]
        + "\n仅核验已列出的规则。交付包含内部差异、草稿和可能暴露身份的文件，不能直接上传匿名投稿系统。\n"
        + "\n".join(build_warnings)
        + "\n\n"
        + "\n\n".join(
            f"{r['status']}  {r['requirement']}\n" + "\n".join(r["evidence"]) + "\n" + r["source_url"]
            for r in final
        ),
        encoding="utf8",
    )
    write(
        out / "manifest.json",
        dict(
            files=t["checksums"],
            needs_review=[r["rule_id"] for r in final if r["status"] not in ("PASS", "NOT_APPLICABLE")],
            draft_only=True,
        ),
    )
    event(
        "DELIVER", "generate_manifest", t["summary"], since=tick, outputs=["manifest.json", "review.txt"]
    )
    write(
        out / "report.json",
        {
            k: t[k]
            for k in (
                "id",
                "name",
                "venue",
                "source",
                "stage",
                "mode",
                "rules",
                "changes",
                "plan",
                "summary",
                "events",
                "guideline",
                "model_call",
                "compiled",
            )
            if k in t
        },
    )
    tick = time.perf_counter()
    bundle = out / "SubmitGuard-review.zip"
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                z.write(path, "project/" + path.relative_to(folder).as_posix())
        for path in sorted(out.iterdir()):
            if path != bundle and path.name not in ("main.tex", "manuscript.pdf"):
                z.write(path, "review/" + path.name)
    with zipfile.ZipFile(bundle) as z:
        if z.testzip():
            raise ValueError("交付包完整性检查失败")
    t["artifacts"] = [
        dict(name=p.name, size=p.stat().st_size, url=f"/api/tasks/{t['id']}/files/{p.name}")
        for p in sorted(out.iterdir())
    ]
    t["elapsed_ms"] = round((time.perf_counter() - start) * 1000, 2)
    t["state"] = "DONE"
    event(
        "DELIVER",
        "package_submission_files",
        f"{len(t['artifacts'])} 项输出 · ZIP 校验通过",
        since=tick,
        outputs=[bundle.name],
    )
    return t


def new_task(
    id,
    name,
    venue,
    mode="audit",
    stage="initial",
    source="",
    provider="offline",
    refresh=False,
    paper_type="research",
):
    return dict(
        id=id,
        name=name,
        venue=venue,
        mode=mode,
        stage=stage,
        source=source,
        provider=provider,
        refresh=refresh,
        paper_type=paper_type,
        state="RUNNING",
        phase="INIT",
        created_at=now(),
        events=[],
        rules=[],
        changes=[],
        diff="",
        artifacts=[],
        summary="",
    )
