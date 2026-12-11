import { ArrowRight, ArrowUpRight, BookOpenText, CirclePlay, FileSearch, GitCompareArrows, PackageCheck, ScrollText, ShieldCheck, X } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { go, http, type Config } from './model'
import Illustration from './Illustration'

export function Brand() {
  return <a href="#" className="brand" aria-label="SubmitGuard 首页"><img alt="" src="/mark.svg"/>SubmitGuard</a>
}
export function Guide({close, config}: {close:()=>void; config?:Config}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(()=>{ ref.current?.showModal() },[])
  return <dialog ref={ref} onClose={close} className="guide" onClick={e=>{if(e.target===ref.current) close()}}>
    <div className="guide-body">
      <div className="between"><h2>使用指南</h2><button className="icon-btn" aria-label="关闭" onClick={close}><X/></button></div>
      <h3>准备稿件</h3>
      <p>{config?.public ? '当前为公开演示版，请使用预置的公开示例。' : '上传一份 PDF、单个 TeX 文件，或包含主文件、图表和参考文献的 ZIP 工程。需要修改源码时，优先选择完整工程。'} 也可以<a className="link" href="/api/sample" download>下载示例工程</a>。</p>
      <h3>选择目标和阶段</h3>
      <p>初次投稿、返修和终稿的适用规则可能不同。转投时同时指定原刊和目标刊，核对新增、移除和变更的要求。</p>
      <h3>核对证据并下载</h3>
      <p>展开规则，核对指南摘录及文件证据。自动修复仅处理程序可以执行的操作。下载交付包后，请逐项复查未知要求、作者声明与草稿。系统不会代为提交。</p>
      {!!config?.venues.length && <><h3>已收录的官方指南</h3><div className="flow">{config.venues.map(v=><a key={v.id} className="link" href={http(v.url)} target="_blank" rel="noreferrer">{v.name} <ArrowUpRight size={14}/></a>)}</div></>}
    </div>
  </dialog>
}
const workflow = [
  [ScrollText, '读取投稿指南', '按投稿阶段提取适用要求，保留指南出处。'],
  [FileSearch, '定位文件证据', '逐条核对稿件与附件，展开查看问题位置。'],
  [GitCompareArrows, '比较并修复', '比较两刊要求，在副本上修改可处理的问题。'],
  [PackageCheck, '复核与交付', '下载结果与变更记录，核对待确认事项。'],
] as const
export default function Home({config, guide}: {config?: Config; guide:()=>void}) {
  const scroll = (id:string) => document.getElementById(id)?.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion)').matches?'auto':'smooth'})
  return <div className="home">
    <header><div className="wrap home-nav">
      <Brand/>
      <nav><button onClick={()=>scroll('process')}>工作流程</button><button onClick={()=>scroll('cases')}>适用场景</button><button onClick={guide}>使用指南</button></nav>
      <div className="flow end">{http(config?.github) && <a className="github" href={config?.github} target="_blank" rel="noreferrer">GitHub <ArrowUpRight size={16}/></a>}
      <a href="#overview" className="btn small">进入工作台 <ArrowRight size={16}/></a></div>
    </div></header>
    <main>
      <section className="wrap hero">
        <div className="hero-text">
          <div className="intro"><ShieldCheck size={19} strokeWidth={2.1}/>科研论文投稿准备智能体</div>
          <h1>Your manuscript is<br className="wide-break"/> ready for research.<br/> Let SubmitGuard<br className="wide-break"/> prepare it for submission.</h1>
          <p>从投稿指南检索到论文核验、自动修复与跨期刊迁移，让科研投稿准备成为一个可自主执行的工作流。</p>
          <div className="flow hero-actions"><button data-testid="home-start" className="btn primary" onClick={()=>go('new')}>开始使用 <ArrowRight size={18}/></button><button className="btn" data-testid="home-demo" onClick={()=>go('demo')}><CirclePlay size={19}/>Try Demo</button></div>
        </div>
        <Illustration/>
      </section>
      <section className="process" id="process"><div className="wrap">
        <h2>从稿件到投稿包</h2>
        <div className="steps">{workflow.map(([Icon,title,body])=><div key={title}>
          <div className="process-line"><Icon size={27} strokeWidth={1.8}/><span/></div><h3>{title}</h3><p>{body}</p>
        </div>)}</div>
      </div></section>
      <section className="wrap cases" id="cases"><div><h2>开始一次投稿准备</h2><p>从公开示例开始，或带上自己的论文工程。</p><button className="link" onClick={guide}><BookOpenText size={17}/>阅读使用指南</button></div>
        <div className="cases-list">
          <button onClick={()=>go('demo')}><div><h3>初次投稿前，检查匿名和必要材料</h3><p>用示例稿件核对指南，追溯每一条结果。</p></div><ArrowUpRight/></button>
          <button onClick={()=>go('repair')}><div><h3>修改稿件后，对照源文件复核</h3><p>查看可执行的变更，保留需要作者判断的事项。</p></div><ArrowUpRight/></button>
          <button onClick={()=>go('migrate')}><div><h3>换投期刊，比较两套规则</h3><p>找出哪些文件受到影响，再检查迁移副本。</p></div><ArrowUpRight/></button>
        </div>
      </section>
    </main>
    <footer><div className="wrap between"><Brand/><button className="link" onClick={()=>window.scrollTo(0,0)}>回到顶部 ↑</button></div></footer>
  </div>
}

