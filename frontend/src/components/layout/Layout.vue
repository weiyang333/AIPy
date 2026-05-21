<template>
  <el-container class="layout">
    <el-aside :width="collapsed ? '64px' : '240px'" class="aside">
      <div class="logo">{{ collapsed ? 'A' : 'ALSys' }}</div>
      <el-menu
        :default-active="active"
        :collapse="collapsed"
        router
        background-color="#001529"
        text-color="rgba(255,255,255,0.75)"
        active-text-color="#409eff"
      >
        <el-menu-item index="/project">
          <span>项目用例管理</span>
        </el-menu-item>
        <el-menu-item index="/upload">
          <span>用例上传</span>
        </el-menu-item>
        <el-menu-item index="/ai">
          <span>AI生成用例</span>
        </el-menu-item>
        <el-menu-item index="/system-log">
          <span>系统日志</span>
        </el-menu-item>
      </el-menu>
      <div class="aside-foot">
        <el-button text type="primary" @click="collapsed = !collapsed">
          {{ collapsed ? '展开' : '收起' }}
        </el-button>
      </div>
    </el-aside>
    <el-container class="layout-main">
      <el-header class="header">
        <span class="title">{{ title }}</span>
        <div class="right">
          <span class="user">{{ userStore.userInfo?.realName || userStore.userInfo?.username }}</span>
          <el-button link type="primary" @click="onLogout">退出</el-button>
        </div>
      </el-header>
      <el-main :class="['main', { 'main--ai-chat': mainAiChat }]">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/store/modules/user'
import { logout as logoutApi } from '@/api/modules/auth'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const collapsed = ref(false)

const active = computed(() => {
  const p = route.path
  if (p.startsWith('/project/')) {
    return '/project'
  }
  if (p === '/upload') {
    return '/upload'
  }
  if (p === '/ai') {
    return '/ai'
  }
  if (p === '/system-log') {
    return '/system-log'
  }
  return p
})

const title = computed(() => (route.meta.title as string) || 'ALSys')

const mainAiChat = computed(() => route.meta.fullHeightChat === true)

async function onLogout() {
  try {
    await logoutApi()
  } catch {
    /* ignore */
  }
  userStore.logout()
  router.replace('/login')
  ElMessage.success('已退出')
}
</script>

<style scoped lang="scss">
.layout {
  height: 100vh;
}
.layout-main {
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.aside {
  background: #001529;
  display: flex;
  flex-direction: column;
  transition: width 0.2s;
}
.logo {
  height: 56px;
  line-height: 56px;
  text-align: center;
  color: #fff;
  font-weight: 600;
  font-size: 16px;
}
.aside-foot {
  padding: 8px;
  :deep(.el-button) {
    color: rgba(255, 255, 255, 0.75);
  }
}
.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #ebeef5;
  background: #fff;
}
.title {
  font-size: 16px;
  font-weight: 600;
}
.right {
  display: flex;
  align-items: center;
  gap: 12px;
}
.user {
  font-size: 14px;
  color: #606266;
}
.main {
  background: #f5f7fa;
  overflow: auto;
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}
.main--ai-chat {
  padding: 0 !important;
  overflow: hidden;
}
.main--ai-chat > * {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}
</style>
