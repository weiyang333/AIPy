<template>
  <div class="app-page detail">
    <div class="breadcrumb">
      <el-breadcrumb separator="/">
        <el-breadcrumb-item :to="{ path: '/project' }">项目用例管理</el-breadcrumb-item>
        <el-breadcrumb-item>{{ project?.projectName || '项目详情' }}</el-breadcrumb-item>
      </el-breadcrumb>
    </div>
    <div class="detail-body">
      <aside class="side app-card">
        <FolderTree
          :data="treeData"
          :tree-render-key="treeRenderKey"
          @select-case="onSelectCase"
          @new-folder="onNewFolder"
          @rename-folder="onRenameFolder"
          @delete-folder="onDeleteFolder"
          @new-case="onNewCase"
          @delete-case="onDeleteCase"
        />
      </aside>
      <main class="main app-card">
        <div v-if="currentCase" class="case-head">
          <h3>{{ currentCase.caseName }}</h3>
          <div class="meta">
            <span>更新：{{ currentCase.updateTime || '—' }}</span>
            <el-button type="primary" :loading="saving" @click="saveCase">保存</el-button>
          </div>
        </div>
        <div v-else class="empty-main">请从左侧选择用例文件，或新建用例</div>
        <MindMapEditor
          v-if="currentCase"
          v-model="mindJson"
          :case-name="currentCase.caseName"
        />
      </main>
    </div>

    <el-dialog v-model="folderDialog" :title="folderMode === 'create' ? '新建文件夹' : '重命名'" width="400px">
      <el-input v-model="folderNameInput" placeholder="文件夹名称" />
      <template #footer>
        <el-button @click="folderDialog = false">取消</el-button>
        <el-button type="primary" @click="confirmFolder">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="caseDialog" title="新建用例文件" width="480px">
      <el-form label-width="88px">
        <el-form-item label="用例名称">
          <el-input v-model="newCaseName" />
        </el-form-item>
        <el-form-item label="用例编号">
          <el-input v-model="newCaseCode" placeholder="项目内唯一" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="caseDialog = false">取消</el-button>
        <el-button type="primary" :loading="caseCreating" @click="confirmNewCase">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import FolderTree from '@/components/business/FolderTree.vue'
import MindMapEditor from '@/components/business/MindMapEditor.vue'
import { getCaseDetail, createCase, updateCase, deleteCase } from '@/api/modules/case'
import { getFolderTree, createFolder, renameFolder, deleteFolder } from '@/api/modules/folder'
import { getProjectDetail } from '@/api/modules/project'
import type { CaseDetail } from '@/api/types/case'
import type { TreeNode } from '@/api/types/case'
import type { ProjectListItem } from '@/api/types/project'

const route = useRoute()
const projectId = computed(() => route.params.projectId as string)

const project = ref<ProjectListItem | null>(null)
const treeData = ref<TreeNode[]>([])
const treeRenderKey = ref(0)
const currentCase = ref<CaseDetail | null>(null)
const mindJson = ref('')
const saving = ref(false)

const folderDialog = ref(false)
const folderMode = ref<'create' | 'rename'>('create')
const folderNameInput = ref('新建文件夹')
const folderParentId = ref<string | null>(null)
const renameTargetId = ref<string | null>(null)

const caseDialog = ref(false)
const newCaseName = ref('新用例')
const newCaseCode = ref('')
const newCaseFolderId = ref<string | null>(null)
const caseCreating = ref(false)

async function loadProject() {
  project.value = await getProjectDetail(projectId.value)
}

async function loadTree() {
  treeData.value = await getFolderTree(projectId.value)
  treeRenderKey.value += 1
}

async function onSelectCase(caseId: string) {
  currentCase.value = await getCaseDetail(caseId)
  mindJson.value = currentCase.value.mindMapJson || ''
}

watch(mindJson, () => {
  /* 编辑态跟踪可后续接 store */
})

async function saveCase() {
  if (!currentCase.value) {
    return
  }
  saving.value = true
  try {
    await updateCase({
      caseId: currentCase.value.caseId,
      mindMapJson: mindJson.value,
    })
    ElMessage.success('保存成功')
    currentCase.value = await getCaseDetail(currentCase.value.caseId)
  } finally {
    saving.value = false
  }
}

function onNewFolder(parentFromTree: string | null) {
  folderMode.value = 'create'
  folderParentId.value = parentFromTree
  folderNameInput.value = '新建文件夹'
  folderDialog.value = true
}

function onRenameFolder(id: string) {
  folderMode.value = 'rename'
  renameTargetId.value = id
  folderNameInput.value = ''
  folderDialog.value = true
}

async function confirmFolder() {
  if (!folderNameInput.value.trim()) {
    ElMessage.warning('请输入名称')
    return
  }
  if (folderMode.value === 'create') {
    await createFolder({
      projectId: projectId.value,
      parentId: folderParentId.value || undefined,
      folderName: folderNameInput.value.trim(),
    })
    ElMessage.success('已创建文件夹')
  } else if (renameTargetId.value) {
    await renameFolder(renameTargetId.value, folderNameInput.value.trim())
    ElMessage.success('已重命名')
  }
  folderDialog.value = false
  await loadTree()
}

async function onDeleteFolder(id: string) {
  await ElMessageBox.confirm('删除后下属内容需先清空；确定删除该文件夹？', '提示', { type: 'warning' })
  await deleteFolder(id)
  ElMessage.success('已删除')
  await loadTree()
}

async function onDeleteCase(caseId: string) {
  await ElMessageBox.confirm('确定删除该用例？', '提示', { type: 'warning' })
  await deleteCase(caseId)
  ElMessage.success('已删除用例')
  if (currentCase.value?.caseId === caseId) {
    currentCase.value = null
    mindJson.value = ''
  }
  await loadTree()
}

function onNewCase(folderId: string | null) {
  newCaseFolderId.value = folderId
  newCaseName.value = '新用例'
  newCaseCode.value = `CASE-${Date.now()}`
  caseDialog.value = true
}

async function confirmNewCase() {
  if (!newCaseName.value.trim() || !newCaseCode.value.trim()) {
    ElMessage.warning('请填写用例名称与编号')
    return
  }
  caseCreating.value = true
  try {
    const fid = newCaseFolderId.value
    const caseId = await createCase({
      projectId: projectId.value,
      caseName: newCaseName.value.trim(),
      caseCode: newCaseCode.value.trim(),
      folderPath: '/',
      folderId: fid ? fid.replace(/^f-/, '') : undefined,
    })
    caseDialog.value = false
    ElMessage.success('创建成功')
    await loadTree()
    await onSelectCase(caseId)
  } finally {
    caseCreating.value = false
  }
}

onMounted(async () => {
  await loadProject()
  await loadTree()
})
</script>

<style scoped lang="scss">
.detail {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.breadcrumb {
  padding: 0 4px;
}
.detail-body {
  display: flex;
  gap: 16px;
  align-items: stretch;
}
.side {
  width: 300px;
  flex-shrink: 0;
}
.main {
  flex: 1;
  min-width: 0;
}
.case-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}
.case-head h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
}
.meta {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 13px;
  color: #909399;
}
.empty-main {
  color: #909399;
  margin-bottom: 12px;
}
</style>
