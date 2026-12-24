<template>
  <StarlightWaterBg />
  <canvas ref="dustCanvas" class="ml-dust-layer" aria-hidden="true"></canvas>

  <div class="luxury-mobile-shell mentor-login-shell">
    <header class="luxury-topbar">
      <div class="luxury-brand">
        <img src="/dayu-logo.png" alt="河海大学大禹学院" class="dayu-nav-logo" />
        <div class="nav-brand-text">
          <span class="luxury-college">大禹学院</span>
          <span class="nav-sub">河海大学 · 导师礼聘厅</span>
        </div>
      </div>
      <span class="mentor-pill">指导教师查询入口</span>
    </header>

    <main class="login-body">
      <div class="login-hero">
        <div class="hero-emblem-astrolabe">
          <div class="hero-logo-halo"></div>
          <svg class="astrolabe-svg" viewBox="0 0 140 140" aria-hidden="true">
            <circle cx="70" cy="70" r="64" fill="none" stroke="rgba(245,223,158,0.48)" stroke-width="1" stroke-dasharray="5 6" />
            <circle cx="70" cy="70" r="54" fill="none" stroke="rgba(56,189,248,0.34)" stroke-width="0.9" />
            <path d="M70 2 L72 9 L70 8 L68 9 Z M70 138 L72 131 L70 132 L68 131 Z M2 70 L9 68 L8 70 L9 72 Z M138 70 L131 68 L132 70 L131 72 Z" fill="#f5df9e" />
          </svg>
          <img src="/dayu-logo.png" alt="河海大学大禹学院院徽" class="hero-dayu-logo" />
        </div>

        <div class="hero-emblem-line">
          <span class="line"></span>
          <span class="kicker">DAYU COLLEGE · MENTOR PORTAL</span>
          <span class="line"></span>
        </div>
        <h1 class="hero-title">本科生导师礼聘与查询厅</h1>
        <div v-if="activity" class="activity-pill">
          <span class="pill-dot"></span>
          <span>{{ activity.name }}</span>
        </div>
      </div>

      <section class="obsidian-card-rim">
        <div class="obsidian-card">
          <div class="card-sheen" aria-hidden="true"></div>
          <span class="co tl"></span>
          <span class="co tr"></span>
          <span class="co bl"></span>
          <span class="co br"></span>

          <div class="card-head">
            <h2>指导教师身份验证</h2>
            <p>请输入姓名（或导师编号）及学院分发的专属查询码</p>
          </div>

          <form class="login-form" @submit.prevent="onSubmit">
            <div class="field">
              <label for="m-ident">导师姓名或编号</label>
              <div class="input-wrap">
                <svg class="f-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
                  <circle cx="12" cy="8" r="3.5" />
                  <path d="M5 19c1.5-3.4 4.2-5 7-5s5.5 1.6 7 5" stroke-linecap="round" />
                </svg>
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
                <svg class="f-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
                  <rect x="4" y="11" width="16" height="9" rx="2" />
                  <path d="M8 11V7a4 4 0 0 1 8 0v4" stroke-linecap="round" />
                  <circle cx="12" cy="15.5" r="1.2" fill="currentColor" />
                </svg>
                <input
                  id="m-code"
                  v-model.trim="accessCode"
                  type="text"
                  autocomplete="one-time-code"
                  placeholder="请输入 6 位专属查询码"
                  maxlength="32"
                  required
                  @input="accessCode = accessCode.toUpperCase()"
                />
              </div>
            </div>

            <div v-if="errorMsg" class="error-box" role="alert">{{ errorMsg }}</div>

            <button type="submit" class="gold-shimmer-btn login-submit" :disabled="loading">
              {{ loading ? '正在启封礼聘厅...' : '登录查看指导本科生名录' }}
            </button>
          </form>

          <div class="trust-strip">
            <span>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 3l7 3v5c0 5-3.2 8.8-7 10-3.8-1.2-7-5-7-10V6l7-3z" /><path d="M9 12l2 2 4-4" stroke-linecap="round" stroke-linejoin="round" /></svg>
              隐私隔离 · 仅本人可见
            </span>
            <span>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="5" width="18" height="14" rx="2" /><path d="M3 7l9 6 9-6" stroke-linecap="round" stroke-linejoin="round" /></svg>
              邮箱名片双向同步
            </span>
          </div>

          <div class="switch-row">
            <button type="button" class="switch-link" @click="router.push('/login')">
              ← 返回学生端入口
            </button>
            <button type="button" class="switch-link gold" @click="router.push('/demo/mentor')">
              预览效果示例 →
            </button>
          </div>
        </div>
      </section>
    </main>
  </div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StarlightWaterBg from '@/components/StarlightWaterBg.vue'
