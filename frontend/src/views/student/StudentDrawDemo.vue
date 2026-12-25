<template>
  <StarlightWaterBg />
  <!-- 常驻微光金尘层（揭晓后持续轻盈浮游） -->
  <canvas ref="ambientCanvas" class="ambient-dust-layer" aria-hidden="true"></canvas>
  <!-- 破封瞬间金箔流苏 + 六角星芒 + 青蓝光珠全屏礼花层 -->
  <canvas ref="confettiCanvas" class="confetti-layer" aria-hidden="true"></canvas>

  <div class="luxury-mobile-shell demo-shell">
    <!-- 顶部栏 -->
    <header class="luxury-topbar">
      <button class="glass-pill-btn" @click="router.push('/login')">返回入口</button>
      <span class="nav-title">{{ currentScene.dirLabel }} · 典藏揭晓 Demo</span>
      <span class="demo-tag">效果预览</span>
    </header>

    <main class="demo-body">
      <!-- 紧凑控制台：4 个脱敏场景切换 + 快捷重播 -->
      <section class="demo-ctrl">
        <div class="scene-pills">
          <button
            v-for="(sc, i) in scenes"
            :key="sc.id"
            class="scene-pill"
            :class="{ active: sceneIdx === i }"
            @click="switchScene(i)"
          >
            {{ sc.shortLabel }}
          </button>
        </div>
        <div class="ctrl-btns">
          <button class="ctrl-mini-btn" @click="replayFull">重播破封动效</button>
          <button class="ctrl-mini-btn gold" @click="jumpToRevealed">直达聘书卡</button>
        </div>
      </section>

      <!-- 四幕式「鎏金破封 · 星河聘书」主舞台 -->
      <section
        ref="stageRef"
        class="ceremony-stage"
        :class="`stage-${stage}`"
        @mousemove="onTiltMove"
        @mouseleave="onTiltReset"
      >
        <!-- 背后星河光晕与蓄势旋转星盘水纹环 -->
        <div class="stage-aura" aria-hidden="true"></div>
        <svg class="astrolabe-ring" viewBox="0 0 320 320" aria-hidden="true">
          <defs>
            <linearGradient id="demoGoldRing" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stop-color="#f5df9e" stop-opacity="0.95" />
              <stop offset="50%" stop-color="#38bdf8" stop-opacity="0.55" />
              <stop offset="100%" stop-color="#c9a661" stop-opacity="0.9" />
            </linearGradient>
          </defs>
          <circle cx="160" cy="160" r="142" fill="none" stroke="url(#demoGoldRing)" stroke-width="1" stroke-dasharray="6 7" />
          <circle cx="160" cy="160" r="126" fill="none" stroke="rgba(240,223,168,0.36)" stroke-width="0.9" />
          <path d="M160 12 L163 24 L160 22 L157 24 Z M160 308 L163 296 L160 298 L157 296 Z M12 160 L24 157 L22 160 L24 163 Z M308 160 L296 157 L298 160 L296 163 Z" fill="#f5df9e" />
        </svg>

        <!-- 火漆破封双层水波冲击环 -->
        <div class="shockwave ring-1" aria-hidden="true"></div>
        <div class="shockwave ring-2" aria-hidden="true"></div>

        <!-- 3D 函封与破匣聘书容器 -->
        <div class="envelope-3d" :style="tiltStyle">
          <!-- 函封底壳 + 破匣上升金青天光柱 -->
          <div class="env-back">
            <div class="pocket-light-beam"></div>
          </div>

          <!-- 第四幕：典藏级「流动鎏金边 · 丝绸扫光 · 落印金章」导师荣光聘书卡 -->
          <article class="glory-card-rim">
            <div class="glory-card">
              <!-- 斜向丝绸烫金流光扫掠 -->
              <div class="silk-sheen" aria-hidden="true"></div>
              <!-- 卡面浮雕大禹院徽暗纹水印 -->
              <img src="/dayu-logo.png" alt="" class="watermark-logo" aria-hidden="true" />

              <!-- 古典镂空回纹四角金花 -->
              <span class="ornament tl"></span>
              <span class="ornament tr"></span>
              <span class="ornament bl"></span>
              <span class="ornament br"></span>

              <div class="card-head">
                <div class="ch-brand">
                  <img src="/dayu-logo.png" alt="大禹学院" class="ch-logo" />
                  <div class="ch-text">
                    <strong>河海大学大禹学院</strong>
                    <span>DAYU COLLEGE · HOHAI UNIVERSITY</span>
                  </div>
                </div>
                <span class="locked-pill">
                  <i class="pill-spark"></i>正式席位 · 已锁定
                </span>
              </div>

              <div class="card-center">
                <div class="dir-ribbon">
                  <span>{{ currentScene.dirLabel }}</span>
                  <template v-if="currentScene.subGroup">
                    <i class="rib-dot"></i>
                    <span>第 {{ currentScene.subGroup }} 组</span>
                  </template>
                  <i class="rib-dot"></i>
                  <span>指导教师</span>
                </div>

                <div class="name-wreath-row">
                  <svg class="branch left" viewBox="0 0 36 52" fill="none" aria-hidden="true">
                    <path d="M28 46C14 38 10 22 18 6" stroke="#c9a661" stroke-width="1.4" stroke-linecap="round" />
                    <path d="M16 36C10 34 6 30 6 24C12 24 16 28 16 36Z" fill="rgba(201,166,97,0.38)" stroke="#b58d3d" stroke-width="0.9" />
                    <path d="M13 24C7 21 5 16 7 11C13 12 15 17 13 24Z" fill="rgba(201,166,97,0.32)" stroke="#b58d3d" stroke-width="0.9" />
                    <path d="M22 41C23 35 28 31 33 31C32 37 28 41 22 41Z" fill="rgba(201,166,97,0.28)" stroke="#b58d3d" stroke-width="0.9" />
                  </svg>
                  <h2 class="mentor-hero-name">{{ currentScene.mentorName }}</h2>
                  <svg class="branch right" viewBox="0 0 36 52" fill="none" aria-hidden="true">
                    <path d="M8 46C22 38 26 22 18 6" stroke="#c9a661" stroke-width="1.4" stroke-linecap="round" />
                    <path d="M20 36C26 34 30 30 30 24C24 24 20 28 20 36Z" fill="rgba(201,166,97,0.38)" stroke="#b58d3d" stroke-width="0.9" />
                    <path d="M23 24C29 21 31 16 29 11C23 12 21 17 23 24Z" fill="rgba(201,166,97,0.32)" stroke="#b58d3d" stroke-width="0.9" />
                    <path d="M14 41C13 35 8 31 3 31C4 37 8 41 14 41Z" fill="rgba(201,166,97,0.28)" stroke="#b58d3d" stroke-width="0.9" />
                  </svg>
                </div>

                <div class="mentor-title-badge">{{ currentScene.title }} · {{ currentScene.college }}</div>
                <div class="reveal-contact-pill">联系邮箱：{{ currentScene.email }}</div>

                <!-- 朱砂鎏金篆刻确认印鉴（1.2s 落印盖章动效） -->
                <div class="vermilion-seal" :class="{ stamped: sealStamped }">
                  <div class="seal-inner">
                    <span>席位</span>
                    <span>落定</span>
                  </div>
                </div>
              </div>

              <div class="card-meta-grid">
                <div class="cm-cell">
                  <span class="cm-lbl">抽取次序</span>
                  <strong class="cm-val tabular-nums">{{ currentScene.seqText }}</strong>
                </div>
                <div class="cm-cell">
                  <span class="cm-lbl">中签时间</span>
                  <strong class="cm-val tabular-nums">{{ drawTimeText }}</strong>
                </div>
              </div>

              <!-- 深海藏青镶金防伪存证底座 -->
              <div class="seal-cert-footer">
                <div class="scf-top">
                  <span class="scf-badge">SHA-256 签池封存</span>
                  <span class="scf-note">CSPRNG 安全随机 · 唯一存证</span>
                </div>
                <div class="scf-code mono">{{ currentScene.ticketCode }}</div>
              </div>
            </div>
          </article>

          <!-- 函封前盖 + 3D 翻折三角盖板 + 院徽火漆金印 -->
          <div class="env-front">
            <div class="env-pocket-frame">
              <span class="env-c tl"></span>
              <span class="env-c tr"></span>
              <span class="env-c bl"></span>
              <span class="env-c br"></span>

              <div class="env-info">
                <div class="env-kicker">DAYU COLLEGE · OFFICIAL ENVELOPE</div>
                <div class="env-dir-name">{{ currentScene.dirLabel }}</div>
                <div class="env-subtitle">
                  本科生导师随机抽签函封<template v-if="currentScene.subGroup"> · 跨组互斥</template>
                </div>
                <div class="env-seq-pill tabular-nums">{{ currentScene.seqText }} · 待启封</div>
              </div>
            </div>

            <!-- 顶部真实 3D 翻折三角盖板 -->
            <div class="env-flap-3d">
              <div class="flap-face flap-outer"></div>
              <div class="flap-face flap-inner"></div>
            </div>

            <!-- 中央大禹院徽呼吸火漆金印 -->
            <div class="wax-seal-anchor">
              <div class="wax-pulse p1"></div>
              <div class="wax-pulse p2"></div>
              <div class="wax-seal">
                <img src="/dayu-logo.png" alt="大禹院徽火漆印" class="wax-logo" />
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- 主操作按钮 -->
      <div class="demo-actions">
        <button
          v-if="stage === 'idle'"
          class="gold-shimmer-btn action-btn"
          @click="startCeremony"
        >
          启封鎏金函封 · 揭晓指导教师
        </button>
        <button
          v-else-if="stage === 'charging' || stage === 'opening'"
          class="gold-shimmer-btn action-btn"
          disabled
        >
          {{ stage === 'charging' ? '正在校验签池指纹并蓄势凝光...' : '火漆破封 · 聘书正在升起...' }}
        </button>
        <button
          v-else
          class="gold-shimmer-btn action-btn"
          @click="replayFull"
        >
          再看一遍破封揭晓仪式
        </button>
        <p class="demo-tip">
          说明：本页为<strong>纯前端脱敏效果演示（Demo）</strong>，导师姓名均为假名示例，不影响线上学生测试与正式签池数据。
        </p>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import StarlightWaterBg from '@/components/StarlightWaterBg.vue'

