import { useEffect, useRef, useState } from 'react'
import { AlertTriangle, ArrowDownToLine, ArrowRight, ArrowUpRight, BookOpenText, Check, ChevronDown, CircleAlert, CircleCheckBig, CircleDashed, CircleHelp, Clock3, Download, FileArchive, FileCode2, FileText, Files, GitCompareArrows, ListChecks, LoaderCircle, PackageCheck, ShieldQuestion, WandSparkles, X } from 'lucide-react'
import { api, go, http, message, modes, phases, providers, sizeLabel, stageNames, venueName, type Task, type Status, type Config, type Change, type Rule, type Artifact } from './model'
import { ErrorNote } from './Workspace'

const statusInfo = {
  PASS: ['通过','good',CircleCheckBig], FAIL: ['未通过','bad',CircleAlert],
  WARNING: ['警告','warn',AlertTriangle], UNKNOWN: ['未知','neutral',CircleHelp],
  NOT_APPLICABLE: ['不适用','neutral',CircleDashed], NEEDS_AUTHOR_CONFIRMATION: ['待作者确认','warn',ShieldQuestion],
} as const
const changeInfo = {Add:['新增','good'],Remove:['移除','bad'],Modify:['修改','warn'],Keep:['保持','neutral'],Unknown:['未知','neutral']} as const
const unresolved = (r:Rule) => !['PASS','NOT_APPLICABLE'].includes(r.status)
const text = (v:unknown) => v==null ? '' : typeof v==='object' ? JSON.stringify(v) : String(v)
const title = (rule:Rule) => rule.requirement || rule.rule_id
function StatusTag({status}:{status:Status}) {
  const [label,color,Icon]=statusInfo[status] || statusInfo.UNKNOWN
  return <span className={'tag '+color}><Icon size={13}/>{label}</span>
}
function Source({url, label='查看官方指南'}: {url?:string;label?:string}) {
  return http(url) ? <a href={url} className="link" target="_blank" rel="noreferrer">{label} <ArrowUpRight size={14}/></a> : <span className="subtle">暂无可核验的外部链接</span>
}
function Evidence({r}: {r:Rule}) {
  return <div className="evidence">
    <div className="between"><h4><BookOpenText size={15}/>规则来源</h4><Source url={r.source_url}/></div>
    <blockquote>{r.source_excerpt || '未获取到规则原文，请手动确认。'}</blockquote>
    <p className="subtle">{r.rule_id}{r.retrieved_at && ' · 采集于 '+r.retrieved_at.slice(0,10)}{r.category==='integrity'?' · 文件完整性':r.mandatory===false?' · 建议项':''}</p>
    {r.condition && <p className="detail-line">适用条件　{text(r.condition).split(' / ').map(k=>stageNames[k]||k).join('、')}</p>}
    <h4><Files size={15}/>文件证据</h4>
    {r.evidence?.length ? <ul>{(Array.isArray(r.evidence)?r.evidence:[r.evidence]).map((v,i)=><li key={i}>{text(v)}</li>)}</ul> : <p>暂无可用证据。</p>}
    {(r.before!==r.status && r.before || r.action) && <><h4><WandSparkles size={15}/>执行与复核</h4>
      {r.prior_evidence?.length && <p className="detail-line">原稿证据　{r.prior_evidence.join('；')}</p>}<div className="flow">{r.before&&<><StatusTag status={r.before}/><ArrowRight size={14}/><StatusTag status={r.status}/></>}{r.action && <span>{text(r.action)}</span>}</div></>}
    <div className="tool-ids">{r.verification_tool&&<span>核验工具 <code>{r.verification_tool}</code></span>}{r.repair_tool && <span>修复方式 <code>{r.repair_tool}</code></span>}</div>
  </div>
}
function Rules({t}: {t:Task}) {
  const [filter,setFilter]=useState('all')
  const [open,setOpen]=useState<number>()
  const shown=t.rules.filter(r=>filter==='all'||(filter==='issues'?unresolved(r):r.status===filter))
  const count = t.rules.filter(unresolved).length
  return <section className="sheet rules">
    <div className="between sheet-head"><h3>规则核验 <span className="num">{t.rules.length}</span></h3>
      <div className="filters">{[['all','全部'],['issues','待处理 '+count],['PASS','通过 '+t.rules.filter(r=>r.status==='PASS').length]].map(([v,label])=>
        <button key={v} aria-pressed={filter===v} onClick={()=>{setOpen(undefined);setFilter(v)}}>{label}</button>)}</div>
    </div>
    {!shown.length && <div className="empty"><ListChecks/><p>{t.rules.length?'该筛选条件下没有规则。':'尚未取得规则，请查看工具活动。'}</p></div>}
    {shown.map((r,i)=><div className="rule" key={r.rule_id+i}>
      <button className="rule-row" data-testid="rule-row" aria-expanded={open===i} onClick={()=>setOpen(open===i?undefined:i)}>
        <div className="grow"><strong>{title(r)}</strong><span className="one-line">{r.evidence?.length?text(r.evidence[0]):r.rule_id}</span></div>
        <div className="rule-badges">{r.before && r.before!==r.status && <span className="subtle">已变更</span>}<StatusTag status={r.status}/></div>
        <ChevronDown size={16}/>
      </button>
      {open===i&&<Evidence r={r}/>}
    </div>)}
  </section>
}
function Diff({diff}: {diff:string}) {
  return <section className="sheet diff">
    <div className="sheet-head between"><h3>源码差异</h3><span className="subtle">− 原文件　+ 修改副本</span></div>
    {diff?<pre tabIndex={0}>{diff.split('\n').map((line,i)=><span className={line.startsWith('@@')?'scope':line.startsWith('+')?'addition':line.startsWith('-')?'deletion':''} key={i}>{line||' '}</span>)}</pre>:
    <p className="blank">本次任务没有可展示的文本差异。</p>}
  </section>
}
function VenueDiff({t,config}: {t:Task;config:Config}) {
  const [open,setOpen]=useState<number>()
  const from=config.venues.find(v=>v.id===t.source)
  const to=config.venues.find(v=>v.id===t.venue)
  return <>
    {t.mode==='migrate' && <section className="sheet comparison">
      <div className="comparison-head"><strong>{venueName(config,t.source)}</strong><ArrowRight size={17}/><strong>{venueName(config,t.venue)}</strong></div>
      {!t.changes.length && <p className="blank">没有可展示的规则差异。</p>}
      {t.changes.map((change:Change,i)=>{
        const [label,color]=changeInfo[change.kind] || changeInfo.Unknown
        const rule=t.rules.find(r=>r.rule_id===change.rule_id)
        return <div className="rule" key={change.rule_id+i}>
          <button className="change-row" data-testid="change-row" aria-expanded={open===i} onClick={()=>setOpen(open===i?undefined:i)}>
            <div>{text(change.from)||'—'}</div><span className={'tag '+color}>{label}</span><div>{text(change.to)||'—'}</div><ChevronDown size={15}/>
          </button>
          {open===i&&<div className="evidence">
            <div className="between"><h4>{change.rule_id}</h4>{rule && <StatusTag status={rule.status}/>}</div>
            <p>{change.action || '请核对两份指南的适用范围。'}</p>
            <div className="tool-ids"><span>影响文件　{change.files?.join('、')||'未确定'}</span>{rule?.action&&<span>实际操作　{text(rule.action)}</span>}</div>
            <div className="flow"><Source label="原刊指南" url={from?.url}/><Source label="目标指南" url={to?.url||change.source_url}/></div>
          </div>}
        </div>
      })}
    </section>}
    <Diff diff={t.diff}/>
  </>
}
const artifactURL = (a:Artifact) => {
  try {const u = new URL(a.url, location.origin);return u.origin===location.origin && u.pathname.startsWith('/api/') ? u.href:undefined} catch{return undefined}
}
function Preview({file,close}: {file:Artifact;close:()=>void}) {
  const [url,setUrl]=useState('')
  const [error,setError]=useState('')
  const [body,setBody]=useState('')
  const panel=useRef<HTMLDivElement>(null)
  useEffect(()=>{panel.current?.scrollIntoView({block:'start'})},[url,body,error])
  const pdf = /\.pdf$/i.test(file.name)
  useEffect(()=>{
    const ctrl=new AbortController()
    let blobUrl=''
    const request=async()=>{
      const path = artifactURL(file)
      if (!path) throw new Error('文件地址无效。')
      const res=await fetch(path,{signal:ctrl.signal})
      if(!res.ok) throw new Error('文件暂不可用，请重试。')
      const blob=await res.blob()
      if(ctrl.signal.aborted)return
      if (pdf) {blobUrl=URL.createObjectURL(new Blob([blob], {type:'application/pdf'}));setUrl(blobUrl)}
      else setBody((await blob.slice(0,180000).text())+(blob.size>180000?'\n… 预览已截断，请下载完整文件。':''))
    }
    request().catch(e=>{if(!ctrl.signal.aborted)setError(message(e))})
    return ()=>{ctrl.abort();if(blobUrl)URL.revokeObjectURL(blobUrl)}
  },[file,pdf])
  return <div className="sheet preview" ref={panel}><div className="between sheet-head"><h3>{file.name}</h3><button aria-label="关闭预览" className="icon-btn" onClick={close}><X/></button></div>
    {error?<ErrorNote text={error}/>:pdf&&url?<iframe title="论文 PDF 预览" src={url}/>:body?<pre>{body}</pre>:<p className="blank">正在加载预览…</p>}
  </div>
}
function Delivery({t}: {t:Task}) {
  const [file,setFile]=useState<Artifact>()
  const bundle=t.artifacts.find(a=>/\.zip$/i.test(a.name))
  const pending=t.rules.filter(unresolved)
  return <>
    <section className="sheet files">
      <div className="between sheet-head"><h3>交付文件 <span className="num">{t.artifacts.length}</span></h3>
        {bundle && <a data-testid="download-bundle" className="btn primary small" download href={artifactURL(bundle)}><Download size={15}/>下载完整 ZIP</a>}
      </div>
      {!t.artifacts.length && <p className="blank">未生成交付文件。请查看工具活动了解原因。</p>}
      {[...t.artifacts].sort((a,b)=>{
        const order=['manuscript.pdf','main.tex','review.txt','manifest.json','changes.diff','report.json']
        const rank=(n:string)=>order.includes(n)?order.indexOf(n):order.length
        return rank(a.name)-rank(b.name)
      }).map((a,i)=>{
        const Icon=/\.zip$/i.test(a.name)?FileArchive:/\.(tex|json|diff)$/i.test(a.name)?FileCode2:FileText
        return <div className="file-row" key={i}><Icon size={19}/><div className="grow"><strong>{a.name}</strong><span>{sizeLabel(a.size)}</span></div>
          {/\.(pdf|tex|md|txt|diff|json|log|csv|bib|patch)$/i.test(a.name)&&<button className="link" onClick={()=>setFile(file===a?undefined:a)}>{file===a?'收起':'预览'}</button>}
          <a href={artifactURL(a)} className="icon-btn" download aria-label={'下载 '+a.name}><ArrowDownToLine/></a></div>
      })}
    </section>
    {file && <Preview key={file.name} file={file} close={()=>setFile(undefined)}/>}
    <section className="sheet panel"><h3>交付前复查 <span className="num">{pending.length}</span></h3>
      <p>已根据当前获取的规则完成自动检查，仍需作者确认无法核验的事项。交付包中的差异、日志和草稿可能含身份信息，请勿整包上传匿名投稿系统。</p>
      {pending.map((r,i)=><div className="pending" key={i}><StatusTag status={r.status}/><span>{title(r)}</span></div>)}
    </section>
  </>
}
export function Results({t,config,apiKey}: {t:Task;config:Config;apiKey:string}) {
  const [tab,setTab]=useState('rules')
  const [error,setError]=useState('')
  const [busy,setBusy]=useState(false)
  const repair=async()=>{
    setBusy(true);setError('')
    const body=new FormData()
    if(apiKey) body.append('api_key',apiKey)
    try { const result=await api<{id:string}>('/tasks/'+t.id+'/repair',{method:'POST',body});go('task/'+result.id) }
    catch(e){ setError(message(e));setBusy(false) }
  }
  const done = t.state==='DONE'
  const running = t.state==='RUNNING'
  const tabs=[['rules','核验结果',ListChecks],['changes',t.mode==='migrate'?'迁移差异':'文件差异',GitCompareArrows],['delivery','交付文件',PackageCheck]] as const
  return <>
    <div className="page-head between"><div className="grow">
      <div className="task-type">{modes[t.mode]} <span>/</span> {stageNames[t.stage]||t.stage} <span>/</span> {providers[t.provider]||t.provider}</div>
      <h1>{t.name || '稿件核验'}</h1><p>{t.source&&t.mode==='migrate'&&<>{venueName(config,t.source)} <ArrowRight size={14}/> </>}{venueName(config,t.venue)}</p>
    </div>
    {done && t.mode==='audit' && <button data-testid="repair-task" className="btn primary" onClick={repair} disabled={busy}>{busy?<LoaderCircle className="spin" size={16}/>:<WandSparkles size={16}/>}自动修复</button>}
    {done && t.mode!=='audit' && <button className="btn primary" onClick={()=>{setTab('delivery');requestAnimationFrame(()=>document.querySelector('.files')?.scrollIntoView({block:'nearest'}))}}><PackageCheck size={16}/>查看交付</button>}
    </div>
    {error&&<ErrorNote text={error}/>}
    {t.state==='ERROR'&&<ErrorNote text={t.error||'任务执行失败，请检查工具活动。'}/>}
    <section className="sheet result-state" data-testid={done?'task-done':running?'task-running':'task-error'} data-task-id={t.id}>
      <div className="state-text">
        {running?<LoaderCircle className="spin" size={21}/>:done?<CircleCheckBig size={21}/>:<CircleAlert size={21} color="var(--red)"/>}
        <div><h3>{running?phases[t.phase]||t.phase||'正在执行':done?'任务已完成':'任务已中止'}</h3>
        <p>{text(t.summary)|| (running?'正在读取实际工具返回结果。':done?'核对以下规则与证据后再准备提交。':'请检查原稿与运行设置。')}</p></div>
      </div>
      {done&&<div className="counts">{[['通过',t.rules.filter(r=>r.status==='PASS').length,'good'],['未通过',t.rules.filter(r=>r.status==='FAIL').length,'warn'],['未知',t.rules.filter(r=>r.status==='UNKNOWN').length,'neutral']].map(([label,count,tone])=><div key={label}><strong className={String(tone)}>{count}</strong><span>{label}</span></div>)}</div>}
    </section>
    {running && <div className="flow subtle live-hint"><Clock3 size={14}/>等待执行结果。离开后可从任务历史重新打开。</div>}
    {!running&&<><div className="result-tabs">{tabs.map(([v,name,Icon])=><button data-testid={'tab-'+v} aria-pressed={tab===v} key={v} onClick={()=>setTab(v)}><Icon size={16}/>{name}</button>)}</div>
      {tab==='rules'?<Rules t={t}/>:tab==='changes'?<VenueDiff t={t} config={config}/>:<Delivery t={t}/>}
    </>}
  </>
}

