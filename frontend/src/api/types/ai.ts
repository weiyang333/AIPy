export type AiCallMode = 'workflow' | 'agent'

export interface AiGeneratedCase {
  tempId: string
  projectId: string
  caseName: string
  caseCode: string
  caseLevel: number
  caseStatus: number
  mindMapJson?: string
}

export interface AiChatMessage {
  role: 'user' | 'assistant'
  content: string
  /** Agent 流式输出中 */
  streaming?: boolean
  /** 工作流首轮回复：可「采用」写入项目 */
  adoptable?: boolean
  /** 采用时保存的数据：结构化用例或纯 Markdown */
  adoptPayload?: { cases: AiGeneratedCase[]; markdown: string; source?: 'workflow' | 'agent' }
}

export interface AiChatRequest {
  projectId: string
  mode: AiCallMode
  messages: AiChatMessage[]
  documentBase64?: string
  documentName?: string
  /** 工作流 parameters.input：文档 OSS 地址 */
  documentUrl?: string
  /** Agent 修改时携带：首次工作流结果的 JSON */
  workflowContextJson?: string
  sceneType: number[]
  caseLevel: number
  /** 服务端会话 ID，多轮与历史隔离 */
  sessionId?: string
}

export interface AiChatResponse {
  reply: string
  cases: AiGeneratedCase[]
  sessionId?: string
}

export interface AiSessionListItem {
  sessionId: string
  title: string
  updateTime: string
}

export interface AiSessionDetail {
  sessionId: string
  title: string
  messages: { role: string; content: string }[]
  workflowContextJson?: string | null
  updateTime: string
}

/** SSE 事件：delta / done / error */
export type AiStreamEvent =
  | { type: 'delta'; text: string }
  | { type: 'done'; reply: string; cases: AiGeneratedCase[]; sessionId?: string }
  | { type: 'error'; message: string }
