<template>
  <div class="folder-tree">
    <div class="tree-head">
      <span>目录</span>
      <el-button size="small" type="primary" link @click="$emit('new-folder', null)">新建文件夹</el-button>
    </div>
    <el-tree
      v-if="data.length"
      :key="treeRenderKey"
      :data="data"
      node-key="id"
      :props="{ label: 'label', children: 'children' }"
      highlight-current
      :expand-on-click-node="false"
      default-expand-all
      @node-click="onNodeClick"
    >
      <template #default="{ data: node }">
        <span class="node-row">
          <el-icon class="icon"><Folder v-if="node.type === 'folder'" /><Document v-else /></el-icon>
          <span class="label">{{ node.label }}</span>
          <span v-if="node.type === 'folder'" class="actions" @click.stop>
            <el-dropdown trigger="click" @command="(cmd: string) => onFolderCmd(cmd, node)">
              <span class="el-dropdown-link">⋯</span>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="subfolder">新建子文件夹</el-dropdown-item>
                  <el-dropdown-item command="rename">重命名</el-dropdown-item>
                  <el-dropdown-item command="newcase">新建用例</el-dropdown-item>
                  <el-dropdown-item command="delete" divided>删除</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </span>
          <span v-else class="actions" @click.stop>
            <el-dropdown trigger="click" @command="(cmd: string) => onFileCmd(cmd, node)">
              <span class="el-dropdown-link">⋯</span>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="open">打开</el-dropdown-item>
                  <el-dropdown-item command="delete" divided>删除</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </span>
        </span>
      </template>
    </el-tree>
    <div v-else class="empty">暂无目录，请新建文件夹或用例</div>
  </div>
</template>

<script setup lang="ts">
import { Document, Folder } from '@element-plus/icons-vue'
import type { TreeNode } from '@/api/types/case'

withDefaults(
  defineProps<{
    data: TreeNode[]
    /** bump after refresh so el-tree remounts with new data */
    treeRenderKey?: number
  }>(),
  { treeRenderKey: 0 },
)

const emit = defineEmits<{
  (e: 'select-case', caseId: string): void
  (e: 'new-folder', parentId: string | null): void
  (e: 'rename-folder', id: string): void
  (e: 'delete-folder', id: string): void
  (e: 'new-case', folderId: string | null): void
  (e: 'delete-case', caseId: string): void
}>()

function onNodeClick(node: TreeNode) {
  if (node.type === 'file' && node.caseId) {
    emit('select-case', node.caseId)
  }
}

function onFolderCmd(cmd: string, node: TreeNode) {
  if (cmd === 'subfolder') {
    emit('new-folder', node.id)
  }
  if (cmd === 'rename') {
    emit('rename-folder', node.id)
  }
  if (cmd === 'delete') {
    emit('delete-folder', node.id)
  }
  if (cmd === 'newcase') {
    emit('new-case', node.id)
  }
}

function onFileCmd(cmd: string, node: TreeNode) {
  if (cmd === 'open' && node.caseId) {
    emit('select-case', node.caseId)
  }
  if (cmd === 'delete' && node.caseId) {
    emit('delete-case', node.caseId)
  }
}
</script>

<style scoped lang="scss">
.folder-tree {
  background: #fff;
  border-radius: 8px;
  padding: 8px;
  min-height: 400px;
}
.tree-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  font-weight: 600;
}
.node-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex: 1;
  padding-right: 8px;
}
.label {
  flex: 1;
}
.icon {
  color: #409eff;
}
.actions {
  opacity: 0;
}
.node-row:hover .actions {
  opacity: 1;
}
.el-dropdown-link {
  cursor: pointer;
  padding: 0 4px;
}
.empty {
  color: #909399;
  font-size: 13px;
  padding: 16px;
}
</style>
