import DOMPurify from 'dompurify'
import { marked } from 'marked'

/** 定位 `"result":"` 后按 JSON 字符串规则解析到结束引号（兼容前缀 `}{}{` 等碎片） */
function parseJsonStringLiteral(raw: string, openQuoteIndex: number): string {
  if (openQuoteIndex < 0 || openQuoteIndex >= raw.length || raw[openQuoteIndex] !== '"') {
    return ''
  }
  let i = openQuoteIndex + 1
  let out = ''
  while (i < raw.length) {
    const c = raw[i]
    if (c === '\\') {
      if (i + 1 >= raw.length) break
      const n = raw[i + 1]
      switch (n) {
        case '"':
          out += '"'
          i += 2
          continue
        case '\\':
          out += '\\'
          i += 2
          continue
        case '/':
          out += '/'
          i += 2
          continue
        case 'b':
          out += '\b'
          i += 2
          continue
        case 'f':
          out += '\f'
          i += 2
          continue
        case 'n':
          out += '\n'
          i += 2
          continue
        case 'r':
          out += '\r'
          i += 2
          continue
        case 't':
          out += '\t'
          i += 2
          continue
        case 'u':
          if (i + 5 < raw.length) {
            const hex = raw.slice(i + 2, i + 6)
            if (/^[0-9a-fA-F]{4}$/.test(hex)) {
              out += String.fromCharCode(parseInt(hex, 16))
              i += 6
              continue
            }
          }
          out += n
          i += 2
          continue
        default:
          out += n
          i += 2
          continue
      }
    }
    if (c === '"') {
      return out
    }
    out += c
    i++
  }
  return out
}

/**
 * 按正则找到所有 `"result"\s*:\s*"`，解析字符串值，取最长一段（应对流式拼接噪声）。
 */
function extractResultStringByRegex(raw: string): string | null {
  const re = /"result"\s*:\s*"/g
  let best: string | null = null
  let m: RegExpExecArray | null
  while ((m = re.exec(raw)) !== null) {
    const openQuote = m.index + m[0].length - 1
    const s = parseJsonStringLiteral(raw, openQuote)
    if (s.length > 0 && (!best || s.length > best.length)) {
      best = s
    }
  }
  return best
}

/** 从扣子返回的 JSON 字符串或带 \\n 的文本中提取可展示正文（优先 result） */
export function extractAiText(raw: string): string {
  const byRegex = extractResultStringByRegex(raw)
  if (byRegex !== null && byRegex.length > 0) {
    return byRegex
  }

  const stringifyResult = (v: unknown): string | null => {
    if (typeof v === 'string') return v.replace(/\\n/g, '\n')
    if (v && typeof v === 'object' && !Array.isArray(v)) {
      const o = v as Record<string, unknown>
      if (typeof o.output === 'string') return o.output.replace(/\\n/g, '\n')
      if (typeof o.content === 'string') return o.content.replace(/\\n/g, '\n')
      if (typeof o.text === 'string') return o.text.replace(/\\n/g, '\n')
      return JSON.stringify(v, null, 2)
    }
    if (Array.isArray(v)) return JSON.stringify(v, null, 2)
    return null
  }

  const tryObj = (s: string): string | null => {
    try {
      const j = JSON.parse(s) as Record<string, unknown>
      if (j.result !== undefined && j.result !== null) {
        const out = stringifyResult(j.result)
        if (out !== null) return out
      }
      if (typeof j.reply === 'string') return j.reply.replace(/\\n/g, '\n')
      if (j.data && typeof j.data === 'object' && j.data !== null) {
        const d = j.data as Record<string, unknown>
        if (d.result !== undefined && d.result !== null) {
          const out = stringifyResult(d.result)
          if (out !== null) return out
        }
        if (typeof d.reply === 'string') return (d.reply as string).replace(/\\n/g, '\n')
      }
    } catch {
      /* ignore */
    }
    return null
  }

  const t = raw.trim()
  let out = tryObj(t)
  if (out !== null) return out
  const i0 = t.indexOf('{')
  const i1 = t.lastIndexOf('}')
  if (i0 >= 0 && i1 > i0) {
    out = tryObj(t.slice(i0, i1 + 1))
    if (out !== null) return out
  }
  const fallback = raw.replace(/\\n/g, '\n').trim()
  if (fallback === '{}' || fallback === 'null') {
    return ''
  }
  return raw.replace(/\\n/g, '\n')
}

/** AI 助手气泡：Markdown → 安全 HTML */
export function renderAssistantHtml(raw: string): string {
  const text = extractAiText(raw)
  const html = marked.parse(text) as string
  return DOMPurify.sanitize(html)
}
