<template>
  <div class="ai-full">
    <el-drawer v-model="drawerOpen" title="生成参数" size="440px" destroy-on-close>
      <p class="intro">
        工作流首次全量生成，之后 Agent 流式追问。请配置扣子 API Key；本地文件上传依赖阿里云 OSS（见项目
        <code>OSS配置说明.md</code>）。
        <span class="muted">首次发送走工作流；生成成功后自动切换 Agent。</span>
      </p>
      <el-form label-width="100px" @submit.prevent>
        <el-form-item label="目标项目" required>
          <el-select v-model="form.projectId" filterable placeholder="请选择项目" style="width: 100%">
            <el-option
              v-for="p in projects"
              :key="p.projectId"
              :label="`${p.projectName}（${p.projectCode}）`"
              :value="p.projectId"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="文档 URL">
          <el-input v-model="documentUrl" clearable placeholder="选择文件上传 OSS 后会自动填入" />
        </el-form-item>
        <el-form-item label="本地文档">
          <div class="doc-row">
            <el-upload
              :auto-upload="false"
              :limit="1"
              :on-change="onDocChange"
              :on-remove="onDocRemove"
              :on-exceed="onDocExceed"
              accept=".pdf,.doc,.docx,.txt,.md"
            >
              <el-button type="primary" plain :loading="ossUploading">选择并上传 OSS</el-button>
            </el-upload>
            <span v-if="documentName" class="doc-name">{{ documentName }}</span>
            <el-button
              v-if="documentUrl.trim()"
              type="danger"
              link
              size="small"
              :loading="ossDeleting"
              @click="removeOssDocument"
            >
              删除 OSS
            </el-button>
          </div>
          <div v-if="documentName" class="doc-preview">
            <div class="doc-preview-title">预览</div>
            <div v-if="previewKind === 'image'" class="doc-preview-img-wrap">
              <img class="doc-preview-img" :src="previewBlobUrl" :alt="documentName" />
            </div>
            <iframe
              v-else-if="previewKind === 'pdf'"
              class="doc-preview-frame"
              :src="previewBlobUrl"
              title="PDF 预览"
            />
            <el-scrollbar v-else-if="previewKind === 'text'" class="doc-preview-scroll">
              <pre class="doc-preview-text">{{ previewText }}</pre>
            </el-scrollbar>
            <div v-else-if="previewKind === 'office'" class="doc-preview-hint">
              Word 文档无法在页面内预览，上传成功后会得到公网 URL；也可在本机打开「{{ documentName }}」查看。
            </div>
            <div v-else class="doc-preview-hint">已选择：{{ documentName }}（该格式暂不提供在线预览）</div>
          </div>
          <div class="hint">需后端启用 alsystem.oss 并配置 AccessKey、Bucket 等</div>
        </el-form-item>
        <el-form-item label="场景类型">
          <el-checkbox-group v-model="form.sceneType">
            <el-checkbox :label="1">功能</el-checkbox>
            <el-checkbox :label="2">接口</el-checkbox>
            <el-checkbox :label="3">性能</el-checkbox>
            <el-checkbox :label="4">安全</el-checkbox>
          </el-checkbox-group>
          <span class="hint">不选则按功能场景轮换生成</span>
        </el-form-item>
        <el-form-item label="用例等级" required>
          <el-select v-model="form.caseLevel" style="width: 160px">
            <el-option :value="1" label="高" />
            <el-option :value="2" label="中" />
            <el-option :value="3" label="低" />
          </el-select>
        </el-form-item>
      </el-form>
    </el-drawer>

    <el-drawer v-model="resultsDrawer" title="用例预览（可多轮累积）" size="75%" destroy-on-close>
      <el-table v-if="results.length" :data="results" border style="width: 100%">
        <el-table-column prop="caseName" label="用例名称" min-width="220" show-overflow-tooltip />
        <el-table-column prop="caseCode" label="建议编号" width="200" />
        <el-table-column prop="caseLevel" label="等级" width="72">
          <template #default="{ row }">{{ levelText(row.caseLevel) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openSave(row)">保存至项目</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div v-else class="chat-empty">暂无生成结果</div>
    </el-drawer>

    <div class="ai-full__toolbar">
      <el-form :inline="true" class="ai-toolbar-form" @submit.prevent>
        <el-form-item label="项目">
          <el-select v-model="form.projectId" filterable placeholder="项目" style="width: 200px">
            <el-option
              v-for="p in projects"
              :key="p.projectId"
              :label="`${p.projectName}（${p.projectCode}）`"
              :value="p.projectId"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="文档 URL" class="ai-toolbar-url">
          <el-input v-model="documentUrl" clearable placeholder="上传 OSS 后自动填入" />
        </el-form-item>
        <el-form-item>
          <el-upload
            :auto-upload="false"
            :limit="1"
            :on-change="onDocChange"
            :on-remove="onDocRemove"
            :on-exceed="onDocExceed"
            accept=".pdf,.doc,.docx,.txt,.md"
          >
            <el-button :loading="ossUploading">上传文档</el-button>
          </el-upload>
        </el-form-item>
        <el-form-item v-if="documentUrl.trim()">
          <el-button type="danger" plain :loading="ossDeleting" @click="removeOssDocument">删除 OSS 文件</el-button>
        </el-form-item>
        <el-form-item>
          <el-button @click="drawerOpen = true">参数</el-button>
        </el-form-item>
        <el-form-item label="会话">
          <el-select
            v-model="currentSessionId"
            filterable
            clearable
            placeholder="新对话或选择历史"
            style="width: 260px"
          >
            <el-option
              v-for="s in aiSessions"
              :key="s.sessionId"
              :label="sessionOptionLabel(s)"
              :value="s.sessionId"
            />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button @click="startNewSession">新会话</el-button>
        </el-form-item>
        <el-form-item v-if="results.length">
          <el-button link type="primary" @click="resultsDrawer = true">用例预览 ({{ results.length }})</el-button>
        </el-form-item>
      </el-form>
    </div>

    <div v-loading="workflowLoading" class="ai-full__chat">
      <div ref="chatScrollRef" class="ai-full__messages">
        <div v-if="!messages.length" class="chat-empty">输入说明并发送；首次生成前请上传文档到 OSS 或填写文档 URL</div>
        <div
          v-for="(m, idx) in messages"
          :key="idx"
          class="msg"
          :class="m.role === 'user' ? 'msg-user' : 'msg-assistant'"
        >
          <div class="msg-role">{{ m.role === 'user' ? '我' : 'AI' }}</div>
          <div v-if="m.role === 'user'" class="msg-bubble msg-bubble--user">{{ m.content }}</div>
          <div v-else class="msg-bubble msg-bubble--assistant">
            <template v-if="m.streaming">
              <span class="msg-md-stream">{{ m.content }}</span><span class="stream-cursor">▋</span>
            </template>
            <template v-else>
              <div class="msg-md-content" v-html="renderAssistantHtml(m.content)" />
              <div v-if="m.adoptable" class="msg-adopt">
                <el-button type="primary" plain size="small" :loading="adoptSaving" :disabled="adoptSaving" @click="openAdoptDialog(idx)">采用</el-button>
              </div>
            </template>
          </div>
        </div>
      </div>
      <div class="ai-full__footer">
        <el-input
          v-model="inputText"
          type="textarea"
          :rows="3"
          maxlength="4000"
          show-word-limit
          placeholder="例如：请根据文档生成功能用例草稿，或追问细节"
          @keydown.enter.exact.prevent="onSend"
        />
        <el-button
          type="primary"
          class="ai-full__send"
          :loading="sending || agentStreaming"
          :disabled="!inputText.trim() || sending || workflowLoading || agentStreaming"
          @click="onSend"
        >
          发送
        </el-button>
      </div>
    </div>

    <el-dialog v-model="saveVisible" title="保存至项目" width="520px" destroy-on-close @closed="saveRow = null">
      <div v-if="saveRow" class="save-tip">将保存用例「{{ saveRow.caseName }}」</div>
      <div v-loading="treeLoading" class="folder-tree-wrap">
        <el-tree
          v-if="treeWithRoot.length"
          :data="treeWithRoot"
          node-key="id"
          :props="{ label: 'label', children: 'children' }"
          highlight-current
          default-expand-all
          :current-node-key="saveFolderKey"
          @node-click="onSaveFolderClick"
        >
          <template #default="{ data }">
            <span class="tree-node">
              <el-icon class="icon"><Folder /></el-icon>
              <span>{{ data.label }}</span>
            </span>
          </template>
        </el-tree>
        <div v-else class="empty-tree">暂无文件夹数据</div>
      </div>
      <div class="selected-path">保存位置：{{ saveFolderLabel }}</div>
      <template #footer>
        <el-button @click="saveVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="confirmSave">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { Folder } from '@element-plus/icons-vue'
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { UploadFile, UploadProps } from 'element-plus'
import { deleteOssByUrl, uploadOss } from '@/api/modules/oss'
import { aiChat, aiChatStream, createAiSession, downloadAiXmind, getAiSessionDetail, listAiSessions } from '@/api/modules/ai'
import { extractAiText, renderAssistantHtml } from '@/utils/aiMarkdown'
import { createCase } from '@/api/modules/case'
import { getFolderTree } from '@/api/modules/folder'
import { getProjectList } from '@/api/modules/project'
import type { AiCallMode, AiChatMessage, AiGeneratedCase, AiSessionListItem } from '@/api/types/ai'
import type { TreeNode } from '@/api/types/case'
import type { ProjectListItem } from '@/api/types/project'

