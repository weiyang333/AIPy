import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/store/modules/user'

const Layout = () => import('@/components/layout/Layout.vue')

const routes = [
  {
    path: '/',
    component: Layout,
    redirect: '/project',
    children: [
      {
        path: 'project',
        name: 'ProjectManage',
        component: () => import('@/views/project-manage/index.vue'),
        meta: { title: '项目用例管理', requiresAuth: true },
      },
      {
        path: 'project/:projectId',
        name: 'ProjectDetail',
        component: () => import('@/views/project-manage/detail.vue'),
        meta: { title: '项目详情', requiresAuth: true },
      },
      {
        path: 'upload',
        name: 'CaseUpload',
        component: () => import('@/views/case-upload/index.vue'),
        meta: { title: '用例上传', requiresAuth: true },
      },
      {
        path: 'ai',
        name: 'AIGenerate',
        component: () => import('@/views/ai-generate/index.vue'),
        meta: { title: 'AI生成用例', requiresAuth: true, fullHeightChat: true },
      },
      {
        path: 'system-log',
        name: 'SystemLog',
        component: () => import('@/views/system-log/index.vue'),
        meta: { title: '系统日志', requiresAuth: true },
      },
    ],
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/login/index.vue'),
    meta: { title: '登录', requiresAuth: false },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/register/index.vue'),
    meta: { title: '注册', requiresAuth: false },
  },
  {
    path: '/404',
    name: 'NotFound',
    component: () => import('@/views/error/404.vue'),
    meta: { requiresAuth: false },
  },
  {
    path: '/403',
    name: 'Forbidden',
    component: () => import('@/views/error/403.vue'),
    meta: { requiresAuth: false },
  },
  { path: '/:pathMatch(.*)*', redirect: '/404' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, _from, next) => {
  const userStore = useUserStore()
  document.title = (to.meta.title as string) || 'ALSys'
  if (to.meta.requiresAuth !== false) {
    if (!userStore.token) {
      next({ path: '/login', query: { redirect: to.fullPath } })
      return
    }
  }
  if ((to.path === '/login' || to.path === '/register') && userStore.token) {
    next('/project')
    return
  }
  next()
})

export default router
