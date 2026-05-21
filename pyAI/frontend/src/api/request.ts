import axios, { type AxiosError, type AxiosResponse } from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '@/store/modules/user'

const baseURL = import.meta.env.VITE_API_BASE_URL || ''

const service = axios.create({
  baseURL: `${baseURL}/api`,
  timeout: 30000,
  headers: { 'Content-Type': 'application/json;charset=utf-8' },
})

interface Result<T = unknown> {
  code: number
  msg: string
  data: T
}

service.interceptors.request.use((config) => {
  const userStore = useUserStore()
  if (userStore.token && config.headers) {
    config.headers.Authorization = `Bearer ${userStore.token}`
  }
  if (config.data instanceof FormData && config.headers) {
    config.headers['Content-Type'] = 'multipart/form-data'
  }
  return config
})

service.interceptors.response.use(
  (response: AxiosResponse<Result<any>>) => {
    if (response.config.responseType === 'blob') {
      return response.data as any
    }
    const payload = response.data as Result<any> | undefined
    if (!payload || typeof payload.code !== 'number') {
      ElMessage.error('服务暂不可用，请稍后再试')
      return Promise.reject(new Error('服务暂不可用，请稍后再试'))
    }
    const { code, msg, data } = payload
    if (code === 200) {
      return data as any
    }
    ElMessage.error(msg || '请求失败')
    return Promise.reject(new Error(msg || '请求失败'))
  },
  (error: AxiosError<Result>) => {
    const { response } = error
    const userStore = useUserStore()
    if (!response) {
      if (error.message?.includes('timeout')) {
        ElMessage.error('请求超时，请稍后重试')
      } else {
        ElMessage.error('网络异常，请检查网络连接')
      }
      return Promise.reject(error)
    }
    const { status, data } = response
    switch (status) {
      case 401:
        ElMessageBox.confirm('登录状态已过期，请重新登录', '提示', {
          confirmButtonText: '重新登录',
          cancelButtonText: '取消',
          type: 'warning',
          closeOnClickModal: false,
          closeOnPressEscape: false,
        }).then(() => {
          userStore.logout()
          void import('@/router').then((m) => m.default.replace('/login'))
        })
        break
      case 403:
        ElMessage.error('无权限访问该资源')
        void import('@/router').then((m) => m.default.push('/403'))
        break
      case 404:
        ElMessage.error('请求的资源不存在')
        void import('@/router').then((m) => m.default.push('/404'))
        break
      case 500:
        ElMessage.error('服务器内部错误，请稍后重试')
        break
      default:
        ElMessage.error(data?.msg || `请求错误，状态码：${status}`)
    }
    return Promise.reject(error)
  },
)

export default service