type PreviewKind = 'none' | 'image' | 'pdf' | 'text' | 'office' | 'other'

const MAX_DOC_BYTES = 12 * 1024 * 1024

const projects = ref<ProjectListItem[]>([])
const sending = ref(false)
const results = ref<AiGeneratedCase[]>([])
const messages = ref<AiChatMessage[]>([])
const inputText = ref('')
const documentBase64 = ref('')
const documentName = ref('')
const documentUrl = ref('')
const previewKind = ref<PreviewKind>('none')
const previewBlobUrl = ref('')
const previewText = ref('')
const workflowSnapshot = ref<{ reply: string; cases: AiGeneratedCase[] } | null>(null)
const workflowLoading = ref(false)
const agentStreaming = ref(false)
const chatScrollRef = ref<HTMLElement | null>(null)
const drawerOpen = ref(false)
const resultsDrawer = ref(false)
const ossUploading = ref(false)
const ossDeleting = ref(false)

const form = reactive({
  projectId: '',
  sceneType: [] as number[],
  caseLevel: 2,
})

const saveVisible = ref(false)
const saveRow = ref<AiGeneratedCase | null>(null)
const folderTree = ref<TreeNode[]>([])
const treeLoading = ref(false)
const saveFolderKey = ref('__root__')
const folderIdForSave = ref('')
const saving = ref(false)

