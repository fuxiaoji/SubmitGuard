export type Venue = { id: string; name: string; url: string }
export type Config = { public: boolean; venues: Venue[]; models: string[]; configured: string[]; github?: string; sample: string }
export type Mode = 'audit' | 'repair' | 'migrate'
export type Settings = { provider: string; key: string; refresh: boolean; paper_type: string }
export type Status = 'PASS' | 'FAIL' | 'WARNING' | 'UNKNOWN' | 'NOT_APPLICABLE' | 'NEEDS_AUTHOR_CONFIRMATION'
export type Rule = {
  rule_id: string; category: string; requirement: string; source_url: string; source_excerpt: string
  retrieved_at: string; status: Status; evidence: string[]; repair_tool?: string; verification_tool: string
  parameters: Record<string, unknown>; before?: Status; prior_evidence?:string[]; action?: string; mandatory?: boolean; condition?: string
}
export type Entry = { phase: string; tool: string; message: string; status: string; ms: number; at: string }
export type Change = { rule_id: string; kind: 'Add'|'Remove'|'Modify'|'Keep'|'Unknown'; from: string; to: string; files: string[]; action: string; source_url: string }
export type Artifact = { name: string; url: string; size: number }
export type Task = {
  id: string; name: string; venue: string; source?: string; mode: Mode; stage: string; provider: string
  created_at: string; state: 'RUNNING'|'DONE'|'ERROR'; phase: string; error?: string
  events: Entry[]; rules: Rule[]; changes: Change[]; diff: string; artifacts: Artifact[]; summary: string
}
export const modes: Record<Mode, string> = {audit: '投稿核验', repair: '自动修复', migrate: '跨期刊迁移'}
export const phases: Record<string, string> = {
  INIT: '接收稿件', RESEARCH: '检索指南', COMPILE_RULES: '编译规则', AUDIT: '核验稿件', PLAN: '制定计划',
  EXECUTE: '执行操作', VERIFY: '复核结果', REPLAN: '分析失败并重试', DELIVER: '整理交付文件',
  NEEDS_INPUT: '等待确认', DONE:'已完成', ERROR:'执行失败',
}
export const providers: Record<string, string> = {offline:'仅规则检查',deepseek:'DeepSeek',minimax:'MiniMax'}
export const stageNames: Record<string,string> = {initial:'初次投稿',revision:'返修',final:'终稿'}
export const ago = (date: string, timeOnly = false) => {
  if (!date) return ''
  const t = new Date(date)
  if (isNaN(t.getTime())) return date
  return t.toLocaleString('zh-CN', timeOnly
    ? {hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false}
    : {month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false})
}
export const sizeLabel = (n: number) => !Number.isFinite(n) ? '' : n < 1024 ? n + ' B' : n < 1048576 ? (n / 1024).toFixed(1) + ' KB' : (n / 1048576).toFixed(1) + ' MB'
export const venueName = (c: Config, id?: string) => c.venues.find(v => v.id === id)?.name || id || '未选择'
export const http = (s?: string) => /^https?:\/\//i.test(s || '') ? s : undefined
export const message = (error: unknown) => error instanceof Error ? error.message : '请求失败，请重试。'
export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch('/api' + path, {cache:'no-store', ...init}).catch(() => {throw new Error('无法连接服务，请检查后端是否运行并重试。')})
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    const detail = data?.detail || data?.error
    throw new Error(typeof detail === 'string' ? detail : Array.isArray(detail) ? detail.map(d=>d.msg).join('，') : '请求失败（HTTP ' + res.status + '），请稍后重试。')
  }
  if (data === null && res.status !== 204 && init.method !== 'DELETE') throw new Error('服务响应格式有误，请检查 API 地址。')
  return data as T
}
export const go = (route: string) => { window.location.hash = route }

