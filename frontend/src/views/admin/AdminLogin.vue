<template>
  <StarlightWaterBg />
  <div class="admin-login-page">
    <div class="admin-login-box">
      <div class="glow-top"></div>
      <div class="brand-head">
        <img src="/dayu-logo.png" alt="河海大学大禹学院" class="brand-logo" />
        <div class="brand-text">
          <h1>大禹学院导师抽签管理后台</h1>
          <p>教务控制台 · 实时监控与数据存档</p>
        </div>
      </div>

      <el-form :model="form" label-position="top" @submit.prevent="onLogin">
        <el-form-item label="管理员账号">
          <el-input v-model.trim="form.username" size="large" placeholder="请输入用户名" />
        </el-form-item>
        <el-form-item label="登录密码">
          <el-input
            v-model="form.password"
            size="large"
            type="password"
            show-password
            placeholder="请输入密码"
            @keyup.enter="onLogin"
          />
        </el-form-item>
        <el-alert v-if="errorMsg" :title="errorMsg" type="error" show-icon :closable="false" style="margin-bottom: 14px;" />
        <button type="submit" class="gold-shimmer-btn admin-submit" :disabled="loading" @click.prevent="onLogin">
          {{ loading ? '正在验证...' : '登录教务管理后台' }}
        </button>
      </el-form>

      <div class="footer-link">
        <router-link to="/login">返回学生抽签入口</router-link>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import StarlightWaterBg from '@/components/StarlightWaterBg.vue'
import { adminApi, extractErrorMessage } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const auth = useAuthStore()
const form = reactive({ username: '', password: '' })
const loading = ref(false)
const errorMsg = ref('')

async function onLogin() {
  if (!form.username || !form.password) {
    errorMsg.value = '请输入账号和密码'
    return
  }
  loading.value = true
  errorMsg.value = ''
  try {
    const { data } = await adminApi.post('/auth/admin/login', form)
    auth.setAdminSession(data.access_token, data.user)
    await auth.fetchActivities()
    try {
      await router.replace('/admin/dashboard')
    } catch {
      window.location.assign('/admin/dashboard')
    }
  } catch (err) {
    errorMsg.value = extractErrorMessage(err, '登录失败')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.admin-login-page {
  min-height: 100vh;
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
}

.admin-login-box {
  position: relative;
  overflow: hidden;
  width: 100%;
  max-width: 440px;
  background: linear-gradient(160deg, rgba(12, 34, 66, 0.85) 0%, rgba(7, 20, 41, 0.9) 100%);
  border: 1px solid rgba(229, 199, 130, 0.34);
  border-radius: 16px;
  padding: 34px 30px 26px;
  box-shadow: 0 28px 64px rgba(0, 0, 0, 0.5);
  backdrop-filter: blur(22px);
}

.glow-top {
  position: absolute;
  top: 0;
  left: 16%;
  right: 16%;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(240, 223, 168, 0.9), transparent);
}

.brand-head {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 26px;
  padding-bottom: 18px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.12);
}

.brand-logo {
  height: 54px;
  width: auto;
  display: block;
  flex-shrink: 0;
  filter: drop-shadow(0 4px 12px rgba(0, 0, 0, 0.35));
}

.brand-text h1 {
  margin: 0;
  font-size: 16.5px;
  font-weight: 600;
  color: #f8fafc;
}

.brand-text p {
  margin: 4px 0 0;
  font-size: 12px;
  color: rgba(203, 213, 225, 0.78);
}

:deep(.el-form-item__label) {
  color: #dbeafe !important;
}

:deep(.el-input__wrapper) {
  background: rgba(4, 13, 26, 0.72) !important;
  box-shadow: 0 0 0 1px rgba(148, 163, 184, 0.28) inset !important;
}

:deep(.el-input__inner) {
  color: #f8fafc !important;
}

.admin-submit {
  width: 100%;
  height: 46px;
  font-size: 15px;
  margin-top: 6px;
}

.footer-link {
  margin-top: 18px;
  text-align: center;
  font-size: 12.5px;
}

.footer-link a {
  color: var(--hhu-gold-light);
  text-decoration: none;
}
</style>