const adoptSaving = ref(false)
const adoptMessageIdx = ref(-1)

/** 服务端会话 ID；切换历史会话会加载不同消息与 workflow 上下文 */
const currentSessionId = ref('')
const aiSessions = ref<AiSessionListItem[]>([])
/** 避免程序回写 sessionId 时触发 watch 重新拉取覆盖当前界面 */
const silentSessionUpdate = ref(false)

/** 未生成过工作流结果前走工作流；之后走 Agent */
const effectiveMode = computed<AiCallMode>(() => (workflowSnapshot.value ? 'agent' : 'workflow'))

function foldersOnly(nodes: TreeNode[]): TreeNode[] {
  const out: TreeNode[] = []
  for (const n of nodes) {
    if (n.type !== 'folder') continue
    const children = foldersOnly(n.children || [])
    out.push({ ...n, children: children.length ? children : undefined })
  }
  return out
}

const treeWithRoot = computed<TreeNode[]>(() => {
  const roots = foldersOnly(folderTree.value)
  return [
    {
      id: '__root__',
      label: '根目录',
      type: 'folder',
      path: '/',
      children: roots.length ? roots : undefined,
    },
  ]
})

function folderPathLabel(key: string): string {
  const find = (nodes: TreeNode[], k: string): string | null => {
    for (const n of nodes) {
      if (n.id === k) return n.path || n.label
      if (n.children?.length) {
        const t = find(n.children, k)
        if (t) return t
      }
    }
    return null
  }
  if (key === '__root__') return '根目录'
  return find(treeWithRoot.value, key) || '—'
}

