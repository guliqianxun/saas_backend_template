import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { login as apiLogin, fetchMe, type UserInfo } from '@/api/auth'

const TOKEN_KEY = 'saas_admin_token'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(localStorage.getItem(TOKEN_KEY))
  const user = ref<UserInfo | null>(null)
  const loading = ref(false)

  const isLoggedIn = computed(() => !!token.value)
  const isSuperuser = computed(() => user.value?.is_superuser === true)

  async function login(email: string, password: string) {
    loading.value = true
    try {
      const accessToken = await apiLogin({ username: email, password })
      token.value = accessToken
      localStorage.setItem(TOKEN_KEY, accessToken)
      await loadUser()
    } finally {
      loading.value = false
    }
  }

  async function loadUser() {
    if (!token.value) return
    try {
      user.value = await fetchMe()
    } catch {
      logout()
    }
  }

  function logout() {
    token.value = null
    user.value = null
    localStorage.removeItem(TOKEN_KEY)
  }

  return { token, user, loading, isLoggedIn, isSuperuser, login, loadUser, logout }
})