import { extractErrorMessage, mentorApi } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const dustCanvas = ref<HTMLCanvasElement | null>(null)
const activity = ref<any>(null)
const identifier = ref('')
const accessCode = ref('')
const selectedCollege = ref('')
const collegeOptions = ref<string[]>([])
const loading = ref(false)
const errorMsg = ref('')
let dustFrame = 0

function startDust() {
  const canvas = dustCanvas.value
  if (!canvas) return
  const dpr = Math.min(window.devicePixelRatio || 1, 2)
  const w = window.innerWidth
  const h = window.innerHeight
  canvas.width = w * dpr
  canvas.height = h * dpr
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  const specks = Array.from({ length: 34 }, (_, i) => ({
    x: Math.random() * w,
    y: Math.random() * h,
    r: 0.9 + Math.random() * 1.9,
    vy: -0.18 - Math.random() * 0.35,
    phase: Math.random() * Math.PI * 2,
    gold: i % 3 !== 0,
  }))
  const tick = (now: number) => {
    ctx.clearRect(0, 0, w, h)
    for (const s of specks) {
      s.y += s.vy
      if (s.y < -10) { s.y = h + 10; s.x = Math.random() * w }
      const tw = 0.25 + 0.75 * (0.5 + 0.5 * Math.sin(now * 0.002 + s.phase))
      ctx.globalAlpha = tw * 0.52
      ctx.fillStyle = s.gold ? '#f5df9e' : '#7dd3fc'
      ctx.beginPath()
      ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2)
      ctx.fill()
    }
    dustFrame = requestAnimationFrame(tick)
  }
  dustFrame = requestAnimationFrame(tick)
}

onMounted(async () => {
  startDust()
  try {
    const slug = (route.query.activity as string) || undefined
    const { data } = await mentorApi.get('/public/activity', { params: slug ? { slug } : undefined })
    activity.value = data
  } catch {
    // ignore
  }
})

onBeforeUnmount(() => cancelAnimationFrame(dustFrame))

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
    try {
      await router.replace('/mentor/home')
    } catch {
      window.location.assign('/mentor/home')
    }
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
.ml-dust-layer {
  position: fixed;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 0;
}

.mentor-login-shell {
  max-width: 500px;
}

.mentor-pill {
  padding: 4px 11px;
  border-radius: 999px;
  font-size: 11px;
  color: #f5df9e;
  background: rgba(201, 166, 97, 0.16);
  border: 1px solid rgba(229, 199, 130, 0.44);
  white-space: nowrap;
  flex-shrink: 0;
}

.login-body {
  flex: 1;
  padding: 28px 20px 30px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.login-hero {
  text-align: center;
  margin-bottom: 22px;
}

.hero-emblem-astrolabe {
  position: relative;
  width: 128px;
  height: 128px;
  margin: 0 auto 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.hero-logo-halo {
  position: absolute;
  width: 112px;
  height: 112px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(245, 223, 158, 0.34) 0%, rgba(56, 189, 248, 0.24) 48%, transparent 72%);
  filter: blur(18px);
}

.astrolabe-svg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  animation: slowSpin 30s linear infinite;
}

@keyframes slowSpin {
  to { transform: rotate(360deg); }
}

.hero-dayu-logo {
  position: relative;
  height: 76px;
  width: auto;
  filter: drop-shadow(0 8px 20px rgba(0, 0, 0, 0.5));
}

.hero-emblem-line {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-bottom: 8px;
}

.hero-emblem-line .line {
  width: 26px;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(229, 199, 130, 0.78));
}
.hero-emblem-line .line:last-child {
  background: linear-gradient(90deg, rgba(229, 199, 130, 0.78), transparent);
}