const saveFolderLabel = computed(() => folderPathLabel(saveFolderKey.value))

function levelText(l: number) {
  if (l === 1) return '高'
  if (l === 2) return '中'
  return '低'
}

function stripDataUrlBase64(dataUrl: string): string {
  const i = dataUrl.indexOf(',')
  return i >= 0 ? dataUrl.slice(i + 1) : dataUrl
}

function readFileAsDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const fr = new FileReader()
    fr.onload = () => resolve(String(fr.result || ''))
    fr.onerror = () => reject(fr.error)
    fr.readAsDataURL(file)
  })
}

function readFileAsText(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const fr = new FileReader()
    fr.onload = () => resolve(String(fr.result || ''))
    fr.onerror = () => reject(fr.error)
    fr.readAsText(file, 'UTF-8')
  })
}

function fileExt(name: string): string {
  const i = name.lastIndexOf('.')
  return i >= 0 ? name.slice(i + 1).toLowerCase() : ''
}

function clearDocPreview() {
  if (previewBlobUrl.value) {
    URL.revokeObjectURL(previewBlobUrl.value)
  }
  previewBlobUrl.value = ''
  previewText.value = ''
  previewKind.value = 'none'
}

async function buildPreview(raw: File) {
  clearDocPreview()
  const ext = fileExt(raw.name)
  const mime = raw.type || ''

  if (mime.startsWith('image/') || ['png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp'].includes(ext)) {
    previewBlobUrl.value = URL.createObjectURL(raw)
    previewKind.value = 'image'
    return
  }
  if (ext === 'pdf' || mime === 'application/pdf') {
    previewBlobUrl.value = URL.createObjectURL(raw)
    previewKind.value = 'pdf'
    return
  }
  if (ext === 'txt' || ext === 'md') {
    try {
      previewText.value = await readFileAsText(raw)
      previewKind.value = 'text'
    } catch {
      previewKind.value = 'other'
    }
    return
  }
  if (ext === 'doc' || ext === 'docx') {
    previewKind.value = 'office'
    return
  }
  previewKind.value = 'other'
}

const onDocChange: UploadProps['onChange'] = async (uploadFile: UploadFile) => {
  const raw = uploadFile.raw
  if (!raw) return
  if (raw.size > MAX_DOC_BYTES) {
    ElMessage.error('文件过大，请选择 12MB 以内的文档')
    return
  }
  ossUploading.value = true
  try {
    const { url } = await uploadOss(raw)
    documentUrl.value = url
    documentName.value = raw.name
    const dataUrl = await readFileAsDataUrl(raw)
    documentBase64.value = stripDataUrlBase64(dataUrl)
    await buildPreview(raw)
    ElMessage.success('已上传至 OSS，文档 URL 已填入')
  } catch {
    documentUrl.value = ''
    documentName.value = ''
    documentBase64.value = ''
    clearDocPreview()
    ElMessage.error('上传 OSS 失败，请检查后端 alsystem.oss 配置（见 OSS配置说明.md）')
  } finally {
    ossUploading.value = false
  }
}

const onDocRemove: UploadProps['onRemove'] = () => {
  documentUrl.value = ''
  documentBase64.value = ''
  documentName.value = ''
  clearDocPreview()
}

const onDocExceed: UploadProps['onExceed'] = () => {
  ElMessage.warning('请先移除当前文件再选择新文档')
}

async function removeOssDocument() {
  const url = documentUrl.value.trim()
  if (!url) return
  try {
    await ElMessageBox.confirm('确定删除 OSS 上的该文件并清空本地文档引用？', '提示', { type: 'warning' })
  } catch {
    return
  }
  ossDeleting.value = true
  try {
    await deleteOssByUrl(url)
    documentUrl.value = ''
    documentBase64.value = ''
    documentName.value = ''
    clearDocPreview()
    ElMessage.success('已删除 OSS 文件')
  } catch {
    /* axios 已提示 */
  } finally {
    ossDeleting.value = false
  }
}

