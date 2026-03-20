<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import {
  NSpace, NText, NCard, NGrid, NGi, NStatistic, NSkeleton, NSelect, NButton,
  NDataTable, NIcon, NSpin, NNumberAnimation,
  type DataTableColumns,
} from 'naive-ui'
import { RefreshOutline } from '@vicons/ionicons5'
import { fetchStatsDashboard, type DashboardStats, type TopUserItem } from '@/api/admin'
import { extractErrorMessage } from '@/api/http'
import { useMessage } from 'naive-ui'

const message = useMessage()
const loading = ref(false)
const stats = ref<DashboardStats | null>(null)
const days = ref(14)
const topN = ref(10)

const daysOptions = [
  { label: '7 天', value: 7 },
  { label: '14 天', value: 14 },
  { label: '30 天', value: 30 },
  { label: '90 天', value: 90 },
]

async function loadStats() {
  loading.value = true
  try {
    const { data } = await fetchStatsDashboard({ days: days.value, top_n: topN.value })
    stats.value = data
  } catch (err) {
    message.error(extractErrorMessage(err))
  } finally {
    loading.value = false
  }
}

// ── KPI ─────────────────────────────────────────
const kpiCards = computed(() => {
  if (!stats.value) return []
  const o = stats.value.overview
  return [
    { label: '总任务数', value: o.total_jobs, suffix: '' },
    { label: '总数据行', value: o.total_rows, suffix: '' },
    { label: '活跃用户', value: o.active_users, suffix: '' },
    { label: '今日Token(估)', value: o.today_token_estimate, suffix: '' },
  ]
})

// ── Trend SVG ───────────────────────────────────
const trendSvgWidth = 600
const trendSvgHeight = 200
const trendPadding = { top: 20, right: 20, bottom: 30, left: 50 }

const trendPath = computed(() => {
  if (!stats.value || stats.value.trend.length === 0) return ''
  const data = stats.value.trend
  const maxJobs = Math.max(...data.map((d) => d.jobs), 1)
  const w = trendSvgWidth - trendPadding.left - trendPadding.right
  const h = trendSvgHeight - trendPadding.top - trendPadding.bottom
  const stepX = w / Math.max(data.length - 1, 1)

  return data
    .map((d, i) => {
      const x = trendPadding.left + i * stepX
      const y = trendPadding.top + h - (d.jobs / maxJobs) * h
      return `${i === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)}`
    })
    .join(' ')
})

const trendAreaPath = computed(() => {
  if (!stats.value || stats.value.trend.length === 0) return ''
  const data = stats.value.trend
  const maxJobs = Math.max(...data.map((d) => d.jobs), 1)
  const w = trendSvgWidth - trendPadding.left - trendPadding.right
  const h = trendSvgHeight - trendPadding.top - trendPadding.bottom
  const stepX = w / Math.max(data.length - 1, 1)
  const baseline = trendPadding.top + h

  const points = data.map((d, i) => {
    const x = trendPadding.left + i * stepX
    const y = trendPadding.top + h - (d.jobs / maxJobs) * h
    return `${x.toFixed(1)},${y.toFixed(1)}`
  })

  return `M${trendPadding.left},${baseline} L${points.join(' L')} L${(trendPadding.left + (data.length - 1) * stepX).toFixed(1)},${baseline} Z`
})

const trendXLabels = computed(() => {
  if (!stats.value) return []
  const data = stats.value.trend
  const w = trendSvgWidth - trendPadding.left - trendPadding.right
  const stepX = w / Math.max(data.length - 1, 1)
  // Show ~5 labels
  const step = Math.max(1, Math.floor(data.length / 5))
  return data
    .filter((_, i) => i % step === 0 || i === data.length - 1)
    .map((d) => {
      const idx = data.indexOf(d)
      return { label: d.day.slice(5), x: trendPadding.left + idx * stepX }
    })
})

// ── Distribution bars ───────────────────────────
const distributionMax = computed(() => {
  if (!stats.value) return 1
  return Math.max(...stats.value.pipeline_distribution.map((d) => d.count), 1)
})

// ── Top Users Table ─────────────────────────────
const topUserColumns: DataTableColumns<TopUserItem> = [
  { title: '#', key: 'rank', width: 50, render(_, index) { return index + 1 } },
  { title: '用户', key: 'email', ellipsis: { tooltip: true }, width: 200 },
  { title: '任务数', key: 'jobs', width: 80 },
  { title: '数据行', key: 'rows', width: 100, render(row) { return row.rows.toLocaleString() } },
  {
    title: '估算Token', key: 'est_tokens', width: 120,
    render(row) { return (row.rows * 120).toLocaleString() },
  },
]

onMounted(loadStats)
</script>

