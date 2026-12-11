// Small, source-bound subset of the local engine. No PDF or network access.
window.SGAudit = (() => {
  "use strict";
  const definitions = {
    ANON: ["匿名与作者信息", /all submissions must be anonymized|all submitted papers should be anonymous/i, "check_anonymity", ["initial","revision"]],
    STYLE: ["会议样式", /(?:You must format your submission using the (NeurIPS) (\d{4}) LaTeX style file|To prepare your submission to (ICLR) (\d{4}), please use the LaTeX style files)/i, "inspect_latex"],
    PAGES: ["初投稿正文页数", /main text (?:of a submitted paper is limited to|should be) (nine|ten|\d+) (?:content )?pages/i, "count_pages", ["initial"]],
    CHECKLIST: ["论文检查清单", /authors are required to complete a paper checklist/i, "check_required_attachments", ["initial"]],
    FUNDING: ["基金披露", /all camera-ready papers must include a funding disclosure/i, "inspect_latex", ["final"]],
    FINAL_PAGES: ["讨论期与终稿正文页数", /during the discussion\/rebuttal phase and for the camera ready, the page limit will be increased to (\d+) pages/i, "count_pages", ["revision","final"]],
    REPRO: ["可复现性声明", /authors are strongly encouraged to include a paragraph-long Reproducibility Statement/i, "inspect_latex"],
    ABSTRACT: ["英文摘要词数", /(?:it must not exceed|not exceed) (\d+) words/i, "count_abstract_words"],
    AUTHOR: ["标题页作者署名", /enter author names on the title page of the manuscript/i, "inspect_latex"],
    LETTER: ["独立投稿信", /upload a cover letter as a separate file in the online system/i, "check_required_attachments", ["initial","revision"]],
    SUMMARY: ["非技术性作者摘要", /all authors of research articles include a (\d+)[–-](\d+) word non-technical summary/i, "count_author_summary"]
  };
  const expected = {
    neurips: ["ANON","STYLE","PAGES","CHECKLIST","FUNDING"],
    iclr: ["ANON","STYLE","PAGES","FINAL_PAGES","REPRO"],
    plosone: ["ABSTRACT","AUTHOR","LETTER"],
    ploscomp: ["ABSTRACT","AUTHOR","LETTER","SUMMARY"]
  };

  function compile(doc, stage) {
    return expected[doc.venue].map(rule_id => {
      const [label, pattern, verification_tool, stages = ["initial","revision","final"]] = definitions[rule_id];
      const found = doc.excerpts.map(text => ({text, match: pattern.exec(text)})).filter(v => v.match);
      const unique = new Set(found.map(({match}) => JSON.stringify(match.slice(1))));
      const rule = {rule_id, requirement: label, verification_tool, submission_stage: stages, manuscript_type:"research",
        mandatory: !["REPRO","SUMMARY"].includes(rule_id), source_url:doc.url,
        source_excerpt:found.map(item=>item.text).join(" | "), retrieved_at:doc.retrieved_at,
        parameters:{}, status:null, evidence:"", lines:[], file:"main.tex"};
      if (unique.size !== 1) {
        rule.status = "UNKNOWN";
        rule.evidence = unique.size ? "摘录中有相互冲突的参数。" : "现有摘录未能识别这一条款。";
        rule.action = "请核实官方指南。";
        return rule;
      }
      const [,a,b,c,d] = found[0].match;
      if (rule_id === "STYLE") {
        const style = a ? "neurips_" + b : "iclr" + d + "_conference";
        if ((a || c).toLowerCase() !== doc.venue || !doc.name.includes(b || d)) {
          Object.assign(rule,{status:"UNKNOWN",evidence:"样式名称或年份与目标版本不符。",action:"请核实样式版本。"});
          return rule;
        }
        rule.parameters.style = style;
      }
      if (rule_id.endsWith("PAGES")) rule.parameters.max_pages = ({nine:9,ten:10})[a.toLowerCase()] || Number(a);
      if (rule_id === "ABSTRACT") rule.parameters.max_words = Number(a);
      if (rule_id === "SUMMARY") rule.parameters = {min_words:Number(a),max_words:Number(b)};
      if (!stages.includes(stage)) {
        Object.assign(rule,{status:"NOT_APPLICABLE",evidence:"当前投稿阶段不适用此条款。",action:"切换阶段后将重新判定。"});
      }
      return rule;
    });
  }

  // The two public fixtures use simple one-line metadata, with no custom macros.
  const authorField = /\\author\s*\{([^{}]*)\}/;
  const pdfField = /pdfauthor\s*=\s*\{([^{}]*)\}/;
  const named = text => Boolean(text?.trim()) && !/^anonymous(?: authors?)?$/i.test(text.trim());
  function check(rule, files) {
    if (rule.status) return rule;
    const src = files["main.tex"].split(/\r?\n/).map(l => l.replace(/(^|[^\\])%.*/, "$1"));
    const find = re => src.findIndex(line=>re.test(line)) + 1;
    const text = src.join("\n");
    const result = (status,evidence,action,lines=[],file="main.tex") =>
      ({...rule,status,evidence,action,lines:lines.filter(Boolean),file});
    const field = text.match(authorField)?.[1];
    const author = named(field) ? find(authorField) : 0;
    const meta = named(text.match(pdfField)?.[1]) ? find(pdfField) : 0;
    const p = rule.parameters;
    switch (rule.rule_id) {
      case "ANON": {
        const labels = [meta && "第 " + meta + " 行的 pdfauthor",author && "第 " + author + " 行的作者字段"].filter(Boolean);
        return labels.length ? result("FAIL", labels.join("、") + "含有署名。","清除署名后，还要复核成稿及正文中的身份线索。",[meta,author])
          : result("UNKNOWN","源码作者字段未见实名。这里没有编译后的 PDF。","请复核 PDF 首页、元数据、致谢和自引。",[find(authorField),find(pdfField)]);
      }
      case "STYLE": {
        const line = find(new RegExp("\\\\usepackage(?:\\[[^\\]]*\\])?\\{"+p.style+"\\}"));
        return line ? result("PASS","已在源码中引用 "+p.style+"。","此处只核对样式引用，未验证样式文件和排版。",[line])
          : result("FAIL","未找到 "+p.style+" 的样式引用。","请使用目标年份的官方样式，并在本地复编译。",[find(/\\documentclass/),find(/\\usepackage/)]);
      }
      case "PAGES": case "FINAL_PAGES":
        return result("UNKNOWN","指南正文上限为 "+p.max_pages+" 页。当前示例没有 PDF。","请对照官方指南划分正文与附录后计页。");
      case "CHECKLIST": {
        const line = find(/\\(?:section\*?|input|include)\{[^}]*checklist/i);
        return line ? result("NEEDS_AUTHOR_CONFIRMATION","找到清单引用。","请逐项确认清单内容。",[line])
          : result("FAIL","在正文和附件目录中均未找到论文检查清单。","请在官方模板中逐项填写清单。");
      }
      case "FUNDING":
        return result("NEEDS_AUTHOR_CONFIRMATION","基金披露内容需要作者本人确认。","请核实资金来源以及需要披露的利益关系。",[find(/funding disclosure/i)]);
      case "REPRO": {
        const line = find(/\\section\*?\{Reproducibility Statement\}/i);
        return line ? result("PASS","已找到可复现性声明章节。","请确认复现说明是否充分。",[line])
          : result("WARNING","没有识别到独立的可复现性声明章节。","指南建议补充一段复现说明。");
      }
      case "ABSTRACT": {
        const abstract = text.match(/\\begin\{abstract\}([\s\S]*?)\\end\{abstract\}/)?.[1];
        if (!abstract?.trim()) return result("UNKNOWN","未识别到摘要环境。","请人工核对摘要位置。");
        const words = abstract.match(/[a-zA-Z0-9]+(?:['’-][a-zA-Z0-9]+)*/g)?.length || 0;
        const start = find(/\\begin\{abstract\}/), end = find(/\\end\{abstract\}/);
        const pass = words <= p.max_words;
        return {...result(pass?"PASS":"FAIL","英文摘要共 "+words+" 词，上限 "+p.max_words+" 词。",pass?"按英文单词计数，连字符连接词计为一个词。":"请作者精简摘要。",Array.from({length:end-start+1},(_,i)=>start+i)),observed_words:words};
      }
      case "AUTHOR":
        return author && find(/\\maketitle/) ? result("PASS","已找到署名和标题生成命令。","请复核成稿上的署名顺序。",[author,find(/\\maketitle/)])
          : result("FAIL","未发现可用于标题页的真实署名。","请作者核实署名顺序和单位后补入。",[find(authorField)]);
      case "LETTER": {
        const file = Object.keys(files).find(f=>/^cover[_ -]?letter\./i.test(f));
        return file ? result("NEEDS_AUTHOR_CONFIRMATION","存在独立投稿信样稿，内容还没签认。","请核实收件人、署名和声明。",[1],file)
          : result("FAIL","示例目录中没有独立投稿信。","请准备独立文件并核实信中声明。");
      }
      case "SUMMARY":
        return result("WARNING","未发现单独的作者摘要。摘录给出的长度为 "+p.min_words+"–"+p.max_words+" 词。","请依据研究论文的最新要求，核实是否需要面向非专业读者的说明。");
      default: return result("UNKNOWN","缺少适用的检查器。","请核实原文。");
    }
  }

  function anonymize(tex) {
    return tex.replace(authorField,"\\author{Anonymous Authors}").replace(pdfField,"pdfauthor={}");
  }
  return {compile,check,anonymize};
})();