async function scrollChatToBottom() {
  await nextTick()
  const el = chatScrollRef.value
  if (el) el.scrollTop = el.scrollHeight
}

watch(
  messages,
  () => {
    void scrollChatToBottom()
  },
  { deep: true },
)

function appendCases(rows: AiGeneratedCase[]) {
  const seen = new Set(results.value.map((r) => r.tempId))
  for (const r of rows) {
    if (!seen.has(r.tempId)) {
      seen.add(r.tempId)
      results.value.push(r)
    }
  }
}

async function loadProjects() {
  const res = await getProjectList({ pageNum: 1, pageSize: 500 })
  projects.value = res.list
}

async function loadFolderTreeForProject(pid: string) {
  treeLoading.value = true
  try {
    folderTree.value = await getFolderTree(pid)
  } finally {
    treeLoading.value = false
  }
}

function toApiMessages(msgs: AiChatMessage[]): { role: 'user' | 'assistant'; content: string }[] {
  return msgs.map(({ role, content }) => ({ role, content }))
}

function normalizeSessionContent(raw: unknown): string {
  if (raw == null) return ''
  if (typeof raw === 'string') return raw
  if (typeof raw === 'object') {
    try {
      return JSON.stringify(raw)
    } catch {
      return String(raw)
    }
  }
  return String(raw)
}

function buildBasePayload() {
  const wfCtx = workflowSnapshot.value
  return {
    projectId: form.projectId,
    sessionId: currentSessionId.value.trim() || undefined,
    documentBase64: documentBase64.value || undefined,
    documentName: documentName.value || undefined,
    documentUrl: documentUrl.value.trim() || undefined,
    workflowContextJson:
      effectiveMode.value === 'agent' && wfCtx
        ? JSON.stringify({
            workflowReply: wfCtx.reply,
            cases: wfCtx.cases,
          })
        : undefined,
    sceneType: form.sceneType,
    caseLevel: form.caseLevel,
  }
}

function sessionOptionLabel(s: AiSessionListItem) {
  const t = s.updateTime ? new Date(s.updateTime).toLocaleString() : ''
  const title = s.title || '会话'
  return t ? `${title} · ${t}` : title
}

function setSessionIdFromServer(id: string) {
  silentSessionUpdate.value = true
  currentSessionId.value = id
  void nextTick(() => {
    silentSessionUpdate.value = false
  })
  void loadSessionList()
}

async function startNewSession() {
  if (!form.projectId) {
    ElMessage.warning('请选择目标项目')
    return
  }
  silentSessionUpdate.value = true
  messages.value = []
  workflowSnapshot.value = null
  results.value = []
  try {
    const res = await createAiSession(form.projectId)
    currentSessionId.value = res.sessionId
    await loadSessionList()
    ElMessage.success('新会话已创建')
  } catch {
    currentSessionId.value = ''
  } finally {
    void nextTick(() => {
      silentSessionUpdate.value = false
    })
  }
}

async function loadSessionList() {
  if (!form.projectId) {
    aiSessions.value = []
    return
  }
  try {
    aiSessions.value = await listAiSessions(form.projectId)
  } catch {
    aiSessions.value = []
  }
}