interface DemoScene {
  id: string
  shortLabel: string
  dirLabel: string
  subGroup: string
  mentorName: string
  title: string
  college: string
  email: string
  seqText: string
  ticketCode: string
}

const router = useRouter()

const scenes: DemoScene[] = [
  {
    id: 'sw',
    shortLabel: '水文',
    dirLabel: '水文方向',
    subGroup: '',
    mentorName: '林清澜',
    title: '教授 / 博导',
    college: '水文水资源学院',
    email: 'linqinglan@hhu.edu.cn',
    seqText: '第 1 / 3 次抽取',
    ticketCode: 'DM26-SW-048-A91F3C2B',
  },
  {
    id: 'ai',
    shortLabel: '人工智能',
    dirLabel: '人工智能方向',
    subGroup: '',
    mentorName: '周泽珩',
    title: '副教授',
    college: '人工智能学院',
    email: 'zhouzeheng@hhu.edu.cn',
    seqText: '第 1 / 2 次抽取',
    ticketCode: 'DM26-AI-019-7E42B8D1',
  },
  {
    id: 'tm',
    shortLabel: '土木·2组',
    dirLabel: '土木工程方向',
    subGroup: '2',
    mentorName: '纪怀澈',
    title: '教授',
    college: '土木与交通学院',
    email: 'jihuaiche@hhu.edu.cn',
    seqText: '第 2 / 3 次抽取',
    ticketCode: 'DM26-TM-027-C5D80F64',
  },
  {
    id: 'hj',
    shortLabel: '环境·1组',
    dirLabel: '环境工程方向',
    subGroup: '1',
    mentorName: '苏慕曜',
    title: '副教授',
    college: '环境学院',
    email: 'sumuyao@hhu.edu.cn',
    seqText: '第 1 / 2 次抽取',
    ticketCode: 'DM26-HJ-012-4F91E2A7',
  },
]

