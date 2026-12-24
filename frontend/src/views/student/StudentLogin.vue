<template>
  <StarlightWaterBg />
  <div class="luxury-mobile-shell">
    <header class="luxury-topbar">
      <div class="luxury-brand">
        <img src="/dayu-logo.png" alt="河海大学大禹学院" class="dayu-nav-logo" />
        <div class="nav-brand-text">
          <span class="luxury-college">大禹学院</span>
          <span class="nav-sub">河海大学</span>
        </div>
      </div>
      <span v-if="activity?.is_demo" class="sim-badge-dark">脱敏测试</span>
    </header>

    <main class="login-body">
      <div class="login-hero">
        <div class="hero-logo-wrap">
          <div class="hero-logo-halo"></div>
          <img src="/dayu-logo.png" alt="河海大学大禹学院院徽" class="hero-dayu-logo" />
        </div>
        <div class="hero-emblem-line">
          <span class="line"></span>
          <span class="kicker">DAYU COLLEGE · MENTOR LOTTERY</span>
          <span class="line"></span>
        </div>
        <h1 class="hero-title">本科生导师抽签系统</h1>
        <div v-if="activity" class="activity-pill">
          <span class="pill-dot"></span>
          <span>{{ activity.name }}</span>
        </div>
        <p v-if="activity?.start_at || activity?.end_at" class="hero-time tabular-nums">
          {{ formatWindow(activity.start_at, activity.end_at) }}
        </p>
        <div v-if="activity?.status === 'PAUSED'" class="status-banner warning">
          活动当前已暂停，暂不可执行抽签
        </div>
        <div v-else-if="activity?.status === 'ENDED'" class="status-banner neutral">
          抽签已截止，登录后仍可查阅本人结果确认书
        </div>
      </div>

      <section class="obsidian-card">
        <div class="card-glow-top"></div>
        <div class="card-head">
          <h2>学生身份验证</h2>
          <p>请输入本人学号及手机号后四位登录</p>
        </div>

        <form @submit.prevent="onSubmit" class="login-form">
          <div class="field">
            <label for="sno">学号</label>
            <div class="input-wrap">
              <svg class="field-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
                <rect x="3" y="4" width="18" height="16" rx="2" />
                <circle cx="9" cy="11" r="2.2" />
                <path d="M14 9h4M14 13h4M6 16c.8-1.5 2.1-2 3-2s2.2.5 3 2" stroke-linecap="round" />
              </svg>
              <input
                id="sno"
                v-model.trim="studentNo"
                type="text"
                inputmode="numeric"
                autocomplete="username"
                placeholder="请输入本人学号"
                required
              />
            </div>
          </div>

          <div class="field">
            <label for="code">手机号后四位</label>
            <div class="input-wrap">
              <svg class="field-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
                <rect x="4" y="11" width="16" height="9" rx="2" />
                <path d="M8 11V7a4 4 0 0 1 8 0v4" stroke-linecap="round" />
                <circle cx="12" cy="15.5" r="1.2" fill="currentColor" />
              </svg>
              <input
                id="code"
                v-model.trim="accessCode"
                type="text"
                inputmode="text"
                autocomplete="one-time-code"
                placeholder="请输入本人手机号后 4 位"
                maxlength="16"
                @input="accessCode = accessCode.toUpperCase()"
                required
              />
            </div>
          </div>

          <div v-if="errorMsg" class="error-box" role="alert">{{ errorMsg }}</div>

          <button type="submit" class="gold-shimmer-btn login-submit" :disabled="loading">
            {{ loading ? '正在验证身份...' : '登录并开启抽签' }}
          </button>
        </form>

        <div class="security-strip">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
            <path d="M12 3l7 3v5c0 5-3.2 8.8-7 10-3.8-1.2-7-5-7-10V6l7-3z" />
            <path d="M9 12l2 2 4-4" stroke-linecap="round" stroke-linejoin="round" />
          </svg>
          <span>服务端安全随机抽签 · 事务级唯一存证</span>
        </div>
      </section>

      <div class="fairness-cta-wrap">
        <button type="button" class="fairness-btn" @click="fairnessOpen = true">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
            <path d="M12 3l7 3v5c0 5-3.2 8.8-7 10-3.8-1.2-7-5-7-10V6l7-3z" />
            <path d="M9 12l2 2 4-4" stroke-linecap="round" stroke-linejoin="round" />
          </svg>
          <span>阳光公示 · 签池封存指纹与公平机制核验</span>
        </button>
        <div v-if="activity?.pool_commitment_hash" class="hash-mini mono">
          SHA-256 指纹：{{ activity.pool_commitment_hash.slice(0, 20) }}...
        </div>
      </div>

      <div class="login-notes">
        <p>所有分配结果均由服务端实时随机产生并永久固化，每人各方向限抽规定次数，一经抽出不可更改或重抽。</p>
      </div>
    </main>

    <FairnessPublicDrawer v-model="fairnessOpen" :slug="activity?.public_slug || (route.query.activity as string) || ''" />

    <footer class="luxury-footer">
      <span>河海大学大禹学院</span>
      <span class="dot">·</span>
      <router-link to="/mentor/login" class="admin-link">导师查询入口</router-link>
      <span class="dot">·</span>
      <router-link to="/admin/login" class="admin-link">教务管理入口</router-link>
    </footer>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StarlightWaterBg from '@/components/StarlightWaterBg.vue'