async function loadSessionById(sid: string) {
  if (!form.projectId || !sid) return
  workflowLoading.value = true
  try {
    const d = await getAiSessionDetail(sid, form.projectId)
    const rawList = d.messages
    const arr = Array.isArray(rawList) ? rawList : []

    let wfCases: AiGeneratedCase[] = []
    let workflowSnapshotData: { reply: string; cases: AiGeneratedCase[] } | null = null
    if (d.workflowContextJson) {
      try {
        const o = JSON.parse(d.workflowContextJson) as {
          workflowReply?: string
          cases?: AiGeneratedCase[]
        }
        wfCases = [...(o.cases || [])]
        workflowSnapshotData = {
          reply: o.workflowReply || '',
          cases: wfCases,
        }
      } catch {
        /* ignore */
      }
    }

    const pid = form.projectId
    let firstAssistantForWorkflow = Boolean(workflowSnapshotData)

    messages.value = arr.map((m: { role?: string; content?: unknown }) => {
      const role = m.role === 'assistant' ? 'assistant' : 'user'
      const raw = m.content
      const text = normalizeSessionContent(raw)
      const content = extractAiText(text)
      const row: AiChatMessage = { role: role as 'user' | 'assistant', content }

      if (role === 'assistant' && content.trim()) {
        row.adoptable = true
        if (firstAssistantForWorkflow) {
          firstAssistantForWorkflow = false
          const casesForAdopt = wfCases.map((c) => ({
            ...c,
            projectId: c.projectId || pid,
          }))
          row.adoptPayload = {
            cases: casesForAdopt,
            markdown: content,
            source: 'workflow',
          }
        } else {
          row.adoptPayload = {
            cases: [],
            markdown: content,
            source: 'agent',
          }
        }
      }

      return row
    })

    results.value = []
    workflowSnapshot.value = workflowSnapshotData
    if (workflowSnapshotData?.cases?.length) {
      appendCases(workflowSnapshotData.cases)
    }
  } finally {
    workflowLoading.value = false
  }
}

watch(currentSessionId, async (n) => {
  if (silentSessionUpdate.value) return
  if (!n) {
    startNewSession()
    return
  }
  if (!form.projectId) return
  await loadSessionById(n)
})

watch(
  () => form.projectId,
  () => {
    startNewSession()
    void loadSessionList()
  },
)

async function onSend() {
  const text = inputText.value.trim()
  if (!form.projectId) {
    ElMessage.warning('请选择目标项目')
    return
  }
  if (effectiveMode.value === 'workflow') {
    if (!documentBase64.value && !documentUrl.value.trim()) {
      ElMessage.warning('请先填写文档 URL 或上传本地文件')
      return
    }
  }
  if (!text) return

  const userMsg: AiChatMessage = { role: 'user', content: text }
  const prevMessages = [...messages.value]
  messages.value = [...messages.value, userMsg]
  inputText.value = ''

  if (effectiveMode.value === 'workflow') {
    sending.value = true
    workflowLoading.value = true
    try {
      const res = await aiChat({
        ...buildBasePayload(),
        mode: 'workflow',
        messages: toApiMessages(messages.value),
      })
      const replyRaw = res.reply?.trim() || '（无文本回复）'
      const displayText = extractAiText(replyRaw)
      const cases = res.cases || []
      messages.value = [
        ...messages.value,
        {
          role: 'assistant',
          content: displayText,
          adoptable: true,
          adoptPayload: { cases, markdown: displayText, source: 'workflow' },
        },
      ]
      appendCases(cases)
      workflowSnapshot.value = { reply: displayText, cases: [...cases] }
      if (res.sessionId) {
        setSessionIdFromServer(res.sessionId)
      } else {
        void loadSessionList()
      }
      ElMessage.success(res.cases?.length ? `本轮返回 ${res.cases.length} 条用例预览` : '工作流已完成')
    } catch {
      messages.value = prevMessages
      inputText.value = text
    } finally {
      sending.value = false
      workflowLoading.value = false
    }
    return
  }

  // agent：流式
  messages.value.push({ role: 'assistant', content: '', streaming: true })
  const assistantIdx = messages.value.length - 1
  sending.value = true
  agentStreaming.value = true
  try {
    await aiChatStream(
      {
        ...buildBasePayload(),
        mode: 'agent',
        messages: toApiMessages(messages.value.filter((_, i) => i !== assistantIdx)),
      },
      (ev) => {
        if (ev.type === 'delta') {
          const m = messages.value[assistantIdx]
          if (m) m.content += ev.text
        } else if (ev.type === 'done') {
          const m = messages.value[assistantIdx]
          if (m) {
            const merged = (ev.reply?.trim() || m.content || '').trim()
            m.content = extractAiText(merged) || merged || '（无文本回复）'
            m.streaming = false
            const agentCases = ev.cases || []
            m.adoptable = true
            m.adoptPayload = {
              cases: agentCases,
              markdown: m.content,
              source: 'agent',
            }
          }
          appendCases(ev.cases || [])
          if (ev.sessionId) {
            setSessionIdFromServer(ev.sessionId)
          } else {
            void loadSessionList()
          }
          ElMessage.success(ev.cases?.length ? `本轮返回 ${ev.cases.length} 条用例预览` : 'Agent 已完成')
        } else if (ev.type === 'error') {
          ElMessage.error(ev.message)
        }
      },
    )
  } catch {
    messages.value = prevMessages
    inputText.value = text
  } finally {
    sending.value = false
    agentStreaming.value = false
    const m = messages.value[assistantIdx]
    if (m?.streaming) {
      m.streaming = false
      if (!m.content) m.content = '（已中断）'
    }
  }
}

