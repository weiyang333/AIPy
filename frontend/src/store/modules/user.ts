import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

const TOKEN_KEY = 'alsystem_token'
const USER_KEY = 'alsystem_user'

export const useUserStore = defineStore('user', () => {
  const token = ref(localStorage.getItem(TOKEN_KEY) || '')
  const userInfo = ref<{
    userId: string
    username: string
    realName: string
    roles: string[]
    permissions: string[]
  } | null>(null)

  try {
    const raw = localStorage.getItem(USER_KEY)
    if (raw) {
      userInfo.value = JSON.parse(raw) as typeof userInfo.value
    }
  } catch {
    userInfo.value = null
  }

  const permissions = computed(() => userInfo.value?.permissions ?? [])

  function setSession(t: string, info: NonNullable<typeof userInfo.value>) {
    token.value = t
    userInfo.value = info
    localStorage.setItem(TOKEN_KEY, t)
    localStorage.setItem(USER_KEY, JSON.stringify(info))
  }

  function logout() {
    token.value = ''
    userInfo.value = null
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
  }

  function hasPermission(code: string) {
    const list = permissions.value
    if (list.includes('*:*:*')) {
      return true
    }
    return list.includes(code)
  }

  return { token, userInfo, permissions, setSession, logout, hasPermission }
})