const sceneIdx = ref(0)
const currentScene = computed(() => scenes[sceneIdx.value])
const stage = ref<'idle' | 'charging' | 'opening' | 'revealed'>('idle')
const sealStamped = ref(false)
const drawTimeText = ref(formatNow())

const stageRef = ref<HTMLElement | null>(null)
const confettiCanvas = ref<HTMLCanvasElement | null>(null)
const ambientCanvas = ref<HTMLCanvasElement | null>(null)
const tiltX = ref(0)
const tiltY = ref(0)
const tiltStyle = computed(() =>
  stage.value === 'revealed'
    ? { transform: `rotateX(${tiltX.value}deg) rotateY(${tiltY.value}deg)` }
    : undefined
)

let timers: number[] = []
let confettiRaf = 0
let ambientRaf = 0

function formatNow() {
  return new Date().toLocaleTimeString('zh-CN', { hour12: false })
}

function clearTimers() {
  timers.forEach((t) => clearTimeout(t))
  timers = []
}

function onTiltMove(e: MouseEvent) {
  if (stage.value !== 'revealed' || !stageRef.value) return
  const rect = stageRef.value.getBoundingClientRect()
  const px = (e.clientX - rect.left) / rect.width - 0.5
  const py = (e.clientY - rect.top) / rect.height - 0.5
  tiltY.value = Number((px * 9).toFixed(2))
  tiltX.value = Number((-py * 7).toFixed(2))
}

function onTiltReset() {
  tiltX.value = 0
  tiltY.value = 0
}

function drawSixPointStar(ctx: CanvasRenderingContext2D, r: number) {
  ctx.beginPath()
  for (let i = 0; i < 8; i++) {
    const rad = (i * Math.PI) / 4
    const len = i % 2 === 0 ? r : r * 0.36
    const x = Math.cos(rad) * len
    const y = Math.sin(rad) * len
    if (i === 0) ctx.moveTo(x, y)
    else ctx.lineTo(x, y)
  }
  ctx.closePath()
  ctx.fill()
}

