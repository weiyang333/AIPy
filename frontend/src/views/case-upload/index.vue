<template>
  <div class="app-page case-upload">
    <div class="app-card head">
      <div class="row">
        <div class="label">选择项目</div>
        <el-select
          v-model="selectedProjectId"
          filterable
          placeholder="请选择项目"
          style="width: 360px"
          @change="onProjectChange"
        >
          <el-option
            v-for="p in projectOptions"
            :key="p.projectId"
            :label="`${p.projectName}（${p.projectCode}）`"
            :value="p.projectId"
          />
        </el-select>

        <el-button :disabled="!selectedProjectId" @click="openFolderDialog">选择上传目录</el-button>
        <div class="folder-pill" v-if="selectedFolderPath">
          {{ selectedFolderPath }}
        </div>
      </div>
    </div>

    <div class="app-card body">
      <el-upload
        ref="uploadRef"
        drag
        :auto-upload="false"
        :multiple="false"
        :limit="1"
        accept=".xmind"
        :on-change="onFileChange"
        :on-exceed="onExceed"
      >
        <div class="upload-inner">
          <div class="title">拖拽或点击选择 XMind 文件</div>
          <div class="tip">仅支持 .xmind</div>
        </div>
      </el-upload>

      <div class="actions">
        <el-button @click="clearAll">清空</el-button>
        <el-button type="primary" :loading="uploading" :disabled="!canUpload" @click="startUpload">
          上传
        </el-button>
      </div>

      <div v-if="lastUpload" class="result">
        <div class="result-title">上传成功</div>
        <div class="result-row">
          <div class="k">文件</div>
          <div class="v">{{ lastUpload.originalFileName }}</div>
        </div>
        <div class="result-row">
          <div class="k">目录</div>
          <div class="v">{{ lastUpload.folderPath }}</div>
        </div>
        <div class="result-row">
          <div class="k">OSS URL</div>
          <div class="v">
            <el-link :href="lastUpload.url" target="_blank" type="primary">{{ lastUpload.url }}</el-link>
          </div>
        </div>
      </div>
    </div>

    <el-dialog v-model="folderDialogVisible" title="选择上传目录" width="560px">
      <div class="folder-dialog">
        <div v-if="!selectedProjectId" class="empty">请先选择项目</div>
        <el-tree
          v-else
          :data="folderTree"
          node-key="id"
          :props="{ label: 'label', children: 'children' }"
          :highlight-current="true"
          :expand-on-click-node="false"
          @node-click="onFolderNodeClick"
        />
      </div>
      <template #footer>
        <el-button @click="folderDialogVisible = false">取消</el-button>
        <el-button type="primary" :disabled="!selectedFolderId" @click="confirmFolder">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import type { UploadInstance, UploadFile } from 'element-plus'
import { ElMessage } from 'element-plus'
import { getProjectList } from '@/api/modules/project'
import { getFolderTree } from '@/api/modules/folder'
import { uploadXmindCase } from '@/api/modules/case'
import type { ProjectListItem } from '@/api/types/project'
import type { TreeNode, XmindUploadResult } from '@/api/types/case'

const uploadRef = ref<UploadInstance>()
const uploading = ref(false)

const projectOptions = ref<ProjectListItem[]>([])
const selectedProjectId = ref<string>('')

const folderDialogVisible = ref(false)
const folderTree = ref<TreeNode[]>([])
const selectedFolderId = ref<string>('') // Tree id: f-xxx
const selectedFolderPath = ref<string>('/')

const pickedFile = ref<File | null>(null)
const lastUpload = ref<XmindUploadResult | null>(null)

const canUpload = computed(() => {
  return !!selectedProjectId.value && !!selectedFolderPath.value && !!pickedFile.value && !uploading.value
})

async function loadProjects() {
  const res = await getProjectList({ pageNum: 1, pageSize: 200 })
  projectOptions.value = res.list || []
}
void loadProjects()

async function onProjectChange() {
  selectedFolderId.value = ''
  selectedFolderPath.value = '/'
  folderTree.value = []
  lastUpload.value = null
}