import FairnessPublicDrawer from '@/components/FairnessPublicDrawer.vue'
import { extractErrorMessage, studentApi } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const activity = ref<any>(null)
const studentNo = ref('')
const accessCode = ref('')
const loading = ref(false)
const errorMsg = ref('')
const fairnessOpen = ref(false)

function formatWindow(start?: string | null, end?: string | null) {
  const fmt = (s: string) =>
    new Date(s).toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
  if (start && end) return `开放时间：${fmt(start)} 至 ${fmt(end)}`
  if (end) return `截止时间：${fmt(end)}`
  if (start) return `开始时间：${fmt(start)}`
  return ''
}

onMounted(async () => {
  try {
    const slug = (route.query.activity as string) || ''
    const { data } = await studentApi.get('/public/activity', { params: slug ? { slug } : {} })
    activity.value = data
  } catch (err) {
    errorMsg.value = extractErrorMessage(err, '暂未读取到当前抽签活动')
  }
})

async function onSubmit() {
  if (!studentNo.value || !accessCode.value) return
  loading.value = true
  errorMsg.value = ''
  try {
    const { data } = await studentApi.post('/auth/student/login', {
      student_no: studentNo.value,
      access_code: accessCode.value,
      activity_slug: (route.query.activity as string) || activity.value?.public_slug || undefined,
    })
    auth.setStudentToken(data.access_token)
    try {
      await router.replace('/home')
    } catch {
      window.location.assign('/home')
    }
  } catch (err) {
    errorMsg.value = extractErrorMessage(err, '学号或手机号后四位不正确')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-body {
  flex: 1;
  padding: 36px 20px 24px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.login-hero {
  text-align: center;
  margin-bottom: 24px;
}

.hero-logo-wrap {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 12px;
}

.hero-logo-halo {
  position: absolute;
  width: 96px;
  height: 96px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(229, 199, 130, 0.34) 0%, rgba(56, 189, 248, 0.24) 48%, transparent 72%);
  filter: blur(16px);
}

.hero-dayu-logo {
  position: relative;
  height: 82px;
  width: auto;
  filter: drop-shadow(0 8px 18px rgba(0, 0, 0, 0.45));
}

.dayu-nav-logo {
  height: 30px;
  width: auto;
  flex-shrink: 0;
  filter: drop-shadow(0 2px 6px rgba(0, 0, 0, 0.35));
}

.nav-brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.15;
}

.nav-sub {
  font-size: 9.5px;
  color: rgba(203, 213, 225, 0.72);
  letter-spacing: 1px;
}

.fairness-cta-wrap {
  margin-top: 16px;
  text-align: center;
}

.fairness-btn {
  width: 100%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  padding: 11px 14px;
  border-radius: 10px;
  border: 1px solid rgba(229, 199, 130, 0.44);
  background: rgba(11, 31, 60, 0.7);
  color: var(--hhu-gold-light);
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
  backdrop-filter: blur(12px);
  transition: all 0.2s;
}

.fairness-btn:hover {
  background: rgba(229, 199, 130, 0.16);
}

.fairness-btn svg {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
}

.hash-mini {
  margin-top: 6px;
  font-size: 10.5px;
  color: rgba(125, 211, 252, 0.78);
}

.mono {
  font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
}

.hero-emblem-line {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  margin-bottom: 12px;
}

.hero-emblem-line .line {
  flex: 1;
  max-width: 44px;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(229, 199, 130, 0.7), transparent);
}

.kicker {
  font-size: 9.5px;
  letter-spacing: 2px;
  color: var(--hhu-gold-light);
  font-weight: 600;
  white-space: nowrap;
}

.hero-title {
  margin: 0 0 14px;
  font-size: 28px;
  line-height: 1.25;
  font-weight: 700;
  letter-spacing: 1.5px;
  background: linear-gradient(120deg, #ffffff 15%, #f5e2ad 55%, #bae6fd 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.activity-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 14px;
  border-radius: 999px;
  background: rgba(14, 165, 233, 0.14);
  border: 1px solid rgba(125, 211, 252, 0.34);
  color: #e0f2fe;
  font-size: 12.5px;
}

.pill-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #38bdf8;
  box-shadow: 0 0 10px #38bdf8;
  animation: pulseDot 2s infinite;
}

