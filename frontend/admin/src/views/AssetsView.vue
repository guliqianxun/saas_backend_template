<script setup lang="ts">
import { ref, h, computed, onMounted } from 'vue'
import {
  NSpace, NText, NButton, NInput, NSelect, NDataTable, NTag, NTabs, NTabPane,
  NDrawer, NDrawerContent, NDescriptions, NDescriptionsItem, NProgress,
  NPopconfirm, NPagination, NStatistic, NCard, NGrid, NGi, useMessage, NIcon, NSpin,
  type DataTableColumns,
} from 'naive-ui'
import { SearchOutline, RefreshOutline } from '@vicons/ionicons5'
import {
  fetchAssetTasks, fetchAssetTaskDetail, fetchAssetFiles, deleteAssetFile, fetchStorageUsage,
  type AssetTask, type AssetTaskDetail, type FileItem, type StorageUsage,
} from '@/api/admin'
import { extractErrorMessage } from '@/api/http'
import { useAuthStore } from '@/stores/auth'
import http from '@/api/http'

const message = useMessage()
const auth = useAuthStore()

// ── Tasks Tab ───────────────────────────────────
const tasksLoading = ref(false)
const tasks = ref<AssetTask[]>([])
const tasksTotal = ref(0)
const taskPage = ref(1)
const taskPageSize = ref(20)
const taskSearch = ref('')
const taskStatusFilter = ref<string | null>(null)

const taskStatusOptions = [
  { label: '全部状态', value: 'all' },
  { label: 'pending', value: 'pending' },
  { label: 'processing', value: 'processing' },
  { label: 'completed', value: 'completed' },
  { label: 'failed', value: 'failed' },
]

async function loadTasks() {
  tasksLoading.value = true
  try {
    if (auth.isSuperuser) {
      const params: Record<string, unknown> = {
        limit: taskPageSize.value,
        offset: (taskPage.value - 1) * taskPageSize.value,
      }
      if (taskSearch.value.trim()) params.q = taskSearch.value.trim()
      if (taskStatusFilter.value && taskStatusFilter.value !== 'all') params.status = taskStatusFilter.value

      const { data } = await fetchAssetTasks(params as Parameters<typeof fetchAssetTasks>[0])
      tasks.value = data.items
      tasksTotal.value = data.total
    } else {
      // Regular user: use user-scoped /tasks endpoint
      const { data } = await http.get<AssetTask[]>('/tasks', {
        params: { limit: taskPageSize.value, offset: (taskPage.value - 1) * taskPageSize.value },
      })
      // Map TaskStatus to AssetTask shape (user-scoped endpoint returns simpler objects)
      tasks.value = data.map((t: any) => ({
        task_id: t.task_id,
        user_id: null,
        user_email: auth.user?.email ?? null,
        status: t.status,
        progress: t.progress,
        total_rows: t.total_rows,
        processed_rows: t.processed_rows,
        original_filename: t.original_filename ?? '—',
        result_url: t.result_url,
        created_at: t.created_at ?? '',
        updated_at: t.updated_at ?? '',
      }))
      tasksTotal.value = tasks.value.length
    }
  } catch (err) {
    message.error(extractErrorMessage(err))
  } finally {
    tasksLoading.value = false
  }
}

function handleTaskSearch() {
  taskPage.value = 1
  loadTasks()
}

const statusColorMap: Record<string, 'success' | 'warning' | 'error' | 'info' | 'default'> = {
  completed: 'success',
  processing: 'warning',
  failed: 'error',
  pending: 'info',
}

const taskColumns = computed<DataTableColumns<AssetTask>>(() => {
  const cols: DataTableColumns<AssetTask> = [
    { title: '文件名', key: 'original_filename', ellipsis: { tooltip: true }, width: 200 },
  ]
  if (auth.isSuperuser) {
    cols.push({ title: '用户', key: 'user_email', width: 180, render(row) { return row.user_email ?? '—' } })
  }
  cols.push(
    {
      title: '状态', key: 'status', width: 100,
      render(row) {
        return h(NTag, { type: statusColorMap[row.status] ?? 'default', size: 'small', bordered: false }, { default: () => row.status })
      },
    },
    {
      title: '进度', key: 'progress', width: 120,
      render(row) {
        return h(NProgress, { type: 'line', percentage: Math.round(row.progress), indicatorPlacement: 'inside', status: row.status === 'failed' ? 'error' : undefined })
      },
    },
    { title: '总行数', key: 'total_rows', width: 80 },
    { title: '已处理', key: 'processed_rows', width: 80 },
    {
      title: '创建时间', key: 'created_at', width: 160,
      render(row) { return row.created_at ? new Date(row.created_at).toLocaleString('zh-CN') : '—' },
    },
  )
  if (auth.isSuperuser) {
    cols.push({
      title: '操作', key: 'actions', width: 80,
      render(row) {
        return h(NButton, { size: 'small', quaternary: true, type: 'info', onClick: () => openTaskDetail(row.task_id) }, { default: () => '详情' })
      },
    })
  }
  return cols
})