function onFileChange(file: UploadFile) {
  lastUpload.value = null
  const raw = file.raw
  if (!raw) return
  if (!raw.name.toLowerCase().endsWith('.xmind')) {
    ElMessage.error('仅支持 .xmind 文件')
    pickedFile.value = null
    uploadRef.value?.clearFiles()
    return
  }
  pickedFile.value = raw
}

function onExceed() {
  ElMessage.warning('一次仅允许选择 1 个文件')
}

async function openFolderDialog() {
  if (!selectedProjectId.value) {
    ElMessage.warning('请先选择项目')
    return
  }
  folderDialogVisible.value = true
  const tree = await getFolderTree(selectedProjectId.value)
  // 仅保留 folder 节点（上传目标必须是文件夹）
  const foldersOnly = filterFolderNodes(tree)
  // 根目录作为可选项：用一个虚拟根节点承载（注意：children 不能引用同一个数组，避免循环引用导致渲染栈溢出）
  folderTree.value = [
    {
      id: 'f-root',
      label: '根目录',
      type: 'folder',
      path: '/',
      children: foldersOnly,
    } as unknown as TreeNode,
  ]
  selectedFolderId.value = 'f-root'
  selectedFolderPath.value = '/'
}

function filterFolderNodes(nodes: TreeNode[]): TreeNode[] {
  const out: TreeNode[] = []
  for (const n of nodes || []) {
    if (n.type !== 'folder') continue
    out.push({
      ...n,
      children: filterFolderNodes(n.children || []),
    })
  }
  return out
}

function onFolderNodeClick(node: TreeNode) {
  if (node.type !== 'folder') return
  selectedFolderId.value = node.id
  selectedFolderPath.value = node.path || '/'
}

function confirmFolder() {
  folderDialogVisible.value = false
}

function clearAll() {
  pickedFile.value = null
  lastUpload.value = null
  uploadRef.value?.clearFiles()
}

async function startUpload() {
  if (!selectedProjectId.value) {
    ElMessage.warning('请选择项目')
    return
  }
  if (!pickedFile.value) {
    ElMessage.warning('请选择 .xmind 文件')
    return
  }
  if (!selectedFolderId.value) {
    ElMessage.warning('请选择上传目录')
    return
  }
  uploading.value = true
  try {
    const fd = new FormData()
    fd.append('file', pickedFile.value)
    fd.append('projectId', selectedProjectId.value)
    if (selectedFolderId.value !== 'f-root') {
      fd.append('folderId', selectedFolderId.value.replace(/^f-/, ''))
    }
    lastUpload.value = await uploadXmindCase(fd)
    ElMessage.success('上传成功')
  } finally {
    uploading.value = false
  }
}
</script>

<style scoped lang="scss">
.case-upload {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.head {
  padding: 16px;
}
.row {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.label {
  font-size: 14px;
  color: #606266;
}
.folder-pill {
  padding: 4px 10px;
  border-radius: 999px;
  background: #f2f6fc;
  color: #606266;
  font-size: 12px;
  max-width: 520px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.body {
  padding: 16px;
}
.upload-inner {
  padding: 24px 0;
}
.title {
  font-size: 16px;
  color: #303133;
}
.tip {
  margin-top: 6px;
  font-size: 12px;
  color: #909399;
}
.actions {
  margin-top: 12px;
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}
.result {
  margin-top: 14px;
  padding: 12px;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
}
.result-title {
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 10px;
  color: #303133;
}
.result-row {
  display: grid;
  grid-template-columns: 80px 1fr;
  gap: 10px;
  margin: 6px 0;
  align-items: start;
}
.k {
  color: #909399;
  font-size: 12px;
}
.v {
  color: #303133;
  font-size: 12px;
  word-break: break-all;
}
.folder-dialog {
  min-height: 260px;
  max-height: 460px;
  overflow: auto;
}
.empty {
  color: #909399;
  font-size: 13px;
  padding: 12px 4px;
}
</style>