function launchLuxuryConfetti() {
  const canvas = confettiCanvas.value
  if (!canvas) return
  const dpr = Math.min(window.devicePixelRatio || 1, 2)
  const w = window.innerWidth
  const h = window.innerHeight
  canvas.width = w * dpr
  canvas.height = h * dpr
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)

  const goldPalette = ['#fff2c2', '#f5df9e', '#d4af37', '#c9a661', '#38bdf8', '#bae6fd', '#ffffff']
  const particles = Array.from({ length: 120 }, (_, idx) => {
    const angle = -Math.PI / 2 + (Math.random() - 0.5) * 1.9
    const speed = 5.5 + Math.random() * 12.5
    const kind = idx % 5 === 0 ? 'star' : idx % 3 === 0 ? 'ribbon' : idx % 4 === 0 ? 'orb' : 'foil'
    return {
      x: w * 0.5 + (Math.random() - 0.5) * 70,
      y: h * 0.43 + (Math.random() - 0.5) * 24,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed - 2.4,
      size: kind === 'ribbon' ? 8 + Math.random() * 7 : 4 + Math.random() * 5,
      rot: Math.random() * Math.PI * 2,
      vrot: (Math.random() - 0.5) * 0.24,
      wobble: Math.random() * Math.PI * 2,
      color: goldPalette[Math.floor(Math.random() * goldPalette.length)],
      kind,
    }
  })

  const started = performance.now()
  const frame = (now: number) => {
    const t = now - started
    ctx.clearRect(0, 0, w, h)
    let alive = 0
    for (const p of particles) {
      p.x += p.vx + Math.sin(t * 0.004 + p.wobble) * 0.65
      p.y += p.vy
      p.vy += 0.21
      p.vx *= 0.99
      p.rot += p.vrot
      const alpha = Math.max(0, 1 - t / 3000)
      if (alpha > 0.02 && p.y < h + 40) alive++
      ctx.save()
      ctx.globalAlpha = alpha
      ctx.translate(p.x, p.y)
      ctx.rotate(p.rot)
      ctx.fillStyle = p.color
      if (p.kind === 'star') {
        drawSixPointStar(ctx, p.size)
      } else if (p.kind === 'ribbon') {
        ctx.fillRect(-p.size * 0.65, -1.8, p.size * 1.3, 3.6)
      } else if (p.kind === 'orb') {
        ctx.beginPath()
        ctx.arc(0, 0, p.size * 0.45, 0, Math.PI * 2)
        ctx.fill()
      } else {
        ctx.fillRect(-p.size * 0.5, -p.size * 0.3, p.size, p.size * 0.6)
      }
      ctx.restore()
    }
    if (alive > 0 && t < 3100) {
      confettiRaf = requestAnimationFrame(frame)
    } else {
      ctx.clearRect(0, 0, w, h)
    }
  }
  cancelAnimationFrame(confettiRaf)
  confettiRaf = requestAnimationFrame(frame)
}

function startAmbientDust() {
  const canvas = ambientCanvas.value
  if (!canvas) return
  const dpr = Math.min(window.devicePixelRatio || 1, 2)
  const w = window.innerWidth
  const h = window.innerHeight
  canvas.width = w * dpr
  canvas.height = h * dpr
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)

  const specks = Array.from({ length: 42 }, (_, i) => ({
    x: Math.random() * w,
    y: Math.random() * h,
    r: 1.0 + Math.random() * 2.2,
    vy: -0.22 - Math.random() * 0.45,
    vx: (Math.random() - 0.5) * 0.25,
    phase: Math.random() * Math.PI * 2,
    gold: i % 3 !== 0,
  }))

  const tick = (now: number) => {
    ctx.clearRect(0, 0, w, h)
    const activeBoost = stage.value === 'revealed' ? 1 : 0.35
    for (const s of specks) {
      s.y += s.vy
      s.x += s.vx + Math.sin(now * 0.001 + s.phase) * 0.16
      if (s.y < -10) {
        s.y = h + 10
        s.x = Math.random() * w
      }
      const twinkle = 0.35 + 0.65 * (0.5 + 0.5 * Math.sin(now * 0.0022 + s.phase))
      ctx.globalAlpha = twinkle * 0.62 * activeBoost
      ctx.fillStyle = s.gold ? '#f5df9e' : '#7dd3fc'
      ctx.beginPath()
      ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2)
      ctx.fill()
    }
    ambientRaf = requestAnimationFrame(tick)
  }
  cancelAnimationFrame(ambientRaf)
  ambientRaf = requestAnimationFrame(tick)
}

function startCeremony() {
  if (stage.value !== 'idle') return
  clearTimers()
  sealStamped.value = false
  drawTimeText.value = formatNow()
  stage.value = 'charging'

  // 第一幕蓄势凝光 -> 第二幕火漆破封与 3D 翻盖 + 天光破匣
  timers.push(
    window.setTimeout(() => {
      stage.value = 'opening'
      launchLuxuryConfetti()
    }, 620)
  )
  // 第三幕聘书破匣升起定格 -> 第四幕朱砂鎏金印鉴落印
  timers.push(
    window.setTimeout(() => {
      stage.value = 'revealed'
    }, 1520)
  )
  timers.push(
    window.setTimeout(() => {
      sealStamped.value = true
    }, 2050)
  )
}

function replayFull() {
  clearTimers()
  onTiltReset()
  sealStamped.value = false
  stage.value = 'idle'
  timers.push(window.setTimeout(() => startCeremony(), 220))
}

function jumpToRevealed() {
  clearTimers()
  drawTimeText.value = formatNow()
  stage.value = 'revealed'
  sealStamped.value = true
}

function switchScene(idx: number) {
  sceneIdx.value = idx
  replayFull()
}

onMounted(() => {
  startAmbientDust()
})

