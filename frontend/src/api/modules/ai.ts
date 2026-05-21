import request from '@/api/request'
import { useUserStore } from '@/store/modules/user'
import type {
  AiChatRequest,
  AiChatResponse,
  AiGeneratedCase,
  AiSessionDetail,
  AiSessionListItem,
  AiStreamEvent,
} from '@/api/types/ai'

/** 工作流全量生成可能较久，与后端 Coze 读取超时一致：1 小时 */
const WORKFLOW_CHAT_TIMEOUT_MS = 60 * 60 * 1000

export const aiChat = (data: AiChatRequest) => {
  return request.post<AiChatResponse>('/case/ai/chat', data, {
    timeout: WORKFLOW_CHAT_TIMEOUT_MS,
  }) as unknown as Promise<AiChatResponse>
}

export const listAiSessions = (projectId: string) => {
  return request.get<AiSessionListItem[]>('/case/ai/sessions', {
    params: { projectId },
  }) as unknown as Promise<AiSessionListItem[]>
}

export const createAiSession = (projectId: string) => {
  return request.post<{ sessionId: string }>('/case/ai/sessions', { projectId }) as unknown as Promise<{
    sessionId: string
  }>
}

export const getAiSessionDetail = (sessionId: string, projectId: string) => {
  return request.get<AiSessionDetail>(`/case/ai/sessions/${encodeURIComponent(sessionId)}`, {
    params: { projectId },
  }) as unknown as Promise<AiSessionDetail>
}

export const downloadAiXmind = (mdContent: string) => {
  return request.post(
    '/case/ai/download',
    { mdContent },
    {
      responseType: 'blob',
    },
  ) as unknown as Promise<Blob>
}

/**
 * Agent 流式：后端转发 Coze SSE，事件为 delta / done / error
 */
export async function aiChatStream(
  data: AiChatRequest,
  onEvent: (ev: AiStreamEvent) => void,
): Promise<void> {
  const base = import.meta.env.VITE_API_BASE_URL || ''
  const token = useUserStore().token
  const res = await fetch(`${base}/api/case/ai/chat/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(data),
  })
  if (!res.ok) {
    const t = await res.text()
    throw new Error(t || `HTTP ${res.status}`)
  }
  const reader = res.body!.getReader()
  const dec = new TextDecoder()
  let lineBuf = ''
  let streamErr: Error | null = null
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    lineBuf += dec.decode(value, { stream: true })
    let nl: number
    while ((nl = lineBuf.indexOf('\n')) >= 0) {
      const line = lineBuf.slice(0, nl).trimEnd()
      lineBuf = lineBuf.slice(nl + 1)
      if (!line.startsWith('data:')) continue
      const raw = line.slice(5).trim()
      if (!raw) continue
      try {
        const obj = JSON.parse(raw) as Record<string, unknown>
        const t = obj.type as string
        if (t === 'delta') {
          onEvent({ type: 'delta', text: String(obj.text ?? '') })
        } else if (t === 'done') {
          const rawCases = obj.cases
          onEvent({
            type: 'done',
            reply: String(obj.reply ?? ''),
            cases: Array.isArray(rawCases) ? (rawCases as AiGeneratedCase[]) : [],
            sessionId: typeof obj.sessionId === 'string' ? obj.sessionId : undefined,
          })
        } else if (t === 'error') {
          const msg = String(obj.message ?? '未知错误')
          onEvent({ type: 'error', message: msg })
          streamErr = new Error(msg)
        }
      } catch {
        /* 忽略非 JSON 行 */
      }
    }
  }
  if (streamErr) {
    throw streamErr
  }
}

