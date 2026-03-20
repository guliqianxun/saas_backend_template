import http from './http'

export interface LoginPayload {
  username: string // FastAPI Users uses 'username' field for email
  password: string
}

export interface UserInfo {
  id: string
  email: string
  is_active: boolean
  is_superuser: boolean
  is_verified: boolean
  nickname: string | null
  quota: number
  organization: string | null
}

/** POST /auth/login — returns access_token */
export async function login(payload: LoginPayload): Promise<string> {
  const form = new URLSearchParams()
  form.set('username', payload.username)
  form.set('password', payload.password)
  const { data } = await http.post<{ access_token: string }>('/auth/login', form, {
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
  })
  return data.access_token
}

export interface RegisterPayload {
  email: string
  password: string
  nickname?: string
  organization?: string
}

/** POST /auth/register — create a new account */
export async function register(payload: RegisterPayload): Promise<UserInfo> {
  const { data } = await http.post<UserInfo>('/auth/register', payload)
  return data
}

/** GET /users/me — current user profile */
export async function fetchMe(): Promise<UserInfo> {
  const { data } = await http.get<UserInfo>('/users/me')
  return data
}
