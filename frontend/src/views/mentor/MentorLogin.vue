<template>
  <StarlightWaterBg />
  <div class="luxury-mobile-shell mentor-login-shell">
    <header class="luxury-topbar">
      <div class="luxury-brand">
        <img src="/dayu-logo.png" alt="河海大学大禹学院" class="dayu-nav-logo" />
        <div class="nav-brand-text">
          <span class="luxury-college">大禹学院</span>
          <span class="nav-sub">河海大学 · 导师端</span>
        </div>
      </div>
      <span class="mentor-pill">指导教师查询入口</span>
    </header>

    <main class="login-body">
      <div class="login-hero">
        <div class="hero-logo-wrap">
          <div class="hero-logo-halo"></div>
          <img src="/dayu-logo.png" alt="河海大学大禹学院院徽" class="hero-dayu-logo" />
        </div>
        <div class="hero-emblem-line">
          <span class="line"></span>
          <span class="kicker">DAYU COLLEGE · MENTOR PORTAL</span>
          <span class="line"></span>
        </div>
        <h1 class="hero-title">本科生导师查询与联系平台</h1>
        <div v-if="activity" class="activity-pill">
          <span class="pill-dot"></span>
          <span>{{ activity.name }}</span>
        </div>
      </div>

      <section class="obsidian-card">
        <div class="card-glow-top"></div>
        <div class="card-head">
          <h2>导师身份验证</h2>
          <p>请输入姓名（或导师唯一编号）及学院分发的专属查询码</p>
        </div>

        <form class="login-form" @submit.prevent="onSubmit">
          <div class="field">
            <label for="m-ident">导师姓名或编号</label>
            <div class="input-wrap">
              <input
                id="m-ident"
                v-model.trim="identifier"
                type="text"
                autocomplete="username"
                placeholder="请输入姓名或编号（如 SW-001）"
                required
              />
            </div>
          </div>

          <div v-if="collegeOptions.length > 0" class="field">
            <label for="m-college">所属学院（检测到跨院同名导师）</label>
            <div class="input-wrap">
              <select id="m-college" v-model="selectedCollege" required>
                <option value="">请选择所属学院</option>
                <option v-for="c in collegeOptions" :key="c" :value="c">{{ c }}</option>
              </select>
            </div>
          </div>

          <div class="field">
            <label for="m-code">专属查询码</label>
            <div class="input-wrap">
              <input
                id="m-code"
                v-model.trim="accessCode"
                type="text"
                autocomplete="one-time-code"
                placeholder="请输入专属查询码"
                maxlength="32"
                required
                @input="accessCode = accessCode.toUpperCase()"
              />
            </div>
          </div>

          <div v-if="errorMsg" class="error-box" role="alert">{{ errorMsg }}</div>

          <button type="submit" class="gold-shimmer-btn login-submit" :disabled="loading">
            {{ loading ? '正在验证身份...' : '登录查看指导学生名单' }}
          </button>
        </form>

        <div class="switch-row">
          <button type="button" class="switch-link" @click="router.push('/login')">
            ← 返回学生端入口
          </button>
          <span class="sec-note">仅展示本人名下已分配本科生</span>
        </div>
      </section>
    </main>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StarlightWaterBg from '@/components/StarlightWaterBg.vue'
import { extractErrorMessage, mentorApi } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const activity = ref<any>(null)
const identifier = ref('')
const accessCode = ref('')
const selectedCollege = ref('')
const collegeOptions = ref<string[]>([])
const loading = ref(false)
const errorMsg = ref('')

onMounted(async () => {
  try {
    const slug = (route.query.activity as string) || undefined
    const { data } = await mentorApi.get('/public/activity', { params: slug ? { slug } : undefined })
    activity.value = data
  } catch {
    // ignore
  }
})

