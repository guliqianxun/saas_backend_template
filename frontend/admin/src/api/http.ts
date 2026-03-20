import axios, { type AxiosError } from 'axios'
import { useAuthStore } from '@/stores/auth'
import router from '@/router'

/** Unified API client with JWT injection and error normalization */
const http = axios.create({
  baseURL: '/api/v1',
  timeout: 30_000,
  headers: { 'Content-Type': 'application/json' },
})

// Inject bearer token
http.interceptors.request.use((config) => {
  const auth = useAuthStore()
  if (auth.token) {
    config.headers.Authorization = `Bearer ${auth.token}`
  }
  return config
})

// Normalize errors
http.interceptors.response.use(
  (res) => res,
  (error: AxiosError<{ detail?: string }>) => {
    const status = error.response?.status
    if (status === 401) {
      const auth = useAuthStore()
      auth.logout()
      router.replace({ name: 'login' })
    }
    return Promise.reject(error)
  },
)

export default http

/** Extract user-facing error message */
export function extractErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) return detail.map((d) => d.msg ?? d).join('; ')
    return err.message
  }
  return String(err)
}