<template>
  <NSpace vertical :size="20">
    <NSpace justify="space-between" align="center">
      <div>
        <NText strong style="font-size: 22px">数据统计</NText>
        <NText depth="3" tag="p" style="margin-top: 4px">运营指标概览与趋势分析</NText>
      </div>
      <NSpace :size="12" align="center">
        <NSelect v-model:value="days" :options="daysOptions" style="width: 100px" @update:value="loadStats" />
        <NButton quaternary circle @click="loadStats">
          <template #icon><NIcon :component="RefreshOutline" /></template>
        </NButton>
      </NSpace>
    </NSpace>

    <!-- KPI Cards -->
    <NGrid cols="1 s:2 m:4" :x-gap="16" :y-gap="16" responsive="screen">
      <NGi v-for="(card, i) in kpiCards" :key="i">
        <NCard size="small">
          <NSkeleton v-if="loading && !stats" text :repeat="2" />
          <NStatistic v-else :label="card.label">
            <NNumberAnimation :from="0" :to="card.value" :duration="800" show-separator />
          </NStatistic>
        </NCard>
      </NGi>
      <template v-if="!stats && !loading">
        <NGi v-for="i in 4" :key="'empty-' + i">
          <NCard size="small"><NStatistic label="—" value="—" /></NCard>
        </NGi>
      </template>
    </NGrid>

    <!-- Charts Row -->
    <NGrid cols="1 m:2" :x-gap="16" :y-gap="16" responsive="screen">
      <!-- Trend Chart -->
      <NGi>
        <NCard title="任务趋势" size="small">
          <NSpin :show="loading">
            <div v-if="stats && stats.trend.length > 0" style="width: 100%; overflow-x: auto">
              <svg :viewBox="`0 0 ${trendSvgWidth} ${trendSvgHeight}`" style="width: 100%; height: auto; min-height: 180px">
                <!-- Grid lines -->
                <line v-for="i in 4" :key="'grid-' + i"
                  :x1="trendPadding.left" :y1="trendPadding.top + (trendSvgHeight - trendPadding.top - trendPadding.bottom) * i / 4"
                  :x2="trendSvgWidth - trendPadding.right" :y2="trendPadding.top + (trendSvgHeight - trendPadding.top - trendPadding.bottom) * i / 4"
                  stroke="#e5e7eb" stroke-width="1" />
                <!-- Area fill -->
                <path :d="trendAreaPath" fill="rgba(37, 99, 235, 0.08)" />
                <!-- Line -->
                <path :d="trendPath" fill="none" stroke="#2563eb" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
                <!-- X labels -->
                <text v-for="lbl in trendXLabels" :key="lbl.label" :x="lbl.x" :y="trendSvgHeight - 8" text-anchor="middle" fill="#9ca3af" font-size="11">{{ lbl.label }}</text>
              </svg>
            </div>
            <NText v-else depth="3" style="display: block; text-align: center; padding: 40px 0">暂无数据</NText>
          </NSpin>
        </NCard>
      </NGi>

      <!-- Distribution Chart -->
      <NGi>
        <NCard title="流水线分布" size="small">
          <NSpin :show="loading">
            <div v-if="stats && stats.pipeline_distribution.length > 0" style="padding: 8px 0">
              <div v-for="item in stats.pipeline_distribution" :key="item.label" style="display: flex; align-items: center; gap: 12px; margin-bottom: 10px">
                <NText style="width: 80px; text-align: right; font-size: 13px; flex-shrink: 0">{{ item.label }}</NText>
                <div style="flex: 1; height: 24px; background: #f3f4f6; border-radius: 4px; overflow: hidden">
                  <div
                    :style="{
                      width: Math.max((item.count / distributionMax) * 100, 2) + '%',
                      height: '100%',
                      background: '#2563eb',
                      borderRadius: '4px',
                      transition: 'width 0.5s ease',
                    }"
                  />
                </div>
                <NText style="width: 60px; font-size: 13px; font-variant-numeric: tabular-nums">{{ item.count.toLocaleString() }}</NText>
              </div>
            </div>
            <NText v-else depth="3" style="display: block; text-align: center; padding: 40px 0">暂无数据</NText>
          </NSpin>
        </NCard>
      </NGi>
    </NGrid>

    <!-- Top Users -->
    <NCard title="用户排行" size="small">
      <NSpin :show="loading">
        <NDataTable
          v-if="stats"
          :columns="topUserColumns"
          :data="stats.top_users"
          :bordered="false"
          size="small"
          :pagination="false"
          striped
        />
        <NText v-else depth="3" style="display: block; text-align: center; padding: 24px 0">加载中…</NText>
      </NSpin>
    </NCard>

    <NText depth="3" style="font-size: 12px">* Token 为估算值（processed_rows × 120），仅供参考，非财务结算依据。</NText>
  </NSpace>
</template>
