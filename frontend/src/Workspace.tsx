import { useRef, useState, type Dispatch, type SetStateAction, type FormEvent } from 'react'
import { ArrowRight, ArrowRightLeft, BookOpenText, Check, ChevronDown, ChevronRight, CircleAlert, CirclePlay, CloudUpload, Download, FileArchive, FileCheck2, FileText, FolderOpen, GitCompareArrows, HardDrive, LoaderCircle, LockKeyhole, Plus, Settings2, Trash2, WandSparkles, X } from 'lucide-react'
import { api, ago, go, http, message, modes, providers, sizeLabel, stageNames, venueName, type Config, type Mode, type Settings, type Task } from './model'

export type Controls = { config: Config; prefs: Settings; setPrefs: Dispatch<SetStateAction<Settings>> }
type Intent = {provider:string; mode:Mode|''; source:string; target:string; constraints:string[]; priority:string[]; tools:{rule:string;label:string;function:string}[]; deliverables:string[]; confirm:string[]}
export function ErrorNote({text, retry}: {text: string; retry?:()=>void}) {
  return <div className="error-note" role="alert"><CircleAlert size={17}/><span>{text}</span>{retry && <button className="link" onClick={retry}>重试</button>}</div>
}
export function Options({config,prefs,setPrefs}: Controls) {
  const update = (fields: Partial<Settings>) => setPrefs(s => ({...s,...fields}))
  const remote = prefs.provider!=='offline'
  return <div className="options">
    <div className="fields">
      <label>执行引擎<select id="provider" value={prefs.provider} onChange={e=>update({provider:e.target.value, key:''})}>
        {config.models.map(v=><option value={v} key={v}>{providers[v] || v}</option>)}</select></label>
      <label>稿件类型<select id="paper_type" value={prefs.paper_type} onChange={e=>update({paper_type:e.target.value})}><option value="research">研究论文</option><option value="methods">方法论文</option><option value="software">软件论文</option></select></label>
      {remote && <label>API Key<input type="password" autoComplete="off" value={prefs.key} onChange={e=>update({key:e.target.value})} placeholder={config.configured.includes(prefs.provider)?'已配置服务端密钥，可留空':'请输入本次调用的密钥'}/></label>}
    </div>
    {remote && <p className="advisory">云端模型接收任务描述、公开规则和工具编号。论文文件在本机处理。API 调用可能产生费用。</p>}
    {!config.public && <label className="checkline"><input type="checkbox" id="refresh" checked={prefs.refresh} onChange={e=>update({refresh:e.target.checked})}/><span>运行时刷新官方指南<small>关闭时读取已保存的指南摘录。开启后需要联网，可能增加等待时间。</small></span></label>}
  </div>
}
export function NewTask({route, config, prefs, setPrefs}: Controls & {route:string}) {
  const [mode,setMode] = useState<Mode>(route==='migrate' ? 'migrate' : route==='repair'?'repair':'audit')
  const [source, setSource] = useState(config.venues[0]?.id || '')
  const [venue,setVenue] = useState(config.venues[route==='migrate'?1:0]?.id || '')
  const [stage,setStage] = useState('initial')
  const [sample,setSample] = useState(config.public || route==='demo')
  const [file, setFile] = useState<File>()
  const [drag, setDrag] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [instruction,setInstruction] = useState('')
  const [parsed,setParsed] = useState<Intent>()
  const remote = prefs.provider!=='offline'
  const intent = parsed?.provider===prefs.provider ? parsed : undefined
  const needsKey = remote && !prefs.key.trim() && !config.configured.includes(prefs.provider)
  const [parsing,setParsing] = useState(false)
  const [confirmed,setConfirmed] = useState(false)
  const parse = async () => {
    if (needsKey) {setError('请在运行设置中输入云端模型的 API Key。');return}
    setParsing(true);setError('');setParsed(undefined);setConfirmed(false)
    try {
      const data = new FormData()
      data.append('instruction',instruction.trim())
      data.append('provider',prefs.provider)
      if(prefs.key.trim()) data.append('api_key',prefs.key.trim())
      const plan = await api<Intent>('/intent',{method:'POST',body:data})
      setMode(plan.mode || 'audit');setSource(plan.source);setVenue(plan.target);setParsed(plan)
    } catch(e) {setError(message(e))} finally {setParsing(false)}
  }
  const input = useRef<HTMLInputElement>(null)
  const setUpload = (f?: File) => {
    setError('')
    if (f && !/\.(tex|zip|pdf)$/i.test(f.name)) { setError('请选择 ZIP、TeX 或 PDF 文件。'); return }
    if (f && f.size > 20 * 1024 ** 2) { setError('文件超过 20 MiB，请缩小工程后再上传。'); return }
    if (f && !f.size) { setError('文件为空，请选择有效的论文文件。'); return }
    setFile(f); setSample(false)
    if (input.current) input.current.value = ''
  }
  const start = async (e:FormEvent) => {
    e.preventDefault()
    if (busy || parsing) return
    if (remote && instruction.trim() && (!intent || !confirmed)) {setError('请先解析任务并核对参数，或清空文字使用表单。');return}
    if (!venue || (mode==='migrate'&&!source)) {setError('请选择任务所需的期刊或会议。');return}
    if (mode==='migrate' && source===venue) {setError('请选择不同的原刊与目标刊。');return}
    if (needsKey) {setError('请在运行设置中输入本次模型调用的 API Key。');return}
    if (!sample&&!file) {setError('请上传论文工程，或选择公开示例。');return}
    const data = new FormData()
    if (intent?.priority.length) data.append('priority',intent.priority.join(','))
    if (!sample && file) data.append('file',file)
    if (mode === 'migrate') data.append('source', source)
    for (const [k,v] of Object.entries({mode,venue,stage,paper_type:prefs.paper_type,provider:prefs.provider, refresh:String(prefs.refresh)})) data.append(k,v)
    if (prefs.key && ['deepseek','minimax'].includes(prefs.provider)) data.append('api_key',prefs.key)
    setError('');setBusy(true)
    try { const {id}=await api<{id:string}>('/tasks',{method:'POST',body:data});go('task/'+id) }
    catch(e) { setError(message(e));setBusy(false) }
  }
  const pickMode = (m:Mode) => {
    if(m==='migrate'&&source===venue) setVenue(config.venues.find(v=>v.id!==source)?.id || '')
    setMode(m);setError('')
  }
  const venueList = config.venues.map(v=><option key={v.id} value={v.id}>{v.name}</option>)
  const selected = config.venues.find(v=>v.id===venue)
  return <form onSubmit={start}>
    <div className="page-head"><h1>{mode==='migrate'?'跨期刊迁移':mode==='repair'?'自动修复':'新建投稿核验'}</h1><p>选择稿件与目标，查看逐条核验依据和可下载的结果。</p></div>
    <div className="sheet composer">
      <div className="mode-tabs">{([['audit',FileCheck2],['repair',WandSparkles],['migrate',GitCompareArrows]] as const).map(([m,Icon])=>
        <button key={m} data-testid={'mode-'+m} type="button" aria-pressed={mode===m} onClick={()=>pickMode(m)}><Icon size={17}/>{modes[m]}</button>)}</div>
      <div className="composer-main">
        {remote && <div className="intent-entry">
          <label htmlFor="instruction">用一句话描述投稿任务 · {providers[prefs.provider]} 云端解析</label>
          <textarea id="instruction" maxLength={1000} rows={2} value={instruction} disabled={parsing || busy}
            placeholder="例如：从 NeurIPS 转投 ICLR，保留正文，核对匿名信息并交付修改后的源码。"
            onChange={e=>{setInstruction(e.target.value);setParsed(undefined);setConfirmed(false);setError('')}}/>
          <button type="button" className="link" onClick={parse} disabled={parsing || busy || !instruction.trim()}>{parsing?'云端解析中…':'解析并填入任务参数'}</button>
          {intent && <div aria-live="polite" className="intent-review">
            {([['用户约束',intent.constraints],['候选检查工具',intent.tools.map(t=>t.label+'（'+t.function+'）')],['所需交付物',intent.deliverables],['待确认',intent.confirm]] as const).map(([label,values])=>values.length>0 && <p key={label}><b>{label}</b>　{values.join('、')}</p>)}
            <label><input type="checkbox" checked={confirmed} onChange={e=>setConfirmed(e.target.checked)}/>我已核对任务参数和待确认事项。工具按下方模式在副本上执行。</label>
          </div>}
        </div>}
        <div className="between field-heading"><h3>论文文件</h3><a className="link" href="/api/sample" download><Download size={14}/>下载示例工程</a></div>
        {!config.public && <input ref={input} type="file" accept=".zip,.tex,.pdf" hidden onChange={e=>setUpload(e.target.files?.[0])}/>}
        {sample || file ? <div className="selected-file">
          <span className="file-glyph">{sample || file?.name.endsWith('.zip')?<FileArchive/>:<FileText/>}</span>
          <div className="grow"><strong>{sample?config.sample || '公开示例工程':file?.name}</strong><p>{sample?'公开示例工程 · 无需上传个人文件':sizeLabel(file!.size)}</p></div>
          {!config.public && <button type="button" aria-label="移除文件" className="icon-btn" onClick={()=>setUpload()}><X/></button>}
        </div> : <div className={'dropzone'+(drag?' drag':'')} onDragOver={e=>{e.preventDefault();setDrag(true)}} onDragLeave={()=>setDrag(false)} onDrop={e=>{e.preventDefault();setDrag(false); setUpload(e.dataTransfer.files[0])}}>
          <button type="button" onClick={()=>input.current?.click()} className="drop-trigger">
            <CloudUpload size={31} strokeWidth={1.65}/><strong>拖入文件，或<span>点击上传</span></strong><small>ZIP 工程、TeX 源码或 PDF 稿件，最大 20 MiB</small>
          </button>
          <button type="button" data-testid="use-sample" className="link" onClick={()=>{setSample(true);setError('')}}><CirclePlay size={15}/>使用公开示例</button>
        </div>}
        <div className={'fields venue-fields'+(mode==='migrate'?' pair':'')}>
          {mode==='migrate' && <><label>原期刊或会议<select id="source" value={source} onChange={e=>setSource(e.target.value)}><option value="">请选择原投稿目标</option>{venueList}</select></label>
          <button className="icon-btn" type="button" aria-label="对调原刊和目标刊" onClick={()=>{setSource(venue);setVenue(source)}}><ArrowRightLeft/></button></>}
          <label>目标期刊或会议<select id="venue" value={venue} onChange={e=>setVenue(e.target.value)}><option value="">请选择目标</option>{venueList}</select></label>
          {mode!=='migrate'&&<label>投稿阶段<select id="stage" value={stage} onChange={e=>setStage(e.target.value)}>{Object.entries(stageNames).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>}
        </div>
        <div className="between under-venue">
          {mode==='migrate' && <label className="stage-inline">投稿阶段<select id="stage" value={stage} onChange={e=>setStage(e.target.value)}>{Object.entries(stageNames).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>}
          {http(selected?.url) && <a className="link" href={selected?.url} target="_blank" rel="noreferrer"><BookOpenText size={14}/>查看官方指南</a>}
        </div>
      </div>
      <details className="options-fold"><summary><Settings2 size={16}/>运行设置<span>{providers[prefs.provider]||prefs.provider} · {prefs.refresh?'在线刷新':'指南快照'}</span><ChevronDown size={15}/></summary>
       <fieldset disabled={parsing || busy} style={{border:0,padding:0,margin:0,minWidth:0}}>
         <Options config={config} prefs={prefs} setPrefs={setPrefs}/>
       </fieldset>
      </details>
      {file && /\.pdf$/i.test(file.name) && mode!=='audit' && <p className="pdf-info">单独上传 PDF 只能核对可读取的证据。如需修改源码或切换模板，请上传 TeX 或完整工程。</p>}
      {error && <ErrorNote text={error}/>}
      <div className="between run-row"><p className="subtle"><LockKeyhole size={14}/> 保留原件，任务在副本中执行</p>
        <button type="submit" data-testid="run-task" className="btn primary" disabled={busy || (!sample&&!file)}>{busy?<><LoaderCircle className="spin" size={16}/>提交中</>:<>{mode==='audit'?'开始核验':mode==='migrate'?'开始迁移':'开始修复'}<ArrowRight size={16}/></>}</button>
      </div>
    </div>
  </form>
}
export function SettingsPage(props:Controls) {
  return <>
    <div className="page-head"><h1>运行设置</h1><p>更改会立即应用于本页新建的任务，刷新页面后恢复默认设置。</p></div>
    <section className="sheet panel"><h3>模型与规则来源</h3><Options {...props}/></section>
    <section className="sheet panel"><h3>任务数据</h3><p>任务与当前浏览器会话关联。请在清理浏览器数据前下载所需文件，并在任务历史中删除不再需要的稿件。</p><a className="link" href="#history">管理任务 <ArrowRight size={15}/></a></section>
  </>
}
export function Library({config,route,tasks,reload}: {config: Config;route:string;tasks:Task[];reload:()=>void}) {
  const [removing,remove] = useState('')
  const [error,setError] = useState('')
  const [busy,setBusy] = useState(false)
  const overview = route==='overview', manuscripts = route==='manuscripts'
  const records = overview ? tasks.slice(0,5) : tasks
  const erase = async () => {
    setBusy(true);setError('')
    try {await api('/tasks/'+removing,{method:'DELETE'});remove('');reload()}
    catch(e) {setError(message(e))} finally {setBusy(false)}
  }
  return <>
    <div className="page-head between"><div><h1>{overview?'工作台概览':manuscripts?'我的稿件':'任务历史'}</h1><p>{overview?'新建投稿任务，或继续查看本次会话的结果。':manuscripts?'按任务保留每次上传或使用的稿件版本。':'回看工具记录、下载交付文件，或删除任务数据。'}</p></div>
      <a className="btn primary small" href="#new"><Plus size={15}/>新建任务</a>
    </div>
    {overview && <div className="sheet quick">
      <a href="#demo"><FileCheck2/><div><h3>试用投稿核验</h3><p>使用公开稿件追溯检查依据</p></div><ChevronRight/></a>
      <a href="#migrate"><GitCompareArrows/><div><h3>跨期刊迁移</h3><p>比较规则并检查迁移后的副本</p></div><ChevronRight/></a>
    </div>}
    {error && <ErrorNote text={error}/>}
    <div className="sheet library">
      <div className="between sheet-head"><h3>{overview?'最近任务':manuscripts?'稿件版本':'全部任务'} <span className="num">{records.length}</span></h3>{overview&&<a href="#history" className="link">全部任务 <ChevronRight size={14}/></a>}</div>
      {!records.length && <div className="empty"><FolderOpen/><h3>还没有{manuscripts?'稿件':'任务'}</h3><p>开始一次核验后，结果会显示在这里。</p><a className="link" href="#demo">试用公开示例 <ArrowRight size={14}/></a></div>}
      {records.map(t=><div key={t.id} className="record-wrap">
        <div className="record"><a className="grow" href={'#task/'+t.id}><span className="file-glyph">{manuscripts?<FileText/>:<HardDrive/>}</span>
          <div className="grow"><strong>{t.name || t.id}</strong><p>{modes[t.mode]} · {venueName(config,t.venue)} · {ago(t.created_at)}</p></div>
          <span className={'tag '+(t.state==='DONE'?'good':t.state==='ERROR'?'bad':'info')}>{t.state==='DONE'?<><Check size={13}/>已完成</>:t.state==='RUNNING'?'执行中':'失败'}</span>
          <ChevronRight size={16}/></a>
          {!overview && t.state!=='RUNNING' && <button className="icon-btn trash" aria-label="删除任务" onClick={()=>remove(t.id)}><Trash2/></button>}
        </div>
        {removing===t.id && <div className="confirm between"><span>永久删除此任务与交付文件？</span><div className="flow"><button className="btn small" onClick={()=>remove('')}>取消</button><button className="btn small danger" disabled={busy} onClick={erase}>确认删除</button></div></div>}
      </div>)}
    </div>
  </>
}

