<script setup lang="ts">
import { h, computed, type Component } from 'vue'
import { RouterView, useRouter, useRoute } from 'vue-router'
import {
  NLayout,
  NLayoutSider,
  NLayoutContent,
  NLayoutHeader,
  NMenu,
  NSpace,
  NButton,
  NAvatar,
  NDropdown,
  NText,
  NIcon,
  type MenuOption,
} from 'naive-ui'
import {
  GridOutline as OverviewIcon,
  PeopleOutline as UsersIcon,
  FolderOutline as AssetsIcon,
  StatsChartOutline as StatsIcon,
  WalletOutline as BillingIcon,
  LogOutOutline as LogoutIcon,
  MoonOutline as MoonIcon,
  SunnyOutline as SunIcon,
  MenuOutline as MenuIcon,
} from '@vicons/ionicons5'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const app = useAppStore()

function renderIcon(icon: Component) {
  return () => h(NIcon, null, { default: () => h(icon) })
}

const allMenuOptions: (MenuOption & { adminOnly?: boolean })[] = [
  { label: '总览', key: 'overview', icon: renderIcon(OverviewIcon) },
  { label: '用户', key: 'users', icon: renderIcon(UsersIcon), adminOnly: true },
  { label: '资产', key: 'assets', icon: renderIcon(AssetsIcon) },
  { label: '统计', key: 'statistics', icon: renderIcon(StatsIcon), adminOnly: true },
  { label: '计费', key: 'billing', icon: renderIcon(BillingIcon), adminOnly: true },
]

const menuOptions = computed(() => {
  if (auth.isSuperuser) return allMenuOptions
  return allMenuOptions.filter(item => !item.adminOnly)
})

const activeKey = computed(() => {
  const name = route.name as string | undefined
  return name ?? 'overview'
})

function handleMenuUpdate(key: string) {
  router.push({ name: key })
}

const profileOptions = [
  { label: '退出登录', key: 'logout', icon: renderIcon(LogoutIcon) },
]

function handleProfileAction(key: string) {
  if (key === 'logout') {
    auth.logout()
    router.replace({ name: 'login' })
  }
}
</script>

<template>
  <NLayout has-sider style="min-height: 100vh">
    <NLayoutSider
      bordered
      :collapsed="app.sidebarCollapsed"
      collapse-mode="width"
      :collapsed-width="64"
      :width="220"
      show-trigger
      @collapse="app.sidebarCollapsed = true"
      @expand="app.sidebarCollapsed = false"
      :native-scrollbar="false"
      style="z-index: 1"
    >
      <div class="sidebar-brand" :class="{ collapsed: app.sidebarCollapsed }">
        <img src="/logo.svg" alt="SaaS" class="brand-mark-img" />
        <transition name="fade">
          <span v-if="!app.sidebarCollapsed" class="brand-text">SaaS Operations</span>
        </transition>
      </div>
      <NMenu
        :collapsed="app.sidebarCollapsed"
        :collapsed-width="64"
        :collapsed-icon-size="20"
        :options="menuOptions"
        :value="activeKey"
        @update:value="handleMenuUpdate"
      />
    </NLayoutSider>

    <NLayout>
      <NLayoutHeader bordered style="height: 56px; display: flex; align-items: center; padding: 0 24px; justify-content: space-between">
        <NSpace align="center">
          <NButton quaternary circle @click="app.toggleSidebar">
            <template #icon><NIcon :component="MenuIcon" /></template>
          </NButton>
          <NText strong style="font-size: 15px">{{ route.meta.title ?? (route.name as string)?.toUpperCase() }}</NText>
        </NSpace>
        <NSpace align="center" :size="16">
          <NButton quaternary circle @click="app.toggleDark">
            <template #icon><NIcon :component="app.darkMode ? SunIcon : MoonIcon" /></template>
          </NButton>
          <NDropdown :options="profileOptions" @select="handleProfileAction" trigger="click">
            <NSpace align="center" style="cursor: pointer" :size="8">
              <NAvatar round size="small">{{ auth.user?.email?.charAt(0)?.toUpperCase() ?? '?' }}</NAvatar>
              <NText depth="3" style="font-size: 13px; max-width: 160px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap">
                {{ auth.user?.email ?? '...' }}
              </NText>
            </NSpace>
          </NDropdown>
        </NSpace>
      </NLayoutHeader>

      <NLayoutContent content-style="padding: 24px" :native-scrollbar="false">
        <RouterView />
      </NLayoutContent>
    </NLayout>
  </NLayout>
</template>

<style scoped>
.sidebar-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 20px 24px 16px;
  transition: padding 0.3s;
}
.sidebar-brand.collapsed {
  padding: 20px 16px 16px;
  justify-content: center;
}
.brand-mark-img {
  width: 32px;
  height: 32px;
  object-fit: contain;
  flex-shrink: 0;
}
.brand-text {
  font-weight: 600;
  font-size: 15px;
  white-space: nowrap;
}
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
