<template>
  <div class="app-page">
    <div class="toolbar">
      <el-input
        v-model="keyword"
        clearable
        placeholder="搜索项目ID、名称"
        style="width: 320px"
        @input="onSearchInput"
      />
      <el-button type="primary" @click="openCreate">创建项目</el-button>
    </div>
    <div class="app-card">
      <el-table v-loading="loading" :data="list" border style="width: 100%">
        <el-table-column prop="projectCode" label="项目ID" width="140" />
        <el-table-column prop="projectName" label="项目名称" min-width="160" />
        <el-table-column label="维护人员" min-width="200">
          <template #default="{ row }">
            {{ formatMaintainers(row) }}
          </template>
        </el-table-column>
        <el-table-column prop="createTime" label="创建时间" width="180" />
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="goDetail(row.projectId)">进入项目</el-button>
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button link type="danger" @click="onDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div class="pager">
        <el-pagination
          v-model:current-page="pageNum"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next"
          @current-change="load"
          @size-change="load"
        />
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="editId ? '编辑项目' : '创建项目'" width="560px" destroy-on-close>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item v-if="editId" label="项目编码">
          <el-input v-model="form.projectCode" disabled />
        </el-form-item>
        <el-form-item label="项目名称" prop="projectName">
          <el-input v-model="form.projectName" />
        </el-form-item>
        <el-form-item label="项目描述" prop="projectDesc">
          <el-input v-model="form.projectDesc" type="textarea" rows="3" />
        </el-form-item>
        <el-form-item label="维护人员" prop="maintainerIds">
          <el-select v-model="form.maintainerIds" multiple filterable placeholder="请选择" style="width: 100%">
            <el-option v-for="u in users" :key="u.userId" :label="u.realName" :value="u.userId" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitForm">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { debounce } from 'lodash-es'
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import type { FormInstance, FormRules } from 'element-plus'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  createProject,
  deleteProject,
  getProjectList,
  updateProject,
} from '@/api/modules/project'
import type { ProjectListItem } from '@/api/types/project'
import { getUserList } from '@/api/modules/user'

const router = useRouter()
const loading = ref(false)
const list = ref<ProjectListItem[]>([])
const total = ref(0)
const pageNum = ref(1)
const pageSize = ref(20)
const keyword = ref('')

const dialogVisible = ref(false)
const saving = ref(false)
const editId = ref<string | null>(null)
const formRef = ref<FormInstance>()
const users = ref<{ userId: string; realName: string }[]>([])

const form = reactive({
  projectCode: '',
  projectName: '',
  projectDesc: '',
  maintainerIds: [] as string[],
})

const rules: FormRules = {
  projectName: [{ required: true, message: '请输入项目名称', trigger: 'blur' }],
  maintainerIds: [{ required: true, message: '请选择维护人员', trigger: 'change' }],
}

function formatMaintainers(row: ProjectListItem) {
  const names = (row.maintainerList || []).map((m) => m.realName).filter(Boolean)
  return names.length ? names.join('、') : '—'
}

async function load() {
  loading.value = true
  try {
    const res = await getProjectList({
      pageNum: pageNum.value,
      pageSize: pageSize.value,
      projectName: keyword.value || undefined,
    })
    list.value = res.list
    total.value = res.total
  } finally {
    loading.value = false
  }
}

const onSearchInput = debounce(() => {
  pageNum.value = 1
  load()
}, 300)

function openCreate() {
  editId.value = null
  form.projectCode = ''
  form.projectName = ''
  form.projectDesc = ''
  form.maintainerIds = []
  dialogVisible.value = true
}

function openEdit(row: ProjectListItem) {
  editId.value = row.projectId
  form.projectCode = row.projectCode
  form.projectName = row.projectName
  form.projectDesc = row.projectDesc || ''
  form.maintainerIds = (row.maintainerList || []).map((m) => m.userId)
  dialogVisible.value = true
}

async function submitForm() {
  await formRef.value?.validate()
  saving.value = true
  try {
    if (editId.value) {
      await updateProject({
        projectId: editId.value,
        projectName: form.projectName,
        projectDesc: form.projectDesc,
        maintainerIdList: form.maintainerIds,
      })
      ElMessage.success('保存成功')
    } else {
      await createProject({
        projectName: form.projectName,
        projectDesc: form.projectDesc,
        maintainerIdList: form.maintainerIds,
      })
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    await load()
  } finally {
    saving.value = false
  }
}

function goDetail(projectId: string) {
  router.push(`/project/${projectId}`)
}

async function onDelete(row: ProjectListItem) {
  await ElMessageBox.confirm('确定删除该项目？', '提示', { type: 'warning' })
  await deleteProject(row.projectId)
  ElMessage.success('已删除')
  load()
}

onMounted(async () => {
  users.value = await getUserList()
  await load()
})
</script>

<style scoped lang="scss">
.toolbar {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
  align-items: center;
}
.pager {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
</style>