async function onSubmit() {
  if (!identifier.value || !accessCode.value) return
  loading.value = true
  errorMsg.value = ''
  try {
    const { data } = await mentorApi.post('/auth/mentor/login', {
      identifier: identifier.value,
      access_code: accessCode.value,
      college: selectedCollege.value || undefined,
      activity_slug: (route.query.activity as string) || activity.value?.public_slug || undefined,
    })
    auth.setMentorToken(data.access_token)
    router.replace('/mentor/home')
  } catch (err: any) {
    const detail = err?.response?.data?.detail
    if (err?.response?.status === 409 && detail?.colleges?.length) {
      collegeOptions.value = detail.colleges
      errorMsg.value = detail.message || '检测到跨院同名导师，请选择所属学院'
    } else {
      errorMsg.value = extractErrorMessage(err, '姓名/编号或专属查询码不正确')
    }
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.mentor-login-shell {
  max-width: 500px;
}

.mentor-pill {
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 11px;
  color: #f5df9e;
  background: rgba(201, 166, 97, 0.16);
  border: 1px solid rgba(229, 199, 130, 0.42);
  white-space: nowrap;
  flex-shrink: 0;
}

.login-body {
  flex: 1;
  padding: 32px 20px 28px;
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
  background: radial-gradient(circle, rgba(229, 199, 130, 0.32) 0%, rgba(56, 189, 248, 0.22) 48%, transparent 72%);
  filter: blur(16px);
}

.hero-dayu-logo {
  position: relative;
  height: 78px;
  width: auto;
  filter: drop-shadow(0 8px 18px rgba(0, 0, 0, 0.45));
}

.hero-emblem-line {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-bottom: 8px;
}

.hero-emblem-line .line {
  width: 24px;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(229, 199, 130, 0.72));
}

.hero-emblem-line .line:last-child {
  background: linear-gradient(90deg, rgba(229, 199, 130, 0.72), transparent);
}

.kicker {
  font-size: 10px;
  letter-spacing: 0.16em;
  color: rgba(240, 223, 168, 0.86);
}

.hero-title {
  margin: 0 0 12px;
  font-size: 22px;
  font-weight: 700;
  color: #f8fbff;
  letter-spacing: 0.04em;
}

.activity-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 12px;
  border-radius: 999px;
  font-size: 12px;
  color: rgba(226, 238, 255, 0.92);
  background: rgba(14, 165, 233, 0.12);
  border: 1px solid rgba(125, 211, 252, 0.28);
}

.pill-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #f5df9e;
}

.obsidian-card {
  position: relative;
  border-radius: 14px;
  padding: 22px 20px 18px;
  background: linear-gradient(165deg, rgba(9, 28, 56, 0.92), rgba(5, 17, 36, 0.96));
  border: 1px solid rgba(229, 199, 130, 0.34);
  box-shadow: 0 18px 42px rgba(0, 0, 0, 0.42);
  overflow: hidden;
}

.card-glow-top {
  position: absolute;
  top: 0;
  left: 16%;
  right: 16%;
  height: 2px;
  background: linear-gradient(90deg, transparent, rgba(245, 223, 158, 0.85), transparent);
}

.card-head h2 {
  margin: 0 0 4px;
  font-size: 17px;
  color: #f8fbff;
}

.card-head p {
  margin: 0 0 18px;
  font-size: 12.5px;
  color: rgba(186, 210, 238, 0.8);
}

.field {
  margin-bottom: 14px;
}

.field label {
  display: block;
  margin-bottom: 6px;
  font-size: 12.5px;
  color: rgba(226, 238, 255, 0.92);
}

.input-wrap input,
.input-wrap select {
  width: 100%;
  height: 44px;
  border-radius: 8px;
  border: 1px solid rgba(148, 197, 255, 0.28);
  background: rgba(3, 14, 30, 0.72);
  color: #f8fbff;
  padding: 0 13px;
  font-size: 14px;
  outline: none;
  box-sizing: border-box;
}

.input-wrap input:focus,
.input-wrap select:focus {
  border-color: rgba(245, 223, 158, 0.76);
  box-shadow: 0 0 0 3px rgba(201, 166, 97, 0.16);
}

.error-box {
  margin-bottom: 12px;
  padding: 9px 12px;
  border-radius: 8px;
  background: rgba(220, 38, 38, 0.16);
  border: 1px solid rgba(248, 113, 113, 0.42);
  color: #fecaca;
  font-size: 12.5px;
}

.login-submit {
  width: 100%;
  height: 46px;
  border-radius: 10px;
  font-size: 15px;
  font-weight: 700;
  margin-top: 4px;
}

.switch-row {
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid rgba(148, 197, 255, 0.14);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.switch-link {
  border: none;
  background: transparent;
  color: #7dd3fc;
  font-size: 12.5px;
  cursor: pointer;
  padding: 0;
}

.sec-note {
  font-size: 11.5px;
  color: rgba(164, 190, 222, 0.72);
}
</style>
