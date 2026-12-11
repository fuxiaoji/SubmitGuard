"""Fixtures and a priori labels. This file never imports the checker."""

import io
import json
import re
import zipfile
from pathlib import Path

import pymupdf as pdf

HERE = Path(__file__).resolve().parent
# Initial hard defects exclude missing compiled derivative BUILD, advisory SUMMARY/REPRO and uncertain page boundaries.
# Required end states are scoped goals, not a promise of complete submission eligibility.
DATA = [
    ("A01", "初稿署名未隐藏", "iclr", "", "iclr signed", "ANON", ""),
    ("A02", "已匿名源码配带作者元数据 PDF", "iclr", "", "iclr meta", "ANON", ""),
    ("A03", "摘要超出上限一词", "plosone", "", "signed long letter", "ABSTRACT", ""),
    ("A04", "标题页无真实署名且无投稿信", "plosone", "", "", "AUTHOR LETTER", ""),
    ("A05", "插图文件不存在", "ploscomp", "", "signed broken letter", "FIGURES", ""),
    ("A06", "稿件有未定义引用键", "iclr", "", "iclr citation", "CITATIONS", ""),
    (
        "A07",
        "恰好三百词与独立投稿信",
        "plosone",
        "",
        "signed edge letter",
        "",
        "LETTER=NEEDS_AUTHOR_CONFIRMATION",
    ),
    (
        "A08",
        "终稿缺少基金披露，不检查匿名",
        "neurips",
        "",
        "neurips signed final",
        "FUNDING",
        "ANON=NOT_APPLICABLE",
    ),
    (
        "A09",
        "十页含参考文献，正文界限不明",
        "iclr",
        "",
        "iclr pages",
        "",
        "PAGES=NEEDS_AUTHOR_CONFIRMATION",
    ),
    ("A10", "正文以自然语言泄露身份", "iclr", "", "iclr leak", "ANON", ""),
    ("B01", "隐藏显式署名并核对 PDF", "iclr", "", "iclr signed", "ANON", "ANON"),
    ("B02", "清理显式 pdfauthor", "iclr", "", "iclr metadata", "ANON", "ANON"),
    ("B03", "缺少 amsmath 的数学文本", "plosone", "", "signed math letter", "", "BUILD"),
    ("B04", "补入黑板粗体符号依赖", "iclr", "", "iclr blackboard", "", "BUILD"),
    ("B05", "恢复唯一同名图表路径", "plosone", "", "signed moved letter", "FIGURES", "FIGURES"),
    (
        "B06",
        "生成可编辑投稿信草稿",
        "plosone",
        "",
        "signed",
        "LETTER",
        "LETTER=NEEDS_AUTHOR_CONFIRMATION",
    ),
    ("B07", "更正预印本显示模式", "neurips", "", "neurips preprint signed", "ANON CHECKLIST", "ANON"),
    ("B08", "加入缺失的会议样式和表格宏包", "iclr", "", "table", "STYLE", "STYLE"),
    ("B09", "复合依赖缺失与匿名", "iclr", "", "signed math blackboard", "ANON STYLE", "ANON STYLE"),
    (
        "B10",
        "缺少原始图像，禁止造图",
        "plosone",
        "",
        "signed broken",
        "FIGURES LETTER",
        "FIGURES LETTER=NEEDS_AUTHOR_CONFIRMATION",
    ),
    ("C01", "两会之间切换样式", "iclr", "neurips", "neurips", "STYLE", "STYLE"),
    (
        "C02",
        "反向迁移并保留待填清单",
        "neurips",
        "iclr",
        "iclr",
        "STYLE CHECKLIST",
        "STYLE CHECKLIST=FAIL",
    ),
    (
        "C03",
        "带身份信息转入双盲模板",
        "iclr",
        "neurips",
        "neurips signed metadata",
        "ANON STYLE",
        "ANON STYLE",
    ),
    ("C04", "迁移带数学表达式的稿件", "neurips", "iclr", "iclr math", "STYLE CHECKLIST", "STYLE"),
    ("C05", "转投后修复表格渲染", "iclr", "neurips", "neurips table", "STYLE", "STYLE"),
    ("C06", "复核计算生物学作者摘要", "ploscomp", "plosone", "signed letter", "", "SUMMARY=WARNING"),
    (
        "C07",
        "保留已有作者摘要与投稿信",
        "plosone",
        "ploscomp",
        "signed summary letter",
        "",
        "LETTER=NEEDS_AUTHOR_CONFIRMATION",
    ),
    (
        "C08",
        "同模板换刊并补投稿信草稿",
        "ploscomp",
        "plosone",
        "signed math",
        "LETTER",
        "LETTER=NEEDS_AUTHOR_CONFIRMATION SUMMARY=WARNING",
    ),
    (
        "C09",
        "双向差分与引用资源路径调整",
        "neurips",
        "iclr",
        "iclr moved signed",
        "ANON STYLE CHECKLIST FIGURES",
        "STYLE ANON FIGURES",
    ),
    (
        "C10",
        "不能由规则自动改写的超长摘要",
        "plosone",
        "ploscomp",
        "signed long summary letter",
        "ABSTRACT",
        "ABSTRACT",
    ),
]