function openSave(row: AiGeneratedCase) {
  saveRow.value = row
  saveFolderKey.value = '__root__'
  folderIdForSave.value = ''
  saveVisible.value = true
  void loadFolderTreeForProject(row.projectId)
}

function onSaveFolderClick(data: TreeNode) {
  if (data.id === '__root__') {
    saveFolderKey.value = '__root__'
    folderIdForSave.value = ''
  } else {
    saveFolderKey.value = data.id
    folderIdForSave.value = data.id.replace(/^f-/, '')
  }
}

async function confirmSave() {
  const row = saveRow.value
  if (!row) return
  saving.value = true
  try {
    await createCase({
      projectId: row.projectId,
      caseName: row.caseName,
      caseCode: row.caseCode,
      folderId: folderIdForSave.value || undefined,
      mdContent: row.mindMapJson,
      caseLevel: row.caseLevel,
    })
    ElMessage.success('已保存到项目')
    saveVisible.value = false
  } catch {
    /* axios 已提示 */
  } finally {
    saving.value = false
  }
}

function openAdoptDialog(idx: number) {
  const m = messages.value[idx]
  if (!m?.adoptable || !m.adoptPayload) return
  adoptMessageIdx.value = idx
  void confirmAdopt()
}

async function confirmAdopt() {
  const m = messages.value[adoptMessageIdx.value]
  const payload = m?.adoptPayload
  const mdContent = payload?.markdown?.trim()
  if (!mdContent) {
    ElMessage.warning('当前消息无可下载内容')
    return
  }
  adoptSaving.value = true
  try {
    const blob = await downloadAiXmind(mdContent)
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `map-${Date.now()}.xmind`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
    ElMessage.success('XMind 文件已开始下载')
  } catch (e) {
    const msg = e instanceof Error ? e.message : '下载失败'
    ElMessage.error(msg)
  } finally {
    adoptSaving.value = false
  }
}

onBeforeUnmount(() => {
  clearDocPreview()
})

onMounted(() => {
  void loadProjects().then(() => {
    if (form.projectId) void loadSessionList()
  })
})
</script>

