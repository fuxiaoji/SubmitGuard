"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const elem = (name, className, value) => {
    const el = document.createElement(name);
    if (className) el.className=className;
    if (value !== undefined) el.textContent=value;
    return el;
  };
  if (!window.SUBMITGUARD_DATA || !window.SGAudit) {
    $("error").hidden=false;
    $("error").textContent="未能加载示例或规则文件，请检查网络后刷新页面。";
    $("run").disabled=true;
    return;
  }
  const {venues,samples}=window.SUBMITGUARD_DATA;
  const {compile,check,anonymize}=window.SGAudit;
  const statusNames={PASS:"通过",FAIL:"未通过",UNKNOWN:"未知",WARNING:"建议",NOT_APPLICABLE:"不适用",NEEDS_AUTHOR_CONFIRMATION:"待确认"};
  const labels={initial:"初次投稿",revision:"返修",final:"终稿"};
  let report, selected, files, changes=[], previous=[];
  for (const [id,item] of Object.entries(samples)) $("sample").add(new Option(item.name,id));
  for (const [id,item] of Object.entries(venues)) $("venue").add(new Option(item.name,id));

  function save(name,content,mime) {
    const blob=new Blob([content],{type:mime+";charset=utf-8"});
    const a=elem("a");
    a.href=URL.createObjectURL(blob);a.download=name;
    document.body.append(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(a.href),2000);
  }
  function showTab(id) {
    for (const tab of ["source","log"]) {
      $(tab).hidden=tab!==id;
      $("show-"+tab).setAttribute("aria-pressed",String(tab===id));
    }
  }
  function renderCode() {
    const file=$("file").value;
    const rule=report.rules.find(r=>r.rule_id===selected);
    const code=$("code");
    code.replaceChildren();
    const refs=rule?.file===file?rule.lines:[];
    files[file].trimEnd().split(/\r?\n/).forEach((line,n)=>{
      const hit=refs.includes(n+1);
      const row=elem("div",hit?"line hit "+rule.status:"line");
      row.append(elem("span","number",n+1),elem("code","",line));
      code.append(row);
    });
    const first=code.querySelector(".hit");
    code.scrollTop=first ? first.offsetTop-40 : 0;
    $("changebar").hidden=!changes.length;
  }
  function renderRules() {
    const root=$("rules");
    root.replaceChildren();
    const total=report.rules.filter(r=>r.status!=="NOT_APPLICABLE").length;
    const passed=report.rules.filter(r=>r.status==="PASS").length;
    const failed=report.rules.filter(r=>r.status==="FAIL").length;
    $("summary").textContent=total+" 项适用，"+passed+" 项通过，"+failed+" 项未通过";
    $("sourceDate").textContent="指南快照 "+report.retrieved_at.slice(0,10);
    $("guideLink").href=report.source_url;
    for (const rule of report.rules) {
      const active=rule.rule_id===selected;
      const item=elem("article","rule "+rule.status+(active?" active":""));
      const button=elem("button","toggle");
      button.id="rule-"+rule.rule_id;
      button.setAttribute("aria-expanded",String(active));
      const name=elem("strong","",rule.requirement);
      if (rule.parameters.max_pages) name.append(elem("small","","≤ "+rule.parameters.max_pages+" 页"));
      if (rule.parameters.max_words && !rule.parameters.min_words) name.append(elem("small","","≤ "+rule.parameters.max_words+" 词"));
      button.append(elem("span","dot"),name,elem("span","state",statusNames[rule.status]),elem("span","arrow"));
      button.onclick=()=>{
        selected=active ? null : rule.rule_id;
        if (selected) {
          $("file").value=rule.file;
          showTab("source");
        }
        renderRules();renderCode();
        $(button.id).focus({preventScroll:true});
      };
      item.append(button);
      if (active) {
        const info=elem("div","info");
        const location=rule.lines.length ? rule.file+" · L"+rule.lines.join(", L") : rule.verification_tool;
        const evidence=elem("p","evidence",rule.evidence);
        info.append(elem("code","location",location),evidence);
        if (rule.source_excerpt) info.append(elem("blockquote","",rule.source_excerpt));
        info.append(elem("p","advice",rule.action));
        if (rule.rule_id==="ANON" && rule.status==="FAIL") {
          const repair=elem("button","button repair","清除署名并复核");
          repair.onclick=()=>run("repair");
          info.append(repair);
        }
        if (rule.rule_id==="ANON" && changes.length) {
          const undo=elem("button","text revert","恢复原稿并复核");
          undo.onclick=reset;info.append(undo);
        }
        item.append(info);
      }
      root.append(item);
    }
  }
  function renderLog() {
    const list=$("log");list.replaceChildren();
    report.events.forEach(event=>{
      const item=elem("li");
      const head=elem("div","row");
      head.append(elem("strong","",event.label),elem("time","",event.ms.toFixed(2)+" ms"));
      item.append(head,elem("code","",event.tool),elem("p","",event.message));
      list.append(item);
    });
  }
  function run(mode="audit") {
    const sample=$("sample").value, venue=$("venue").value, stage=$("stage").value;
    const events=[];
    function step(tool,label,fn,describe) {
      const at=new Date().toISOString(), start=performance.now();
      const result=fn();
      events.push({tool,label,at,ms:+(performance.now()-start).toFixed(3),message:describe(result)});
      return result;
    }
    const doc=step("read_snapshot","读取指南快照",()=>venues[venue],d=>d.name+"，"+d.excerpts.length+" 条英文摘录");
    const specs=step("extract_submission_rules","提取规则",()=>compile(doc,stage),r=>labels[stage]+"，识别 "+r.filter(x=>x.source_excerpt).length+" 条");
    const title=step("inspect_latex","读取示例工程",()=>files["main.tex"].match(/\\title\{([^{}]+)\}/)?.[1],()=>Object.keys(files).join("、"));
    if (mode==="repair") {
      previous=report.rules.map(r=>({rule_id:r.rule_id,status:r.status,evidence:r.evidence}));
      step("anonymize","清理示例署名",()=>{
        const old=files["main.tex"];
        const edited=anonymize(old);
        const before=old.split("\n");
        changes=edited.split("\n").flatMap((line,i)=>line===before[i]?[]:[{file:"main.tex",line:i+1,before:before[i],after:line}]);
        files["main.tex"]=edited;
        return changes;
      },items=>"工作副本修改 "+items.length+" 行。原稿保持不变。");
    }
    const rules=specs.map(rule=>rule.status?rule:step(rule.verification_tool,rule.requirement,()=>check(rule,files),r=>statusNames[r.status]+"。"+r.evidence));
    const complete=step("generate_manifest","汇总核验结果",()=>rules.reduce((acc,r)=>{acc[r.status]=(acc[r.status]||0)+1;return acc;},{}),x=>Object.entries(x).map(([k,n])=>statusNames[k]+" "+n).join("，"));
    report={mode:"browser-demo",scope:"仅核验公开源码和附件，未联网检索、调用模型或编译 PDF。",sample,title,
      stage,venue,venue_name:doc.name,source_url:doc.url,source_sha256:doc.sha256,retrieved_at:doc.retrieved_at,
      created_at:new Date().toISOString(),files:Object.keys(files),changes,previous,rules,counts:complete,events};
    selected=(mode==="repair"?rules.find(r=>r.rule_id==="ANON"):rules.find(r=>r.status==="FAIL"))?.rule_id || rules[0].rule_id;
    $("file").replaceChildren(...Object.keys(files).map(file=>new Option(file,file)));
    $("file").value=rules.find(rule=>rule.rule_id===selected)?.file || "main.tex";
    $("download").disabled=false;
    renderRules();renderLog();showTab("source");renderCode();
  }
  function reset() {
    changes=[];previous=[];
    files={...samples[$("sample").value].files};
    run();
  }
  $("show-source").onclick=()=>{showTab("source");renderCode();};
  $("show-log").onclick=()=>showTab("log");
  $("download").onclick=()=>save("SubmitGuard-"+report.sample+"-"+report.venue+"-"+report.stage+".json",JSON.stringify(report,null,2),"application/json");
  $("saveFile").onclick=()=>save($("file").value,files[$("file").value],"text/plain");
  $("undo").onclick=reset;
  $("file").onchange=renderCode;
  $("config").onsubmit=e=>{e.preventDefault();run();$("show-log").click();};
  $("sample").onchange=reset;
  $("venue").onchange=$("stage").onchange=reset;
  $("help").onclick=()=>$("instructions").showModal();
  $("close").onclick=()=>$("instructions").close();
  reset();
})();