.hero-time {
  margin: 10px 0 0;
  font-size: 12px;
  color: rgba(203, 213, 225, 0.8);
}

.status-banner {
  margin-top: 14px;
  padding: 9px 14px;
  font-size: 12px;
  border-radius: 8px;
  backdrop-filter: blur(10px);
}

.status-banner.warning {
  background: rgba(161, 98, 7, 0.25);
  border: 1px solid rgba(250, 204, 21, 0.45);
  color: #fef08a;
}

.status-banner.neutral {
  background: rgba(148, 163, 184, 0.18);
  border: 1px solid rgba(203, 213, 225, 0.3);
  color: #e2e8f0;
}

.obsidian-card {
  position: relative;
  overflow: hidden;
  border-radius: 16px;
  padding: 26px 22px 20px;
  background: linear-gradient(160deg, rgba(12, 34, 66, 0.82) 0%, rgba(7, 20, 41, 0.88) 100%);
  border: 1px solid rgba(229, 199, 130, 0.3);
  box-shadow:
    0 24px 60px rgba(0, 0, 0, 0.45),
    0 0 0 1px rgba(56, 189, 248, 0.08) inset;
  backdrop-filter: blur(22px);
  -webkit-backdrop-filter: blur(22px);
}

.card-glow-top {
  position: absolute;
  top: 0;
  left: 16%;
  right: 16%;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(240, 223, 168, 0.9), transparent);
}

.card-head h2 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #f8fafc;
  letter-spacing: 0.6px;
}

.card-head p {
  margin: 5px 0 22px;
  font-size: 12.5px;
  color: rgba(203, 213, 225, 0.78);
}

.field {
  margin-bottom: 16px;
}

.field label {
  display: block;
  font-size: 12.5px;
  font-weight: 500;
  color: #dbeafe;
  margin-bottom: 7px;
  letter-spacing: 0.4px;
}

.input-wrap {
  position: relative;
  display: flex;
  align-items: center;
}

.field-icon {
  position: absolute;
  left: 14px;
  width: 18px;
  height: 18px;
  color: rgba(229, 199, 130, 0.82);
  pointer-events: none;
}

.input-wrap input {
  width: 100%;
  height: 48px;
  padding: 0 14px 0 42px;
  border-radius: 10px;
  border: 1px solid rgba(148, 163, 184, 0.28);
  background: rgba(4, 13, 26, 0.68);
  color: #f8fafc;
  font-size: 15px;
  letter-spacing: 0.5px;
  transition: border-color 0.2s, box-shadow 0.2s, background-color 0.2s;
}

.input-wrap input::placeholder {
  color: rgba(148, 163, 184, 0.6);
}

.input-wrap input:focus {
  outline: none;
  border-color: rgba(229, 199, 130, 0.8);
  background: rgba(6, 20, 40, 0.86);
  box-shadow: 0 0 0 3px rgba(229, 199, 130, 0.16), 0 0 16px rgba(56, 189, 248, 0.12);
}

.error-box {
  margin-bottom: 14px;
  padding: 10px 12px;
  font-size: 13px;
  color: #fecaca;
  background: rgba(185, 28, 28, 0.24);
  border: 1px solid rgba(248, 113, 113, 0.45);
  border-radius: 8px;
}

.login-submit {
  width: 100%;
  height: 48px;
  margin-top: 8px;
  font-size: 15.5px;
}

.security-strip {
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  font-size: 11.5px;
  color: rgba(186, 230, 253, 0.78);
}

.security-strip svg {
  width: 15px;
  height: 15px;
  color: var(--hhu-gold-light);
}

.login-notes {
  margin-top: 20px;
  padding: 0 6px;
  text-align: center;
  font-size: 12px;
  color: rgba(203, 213, 225, 0.62);
  line-height: 1.7;
}

.login-notes p {
  margin: 0;
}

.luxury-footer {
  padding: 16px;
  text-align: center;
  font-size: 12px;
  color: rgba(148, 163, 184, 0.8);
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  background: rgba(3, 11, 24, 0.6);
  backdrop-filter: blur(12px);
}

.dot {
  margin: 0 8px;
  color: rgba(229, 199, 130, 0.6);
}

.admin-link {
  color: var(--hhu-gold-light);
  text-decoration: none;
}

@keyframes pulseDot {
  0%, 100% { transform: scale(1); opacity: 1; }
  50% { transform: scale(1.3); opacity: 0.7; }
}
</style>
