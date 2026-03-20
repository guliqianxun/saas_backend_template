<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import {
  NSpace, NText, NCard, NGrid, NGi, NStatistic, NDataTable, NIcon, NTag,
  NSpin, NButton, NInputNumber, NAlert, NNumberAnimation, NSkeleton,
  type DataTableColumns,
} from 'naive-ui'
import { RefreshOutline, WarningOutline } from '@vicons/ionicons5'
import {
  fetchBillingDashboard,
  type BillingDashboard, type BillingUserUsage, type BillingChannelCost, type BillingAlert,
} from '@/api/admin'
import { extractErrorMessage } from '@/api/http'
import { useMessage } from 'naive-ui'

const message = useMessage()
const loading = ref(false)
const billing = ref<BillingDashboard | null>(null)
const threshold = ref(1000)

async function loadBilling() {
  loading.value = true
  try {
    const { data } = await fetchBillingDashboard({ quota_alert_threshold: threshold.value })
    billing.value = data
  } catch (err) {
    message.error(extractErrorMessage(err))
  } finally {
    loading.value = false
  }
}

// ── KPI summary ──────────────────────────────────
const totalTokens = computed(() =>
  billing.value?.user_usage.reduce((s, u) => s + u.estimated_tokens_used, 0) ?? 0
)
const totalCost = computed(() =>
  billing.value?.channel_costs.reduce((s, c) => s + c.estimated_cost, 0) ?? 0
)
const alertCount = computed(() => billing.value?.alerts.length ?? 0)

// ── User Usage Table ─────────────────────────────
const usageColumns: DataTableColumns<BillingUserUsage> = [
  { title: '用户', key: 'email', ellipsis: { tooltip: true }, width: 200,
    render(row) { return row.email ?? row.user_id.slice(0, 8) } },
  { title: '任务数', key: 'job_count', width: 80, sorter: (a, b) => a.job_count - b.job_count },
  { title: 'Token(估)', key: 'estimated_tokens_used', width: 120, sorter: (a, b) => a.estimated_tokens_used - b.estimated_tokens_used,
    render(row) { return row.estimated_tokens_used.toLocaleString() } },
  { title: '配额', key: 'quota', width: 80, render(row) { return row.quota.toLocaleString() } },
  { title: '用量占比', key: 'usage_pct', width: 140,
    render(row) {
      if (row.quota <= 0) return '—'
      const pct = (row.estimated_tokens_used / row.quota) * 100
      const color = pct >= 90 ? 'error' : pct >= 70 ? 'warning' : 'success'
      return h(NTag, { type: color, size: 'small', bordered: false }, { default: () => pct.toFixed(1) + '%' })
    },
    sorter: (a, b) => {
      const pa = a.quota > 0 ? a.estimated_tokens_used / a.quota : 0
      const pb = b.quota > 0 ? b.estimated_tokens_used / b.quota : 0
      return pa - pb
    },
  },
]

// ── Channel Cost Table ──────────────────────────
const costColumns: DataTableColumns<BillingChannelCost> = [
  { title: '模型', key: 'model_name', width: 200, ellipsis: { tooltip: true } },
  { title: 'Token(估)', key: 'estimated_tokens', width: 120, sorter: (a, b) => a.estimated_tokens - b.estimated_tokens,
    render(row) { return row.estimated_tokens.toLocaleString() } },
  { title: '估算成本 ¥', key: 'estimated_cost', width: 120, sorter: (a, b) => a.estimated_cost - b.estimated_cost,
    render(row) { return '¥' + row.estimated_cost.toFixed(2) } },
]

// ── Alert Table ─────────────────────────────────
const alertColumns: DataTableColumns<BillingAlert> = [
  { title: '用户', key: 'email', ellipsis: { tooltip: true }, width: 200,
    render(row) { return row.email ?? row.user_id.slice(0, 8) } },
  { title: '配额', key: 'quota', width: 80 },
  { title: '阈值', key: 'threshold', width: 120,
    render(row) { return row.threshold.toLocaleString() } },
]

onMounted(loadBilling)

