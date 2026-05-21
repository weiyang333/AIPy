<template>
  <div class="app-page">
    <div class="toolbar">
      <el-input v-model="filters.operatorName" clearable placeholder="操作人" style="width: 180px" />
      <el-select v-model="filters.operationType" clearable placeholder="操作类型" style="width: 140px">
        <el-option label="新增" value="新增" />
        <el-option label="修改" value="修改" />
        <el-option label="删除" value="删除" />
        <el-option label="上传" value="上传" />
        <el-option label="AI生成" value="AI生成" />
      </el-select>
      <el-select v-model="filters.status" clearable placeholder="执行结果" style="width: 120px">
        <el-option label="成功" value="SUCCESS" />
        <el-option label="失败" value="FAIL" />
      </el-select>
      <el-input v-model="filters.apiPath" clearable placeholder="接口路径" style="width: 220px" />
      <el-date-picker
        v-model="timeRange"
        type="datetimerange"
        start-placeholder="开始时间"
        end-placeholder="结束时间"
        value-format="YYYY-MM-DD HH:mm:ss"
      />
      <el-button type="primary" @click="onSearch">查询</el-button>
      <el-button @click="onReset">重置</el-button>
    </div>

    <div class="app-card">
      <el-table v-loading="loading" :data="list" border>
        <el-table-column prop="operatorName" label="操作人" width="120" />
        <el-table-column prop="operationTime" label="操作时间" width="180" />
        <el-table-column prop="operationType" label="操作类型" width="90" />
        <el-table-column prop="apiPath" label="接口地址" min-width="220" />
        <el-table-column prop="apiPurpose" label="接口用处" min-width="180" />
        <el-table-column label="业务信息" min-width="260">
          <template #default="{ row }">
            <span v-if="row.projectId">项目ID: {{ row.projectId }}; </span>
            <span v-if="row.fileName">文件名: {{ row.fileName }}; </span>
            <span v-if="row.caseName">用例/需求: {{ row.caseName }}; </span>
            <span v-if="row.uploadPath">路径: {{ row.uploadPath }}</span>
          </template>
        </el-table-column>
        <el-table-column label="结果" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === 'SUCCESS' ? 'success' : 'danger'">
              {{ row.status === 'SUCCESS' ? '成功' : '失败' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="errorMessage" label="失败原因" min-width="180" show-overflow-tooltip />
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
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { getOperationLogList } from '@/api/modules/operation-log'
import type { OperationLogItem } from '@/api/types/operation-log'

const loading = ref(false)
const list = ref<OperationLogItem[]>([])
const total = ref(0)
const pageNum = ref(1)
const pageSize = ref(20)
const timeRange = ref<[string, string] | []>([])

const filters = reactive({
  operatorName: '',
  operationType: '',
  apiPath: '',
  status: '',
})

async function load() {
  loading.value = true
  try {
    const res = await getOperationLogList({
      pageNum: pageNum.value,
      pageSize: pageSize.value,
      operatorName: filters.operatorName || undefined,
      operationType: filters.operationType || undefined,
      apiPath: filters.apiPath || undefined,
      status: filters.status || undefined,
      startTime: timeRange.value?.[0] || undefined,
      endTime: timeRange.value?.[1] || undefined,
    })
    list.value = res.list || []
    total.value = res.total || 0
  } catch {
    list.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

function onSearch() {
  pageNum.value = 1
  void load()
}

function onReset() {
  filters.operatorName = ''
  filters.operationType = ''
  filters.apiPath = ''
  filters.status = ''
  timeRange.value = []
  pageNum.value = 1
  void load()
}

onMounted(() => {
  void load()
})
</script>

<style scoped lang="scss">
.toolbar {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
  align-items: center;
  flex-wrap: wrap;
}

.pager {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
</style>

