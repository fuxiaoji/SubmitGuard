import { createRoot } from 'react-dom/client'
import { useState, useEffect, useRef } from 'react'
import { Activity, ArrowUpRight, BookOpenText, ChevronRight, CircleAlert, CircleCheck, CircleHelp, ClipboardCheck, FileSearch, FolderOpen, GitCompareArrows, History, LaptopMinimal, LayoutGrid, LoaderCircle, Menu, PanelRightClose, PanelRightOpen, Plus, Settings2, ShieldCheck, Workflow, X } from 'lucide-react'
import Home, { Brand, Guide } from './Home'
import { ErrorNote, Library, NewTask, SettingsPage } from './Workspace'
import { Results } from './Results'
import { ago, api, http, message, modes, phases, type Task, type Settings, type Config } from './model'
import './common.css'
import './workspace.css'

const nav = [['overview','概览', LayoutGrid],['manuscripts','我的稿件',FolderOpen],['new','投稿核验',FileSearch],['migrate','期刊迁移',GitCompareArrows],['history','任务历史',History],['settings','运行设置',Settings2]] as const
const labels: Record<string,string> = Object.fromEntries(nav.map(([key,title])=>[key,title]))
const routeNow=()=>location.hash.slice(1)
const startSteps=[
  [BookOpenText,'读取指南','根据所选刊物和投稿阶段，提取规则与出处。'],
  [FileSearch,'核对文件','检查稿件、附件和可用的 PDF 证据。'],
  [ClipboardCheck,'整理结果','交付报告和文件副本，标出待确认事项。']
] as const
function Timeline({task,onClose}:{task?:Task;onClose:()=>void}) {
  const stream=useRef<HTMLDivElement>(null)
  const follow=useRef(true)
  const running=task?.state==='RUNNING'
  useEffect(()=>{if(stream.current && follow.current && running)stream.current.scrollTop=stream.current.scrollHeight},[task?.events.length,running])
  const state = task ? running ? phases[task.phase] || task.phase : task.state==='DONE'?'已完成':'已中止' : '等待任务'
  return <aside className="activity">
    <div className="activity-head between"><h3><Activity size={18}/>智能体活动</h3><button className="icon-btn" aria-label="收起活动" onClick={onClose}><PanelRightClose/></button></div>
    <div className="between activity-status"><span className={'signal '+(running?'live':task?.state==='DONE'?'ready':task?.state==='ERROR'?'failed':'')}>{state}</span><span className="subtle">{task?task.events.length+' 条记录':''}</span></div>
    <div className="stream" ref={stream} onScroll={e=>{const el=e.currentTarget;follow.current=el.scrollHeight-el.scrollTop-el.clientHeight<45}}>
      {!task && <div className="prepare"><p>开始后，这里会显示实际工具调用、执行耗时和反馈。</p>
        {startSteps.map(([Icon,h,p])=><div className="prep" key={h}><span><Icon size={17}/></span><div><h4>{h}</h4><p>{p}</p></div></div>)}
      </div>}
      {task && <ol className="events" aria-live="polite">{task.events.map((e,i)=>{
        const bad=/error|fail|warning|retry|confirmation/i.test(e.status),neutral=/unknown|not_applicable/i.test(e.status),active=/running|start|pending/i.test(e.status)
        return <li key={i} className={bad?'bad-event':neutral?'neutral-event':active?'active-event':''}>
          {bad?<CircleAlert size={16}/>:neutral?<CircleHelp size={16}/>:active?<LoaderCircle size={16}/>:<CircleCheck size={16}/>}
          <div className="between"><strong>{phases[e.phase]||e.phase}</strong><time>{ago(e.at,true)}</time></div>
          <div className="event-tool"><code>{e.tool}</code>{e.ms!=null&&<small>{Number(e.ms)>=1000?(Number(e.ms)/1000).toFixed(2)+' s':Number(e.ms)<1?'< 1 ms':Math.round(Number(e.ms))+' ms'}</small>}</div>
          <p>{e.message}</p>
        </li>
      })}</ol>}
    </div>
    <div className="next"><div><Workflow size={15}/>下一步</div><p>{!task?'选择一份稿件与目标，启动核验。':running?'工具正在执行，结果将自动更新。':task.state==='ERROR'?'根据错误提示检查文件与配置后重新运行。':task.mode==='audit'?'展开规则查看依据，或执行自动修复。':'核对修改差异和待确认事项，再下载交付包。'}</p></div>
  </aside>
}
function App() {
  const [route,setRoute] = useState(routeNow)
  const [config,setConfig]=useState<Config>()
  const [task,setTask]=useState<Task>()
  const [history,setHistory]=useState<Task[]>([])
  const [prefs,setPrefs]=useState<Settings>({provider:'offline',key:'',refresh:false,paper_type:'research'})
  const [menu,setMenu]=useState(false)
  const [guide,setGuide]=useState(false)
  const [activity,setActivity]=useState(()=>window.innerWidth>=1090)
  const [error,setError]=useState('')
  const [reloadKey,refresh]=useState(0)
  const [loading,setLoading]=useState(false)
  const [page,id]=route.split('/')
  const reload=()=>refresh(k=>k+1)
  useEffect(()=>{
    const navigate=()=>{setRoute(routeNow());setMenu(false);setGuide(false);setTask(undefined);setError('');setActivity(innerWidth>=1090);window.scrollTo(0,0)}
    const keyboard=(e:KeyboardEvent)=>{if(e.key==='Escape'){setMenu(false);if(innerWidth<1090)setActivity(false)}}
    const media=window.matchMedia('(min-width:1090px)')
    const resize=()=>{setMenu(false);setActivity(media.matches)}
    window.addEventListener('hashchange',navigate)
    window.addEventListener('keydown',keyboard)
    media.addEventListener('change',resize)
    return ()=>{window.removeEventListener('hashchange',navigate);window.removeEventListener('keydown',keyboard);media.removeEventListener('change',resize)}
  },[])
  useEffect(()=>{
    let cancelled=false
    let timer:number|undefined
    const run=async()=>{
      try {
        if (!config) {
          const c=await api<Config>('/config')
          if(cancelled)return
          setConfig(c)
          setPrefs(p=>({...p,provider:c.models[0]}))
        }
        if (page==='task'&&id) {
          const t=await api<Task>('/tasks/'+encodeURIComponent(id))
          if(cancelled)return
          setTask({...t,rules:t.rules||[],events:t.events||[],changes:t.changes||[],artifacts:t.artifacts||[]})
          if(t.state==='RUNNING')timer=window.setTimeout(run,500)
        } else if(['history','overview','manuscripts'].includes(page)){
          const records=await api<Task[]>('/tasks')
          if(cancelled)return
          setHistory(records)
          if(records.some(t=>t.state==='RUNNING'))timer=window.setTimeout(run,2000)
        }
        if(!cancelled)setError('')
      }catch(e){if(!cancelled)setError(message(e))}
      finally{if(!cancelled)setLoading(false)}
    }
    setLoading(true);setError('');run()
    return ()=>{cancelled=true;clearTimeout(timer)}
  },[route,reloadKey])
  const section=page==='task'?(task?.mode==='migrate'?'migrate':'new'):page==='demo'||page==='repair'?'new':page
  const label=page==='task'&&task?modes[task.mode]:labels[section]||'工作台'
  const controls=config&&{config,prefs,setPrefs}
  const view=()=>{
    if(!config||!controls)return null
    if(page==='task') return task && <Results t={task} key={task.id} config={config} apiKey={task.provider===prefs.provider ? prefs.key : ''}/>
    if(page==='settings')return <SettingsPage {...controls}/>
    if(['overview','manuscripts','history'].includes(page))return <Library config={config} route={route} tasks={history} reload={reload}/>
    return <NewTask {...controls} key={route} route={route}/>
  }
  return <>
    {guide&&<Guide config={config} close={()=>setGuide(false)}/>}
    {!route?<Home config={config} guide={()=>setGuide(true)}/>:<div className={'desk'+(activity?' with-log':'')}>
      {menu&&<button className="scrim menu-scrim" onClick={()=>setMenu(false)} aria-label="关闭菜单"/>}
      <aside className={'sidebar'+(menu?' expanded':'')}>
        <div className="between side-brand"><Brand/><button className="icon-btn mobile" aria-label="收起导航" onClick={()=>setMenu(false)}><X/></button></div>
        <a href="#new" className="btn primary new-link" onClick={()=>setMenu(false)}><Plus size={17}/>新建任务</a>
        <nav>{nav.map(([key,title,Icon])=><a href={'#'+key} data-testid={'nav-'+key} key={key} aria-current={section===key?'page':undefined} onClick={()=>setMenu(false)}><Icon size={17}/>{title}</a>)}</nav>
        <div className="nav-bottom"><button onClick={()=>{setGuide(true);setMenu(false)}}><CircleHelp size={17}/>使用指南</button>
          {http(config?.github)&&<a href={config?.github} target="_blank" rel="noreferrer"><ArrowUpRight size={17}/>GitHub</a>}
          <div className="env"><LaptopMinimal size={18}/>{config?config.public?'公开演示版':'本地工作区':'连接服务中'}</div>
        </div>
      </aside>
      <section className="center">
        <header className="bar between">
          <div className="flow tight"><button aria-label="打开导航" className="icon-btn mobile" onClick={()=>setMenu(true)}><Menu/></button><a className="crumb" href="#overview">工作台</a><ChevronRight className="crumb" size={14}/><strong>{label}</strong>{page==='task'&&<span className="task-no">#{id?.slice(0,7)}</span>}</div>
          <div className="flow tight"><span className="env-note"><ShieldCheck size={15}/>{config?.public?'公开示例':'原稿保护'}</span><button title="使用指南" aria-label="使用指南" className="icon-btn" onClick={()=>setGuide(true)}><CircleHelp/></button>
          {!activity&&<button className="icon-btn open-log" aria-label="查看智能体活动" onClick={()=>setActivity(true)}><PanelRightOpen/></button>}</div>
        </header>
        <main className="content">
          {error&&<ErrorNote text={error} retry={reload}/>}
          {loading&&(!config||page==='task'&&!task)?<div className="empty"><LoaderCircle className="spin"/>正在读取任务</div>:view()}
        </main>
      </section>
      {activity&&<><button className="scrim log-scrim" aria-label="关闭活动" onClick={()=>setActivity(false)}/><Timeline key={id||route} task={task} onClose={()=>setActivity(false)}/></>}
    </div>}
  </>
}
createRoot(document.getElementById('root')!).render(<App/>)