// ── Task Detail Drawer ──────────────────────────
const taskDrawerVisible = ref(false)
const taskDetail = ref<AssetTaskDetail | null>(null)
const taskDetailLoading = ref(false)

async function openTaskDetail(taskId: string) {
  taskDrawerVisible.value = true
  taskDetailLoading.value = true
  try {
    const { data } = await fetchAssetTaskDetail(taskId)
    taskDetail.value = data
  } catch (err) {
    message.error(extractErrorMessage(err))
  } finally {
    taskDetailLoading.value = false
  }
}

// ── Files Tab ───────────────────────────────────
const filesLoading = ref(false)
const files = ref<FileItem[]>([])
const fileScope = ref<string>('all')
const fileSearch = ref('')

const scopeOptions = [
  { label: '全部', value: 'all' },
  { label: '上传文件', value: 'uploads' },
  { label: '输出文件', value: 'outputs' },
]

async function loadFiles() {
  filesLoading.value = true
  try {
    const params: Record<string, string> = {}
    if (fileScope.value !== 'all') params.scope = fileScope.value
    if (fileSearch.value.trim()) params.q = fileSearch.value.trim()

    const { data } = await fetchAssetFiles(params)
    files.value = data.items
  } catch (err) {
    message.error(extractErrorMessage(err))
  } finally {
    filesLoading.value = false
  }
}

async function handleDeleteFile(item: FileItem) {
  try {
    await deleteAssetFile(item.scope, item.name)
    message.success('已删除')
    loadFiles()
  } catch (err) {
    message.error(extractErrorMessage(err))
  }
}

function formatBytes(bytes: number): string {
  if (bytes === 0) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(1024))
  return `${(bytes / Math.pow(1024, i)).toFixed(1)} ${units[i]}`
}

const fileColumns: DataTableColumns<FileItem> = [
  { title: '文件名', key: 'name', ellipsis: { tooltip: true }, width: 300 },
  {
    title: '类型', key: 'scope', width: 100,
    render(row) { return h(NTag, { size: 'small', bordered: false }, { default: () => row.scope === 'uploads' ? '上传' : '输出' }) },
  },
  { title: '大小', key: 'size', width: 100, render(row) { return formatBytes(row.size) } },
  { title: '修改时间', key: 'modified_at', width: 160, render(row) { return new Date(row.modified_at).toLocaleString('zh-CN') } },
  {
    title: '操作', key: 'actions', width: 80,
    render(row) {
      return h(NPopconfirm, { onPositiveClick: () => handleDeleteFile(row) }, {
        trigger: () => h(NButton, { size: 'small', quaternary: true, type: 'error' }, { default: () => '删除' }),
        default: () => `确定删除 ${row.name}？`,
      })
    },
  },
]

// ── Storage ─────────────────────────────────────
const storage = ref<StorageUsage | null>(null)

async function loadStorage() {
  try {
    const { data } = await fetchStorageUsage()
    storage.value = data
  } catch (err) {
    message.error(extractErrorMessage(err))
  }
}

const activeTab = ref('tasks')

function handleTabChange(tab: string) {
  activeTab.value = tab
  if (tab === 'tasks') loadTasks()
  else if (tab === 'files') loadFiles()
  else if (tab === 'storage') loadStorage()
}

onMounted(() => { loadTasks() })
</script>