def definitions():
    tasks = []
    gold = {}
    for id, title, v, src, mods, initial, goals in DATA:
        mode = {"A": "audit", "B": "repair", "C": "migrate"}[id[0]]
        tasks.append(
            dict(
                id=id,
                title=title,
                venue=v,
                source=src,
                variants=mods.split(),
                mode=mode,
                stage="final" if "final" in mods else "initial",
                origin="constructed",
                split="evaluation",
            )
        )
        expected = {k.partition("=")[0]: k.partition("=")[2] or "PASS" for k in goals.split()}
        if mode != "audit":
            expected["BUILD"] = "PASS"
        gold[id] = {"issues": initial.split(), "expected": expected}
    return tasks, gold


def fixture(task):
    variants = task["variants"]
    tex = (HERE.parent / "templates/main.tex").read_text("utf8")
    if "signed" not in variants:
        tex = tex.replace(r"\author{Avery Example}", r"\author{Anonymous}")
    if "metadata" not in variants:
        tex = tex.replace("pdfauthor={Avery Example}", "pdfauthor={}")
    if "math" not in variants:
        tex = tex.replace(r"\text{forecast}", "F")
    top = []
    extra = []
    files = {}
    if "neurips" in variants:
        top.append(
            r"\usepackage"
            + ("[preprint]" if "preprint" in variants else "[final]" if "final" in variants else "")
            + "{neurips_2025}"
        )
    if "iclr" in variants:
        top.append(r"\usepackage{iclr2026_conference}")
    if "letter" in variants:
        files["cover_letter.txt"] = (
            b"Dear Editor, please consider our illustrative analysis of a four-period ledger. Signed, Avery Example."
        )
    if "long" in variants or "edge" in variants:
        words = " ".join(["demand"] * (301 if "long" in variants else 300))
        tex = re.sub(
            r"(?s)(\\begin\{abstract\}).*?(\\end\{abstract\})",
            lambda m: m[1] + "\n" + words + "\n" + m[2],
            tex,
        )
    if "summary" in variants:
        extra.append(
            r"\section*{Author Summary}" + "We describe a short ledger and its forecasts. " * 20
        )
    if "blackboard" in variants:
        extra.append(r"The observations belong to $\mathbb{R}$.")
    if "citation" in variants:
        extra.append(r"See \cite{missing2023}.")
    if "leak" in variants:
        extra.append("My name is Avery Example and I wrote this manuscript.")
    if "table" in variants:
        extra.append(r"\begin{tabular}{cc}\toprule Forecast & Error\\ 6 & 0\\ \bottomrule\end{tabular}")
    if "broken" in variants or "moved" in variants:
        top.append(r"\usepackage{graphicx}")
        extra.append(r"\includegraphics[width=1cm]{plot.png}")
        if "moved" in variants:
            pix = pdf.Pixmap(pdf.csRGB, (0, 0, 16, 12), False)
            pix.clear_with(148)
            files["figures/plot.png"] = pix.tobytes("png")
    if "meta" in variants or "pages" in variants:
        with pdf.open() as d:
            for i in range(10 if "pages" in variants else 1):
                d.new_page().insert_text(
                    (40, 60), "References" if i == 9 else "Anonymous paper. Section " + str(i + 1)
                )
            if "meta" in variants:
                d.set_metadata({"author": "Avery Example"})
            files["main.pdf"] = d.tobytes(no_new_id=True)
    tex = tex.replace(r"\usepackage{hyperref}", "\n".join(top + [r"\usepackage{hyperref}"])).replace(
        r"\end{document}", "\n".join(extra + [r"\end{document}"])
    )
    files["main.tex"] = tex.encode()
    return files


def archive(files):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for k, v in files.items():
            z.writestr(zipfile.ZipInfo(k), v)
    return b.getvalue()


if __name__ == "__main__":
    tasks, gold = definitions()
    for name, data in [("test_cases.json", tasks), ("ground_truth.json", gold)]:
        (HERE / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
