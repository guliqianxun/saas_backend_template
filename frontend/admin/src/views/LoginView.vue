<script setup lang="ts">
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { NCard, NForm, NFormItem, NInput, NButton, NSpace, NText, useMessage } from 'naive-ui'
import { useAuthStore } from '@/stores/auth'
import { extractErrorMessage } from '@/api/http'
import { register as apiRegister } from '@/api/auth'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const message = useMessage()

const email = ref('')
const password = ref('')
const nickname = ref('')
const submitting = ref(false)
const mode = ref<'login' | 'register'>('login')

async function handleLogin() {
  if (!email.value || !password.value) {
    message.warning('请输入邮箱与密码')
    return
  }
  submitting.value = true
  try {
    await auth.login(email.value, password.value)
    const redirect = (route.query.redirect as string) || '/'
    router.replace(redirect)
  } catch (err) {
    message.error(extractErrorMessage(err))
  } finally {
    submitting.value = false
  }
}

async function handleRegister() {
  if (!email.value || !password.value) {
    message.warning('请输入邮箱与密码')
    return
  }
  submitting.value = true
  try {
    await apiRegister({
      email: email.value,
      password: password.value,
      nickname: nickname.value || undefined,
    })
    message.success('注册成功，正在登录…')
    // Auto-login after registration
    await auth.login(email.value, password.value)
    const redirect = (route.query.redirect as string) || '/'
    router.replace(redirect)
  } catch (err) {
    message.error(extractErrorMessage(err))
  } finally {
    submitting.value = false
  }
}

function toggleMode() {
  mode.value = mode.value === 'login' ? 'register' : 'login'
}
</script>

<template>
  <div class="login-page">
    <div class="login-backdrop" />
    <NCard class="login-card" :bordered="false">
      <template #header>
        <NSpace vertical align="center" :size="4">
          <img src="/logo.svg" alt="SaaS" class="login-brand" />
          <NText strong style="font-size: 20px">SaaS Operations Console</NText>
          <NText depth="3" style="font-size: 13px">{{ mode === 'login' ? '登录控制台' : '注册账号' }}</NText>
        </NSpace>
      </template>
      <NForm @submit.prevent="mode === 'login' ? handleLogin() : handleRegister()">
        <NFormItem label="邮箱">
          <NInput v-model:value="email" placeholder="admin@example.com" autofocus />
        </NFormItem>
        <NFormItem v-if="mode === 'register'" label="昵称">
          <NInput v-model:value="nickname" placeholder="可选" />
        </NFormItem>
        <NFormItem label="密码">
          <NInput v-model:value="password" type="password" show-password-on="click" placeholder="••••••••" @keyup.enter="mode === 'login' ? handleLogin() : handleRegister()" />
        </NFormItem>
        <NButton type="primary" block :loading="submitting" @click="mode === 'login' ? handleLogin() : handleRegister()" attr-type="submit">
          {{ mode === 'login' ? '登录' : '注册' }}
        </NButton>
        <div style="text-align: center; margin-top: 12px">
          <NButton text type="primary" @click="toggleMode">
            {{ mode === 'login' ? '没有账号？注册' : '已有账号？登录' }}
          </NButton>
        </div>
      </NForm>
    </NCard>
  </div>
</template>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f5f5f5;
  position: relative;
  overflow: hidden;
}
.login-backdrop {
  position: absolute;
  inset: 0;
  background: linear-gradient(135deg, #eff6ff 0%, #f5f3ff 50%, #fdf2f8 100%);
  z-index: 0;
}
.login-card {
  position: relative;
  z-index: 1;
  width: 380px;
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.08);
}
.login-brand {
  width: 48px;
  height: 48px;
  object-fit: contain;
}
</style>