<template>
  <NSpace vertical :size="20">
    <div>
      <NText strong style="font-size: 22px">{{ auth.isSuperuser ? '资产管理' : '我的资产' }}</NText>
      <NText depth="3" tag="p" style="margin-top: 4px">{{ auth.isSuperuser ? '任务、文件与存储管理' : '我的任务' }}</NText>
    </div>

    <NTabs v-model:value="activeTab" type="line" @update:value="handleTabChange">
      <!-- Tasks Tab -->
      <NTabPane name="tasks" tab="任务列表">
        <NSpace vertical :size="16" style="margin-top: 12px">
          <NSpace align="center" :size="12">
            <NInput v-model:value="taskSearch" placeholder="搜索文件名 / 用户邮箱" clearable style="width: 260px" @keyup.enter="handleTaskSearch">
              <template #prefix><NIcon :component="SearchOutline" /></template>
            </NInput>
            <NSelect v-model:value="taskStatusFilter" :options="taskStatusOptions" style="width: 130px" @update:value="handleTaskSearch" />
            <NButton quaternary circle @click="loadTasks">
              <template #icon><NIcon :component="RefreshOutline" /></template>
            </NButton>
          </NSpace>

          <NSpin :show="tasksLoading">
            <NDataTable :columns="taskColumns" :data="tasks" :row-key="(row: AssetTask) => row.task_id" :bordered="false" :scroll-x="1000" size="small" striped />
          </NSpin>

          <NSpace justify="end">
            <NPagination v-model:page="taskPage" :page-count="Math.ceil(tasksTotal / taskPageSize)" :page-size="taskPageSize" show-quick-jumper @update:page="(p: number) => { taskPage = p; loadTasks() }" />
          </NSpace>
        </NSpace>
      </NTabPane>

      <!-- Files Tab (admin only) -->
      <NTabPane v-if="auth.isSuperuser" name="files" tab="文件管理">
        <NSpace vertical :size="16" style="margin-top: 12px">
          <NSpace align="center" :size="12">
            <NInput v-model:value="fileSearch" placeholder="搜索文件名" clearable style="width: 260px" @keyup.enter="loadFiles">
              <template #prefix><NIcon :component="SearchOutline" /></template>
            </NInput>
            <NSelect v-model:value="fileScope" :options="scopeOptions" style="width: 130px" @update:value="() => loadFiles()" />
            <NButton quaternary circle @click="loadFiles">
              <template #icon><NIcon :component="RefreshOutline" /></template>
            </NButton>
          </NSpace>

          <NSpin :show="filesLoading">
            <NDataTable :columns="fileColumns" :data="files" :row-key="(row: FileItem) => `${row.scope}/${row.name}`" :bordered="false" :scroll-x="740" size="small" striped />
          </NSpin>
        </NSpace>
      </NTabPane>

      <!-- Storage Tab (admin only) -->
      <NTabPane v-if="auth.isSuperuser" name="storage" tab="存储用量">
        <NGrid cols="1 s:3" :x-gap="16" :y-gap="16" responsive="screen" style="margin-top: 12px">
          <NGi>
            <NCard size="small">
              <NStatistic label="上传文件" :value="storage ? formatBytes(storage.uploads_bytes) : '—'" />
            </NCard>
          </NGi>
          <NGi>
            <NCard size="small">
              <NStatistic label="输出文件" :value="storage ? formatBytes(storage.outputs_bytes) : '—'" />
            </NCard>
          </NGi>
          <NGi>
            <NCard size="small">
              <NStatistic label="总计" :value="storage ? formatBytes(storage.total_bytes) : '—'" />
            </NCard>
          </NGi>
        </NGrid>
      </NTabPane>
    </NTabs>

    <!-- Task Detail Drawer -->
    <NDrawer v-model:show="taskDrawerVisible" :width="500" placement="right">
      <NDrawerContent title="任务详情" closable>
        <NSpin :show="taskDetailLoading">
          <template v-if="taskDetail">
            <NDescriptions label-placement="left" :column="1" bordered size="small" style="margin-bottom: 16px">
              <NDescriptionsItem label="任务ID">{{ taskDetail.task_id }}</NDescriptionsItem>
              <NDescriptionsItem label="用户">{{ taskDetail.user_email ?? '—' }}</NDescriptionsItem>
              <NDescriptionsItem label="文件">{{ taskDetail.original_filename }}</NDescriptionsItem>
              <NDescriptionsItem label="状态">
                <NTag :type="statusColorMap[taskDetail.status] ?? 'default'" size="small">{{ taskDetail.status }}</NTag>
              </NDescriptionsItem>
              <NDescriptionsItem label="进度">{{ Math.round(taskDetail.progress) }}% ({{ taskDetail.processed_rows }}/{{ taskDetail.total_rows }})</NDescriptionsItem>
              <NDescriptionsItem v-if="taskDetail.error" label="错误">
                <NText type="error">{{ taskDetail.error }}</NText>
              </NDescriptionsItem>
            </NDescriptions>

            <div v-if="taskDetail.sample_results.length > 0">
              <NText strong style="margin-bottom: 8px; display: block">样例结果 (前10条)</NText>
              <NDataTable
                :columns="[
                  { title: '行号', key: 'row_index', width: 60 },
                  { title: '分类', key: 'category', width: 100 },
                  { title: '置信度', key: 'confidence', width: 80, render: (row: any) => (row.confidence * 100).toFixed(0) + '%' },
                  { title: '原因', key: 'reason', ellipsis: { tooltip: true } },
                ]"
                :data="taskDetail.sample_results"
                :bordered="false"
                size="small"
                :pagination="false"
              />
            </div>
          </template>
        </NSpin>
      </NDrawerContent>
    </NDrawer>
  </NSpace>
</template>