onBeforeUnmount(() => {
  clearTimers()
  cancelAnimationFrame(confettiRaf)
  cancelAnimationFrame(ambientRaf)
})
</script>

<style scoped>
.ambient-dust-layer,
.confetti-layer {
  position: fixed;
  inset: 0;
  width: 100vw;
  height: 100vh;
  pointer-events: none;
}
.ambient-dust-layer { z-index: 1; }
.confetti-layer { z-index: 95; }

.demo-shell {
  position: relative;
  z-index: 2;
}

.nav-title {
  font-size: 13.5px;
  font-weight: 600;
  color: #f8fafc;
}

.demo-tag {
  font-size: 10.5px;
  padding: 2px 8px;
  border-radius: 999px;
  background: rgba(229, 199, 130, 0.2);
  border: 1px solid rgba(240, 223, 168, 0.55);
  color: #f5df9e;
}

.demo-body {
  padding: 12px 16px 26px;
  flex: 1;
  display: flex;
  flex-direction: column;
}

/* 顶部紧凑 Demo 控制台 */
.demo-ctrl {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 10px 12px;
  border-radius: 12px;
  background: rgba(7, 22, 46, 0.72);
  border: 1px solid rgba(229, 199, 130, 0.26);
  backdrop-filter: blur(12px);
}

.scene-pills {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 6px;
}

