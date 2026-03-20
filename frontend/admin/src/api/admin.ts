import http from './http'

// ── Types ──────────────────────────────────────────────

export interface AdminUser {
  id: string
  email: string
  nickname: string | null
  organization: string | null
  quota: number
  is_active: boolean
  is_superuser: boolean
  is_verified: boolean
}

export interface AdminUserListResponse {
  total: number
  items: AdminUser[]
}

export interface AdminUserUpdatePayload {
  nickname?: string
  organization?: string
  quota?: number
  is_superuser?: boolean
  is_active?: boolean
}

export interface AssetTask {
  task_id: string
  user_id: string | null
  user_email: string | null
  status: string
  progress: number
  total_rows: number
  processed_rows: number
  original_filename: string
  result_url: string | null
  created_at: string
  updated_at: string
}

export interface AssetTaskListResponse {
  total: number
  items: AssetTask[]
}

export interface AssetTaskDetail extends AssetTask {
  file_path: string
  error: string | null
  sample_results: Array<{
    row_index: number
    category: string
    confidence: number
    reason: string | null
  }>
}

export interface FileItem {
  scope: 'uploads' | 'outputs'
  name: string
  size: number
  modified_at: string
}

export interface StorageUsage {
  uploads_bytes: number
  outputs_bytes: number
  total_bytes: number
}

export interface OverviewStats {
  total_jobs: number
  total_rows: number
  active_users: number
  today_token_estimate: number
}

export interface TrendItem {
  day: string
  jobs: number
}

export interface DistributionItem {
  label: string
  count: number
}

export interface TopUserItem {
  user_id: string
  email: string | null
  jobs: number
  rows: number
}

export interface DashboardStats {
  overview: OverviewStats
  trend: TrendItem[]
  pipeline_distribution: DistributionItem[]
  top_users: TopUserItem[]
}

export interface BillingUserUsage {
  user_id: string
  email: string | null
  quota: number
  estimated_tokens_used: number
  job_count: number
}

export interface BillingChannelCost {
  model_name: string
  estimated_tokens: number
  estimated_cost: number
}

export interface BillingAlert {
  user_id: string
  email: string | null
  quota: number
  threshold: number
}

export interface BillingDashboard {
  user_usage: BillingUserUsage[]
  channel_costs: BillingChannelCost[]
  alerts: BillingAlert[]
}

// ── Users ──────────────────────────────────────────────

export function fetchUsers(params: { limit?: number; offset?: number; q?: string; role?: string; active?: boolean }) {
  return http.get<AdminUserListResponse>('/admin/users', { params })
}

export function fetchUser(userId: string) {
  return http.get<AdminUser>(`/admin/users/${userId}`)
}

export function updateUser(userId: string, payload: AdminUserUpdatePayload) {
  return http.patch<AdminUser>(`/admin/users/${userId}`, payload)
}

export function enableUser(userId: string) {
  return http.post<AdminUser>(`/admin/users/${userId}/enable`)
}

export function disableUser(userId: string) {
  return http.post<AdminUser>(`/admin/users/${userId}/disable`)
}

// ── Assets ─────────────────────────────────────────────

export function fetchAssetTasks(params: { limit?: number; offset?: number; q?: string; status?: string; user_id?: string }) {
  return http.get<AssetTaskListResponse>('/admin/assets/tasks', { params })
}

export function fetchAssetTaskDetail(taskId: string) {
  return http.get<AssetTaskDetail>(`/admin/assets/tasks/${taskId}`)
}

export function fetchAssetFiles(params: { scope?: string; q?: string }) {
  return http.get<{ total: number; items: FileItem[] }>('/admin/assets/files', { params })
}

export function deleteAssetFile(scope: string, filename: string) {
  return http.delete(`/admin/assets/files/${scope}/${filename}`)
}

export function fetchStorageUsage() {
  return http.get<StorageUsage>('/admin/assets/storage')
}

// ── Statistics ─────────────────────────────────────────

export function fetchStatsDashboard(params: { days?: number; top_n?: number }) {
  return http.get<DashboardStats>('/admin/statistics/dashboard', { params })
}

// ── Billing ────────────────────────────────────────────

export function fetchBillingDashboard(params: { quota_alert_threshold?: number }) {
  return http.get<BillingDashboard>('/admin/billing/dashboard', { params })
}

// ── Personal endpoints (any authenticated user) ──

export interface MyOverview {
  my_jobs: number
  my_rows: number
  quota: number
  estimated_tokens_used: number
}

export function fetchMyOverview() {
  return http.get<MyOverview>('/me/overview')
}

// ── Admin create user ──────────────────────────────

export interface AdminUserCreatePayload {
  email: string
  password: string
  nickname?: string
  organization?: string
  is_superuser?: boolean
}

export function createUser(payload: AdminUserCreatePayload) {
  return http.post<AdminUser>('/admin/users/create', payload)
}