.kicker {
  font-size: 10px;
  letter-spacing: 0.16em;
  color: rgba(245, 223, 158, 0.88);
  font-weight: 600;
}

.hero-title {
  margin: 0 0 12px;
  font-size: 25px;
  font-weight: 700;
  letter-spacing: 0.06em;
  background: linear-gradient(115deg, #ffffff 12%, #f5df9e 56%, #bae6fd 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.activity-pill {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 5px 13px;
  border-radius: 999px;
  font-size: 12px;
  color: rgba(226, 238, 255, 0.94);
  background: rgba(14, 165, 233, 0.13);
  border: 1px solid rgba(125, 211, 252, 0.3);
}

.pill-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #f5df9e;
  box-shadow: 0 0 8px #f5df9e;
}

.obsidian-card-rim {
  padding: 1.5px;
  border-radius: 18px;
  background: linear-gradient(145deg, rgba(245, 223, 158, 0.65), rgba(56, 189, 248, 0.28), rgba(201, 166, 97, 0.55));
  box-shadow: 0 24px 56px rgba(0, 0, 0, 0.48);
}

.obsidian-card {
  position: relative;
  border-radius: 16.5px;
  padding: 24px 22px 18px;
  background:
    radial-gradient(ellipse at 50% 0%, rgba(56, 189, 248, 0.12), transparent 55%),
    linear-gradient(165deg, rgba(10, 30, 60, 0.95), rgba(5, 16, 34, 0.98));
  overflow: hidden;
}

.card-sheen {
  position: absolute;
  inset: 0;
  pointer-events: none;
  background: linear-gradient(115deg, transparent 22%, rgba(245, 223, 158, 0.08) 48%, transparent 72%);
  transform: translateX(-110%);
  animation: cardSheen 8s ease-in-out infinite;
}

@keyframes cardSheen {
  0%, 58% { transform: translateX(-110%); }
  100% { transform: translateX(120%); }
}

.co {
  position: absolute;
  width: 14px;
  height: 14px;
  border: 1.6px solid rgba(245, 223, 158, 0.58);
  pointer-events: none;
}
.co.tl { top: 10px; left: 10px; border-right: none; border-bottom: none; }
.co.tr { top: 10px; right: 10px; border-left: none; border-bottom: none; }
.co.bl { bottom: 10px; left: 10px; border-right: none; border-top: none; }
.co.br { bottom: 10px; right: 10px; border-left: none; border-top: none; }

.card-head {
  position: relative;
  z-index: 1;
}

.card-head h2 {
  margin: 0 0 4px;
  font-size: 18px;
  color: #f8fbff;
}

.card-head p {
  margin: 0 0 18px;
  font-size: 12.5px;
  color: rgba(186, 210, 238, 0.8);
}

.login-form {
  position: relative;
  z-index: 1;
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

.input-wrap {
  position: relative;
}

.f-ico {
  position: absolute;
  left: 12px;
  top: 50%;
  transform: translateY(-50%);
  width: 17px;
  height: 17px;
  color: rgba(245, 223, 158, 0.72);
  pointer-events: none;
}

.input-wrap input,
.input-wrap select {
  width: 100%;
  height: 44px;
  border-radius: 9px;
  border: 1px solid rgba(148, 197, 255, 0.28);
  background: rgba(3, 14, 30, 0.78);
  color: #f8fbff;
  padding: 0 13px 0 38px;
  font-size: 14px;
  outline: none;
  box-sizing: border-box;
}

.input-wrap select {
  padding-left: 13px;
}

.input-wrap input:focus,
.input-wrap select:focus {
  border-color: rgba(245, 223, 158, 0.78);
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
  margin-top: 4px;
}

.trust-strip {
  position: relative;
  z-index: 1;
  margin-top: 15px;
  padding-top: 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  display: flex;
  justify-content: center;
  gap: 18px;
  flex-wrap: wrap;
  font-size: 11.5px;
  color: rgba(186, 230, 253, 0.8);
}

.trust-strip span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.trust-strip svg {
  width: 14px;
  height: 14px;
  color: #f5df9e;
}

.switch-row {
  position: relative;
  z-index: 1;
  margin-top: 12px;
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

.switch-link.gold {
  color: #f5df9e;
}
</style>