.scene-pill {
  padding: 5px 4px;
  border-radius: 7px;
  border: 1px solid rgba(148, 163, 184, 0.28);
  background: rgba(255, 255, 255, 0.04);
  color: #cbd5e1;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}
.scene-pill.active {
  background: linear-gradient(120deg, #0ea5e9, #0284c7);
  border-color: #7dd3fc;
  color: #fff;
}

.ctrl-btns {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.ctrl-mini-btn {
  padding: 6px 10px;
  border-radius: 7px;
  border: 1px solid rgba(125, 211, 252, 0.36);
  background: rgba(14, 165, 233, 0.14);
  color: #e0f2fe;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}
.ctrl-mini-btn.gold {
  border-color: rgba(240, 223, 168, 0.6);
  background: rgba(201, 166, 97, 0.18);
  color: #f5df9e;
}

/* ==================== 四幕式仪式主舞台 ==================== */
.ceremony-stage {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 446px;
  margin: 10px 0 8px;
  perspective: 1250px;
}

.stage-aura {
  position: absolute;
  width: 320px;
  height: 320px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(229, 199, 130, 0.2) 0%, rgba(14, 165, 233, 0.14) 48%, transparent 72%);
  filter: blur(28px);
  transition: transform 1s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.8s ease;
}
.stage-charging .stage-aura {
  transform: scale(1.22);
  background: radial-gradient(circle, rgba(245, 223, 158, 0.42) 0%, rgba(56, 189, 248, 0.28) 48%, transparent 74%);
}
.stage-opening .stage-aura,
.stage-revealed .stage-aura {
  transform: scale(1.55);
  background: radial-gradient(circle, rgba(245, 223, 158, 0.44) 0%, rgba(56, 189, 248, 0.24) 45%, transparent 72%);
}

/* 蓄势双层旋转星盘水纹金环 */
.astrolabe-ring {
  position: absolute;
  width: 360px;
  height: 360px;
  opacity: 0.22;
  pointer-events: none;
  transition: opacity 0.6s ease, transform 1s ease;
  animation: slowSpin 38s linear infinite;
}
.stage-charging .astrolabe-ring {
  opacity: 0.92;
  animation: fastSpin 3.2s linear infinite;
}
.stage-opening .astrolabe-ring {
  opacity: 0.55;
  transform: scale(1.16);
}
.stage-revealed .astrolabe-ring {
  opacity: 0.28;
  transform: scale(1.12);
}

/* 双层破封水波冲击环 */
.shockwave {
  position: absolute;
  width: 90px;
  height: 90px;
  border-radius: 50%;
  border: 2px solid #f5df9e;
  opacity: 0;
  pointer-events: none;
  z-index: 12;
}
.stage-opening .shockwave.ring-1 {
  animation: shockExpand 1.1s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}
.stage-opening .shockwave.ring-2 {
  border-color: #38bdf8;
  animation: shockExpand 1.25s cubic-bezier(0.16, 1, 0.3, 1) 0.14s forwards;
}

.envelope-3d {
  position: relative;
  width: 100%;
  max-width: 348px;
  height: 416px;
  transform-style: preserve-3d;
  transition: transform 0.25s ease-out;
}
.stage-opening .envelope-3d,
.stage-revealed .envelope-3d {
  transform-style: flat;
}
.stage-idle .envelope-3d {
  animation: floatEnvelope 4.8s ease-in-out infinite;
}

/* 函封背衬 + 内腔天光柱 */
.env-back {
  position: absolute;
  inset: 22px 6px 8px;
  border-radius: 14px;
  background: linear-gradient(165deg, #071b36 0%, #030e20 100%);
  border: 1px solid rgba(229, 199, 130, 0.24);
  box-shadow: 0 28px 60px rgba(0, 0, 0, 0.58);
  overflow: hidden;
  transition: opacity 0.55s ease, transform 0.65s ease;
}
.stage-opening .env-back,
.stage-revealed .env-back {
  opacity: 0;
  transform: scale(0.94) translateY(18px);
}

.pocket-light-beam {
  position: absolute;
  left: 12%;
  right: 12%;
  top: -100%;
  height: 180%;
  background: linear-gradient(
    180deg,
    rgba(56, 189, 248, 0) 0%,
    rgba(245, 223, 158, 0.58) 55%,
    rgba(255, 250, 225, 0.85) 100%
  );
  filter: blur(18px);
  opacity: 0;
  transition: opacity 0.5s ease;
}
.stage-opening .pocket-light-beam {
  opacity: 1;
  animation: beamShoot 1.2s ease-out forwards;
}

/* ==================== 典藏级流动鎏金边框导师荣光聘书卡 ==================== */
.glory-card-rim {
  position: absolute;
  inset: 0;
  padding: 2.5px;
  border-radius: 16px;
  background: conic-gradient(
    from var(--rim-angle, 0deg),
    #b58d3d 0%,
    #fff2c2 18%,
    #38bdf8 34%,
    #c9a661 52%,
    #fff2c2 68%,
    #0ea5e9 84%,
    #b58d3d 100%
  );
  box-shadow:
    0 24px 58px rgba(0, 0, 0, 0.55),
    0 0 34px rgba(240, 223, 168, 0.32),
    0 0 58px rgba(56, 189, 248, 0.16);
  opacity: 0;
  transform: translateY(64px) rotateX(16deg) scale(0.84);
  transition: transform 0.95s cubic-bezier(0.2, 1.05, 0.35, 1), opacity 0.55s ease;
  /* 保持在函封内腔层，通过动画升起，待前盖 0.34s 淡出退场后再自然置顶 */
  z-index: 4;
  transition: transform 0.95s cubic-bezier(0.2, 1.05, 0.35, 1), opacity 0.55s ease, z-index 0s linear 0.42s;
  animation: rimRotate 6s linear infinite;
}
.stage-opening .glory-card-rim {
  opacity: 1;
  transform: translateY(-22px) rotateX(0deg) scale(0.96);
  z-index: 10;
}
.stage-revealed .glory-card-rim {
  opacity: 1;
  transform: translateY(0) rotateX(0deg) scale(1);
  z-index: 10;
  transition-delay: 0s;
}

.glory-card {
  position: relative;
  height: 100%;
  border-radius: 13.5px;
  padding: 18px 18px 14px;
  background:
    radial-gradient(circle at 50% 18%, rgba(245, 223, 158, 0.28) 0%, transparent 56%),
    linear-gradient(180deg, #fffef9 0%, #f8f2e4 100%);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  overflow: hidden;
}

/* 斜向丝绸烫金流光扫掠 */
.silk-sheen {
  position: absolute;
  top: -30%;
  left: -120%;
  width: 70%;
  height: 160%;
  background: linear-gradient(
    108deg,
    transparent 0%,
    rgba(255, 255, 255, 0.05) 35%,
    rgba(255, 248, 220, 0.65) 50%,
    rgba(186, 230, 253, 0.25) 60%,
    transparent 100%
  );
  transform: rotate(12deg);
  pointer-events: none;
}
.stage-revealed .silk-sheen {
  animation: cardSheen 4.4s ease-in-out infinite 0.5s;
}

/* 浮雕院徽暗纹 */
.watermark-logo {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -48%);
  height: 196px;
  width: auto;
  opacity: 0.055;
  pointer-events: none;
}

.ornament {
  position: absolute;
  width: 15px;
  height: 15px;
  border: 2px solid #b58d3d;
}
.ornament.tl { top: 8px; left: 8px; border-right: none; border-bottom: none; }
.ornament.tr { top: 8px; right: 8px; border-left: none; border-bottom: none; }
.ornament.bl { bottom: 8px; left: 8px; border-right: none; border-top: none; }
.ornament.br { bottom: 8px; right: 8px; border-left: none; border-top: none; }

.card-head {
  position: relative;
  z-index: 2;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  padding-bottom: 10px;
  border-bottom: 1px solid rgba(201, 166, 97, 0.42);
}

.ch-brand {
  display: flex;
  align-items: center;
  gap: 7px;
  min-width: 0;
}
.ch-logo {
  height: 30px;
  width: auto;
  flex-shrink: 0;
}
.ch-text {
  display: flex;
  flex-direction: column;
  line-height: 1.15;
}
.ch-text strong {
  font-size: 12.5px;
  color: #0b2e59;
  letter-spacing: 0.6px;
}
.ch-text span {
  font-size: 7.5px;
  color: #9c7938;
  letter-spacing: 0.7px;
  font-weight: 700;
}

.locked-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 10px;
  font-weight: 700;
  background: linear-gradient(120deg, #0b2e59, #134680);
  color: #f5df9e;
  white-space: nowrap;
}
.pill-spark {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #f5df9e;
  box-shadow: 0 0 8px #f5df9e;
}

.card-center {
  position: relative;
  z-index: 2;
  text-align: center;
  padding: 16px 0 12px;
}

.dir-ribbon {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 12px;
  border-radius: 999px;
  background: rgba(14, 107, 168, 0.1);
  border: 1px solid rgba(14, 107, 168, 0.25);
  color: #0b4a7a;
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: 0.6px;
}
.rib-dot {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: #c9a661;
}

.name-wreath-row {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin: 14px 0 10px;
}
.branch {
  width: 28px;
  height: 44px;
  flex-shrink: 0;
}
.mentor-hero-name {
  margin: 0;
  font-size: 38px;
  font-weight: 800;
  letter-spacing: 4px;
  line-height: 1.15;
  background: linear-gradient(160deg, #082347 18%, #13489d 55%, #8a6421 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  filter: drop-shadow(0 2px 6px rgba(11, 46, 89, 0.15));
}

.mentor-title-badge {
  font-size: 13px;
  font-weight: 600;
  color: #334155;
  letter-spacing: 0.4px;
}

/* 朱砂鎏金篆刻落印印鉴 */
.vermilion-seal {
  position: absolute;
  right: -2px;
  bottom: 0;
  width: 52px;
  height: 52px;
  border-radius: 6px;
  border: 2.5px solid #b91c1c;
  padding: 2px;
  transform: rotate(-12deg) scale(2.1);
  opacity: 0;
  pointer-events: none;
  background: rgba(254, 242, 242, 0.85);
}
.vermilion-seal.stamped {
  animation: stampDown 0.42s cubic-bezier(0.22, 1.25, 0.36, 1) forwards;
}
.seal-inner {
  width: 100%;
  height: 100%;
  border: 1px solid #b91c1c;
  border-radius: 3px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #b91c1c;
  font-size: 12px;
  font-weight: 800;
  line-height: 1.1;
  letter-spacing: 1px;
}

.card-meta-grid {
  position: relative;
  z-index: 2;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  padding: 10px 0 11px;
  border-top: 1px dashed rgba(201, 166, 97, 0.55);
}
.cm-cell {
  display: flex;
  flex-direction: column;
  gap: 2px;
  text-align: center;
}
.cm-lbl {
  font-size: 10.5px;
  color: #64748b;
}
.cm-val {
  font-size: 12.5px;
  color: #0b2e59;
  font-weight: 700;
}

/* 深海藏青镶金防伪存证底座 */
.seal-cert-footer {
  position: relative;
  z-index: 2;
  border-radius: 9px;
  padding: 9px 12px;
  background: linear-gradient(125deg, #071e3d 0%, #0d3260 100%);
  border: 1px solid rgba(229, 199, 130, 0.48);
  text-align: center;
}
.scf-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 9.5px;
  margin-bottom: 4px;
}
.scf-badge {
  color: #f5df9e;
  font-weight: 700;
}
.scf-note {
  color: rgba(186, 230, 253, 0.82);
}
.scf-code {
  font-size: 12px;
  font-weight: 700;
  color: #ffffff;
  letter-spacing: 1.4px;
}
.mono {
  font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
}

/* ==================== 函封前盖与真实 3D 翻折盖板 ==================== */
.env-front {
  position: absolute;
  inset: 22px 6px 8px;
  border-radius: 14px;
  background:
    radial-gradient(circle at 50% 30%, rgba(229, 199, 130, 0.16) 0%, transparent 56%),
    linear-gradient(168deg, #103b72 0%, #092549 58%, #05162d 100%);
  border: 1.5px solid rgba(229, 199, 130, 0.5);
  box-shadow: 0 26px 56px rgba(0, 0, 0, 0.56), inset 0 1px 0 rgba(255, 255, 255, 0.2);
  padding: 12px;
  display: flex;
  z-index: 6;
  transform-style: preserve-3d;
  transition: transform 0.65s cubic-bezier(0.4, 0, 0.2, 1), opacity 0.45s ease;
}
.stage-opening .env-front,
.stage-revealed .env-front {
  transform: translateY(72px) scale(0.9);
  opacity: 0;
  pointer-events: none;
  z-index: 2;
  transition-delay: 0.28s;
}

.env-pocket-frame {
  position: relative;
  flex: 1;
  border: 1px solid rgba(229, 199, 130, 0.36);
  border-radius: 9px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: flex-end;
  padding: 18px 16px 36px;
  text-align: center;
}

.env-c {
  position: absolute;
  width: 11px;
  height: 11px;
  border: 1.5px solid rgba(240, 223, 168, 0.75);
}
.env-c.tl { top: 7px; left: 7px; border-right: none; border-bottom: none; }
.env-c.tr { top: 7px; right: 7px; border-left: none; border-bottom: none; }
.env-c.bl { bottom: 7px; left: 7px; border-right: none; border-top: none; }
.env-c.br { bottom: 7px; right: 7px; border-left: none; border-top: none; }

.env-kicker {
  font-size: 8.5px;
  letter-spacing: 1.6px;
  color: rgba(245, 223, 158, 0.8);
  font-weight: 700;
  margin-bottom: 8px;
}
.env-dir-name {
  font-size: 26px;
  font-weight: 700;
  letter-spacing: 2px;
  background: linear-gradient(110deg, #ffffff 0%, #f5df9e 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.env-subtitle {
  margin-top: 6px;
  font-size: 12.5px;
  color: rgba(203, 213, 225, 0.82);
}
.env-seq-pill {
  margin-top: 18px;
  font-size: 11.5px;
  color: #f5df9e;
  padding: 4px 14px;
  border-radius: 999px;
  background: rgba(4, 15, 32, 0.62);
  border: 1px solid rgba(240, 223, 168, 0.45);
}

/* 顶部三角折盖 3D 翻开 */
.env-flap-3d {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 158px;
  transform-origin: top center;
  transform-style: preserve-3d;
  transition: transform 0.68s cubic-bezier(0.32, 0.72, 0.35, 1.05);
  z-index: 7;
}
.stage-opening .env-flap-3d,
.stage-revealed .env-flap-3d {
  transform: rotateX(180deg);
}
.flap-face {
  position: absolute;
  inset: 0;
  clip-path: polygon(0 0, 100% 0, 50% 100%);
  backface-visibility: hidden;
}
.flap-outer {
  background: linear-gradient(180deg, #1b5aa0 0%, #0e386c 100%);
  filter: drop-shadow(0 8px 14px rgba(2, 10, 24, 0.52));
}
.flap-inner {
  background: linear-gradient(180deg, #d4b06a 0%, #9b7733 100%);
  transform: rotateX(180deg);
}

/* 中央大禹院徽火漆金印 */
.wax-seal-anchor {
  position: absolute;
  top: 112px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 9;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: transform 0.48s ease, opacity 0.42s ease;
}
.stage-charging .wax-seal-anchor {
  transform: translateX(-50%) scale(1.12);
}
.stage-opening .wax-seal-anchor,
.stage-revealed .wax-seal-anchor {
  transform: translateX(-50%) scale(1.65);
  opacity: 0;
}

.wax-pulse {
  position: absolute;
  width: 84px;
  height: 84px;
  border-radius: 50%;
  border: 1.5px solid rgba(245, 223, 158, 0.58);
  animation: waxPulse 2.4s ease-out infinite;
}
.wax-pulse.p2 {
  border-color: rgba(56, 189, 248, 0.48);
  animation-delay: 1.2s;
}

.wax-seal {
  position: relative;
  width: 84px;
  height: 84px;
  border-radius: 50%;
  border: 2.5px solid #f5df9e;
  background: radial-gradient(circle at 35% 28%, #ffffff 0%, #faf5e8 68%, #e6d5ad 100%);
  box-shadow:
    0 10px 26px rgba(0, 0, 0, 0.5),
    0 0 22px rgba(245, 223, 158, 0.32),
    inset 0 0 0 4px rgba(201, 166, 97, 0.32);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 8px;
}
.wax-logo {
  height: 58px;
  width: auto;
  display: block;
}

/* 底部按钮与提示 */
.demo-actions {
  margin-top: 8px;
}
.action-btn {
  width: 100%;
  height: 50px;
  font-size: 15.5px;
}
.demo-tip {
  margin: 12px 2px 0;
  text-align: center;
  font-size: 11.5px;
  color: rgba(203, 213, 225, 0.72);
  line-height: 1.6;
}
.demo-tip strong {
  color: #f5df9e;
}

@property --rim-angle {
  syntax: '<angle>';
  inherits: false;
  initial-value: 0deg;
}

@keyframes rimRotate {
  to { --rim-angle: 360deg; }
}
@keyframes slowSpin {
  to { transform: rotate(360deg); }
}
@keyframes fastSpin {
  to { transform: rotate(360deg); }
}
@keyframes floatEnvelope {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-7px); }
}
@keyframes waxPulse {
  0% { transform: scale(0.92); opacity: 0.78; }
  100% { transform: scale(1.62); opacity: 0; }
}
@keyframes shockExpand {
  0% { transform: scale(0.8); opacity: 0.95; }
  100% { transform: scale(4.2); opacity: 0; }
}
@keyframes beamShoot {
  0% { transform: translateY(40%); opacity: 0; }
  40% { opacity: 1; }
  100% { transform: translateY(-30%); opacity: 0; }
}
@keyframes cardSheen {
  0%, 60% { left: -120%; opacity: 0; }
  70% { opacity: 1; }
  92%, 100% { left: 160%; opacity: 0; }
}
@keyframes stampDown {
  0% { transform: rotate(-20deg) scale(2.4); opacity: 0; }
  70% { transform: rotate(-11deg) scale(0.94); opacity: 1; }
  100% { transform: rotate(-12deg) scale(1); opacity: 0.92; }
}
.reveal-contact-pill {
  margin-top: 8px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 4px 10px;
  border-radius: 999px;
  background: rgba(11, 46, 89, 0.08);
  border: 1px solid rgba(14, 107, 168, 0.25);
  color: #0b4c7a;
  font-size: 11px;
  word-break: break-all;
}
</style>