// Need h for render functions
import { h } from 'vue'
</script>

<template>
  <NSpace vertical :size="20">
    <NSpace justify="space-between" align="center">
      <div>
        <NText strong style="font-size: 22px">计费中心</NText>
        <NText depth="3" tag="p" style="margin-top: 4px">Token 消耗与成本估算</NText>
      </div>
      <NSpace :size="12" align="center">
        <NText depth="3" style="font-size: 13px">剩余额度告警阈值</NText>
        <NInputNumber
          v-model:value="threshold"
          :min="0" :step="100"
          size="small" style="width: 120px"
          @update:value="loadBilling"
        />
        <NButton quaternary circle @click="loadBilling">
          <template #icon><NIcon :component="RefreshOutline" /></template>
        </NButton>
      </NSpace>
    </NSpace>

    <!-- KPI Summary -->
    <NGrid cols="1 s:3" :x-gap="16" :y-gap="16" responsive="screen">
      <NGi>
        <NCard size="small">
          <NSkeleton v-if="loading && !billing" text :repeat="2" />
          <NStatistic v-else label="总 Token 消耗(估)">
            <NNumberAnimation :from="0" :to="totalTokens" :duration="800" show-separator />
          </NStatistic>
        </NCard>
      </NGi>
      <NGi>
        <NCard size="small">
          <NSkeleton v-if="loading && !billing" text :repeat="2" />
          <NStatistic v-else label="渠道总成本(估)">
            <template #prefix>¥</template>
            <NNumberAnimation :from="0" :to="totalCost" :duration="800" :precision="2" />
          </NStatistic>
        </NCard>
      </NGi>
      <NGi>
        <NCard size="small">
          <NSkeleton v-if="loading && !billing" text :repeat="2" />
          <NStatistic v-else label="超额告警">
            <template #prefix>
              <NIcon :component="WarningOutline" :color="alertCount > 0 ? '#f0a020' : '#63e2b7'" />
            </template>
            <NNumberAnimation :from="0" :to="alertCount" :duration="500" />
          </NStatistic>
        </NCard>
      </NGi>
    </NGrid>

    <!-- Alerts banner -->
    <NAlert v-if="billing && billing.alerts.length > 0" type="warning" :title="`${billing.alerts.length} 位用户接近配额上限`" closable>
      已按剩余额度小于等于 {{ threshold.toLocaleString() }} 的条件筛选，请及时调整配额或通知相关用户。
    </NAlert>

    <!-- Alert Table -->
    <NCard v-if="billing && billing.alerts.length > 0" title="告警用户" size="small">
      <NDataTable :columns="alertColumns" :data="billing.alerts" :bordered="false" size="small" striped :pagination="false" />
    </NCard>

    <!-- Tables Row -->
    <NGrid cols="1 m:2" :x-gap="16" :y-gap="16" responsive="screen">
      <!-- User Usage -->
      <NGi>
        <NCard title="用户消耗明细" size="small">
          <NSpin :show="loading">
            <NDataTable
              v-if="billing"
              :columns="usageColumns"
              :data="billing.user_usage"
              :bordered="false"
              size="small"
              striped
              :pagination="{ pageSize: 10 }"
              :scroll-x="660"
            />
            <NText v-else depth="3" style="display: block; text-align: center; padding: 24px 0">加载中…</NText>
          </NSpin>
        </NCard>
      </NGi>

      <!-- Channel Cost -->
      <NGi>
        <NCard title="渠道成本" size="small">
          <NSpin :show="loading">
            <NDataTable
              v-if="billing"
              :columns="costColumns"
              :data="billing.channel_costs"
              :bordered="false"
              size="small"
              striped
              :pagination="false"
              :scroll-x="440"
            />
            <NText v-else depth="3" style="display: block; text-align: center; padding: 24px 0">加载中…</NText>
          </NSpin>
        </NCard>
      </NGi>
    </NGrid>

    <NText depth="3" style="font-size: 12px">* 所有 Token 与成本均为估算值，仅供运营参考；告警阈值表示“剩余额度”绝对值，不是百分比。</NText>
  </NSpace>
</template>