<style scoped lang="scss">
.ai-full {
  height: 100%;
  min-height: 0;
  display: flex;
  flex-direction: column;
}
.ai-full__toolbar {
  flex-shrink: 0;
  padding: 8px 12px;
  background: #fff;
  border-bottom: 1px solid #ebeef5;
}
.ai-toolbar-form {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 12px;
}
.ai-toolbar-url {
  min-width: 180px;
  flex: 1;
  max-width: 560px;
}
.ai-full__chat {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  background: #fff;
  margin: 0 12px 12px;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  overflow: hidden;
}
.ai-full__messages {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 12px;
  background: #f5f7fa;
}
.ai-full__footer {
  flex-shrink: 0;
  display: flex;
  gap: 12px;
  align-items: flex-end;
  padding: 12px;
  background: #fff;
  border-top: 1px solid #ebeef5;
}
.ai-full__footer .el-textarea {
  flex: 1;
}
.ai-full__send {
  flex-shrink: 0;
}
.intro {
  margin: 0;
  font-size: 14px;
  color: #606266;
  line-height: 1.6;
}
.intro .muted {
  color: #909399;
  font-size: 13px;
}
.form-card {
  padding: 16px 16px 4px;
}
.hint {
  margin-left: 12px;
  font-size: 13px;
  color: #909399;
}
.doc-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}
.doc-name {
  font-size: 13px;
  color: #606266;
}
.doc-preview {
  margin-top: 12px;
  padding: 12px;
  background: #fafafa;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  max-width: 720px;
}
.doc-preview-title {
  font-size: 13px;
  font-weight: 600;
  color: #606266;
  margin-bottom: 8px;
}
.doc-preview-img-wrap {
  max-height: 280px;
  overflow: auto;
  text-align: center;
  background: #fff;
  border-radius: 6px;
}
.doc-preview-img {
  max-width: 100%;
  max-height: 260px;
  object-fit: contain;
  vertical-align: middle;
}
.doc-preview-frame {
  width: 100%;
  min-height: 320px;
  max-height: 480px;
  border: none;
  border-radius: 6px;
  background: #fff;
}
.doc-preview-scroll {
  max-height: 280px;
  background: #fff;
  border-radius: 6px;
  padding: 8px 12px;
}
.doc-preview-text {
  margin: 0;
  font-size: 13px;
  line-height: 1.5;
  white-space: pre-wrap;
  word-break: break-word;
  color: #303133;
}
.doc-preview-hint {
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
}
.chat-empty {
  font-size: 13px;
  color: #909399;
  text-align: center;
  padding: 24px 8px;
}
.msg {
  margin-bottom: 12px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.msg-user {
  align-items: flex-end;
}
.msg-assistant {
  align-items: flex-start;
}
.msg-role {
  font-size: 12px;
  color: #909399;
}
.msg-bubble {
  max-width: 92%;
  padding: 10px 12px;
  border-radius: 10px;
  font-size: 14px;
  line-height: 1.5;
  word-break: break-word;
}
.msg-bubble--user {
  white-space: pre-wrap;
  background: #409eff;
  color: #fff;
}
.msg-bubble--assistant {
  background: #fff;
  color: #303133;
  border: 1px solid #ebeef5;
}
.msg-adopt {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid #ebeef5;
}
.adopt-tip {
  margin: 0 0 12px;
  font-size: 13px;
  color: #606266;
  line-height: 1.5;
}
.msg-md-stream {
  white-space: pre-wrap;
}
.msg-md-content {
  font-size: 14px;
  line-height: 1.6;
  :deep(h1),
  :deep(h2),
  :deep(h3) {
    margin: 0.6em 0 0.35em;
    font-weight: 600;
  }
  :deep(h1) {
    font-size: 1.25em;
  }
  :deep(h2) {
    font-size: 1.1em;
  }
  :deep(p) {
    margin: 0.35em 0;
  }
  :deep(ul),
  :deep(ol) {
    margin: 0.35em 0;
    padding-left: 1.35em;
  }
  :deep(ul) {
    list-style: disc;
  }
  :deep(li) {
    margin: 0.2em 0;
  }
  :deep(code) {
    background: #f0f2f5;
    padding: 0.1em 0.35em;
    border-radius: 4px;
    font-size: 0.92em;
  }
  :deep(pre) {
    background: #f5f7fa;
    padding: 10px 12px;
    border-radius: 8px;
    overflow: auto;
    margin: 0.5em 0;
  }
  :deep(pre code) {
    background: none;
    padding: 0;
  }
  :deep(blockquote) {
    margin: 0.5em 0;
    padding-left: 10px;
    border-left: 3px solid #dcdfe6;
    color: #606266;
  }
}
.stream-cursor {
  display: inline-block;
  margin-left: 2px;
  color: #409eff;
  animation: stream-blink 1s step-end infinite;
}
@keyframes stream-blink {
  50% {
    opacity: 0;
  }
}
.table-head {
  font-weight: 600;
  margin-bottom: 12px;
}
.folder-tree-wrap {
  max-height: 280px;
  overflow: auto;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 8px;
  background: #fafafa;
}
.tree-node {
  display: flex;
  align-items: center;
  gap: 6px;
}
.tree-node .icon {
  color: #409eff;
}
.empty-tree {
  padding: 12px;
  color: #909399;
  font-size: 13px;
}
.selected-path {
  margin-top: 10px;
  font-size: 13px;
  color: #606266;
}
.save-tip {
  margin-bottom: 10px;
  font-size: 13px;
  color: #606266;
}
</style>
