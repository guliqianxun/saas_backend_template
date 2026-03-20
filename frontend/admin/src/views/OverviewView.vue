<script setup lang="ts">
import { NSpace, NText, NCard, NGi, NGrid, NStatistic, NSkeleton, NNumberAnimation, NIcon, NButton } from 'naive-ui'
import { ref, computed, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { useRouter } from 'vue-router'
import { fetchStatsDashboard, fetchMyOverview, type DashboardStats, type MyOverview } from '@/api/admin'
import { PeopleOutline, DocumentTextOutline, BarChartOutline, WalletOutline } from '@vicons/ionicons5'

const auth = useAuthStore()
const router = useRouter()
const loading = ref(false)
const adminStats = ref<DashboardStats | null>(null)
const myStats = ref<MyOverview | null>(null)

async function loadOverview() {
  loading.value = true
  try {
    if (auth.isSuperuser) {
      const { data } = await fetchStatsDashboard({ days: 14, top_n: 5 })
      adminStats.value = data
    } else {
      const { data } = await fetchMyOverview()
      myStats.value = data
    }
  } catch { /* fail silently on overview */ }
  finally { loading.value = false }
}

const kpiCards = computed(() => {
  if (auth.isSuperuser && adminStats.value) {
    const o = adminStats.value.overview
    return [
      { label: '总任务数', value: o.total_jobs },
      { label: '总数据行', value: o.total_rows },
      { label: '活跃用户', value: o.active_users },
      { label: '今日Token(估)', value: o.today_token_estimate },
    ]
  }
  if (!auth.isSuperuser && myStats.value) {
    return [
      { label: '我的任务', value: myStats.value.my_jobs },
      { label: '我的数据行', value: myStats.value.my_rows },
      { label: '剩余配额', value: myStats.value.quota },
      { label: '已用Token(估)', value: myStats.value.estimated_tokens_used },
    ]
  }
  return null
})

const adminShortcuts = [
  { label: '用户管理', icon: PeopleOutline, route: '/users' },
  { label: '资产管理', icon: DocumentTextOutline, route: '/assets' },
  { label: '数据统计', icon: BarChartOutline, route: '/statistics' },
  { label: '计费中心', icon: WalletOutline, route: '/billing' },
]

const userShortcuts = [
  { label: '我的资产', icon: DocumentTextOutline, route: '/assets' },
]

const shortcuts = computed(() => auth.isSuperuser ? adminShortcuts : userShortcuts)

onMounted(loadOverview)
</script>

<template>
  <NSpace vertical :size="24">
    <div>
      <NText strong style="font-size: 22px">总览</NText>
      <NText depth="3" tag="p" style="margin-top: 4px">
        欢迎回来，{{ auth.user?.nickname ?? auth.user?.email ?? '用户' }}
      </NText>
    </div>

    <NGrid cols="1 s:2 m:4" :x-gap="16" :y-gap="16" responsive="screen">
      <template v-if="kpiCards">
        <NGi v-for="card in kpiCards" :key="card.label">
          <NCard size="small">
            <NStatistic :label="card.label">
              <NNumberAnimation :from="0" :to="card.value" :duration="800" show-separator />
            </NStatistic>
          </NCard>
        </NGi>
      </template>
      <template v-else>
        <NGi v-for="i in 4" :key="i">
          <NCard size="small">
            <NSkeleton v-if="loading" text :repeat="2" />
            <NStatistic v-else label="—" value="—" />
          </NCard>
        </NGi>
      </template>
    </NGrid>

    <NCard title="快速入口" size="small">
      <NGrid cols="2 s:4" :x-gap="12" :y-gap="12" responsive="screen">
        <NGi v-for="s in shortcuts" :key="s.label">
          <NButton block quaternary style="height: 64px" @click="router.push(s.route)">
            <template #icon><NIcon :component="s.icon" :size="20" /></template>
            {{ s.label }}
          </NButton>
        </NGi>
      </NGrid>
    </NCard>
  </NSpace>
</template>
