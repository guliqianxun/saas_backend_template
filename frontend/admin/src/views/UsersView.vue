<script setup lang="ts">
import { ref, reactive, h, onMounted } from 'vue'
import {
  NSpace, NText, NButton, NInput, NSelect, NDataTable, NTag, NDrawer, NDrawerContent,
  NForm, NFormItem, NInputNumber, NSwitch, NDescriptions, NDescriptionsItem,
  NPopconfirm, NPagination, useMessage, NIcon, NSpin, NModal,
  type DataTableColumns,
} from 'naive-ui'
import { SearchOutline, RefreshOutline } from '@vicons/ionicons5'
import {
  fetchUsers, updateUser, enableUser, disableUser, createUser,
  type AdminUser, type AdminUserUpdatePayload, type AdminUserCreatePayload,
} from '@/api/admin'
import { extractErrorMessage } from '@/api/http'

const message = useMessage()

// ── List state ──────────────────────────────────
const loading = ref(false)
const users = ref<AdminUser[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const searchQuery = ref('')
const roleFilter = ref<string>('all')
const activeFilter = ref<string | null>(null)

const roleOptions = [
  { label: '全部角色', value: 'all' },
  { label: '管理员', value: 'admin' },
  { label: '普通用户', value: 'member' },
]

const activeOptions = [
  { label: '全部状态', value: 'all' },
  { label: '已启用', value: 'true' },
  { label: '已禁用', value: 'false' },
]

async function loadUsers() {
  loading.value = true
  try {
    const params: Record<string, unknown> = {
      limit: pageSize.value,
      offset: (page.value - 1) * pageSize.value,
    }
    if (searchQuery.value.trim()) params.q = searchQuery.value.trim()
    if (roleFilter.value !== 'all') params.role = roleFilter.value
    if (activeFilter.value && activeFilter.value !== 'all') params.active = activeFilter.value === 'true'

    const { data } = await fetchUsers(params as Parameters<typeof fetchUsers>[0])
    users.value = data.items
    total.value = data.total
  } catch (err) {
    message.error(extractErrorMessage(err))
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  page.value = 1
  loadUsers()
}

function handlePageChange(p: number) {
  page.value = p
  loadUsers()
}

// ── Drawer state ────────────────────────────────
const drawerVisible = ref(false)
const drawerUser = ref<AdminUser | null>(null)
const editForm = reactive<AdminUserUpdatePayload>({})
const saving = ref(false)

function openDrawer(user: AdminUser) {
  drawerUser.value = user
  editForm.nickname = user.nickname ?? undefined
  editForm.organization = user.organization ?? undefined
  editForm.quota = user.quota
  editForm.is_superuser = user.is_superuser
  editForm.is_active = user.is_active
  drawerVisible.value = true
}

async function saveUser() {
  if (!drawerUser.value) return
  saving.value = true
  try {
    const payload: AdminUserUpdatePayload = {}
    if (editForm.nickname !== (drawerUser.value.nickname ?? undefined)) payload.nickname = editForm.nickname
    if (editForm.organization !== (drawerUser.value.organization ?? undefined)) payload.organization = editForm.organization
    if (editForm.quota !== drawerUser.value.quota) payload.quota = editForm.quota
    if (editForm.is_superuser !== drawerUser.value.is_superuser) payload.is_superuser = editForm.is_superuser
    if (editForm.is_active !== drawerUser.value.is_active) payload.is_active = editForm.is_active

    if (Object.keys(payload).length === 0) {
      message.info('无变更')
      return
    }

    const { data } = await updateUser(drawerUser.value.id, payload)
    message.success('已保存')
    const idx = users.value.findIndex((u) => u.id === data.id)
    if (idx >= 0) users.value[idx] = data
    drawerUser.value = data
  } catch (err) {
    message.error(extractErrorMessage(err))
  } finally {
    saving.value = false
  }
}

// ── Enable / Disable ────────────────────────────
async function handleToggleActive(user: AdminUser) {
  try {
    const action = user.is_active ? disableUser : enableUser
    const { data } = await action(user.id)
    const idx = users.value.findIndex((u) => u.id === data.id)
    if (idx >= 0) users.value[idx] = data
    if (drawerUser.value?.id === data.id) drawerUser.value = data
    message.success(data.is_active ? '已启用' : '已禁用')
  } catch (err) {
    message.error(extractErrorMessage(err))
  }
}

// ── Create user modal ───────────────────────────
const createModalVisible = ref(false)
const createForm = reactive<AdminUserCreatePayload>({
  email: '',
  password: '',
  nickname: '',
  organization: '',
  is_superuser: false,
})
const creating = ref(false)

function openCreateModal() {
  createForm.email = ''
  createForm.password = ''
  createForm.nickname = ''
  createForm.organization = ''
  createForm.is_superuser = false
  createModalVisible.value = true
}

async function handleCreateUser() {
  if (!createForm.email || !createForm.password) {
    message.warning('请填写邮箱和密码')
    return
  }
  creating.value = true
  try {
    await createUser({
      email: createForm.email,
      password: createForm.password,
      nickname: createForm.nickname || undefined,
      organization: createForm.organization || undefined,
      is_superuser: createForm.is_superuser,
    })
    message.success('用户创建成功')
    createModalVisible.value = false
    loadUsers()
  } catch (err) {
    message.error(extractErrorMessage(err))
  } finally {
    creating.value = false
  }
}

// ── Table columns ───────────────────────────────
const columns: DataTableColumns<AdminUser> = [
  { title: '邮箱', key: 'email', ellipsis: { tooltip: true }, width: 220 },
  { title: '昵称', key: 'nickname', width: 120, render(row) { return row.nickname ?? '—' } },
  {
    title: '角色', key: 'is_superuser', width: 80,
    render(row) {
      return h(NTag, { type: row.is_superuser ? 'warning' : 'default', size: 'small', bordered: false }, { default: () => row.is_superuser ? '管理员' : '用户' })
    },
  },
  {
    title: '状态', key: 'is_active', width: 80,
    render(row) {
      return h(NTag, { type: row.is_active ? 'success' : 'error', size: 'small', bordered: false }, { default: () => row.is_active ? '启用' : '禁用' })
    },
  },
  { title: '配额', key: 'quota', width: 100, render(row) { return row.quota.toLocaleString() } },
  { title: '组织', key: 'organization', width: 120, render(row) { return row.organization ?? '—' } },
  {
    title: '操作', key: 'actions', width: 160, fixed: 'right',
    render(row) {
      return h(NSpace, { size: 'small' }, {
        default: () => [
          h(NButton, { size: 'small', quaternary: true, type: 'info', onClick: () => openDrawer(row) }, { default: () => '详情' }),
          h(
            NPopconfirm,
            { onPositiveClick: () => handleToggleActive(row) },
            {
              trigger: () => h(NButton, { size: 'small', quaternary: true, type: row.is_active ? 'error' : 'success' }, { default: () => row.is_active ? '禁用' : '启用' }),
              default: () => `确定${row.is_active ? '禁用' : '启用'}该用户？`,
            },
          ),
        ],
      })
    },
  },
]

onMounted(loadUsers)
</script>

<template>
  <NSpace vertical :size="20">
    <div>
      <NText strong style="font-size: 22px">用户管理</NText>
      <NText depth="3" tag="p" style="margin-top: 4px">管理平台用户账号、角色与配额</NText>
    </div>

    <NSpace align="center" :size="12">
      <NInput v-model:value="searchQuery" placeholder="搜索邮箱 / 昵称 / 组织" clearable style="width: 260px" @keyup.enter="handleSearch">
        <template #prefix><NIcon :component="SearchOutline" /></template>
      </NInput>
      <NSelect v-model:value="roleFilter" :options="roleOptions" style="width: 130px" @update:value="handleSearch" />
      <NSelect v-model:value="activeFilter" :options="activeOptions" style="width: 130px" @update:value="handleSearch" />
      <NButton quaternary circle @click="loadUsers">
        <template #icon><NIcon :component="RefreshOutline" /></template>
      </NButton>
      <NButton type="primary" @click="openCreateModal">新增用户</NButton>
    </NSpace>

    <NSpin :show="loading">
      <NDataTable :columns="columns" :data="users" :row-key="(row: AdminUser) => row.id" :bordered="false" :scroll-x="900" size="small" striped />
    </NSpin>

    <NSpace justify="end">
      <NPagination v-model:page="page" :page-count="Math.ceil(total / pageSize)" :page-size="pageSize" show-quick-jumper @update:page="handlePageChange" />
    </NSpace>

    <NDrawer v-model:show="drawerVisible" :width="420" placement="right">
      <NDrawerContent :title="drawerUser?.email ?? '用户详情'" closable>
        <template v-if="drawerUser">
          <NDescriptions label-placement="left" :column="1" bordered size="small" style="margin-bottom: 24px">
            <NDescriptionsItem label="ID">{{ drawerUser.id }}</NDescriptionsItem>
            <NDescriptionsItem label="邮箱">{{ drawerUser.email }}</NDescriptionsItem>
            <NDescriptionsItem label="已验证">
              <NTag :type="drawerUser.is_verified ? 'success' : 'default'" size="small">{{ drawerUser.is_verified ? '是' : '否' }}</NTag>
            </NDescriptionsItem>
          </NDescriptions>

          <NForm label-placement="left" label-width="80">
            <NFormItem label="昵称"><NInput v-model:value="editForm.nickname" placeholder="可选" /></NFormItem>
            <NFormItem label="组织"><NInput v-model:value="editForm.organization" placeholder="可选" /></NFormItem>
            <NFormItem label="配额"><NInputNumber v-model:value="editForm.quota" :min="0" style="width: 100%" /></NFormItem>
            <NFormItem label="管理员"><NSwitch v-model:value="editForm.is_superuser" /></NFormItem>
            <NFormItem label="启用"><NSwitch v-model:value="editForm.is_active" /></NFormItem>
          </NForm>
        </template>
        <template #footer>
          <NSpace justify="end">
            <NButton @click="drawerVisible = false">取消</NButton>
            <NButton type="primary" :loading="saving" @click="saveUser">保存</NButton>
          </NSpace>
        </template>
      </NDrawerContent>
    </NDrawer>

    <!-- Create User Modal -->
    <NModal v-model:show="createModalVisible" preset="card" title="新增用户" style="width: 440px" :mask-closable="false">
      <NForm label-placement="left" label-width="80">
        <NFormItem label="邮箱" required><NInput v-model:value="createForm.email" placeholder="user@example.com" /></NFormItem>
        <NFormItem label="密码" required><NInput v-model:value="createForm.password" type="password" show-password-on="click" placeholder="至少6位" /></NFormItem>
        <NFormItem label="昵称"><NInput v-model:value="createForm.nickname" placeholder="可选" /></NFormItem>
        <NFormItem label="组织"><NInput v-model:value="createForm.organization" placeholder="可选" /></NFormItem>
        <NFormItem label="管理员"><NSwitch v-model:value="createForm.is_superuser" /></NFormItem>
      </NForm>
      <template #footer>
        <NSpace justify="end">
          <NButton @click="createModalVisible = false">取消</NButton>
          <NButton type="primary" :loading="creating" @click="handleCreateUser">创建</NButton>
        </NSpace>
      </template>
    </NModal>
  </NSpace>
</template>
