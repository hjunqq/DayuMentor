<template>
  <StarlightWaterBg />
  <!-- 正式场常驻微光金青星尘画布 -->
  <canvas v-show="isFormal" ref="ambientCanvas" class="ambient-dust-layer" aria-hidden="true"></canvas>
  <!-- 全屏轻量原生金箔星尘礼花庆贺画布 -->
  <canvas ref="confettiCanvas" class="confetti-layer" aria-hidden="true"></canvas>

  <div class="luxury-mobile-shell" :class="{ 'formal-shell': isFormal }">
    <header class="luxury-topbar">
      <button class="glass-pill-btn" @click="router.push('/home')">返回首页</button>
      <span class="nav-title">{{ detail?.direction?.direction_name || '' }}方向 · 启封抽签</span>
      <span style="width: 68px"></span>
    </header>

    <main v-if="detail" class="draw-body">
      <div class="progress-bar-row">
        <div class="p-pill">
          <span>本方向进度</span>
          <strong class="tabular-nums">{{ detail.direction.completed_count }} / {{ detail.direction.required_count }}</strong>
        </div>
        <span v-if="detail.student.is_simulated" class="sim-badge-dark">模拟数据</span>
        <span v-else-if="detail.activity.is_demo" class="sim-badge-dark">预演测试</span>
        <span v-else class="formal-live-pill">正式抽签</span>
      </div>

      <!-- ============== 正式版四幕式「鎏金破封 · 星河聘书」主舞台 (is_demo === false) ============== -->
      <section
        v-if="isFormal"
        ref="formalStageRef"
        class="ceremony-stage"
        :class="`stage-${formalStageClass}`"
        @mousemove="onTiltMove"
        @mouseleave="onTiltReset"
      >
        <div class="stage-aura" aria-hidden="true"></div>
        <svg class="astrolabe-ring" viewBox="0 0 320 320" aria-hidden="true">
          <defs>
            <linearGradient id="formalGoldRing" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stop-color="#f5df9e" stop-opacity="0.95" />
              <stop offset="50%" stop-color="#38bdf8" stop-opacity="0.55" />
              <stop offset="100%" stop-color="#c9a661" stop-opacity="0.9" />
            </linearGradient>
          </defs>
          <circle cx="160" cy="160" r="142" fill="none" stroke="url(#formalGoldRing)" stroke-width="1" stroke-dasharray="6 7" />
          <circle cx="160" cy="160" r="126" fill="none" stroke="rgba(240,223,168,0.36)" stroke-width="0.9" />
          <path d="M160 12 L163 24 L160 22 L157 24 Z M160 308 L163 296 L160 298 L157 296 Z M12 160 L24 157 L22 160 L24 163 Z M308 160 L296 157 L298 160 L296 163 Z" fill="#f5df9e" />
        </svg>

        <div class="shockwave ring-1" aria-hidden="true"></div>
        <div class="shockwave ring-2" aria-hidden="true"></div>

        <div class="envelope-3d" :style="tiltStyle">
          <div class="env-back-f">
            <div class="pocket-light-beam"></div>
          </div>

          <!-- 流动鎏金边框导师荣光聘书卡 -->
          <article class="glory-card-rim">
            <div class="glory-card">
              <div class="silk-sheen" aria-hidden="true"></div>
              <img src="/dayu-logo.png" alt="" class="watermark-logo" aria-hidden="true" />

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
                  <i class="pill-spark"></i>
                  {{ revealedResult?.source === 'PRE_ASSIGNED' ? '学院先行备案' : '正式席位 · 已锁定' }}
                </span>
              </div>

              <div class="card-center">
                <div class="dir-ribbon">
                  <span>{{ detail.direction.direction_name }}方向</span>
                  <template v-if="revealedResult?.mentor_sub_group">
                    <i class="rib-dot"></i>
                    <span>第 {{ revealedResult.mentor_sub_group }} 组</span>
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
                  <h2 class="mentor-hero-name" :class="{ 'is-long': isLongMentorName }">
                    {{ revealedResult?.mentor_name || '—' }}
                  </h2>
                  <svg class="branch right" viewBox="0 0 36 52" fill="none" aria-hidden="true">
                    <path d="M8 46C22 38 26 22 18 6" stroke="#c9a661" stroke-width="1.4" stroke-linecap="round" />
                    <path d="M20 36C26 34 30 30 30 24C24 24 20 28 20 36Z" fill="rgba(201,166,97,0.38)" stroke="#b58d3d" stroke-width="0.9" />
                    <path d="M23 24C29 21 31 16 29 11C23 12 21 17 23 24Z" fill="rgba(201,166,97,0.32)" stroke="#b58d3d" stroke-width="0.9" />
                    <path d="M14 41C13 35 8 31 3 31C4 37 8 41 14 41Z" fill="rgba(201,166,97,0.28)" stroke="#b58d3d" stroke-width="0.9" />
                  </svg>
                </div>

                <div class="mentor-title-badge">
                  {{ revealedResult?.mentor_title || '指导教师' }} · {{ revealedResult?.mentor_college || '—' }}
                </div>

                <div v-if="revealedResult?.mentor_email" class="reveal-contact-pill">
                  <span>联系邮箱：</span>
                  <a :href="`mailto:${primaryEmail(revealedResult.mentor_email)}`">{{ revealedResult.mentor_email }}</a>
                  <button type="button" class="rcp-copy" @click="copyEmail(revealedResult.mentor_email)">复制</button>
                </div>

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
                  <strong class="cm-val tabular-nums">
                    第 {{ revealedResult?.draw_seq || nextSeq }} / {{ detail.direction.required_count }} 次
                  </strong>
                </div>
                <div class="cm-cell">
                  <span class="cm-lbl">中签时间</span>
                  <strong class="cm-val tabular-nums">{{ formatTime(revealedResult?.drawn_at) }}</strong>
                </div>
              </div>

              <div v-if="revealedResult?.source === 'PRE_ASSIGNED'" class="pre-tip formal-tip">
                先行定向备案：{{ revealedResult?.remark || '发布前经学院审核确认并扣减名额' }}
              </div>
              <div v-else-if="revealedResult?.idempotent_replay" class="replay-tip formal-tip">
                已自动恢复本次已生成的真实抽签结果
              </div>

              <div class="seal-cert-footer">
                <div class="scf-top">
                  <span class="scf-badge">SHA-256 签池封存</span>
                  <span class="scf-note">CSPRNG 安全随机 · 唯一存证</span>
                </div>
                <div class="scf-code mono">{{ revealedResult?.ticket_code || revealedResult?.request_id || '—' }}</div>
              </div>
            </div>
          </article>

          <!-- 函封前盖 + 真实 3D 翻折盖板 + 院徽火漆金印 -->
          <div class="env-front-f">
            <div class="env-pocket-frame">
              <span class="env-c tl"></span>
              <span class="env-c tr"></span>
              <span class="env-c bl"></span>
              <span class="env-c br"></span>

              <div class="env-info">
                <div class="env-kicker">DAYU COLLEGE · OFFICIAL ENVELOPE</div>
                <div class="env-dir-name">{{ detail.direction.direction_name }}方向</div>
                <div class="env-subtitle">
                  本科生导师正式抽签函封<template v-if="detail.direction.enforce_group_mutex"> · 跨组互斥</template>
                </div>
                <div class="env-seq-pill tabular-nums">
                  待启封：第 {{ nextSeq }} / {{ detail.direction.required_count }} 次
                </div>
              </div>
            </div>

            <div class="env-flap-3d">
              <div class="flap-face flap-outer"></div>
              <div class="flap-face flap-inner"></div>
            </div>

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

      <!-- ============== 预演测试场原版 3D 皇家鎏金函封舞台 (is_demo === true) ============== -->
      <section v-else class="envelope-stage">
        <div class="stage-halo" :class="{ burst: stage === 'revealing' || stage === 'revealed' }"></div>

        <div
          class="envelope-wrap"
          :class="{
            'is-floating': stage === 'idle',
            'is-opening': stage === 'revealing',
            'is-opened': stage === 'revealed',
          }"
        >
          <div class="envelope-back"></div>

          <div class="mentor-slip" :class="{ visible: stage === 'revealing' || stage === 'revealed' }">
            <span class="corner tl"></span>
            <span class="corner tr"></span>
            <span class="corner bl"></span>
            <span class="corner br"></span>

            <div class="slip-header">
              <div class="slip-brand">
                <img src="/dayu-logo.png" alt="大禹学院" class="slip-logo" />
                <span>河海大学大禹学院</span>
              </div>
              <span class="slip-seq tabular-nums">
                {{ revealedResult?.source === 'PRE_ASSIGNED' ? '学院先行备案' : `第 ${revealedResult?.draw_seq} 次抽取` }}
              </span>
            </div>

            <div class="slip-body">
              <div class="slip-dir">{{ detail.direction.direction_name }}方向 · 指导教师</div>
              <div class="slip-name">{{ revealedResult?.mentor_name || '—' }}</div>
              <div class="slip-gold-line"></div>
            </div>

            <div class="slip-meta">
              <div class="meta-item">
                <span class="meta-lbl">职称</span>
                <span class="meta-val">
                  {{ revealedResult?.mentor_title || '—' }}<template v-if="revealedResult?.mentor_sub_group"> · 第{{ revealedResult.mentor_sub_group }}组</template>
                </span>
              </div>
              <div class="meta-item">
                <span class="meta-lbl">所属学院</span>
                <span class="meta-val">{{ revealedResult?.mentor_college || '—' }}</span>
              </div>
              <div class="meta-item">
                <span class="meta-lbl">抽签时间</span>
                <span class="meta-val tabular-nums">{{ formatTime(revealedResult?.drawn_at) }}</span>
              </div>
              <div class="meta-item">
                <span class="meta-lbl">唯一签号</span>
                <span class="meta-val mono">{{ revealedResult?.ticket_code || revealedResult?.request_id || '—' }}</span>
              </div>
            </div>

            <div v-if="revealedResult?.source === 'PRE_ASSIGNED'" class="pre-tip">
              先行定向备案：{{ revealedResult?.remark || '发布前经学院审核确认并扣减名额' }}
            </div>
            <div v-else-if="revealedResult?.idempotent_replay" class="replay-tip">
              已自动恢复本次已生成的真实抽签结果
            </div>
          </div>

          <div class="envelope-front">
            <div class="envelope-flap"></div>
            <div class="env-border">
              <span class="env-corner tl"></span>
              <span class="env-corner tr"></span>
              <span class="env-corner bl"></span>
              <span class="env-corner br"></span>

              <div class="env-seal-wrap">
                <div class="seal-ripple"></div>
                <div class="env-seal">
                  <img src="/dayu-logo.png" alt="大禹学院" class="seal-logo" />
                </div>
              </div>

              <div class="env-title">{{ detail.direction.direction_name }}方向</div>
              <div class="env-sub">本科生导师随机抽签函封</div>
              <div class="env-count tabular-nums">
                待启封：第 {{ nextSeq }} / {{ detail.direction.required_count }} 次
              </div>
            </div>
          </div>
        </div>
      </section>

      <div v-if="errorMsg" class="error-box" role="alert">{{ errorMsg }}</div>

      <!-- 主操作按钮 -->
      <div class="action-area">
        <button
          v-if="stage === 'idle' && !detail.direction.is_completed"
          class="gold-shimmer-btn primary-draw-btn"
          :disabled="drawing || detail.activity.status !== 'ACTIVE'"
          @click="startDraw"
        >
          {{
            detail.activity.status !== 'ACTIVE'
              ? '活动暂未开放抽签'
              : (isFormal ? '启封鎏金函封 · 开始正式抽签' : '开启鎏金函封 · 开始抽签')
          }}
        </button>

        <button
          v-else-if="stage === 'requesting' || stage === 'revealing'"
          class="gold-shimmer-btn primary-draw-btn"
          disabled
        >
          {{
            stage === 'requesting'
              ? (isFormal ? '正在校验签池指纹并蓄势凝光...' : '正在向服务端安全抽取...')
              : (isFormal ? '火漆破封 · 聘书正在升起...' : '正在破封揭晓导师席位...')
          }}
        </button>

        <template v-else>
          <button
            v-if="!detail.direction.is_completed"
            class="gold-shimmer-btn primary-draw-btn"
            @click="resetForNextDraw"
          >
            继续抽取本方向第 {{ detail.direction.completed_count + 1 }} 位导师
          </button>
          <button
            v-else-if="detail.next_incomplete_direction"
            class="gold-shimmer-btn primary-draw-btn"
            @click="goNextDirection"
          >
            前往「{{ detail.next_incomplete_direction.direction_name }}」方向抽签
          </button>
          <button
            v-else
            class="gold-shimmer-btn primary-draw-btn"
            @click="router.push('/result')"
          >
            查看典藏版导师分配荣誉确认书
          </button>
        </template>
      </div>

      <!-- 本方向已落定导师记录 -->
      <section v-if="detail.direction.records.length > 0" class="history-box">
        <div class="history-title">本方向已落定导师</div>
        <div v-for="r in detail.direction.records" :key="r.record_id" class="history-item">
          <div>
            <span class="hi-name">{{ r.mentor_name }}</span>
            <span class="hi-meta">{{ r.mentor_title }} · {{ r.mentor_college }}<template v-if="r.mentor_sub_group"> · 第{{ r.mentor_sub_group }}组</template></span>
            <div v-if="r.mentor_email" class="hi-contact">
              <span>联系邮箱：</span>
              <a :href="`mailto:${primaryEmail(r.mentor_email)}`" class="hi-mail-link">{{ r.mentor_email }}</a>
              <button type="button" class="hi-copy-btn" @click="copyEmail(r.mentor_email)">复制</button>
            </div>
            <div v-if="r.ticket_code" class="hi-ticket mono">签号：{{ r.ticket_code }}</div>
          </div>
          <span class="hi-time tabular-nums">
            {{ r.source === 'PRE_ASSIGNED' ? '先行备案' : `第 ${r.draw_seq} 次` }}
          </span>
        </div>
      </section>
    </main>

    <div v-else class="loading-wrap">{{ errorMsg || '正在准备抽签函封...' }}</div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StarlightWaterBg from '@/components/StarlightWaterBg.vue'
import { extractErrorMessage, studentApi } from '@/api/http'

const route = useRoute()
const router = useRouter()

const formalStageRef = ref<HTMLElement | null>(null)
const confettiCanvas = ref<HTMLCanvasElement | null>(null)
const ambientCanvas = ref<HTMLCanvasElement | null>(null)
let animFrame = 0
let ambientFrame = 0
let sealTimer: number | null = null

const detail = ref<any>(null)
const stage = ref<'idle' | 'requesting' | 'revealing' | 'revealed'>('idle')
const revealedResult = ref<any>(null)
const sealStamped = ref(false)
const drawing = ref(false)
const errorMsg = ref('')

const tiltX = ref(0)
const tiltY = ref(0)

const directionId = computed(() => Number(route.params.directionId))
const nextSeq = computed(() => (detail.value?.direction?.completed_count || 0) + 1)
const isFormal = computed(() => Boolean(detail.value && !detail.value.activity?.is_demo))
const isLongMentorName = computed(() => String(revealedResult.value?.mentor_name || '').trim().length >= 4)

const formalStageClass = computed(() => {
  if (stage.value === 'requesting') return 'charging'
  if (stage.value === 'revealing') return 'opening'
  return stage.value
})

const tiltStyle = computed(() =>
  isFormal.value && stage.value === 'revealed'
    ? { transform: `rotateX(${tiltX.value}deg) rotateY(${tiltY.value}deg)` }
    : undefined
)

function onTiltMove(e: MouseEvent) {
  if (!isFormal.value || stage.value !== 'revealed' || !formalStageRef.value) return
  const rect = formalStageRef.value.getBoundingClientRect()
  const px = (e.clientX - rect.left) / rect.width - 0.5
  const py = (e.clientY - rect.top) / rect.height - 0.5
  tiltY.value = Number((px * 9).toFixed(2))
  tiltX.value = Number((-py * 7).toFixed(2))
}

function onTiltReset() {
  tiltX.value = 0
  tiltY.value = 0
}

function clearSealTimer() {
  if (sealTimer !== null) {
    clearTimeout(sealTimer)
    sealTimer = null
  }
}

function getOrCreateIdempotencyKey(actId: number, dirId: number, seq: number): string {
  const storageKey = `dayu_idem_${actId}_${dirId}_${seq}`
  let val = sessionStorage.getItem(storageKey)
  if (!val) {
    val = `dm-${actId}-${dirId}-${seq}-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`
    sessionStorage.setItem(storageKey, val)
  }
  return val
}

function clearIdempotencyKey(actId: number, dirId: number, seq: number) {
  sessionStorage.removeItem(`dayu_idem_${actId}_${dirId}_${seq}`)
}

function formatTime(s?: string) {
  if (!s) return '—'
  return new Date(s).toLocaleString('zh-CN', {
    month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit',
  })
}

function drawStar(ctx: CanvasRenderingContext2D, r: number) {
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
      if (p.kind === 'star') drawStar(ctx, p.size)
      else if (p.kind === 'ribbon') ctx.fillRect(-p.size * 0.65, -1.8, p.size * 1.3, 3.6)
      else if (p.kind === 'orb') {
        ctx.beginPath()
        ctx.arc(0, 0, p.size * 0.45, 0, Math.PI * 2)
        ctx.fill()
      } else {
        ctx.fillRect(-p.size * 0.5, -p.size * 0.3, p.size, p.size * 0.6)
      }
      ctx.restore()
    }
    if (alive > 0 && t < 3100) animFrame = requestAnimationFrame(frame)
    else ctx.clearRect(0, 0, w, h)
  }
  cancelAnimationFrame(animFrame)
  animFrame = requestAnimationFrame(frame)
}

function launchGoldConfetti() {
  if (isFormal.value) {
    launchLuxuryConfetti()
    return
  }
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

  const colors = ['#f5df9e', '#d4af37', '#38bdf8', '#bae6fd', '#ffffff', '#e5c782']
  const particles = Array.from({ length: 85 }, () => {
    const angle = -Math.PI / 2 + (Math.random() - 0.5) * 1.45
    const speed = 6 + Math.random() * 11
    return {
      x: w * 0.5 + (Math.random() - 0.5) * 80,
      y: h * 0.42,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed - 2,
      size: 4 + Math.random() * 5,
      rot: Math.random() * Math.PI * 2,
      vrot: (Math.random() - 0.5) * 0.25,
      color: colors[Math.floor(Math.random() * colors.length)],
      alpha: 1,
      shape: Math.random() > 0.35 ? 'rect' : 'circle',
    }
  })

  const start = performance.now()
  const draw = (now: number) => {
    const elapsed = now - start
    ctx.clearRect(0, 0, w, h)
    let alive = 0
    for (const p of particles) {
      p.x += p.vx
      p.y += p.vy
      p.vy += 0.26
      p.vx *= 0.992
      p.rot += p.vrot
      p.alpha = Math.max(0, 1 - elapsed / 2400)
      if (p.alpha > 0.02 && p.y < h + 40) alive++
      ctx.save()
      ctx.globalAlpha = p.alpha
      ctx.translate(p.x, p.y)
      ctx.rotate(p.rot)
      ctx.fillStyle = p.color
      if (p.shape === 'rect') ctx.fillRect(-p.size / 2, -p.size / 3, p.size, p.size * 0.6)
      else {
        ctx.beginPath()
        ctx.arc(0, 0, p.size * 0.42, 0, Math.PI * 2)
        ctx.fill()
      }
      ctx.restore()
    }
    if (alive > 0 && elapsed < 2600) animFrame = requestAnimationFrame(draw)
    else ctx.clearRect(0, 0, w, h)
  }
  cancelAnimationFrame(animFrame)
  animFrame = requestAnimationFrame(draw)
}

function startAmbientDust() {
  const canvas = ambientCanvas.value
  if (!canvas || ambientFrame) return
  const dpr = Math.min(window.devicePixelRatio || 1, 2)
  const w = window.innerWidth
  const h = window.innerHeight
  canvas.width = w * dpr
  canvas.height = h * dpr
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)

  const specks = Array.from({ length: 40 }, (_, i) => ({
    x: Math.random() * w,
    y: Math.random() * h,
    r: 1.0 + Math.random() * 2.1,
    vy: -0.22 - Math.random() * 0.44,
    vx: (Math.random() - 0.5) * 0.24,
    phase: Math.random() * Math.PI * 2,
    gold: i % 3 !== 0,
  }))

  const tick = (now: number) => {
    ctx.clearRect(0, 0, w, h)
    if (isFormal.value) {
      const activeBoost = stage.value === 'revealed' ? 1 : 0.36
      for (const s of specks) {
        s.y += s.vy
        s.x += s.vx + Math.sin(now * 0.001 + s.phase) * 0.16
        if (s.y < -10) {
          s.y = h + 10
          s.x = Math.random() * w
        }
        const twinkle = 0.35 + 0.65 * (0.5 + 0.5 * Math.sin(now * 0.0022 + s.phase))
        ctx.globalAlpha = twinkle * 0.6 * activeBoost
        ctx.fillStyle = s.gold ? '#f5df9e' : '#7dd3fc'
        ctx.beginPath()
        ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2)
        ctx.fill()
      }
    }
    ambientFrame = requestAnimationFrame(tick)
  }
  ambientFrame = requestAnimationFrame(tick)
}

async function loadDetail(showLatestIfCompleted = true) {
  errorMsg.value = ''
  clearSealTimer()
  try {
    const { data } = await studentApi.get(`/student/me/directions/${directionId.value}`)
    detail.value = data
    if (!data.activity?.is_demo) startAmbientDust()
    if (showLatestIfCompleted && data.direction.is_completed && data.direction.records.length > 0) {
      revealedResult.value = data.direction.records[data.direction.records.length - 1]
      stage.value = 'revealed'
      sealStamped.value = true
    } else if (!data.direction.is_completed) {
      stage.value = 'idle'
      revealedResult.value = null
      sealStamped.value = false
    }
  } catch (err) {
    errorMsg.value = extractErrorMessage(err, '加载方向信息失败')
  }
}

async function startDraw() {
  if (!detail.value || drawing.value) return
  drawing.value = true
  errorMsg.value = ''
  clearSealTimer()
  sealStamped.value = false
  onTiltReset()
  stage.value = 'requesting'
  const reqStarted = performance.now()
  const actId = Number(detail.value.activity?.id || 0)
  const dirId = directionId.value
  const seq = nextSeq.value
  const idemKey = getOrCreateIdempotencyKey(actId, dirId, seq)

  try {
    // 真实抽签完全在服务端事务内完成；动画与礼花仅用于揭晓已确定结果
    const { data } = await studentApi.post('/student/draw', {
      direction_id: dirId,
      idempotency_key: idemKey,
      expected_seq: seq,
    })
    revealedResult.value = data
    clearIdempotencyKey(actId, dirId, seq)

    // 动画播放期间并发拉取服务端最新快照，但不提前写入页面历史栏，待揭晓瞬间再同步展示
    const latestPromise = studentApi.get(`/student/me/directions/${dirId}`).catch(() => null)
    const applyRevealedDetail = (latestData: any) => {
      if (latestData) {
        detail.value = latestData
        return
      }
      if (detail.value?.direction) {
        const dObj = detail.value.direction
        const completedCnt = Number(data.direction_completed_count ?? dObj.completed_count + 1)
        const remainingCnt = Number(data.direction_remaining_count ?? Math.max(0, dObj.required_count - completedCnt))
        dObj.completed_count = completedCnt
        dObj.remaining_count = remainingCnt
        dObj.is_completed = remainingCnt <= 0
        if (Array.isArray(dObj.records) && !dObj.records.some((r: any) => r.record_id === data.record_id)) {
          dObj.records.push(data)
        }
      }
    }

    if (isFormal.value) {
      // 保障极速网络下也能呈现完整的蓄势凝光仪式感（总时长约 1.8~2.1s）
      const elapsed = performance.now() - reqStarted
      const minCharge = 420
      if (elapsed < minCharge) {
        await new Promise((resolve) => setTimeout(resolve, minCharge - elapsed))
      }
      stage.value = 'revealing'
      launchLuxuryConfetti()
      await new Promise((resolve) => setTimeout(resolve, 1080))
      const latestRes = await latestPromise
      applyRevealedDetail(latestRes?.data)
      stage.value = 'revealed'
      sealTimer = window.setTimeout(() => {
        sealStamped.value = true
      }, 420)
    } else {
      stage.value = 'revealing'
      setTimeout(() => launchGoldConfetti(), 360)
      await new Promise((resolve) => setTimeout(resolve, 1800))
      const latestRes = await latestPromise
      applyRevealedDetail(latestRes?.data)
      stage.value = 'revealed'
    }
  } catch (err: any) {
    try {
      const { data: check } = await studentApi.get(`/student/me/directions/${dirId}`)
      if (check.direction.completed_count >= seq) {
        detail.value = check
        const matched = Array.isArray(check.direction.records)
          ? check.direction.records.find((r: any) => r.draw_seq === seq)
          : null
        revealedResult.value = {
          ...(matched || check.direction.records[check.direction.records.length - 1]),
          idempotent_replay: true,
        }
        clearIdempotencyKey(actId, dirId, seq)
        stage.value = 'revealed'
        sealStamped.value = true
        drawing.value = false
        return
      }
    } catch {
      // ignore
    }
    stage.value = 'idle'
    sealStamped.value = false
    errorMsg.value = extractErrorMessage(err, '网络波动导致抽签未完成，请重试（不会重复抽取）')
  } finally {
    drawing.value = false
  }
}

function resetForNextDraw() {
  clearSealTimer()
  onTiltReset()
  revealedResult.value = null
  sealStamped.value = false
  stage.value = 'idle'
  errorMsg.value = ''
}

function primaryEmail(raw?: string): string {
  return (raw || '').split(/[;；,，\s]+/).map((s) => s.trim()).filter(Boolean)[0] || ''
}

async function copyEmail(raw: string) {
  try {
    await navigator.clipboard.writeText(raw)
    errorMsg.value = ''
  } catch {
    // ignore clipboard fallback
  }
}

function goNextDirection() {
  const next = detail.value?.next_incomplete_direction
  if (next) {
    router.push(`/draw/${next.direction_id}`)
  } else {
    router.push('/result')
  }
}

watch(directionId, () => loadDetail(true))
onMounted(() => loadDetail(true))
onBeforeUnmount(() => {
  clearSealTimer()
  cancelAnimationFrame(animFrame)
  cancelAnimationFrame(ambientFrame)
})
</script>

<style scoped>
.ambient-dust-layer {
  position: fixed;
  inset: 0;
  width: 100vw;
  height: 100vh;
  pointer-events: none;
  z-index: 1;
}

.confetti-layer {
  position: fixed;
  inset: 0;
  width: 100vw;
  height: 100vh;
  pointer-events: none;
  z-index: 95;
}

.formal-shell {
  position: relative;
  z-index: 2;
}

.nav-title {
  font-size: 14.5px;
  font-weight: 600;
  letter-spacing: 0.6px;
  color: #f8fafc;
}

.draw-body {
  padding: 16px 18px 32px;
  flex: 1;
}

.progress-bar-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
}

.p-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 5px 12px;
  border-radius: 999px;
  background: rgba(14, 165, 233, 0.16);
  border: 1px solid rgba(125, 211, 252, 0.28);
  font-size: 12px;
  color: #dbeafe;
}

.p-pill strong {
  color: var(--hhu-gold-light);
}

.formal-live-pill {
  font-size: 11px;
  font-weight: 600;
  padding: 3px 10px;
  border-radius: 999px;
  color: #f5df9e;
  background: rgba(201, 166, 97, 0.18);
  border: 1px solid rgba(240, 223, 168, 0.52);
}

/* ==================== 正式版四幕式「鎏金破封 · 星河聘书」舞台 ==================== */
.ceremony-stage {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 446px;
  margin: 8px 0 12px;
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

.astrolabe-ring {
  position: absolute;
  width: 356px;
  height: 356px;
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
  min-height: 418px;
  transform-style: preserve-3d;
  transition: transform 0.25s ease-out;
}
.stage-idle .envelope-3d {
  animation: floatEnvelope 4.8s ease-in-out infinite;
}
.stage-opening .envelope-3d,
.stage-revealed .envelope-3d {
  transform-style: flat;
}

.env-back-f {
  position: absolute;
  inset: 22px 6px 8px;
  border-radius: 14px;
  background: linear-gradient(165deg, #071b36 0%, #030e20 100%);
  border: 1px solid rgba(229, 199, 130, 0.24);
  box-shadow: 0 28px 60px rgba(0, 0, 0, 0.58);
  overflow: hidden;
  transition: opacity 0.55s ease, transform 0.65s ease;
}
.stage-opening .env-back-f,
.stage-revealed .env-back-f {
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
}
.stage-opening .pocket-light-beam {
  animation: beamShoot 1.15s ease-out forwards;
}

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
  z-index: 4;
  transition: transform 0.95s cubic-bezier(0.2, 1.05, 0.35, 1), opacity 0.55s ease, z-index 0s linear 0.42s;
  animation: rimRotate 6s linear infinite;
}
.stage-opening .glory-card-rim {
  opacity: 1;
  transform: translateY(-20px) rotateX(0deg) scale(0.96);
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
  padding: 18px 17px 14px;
  background:
    radial-gradient(circle at 50% 18%, rgba(245, 223, 158, 0.28) 0%, transparent 56%),
    linear-gradient(180deg, #fffef9 0%, #f8f2e4 100%);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  overflow: hidden;
}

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
  gap: 6px;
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
  height: 29px;
  width: auto;
  flex-shrink: 0;
}
.ch-text {
  display: flex;
  flex-direction: column;
  line-height: 1.15;
}
.ch-text strong {
  font-size: 12px;
  color: #0b2e59;
  letter-spacing: 0.5px;
  white-space: nowrap;
}
.ch-text span {
  font-size: 7.2px;
  color: #9c7938;
  letter-spacing: 0.5px;
  font-weight: 700;
  white-space: nowrap;
}

.locked-pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 8px;
  border-radius: 999px;
  font-size: 9.5px;
  font-weight: 700;
  background: linear-gradient(120deg, #0b2e59, #134680);
  color: #f5df9e;
  white-space: nowrap;
  flex-shrink: 0;
}
.pill-spark {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: #f5df9e;
  box-shadow: 0 0 8px #f5df9e;
}

.card-center {
  position: relative;
  z-index: 2;
  text-align: center;
  padding: 14px 0 10px;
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
  letter-spacing: 0.5px;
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
  gap: 6px;
  margin: 14px 0 10px;
}
.branch {
  width: 26px;
  height: 42px;
  flex-shrink: 0;
}
.mentor-hero-name {
  margin: 0;
  font-size: 36px;
  font-weight: 800;
  letter-spacing: 3.5px;
  line-height: 1.15;
  white-space: nowrap;
  background: linear-gradient(160deg, #082347 18%, #13489d 55%, #8a6421 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  filter: drop-shadow(0 2px 6px rgba(11, 46, 89, 0.15));
}
.mentor-hero-name.is-long {
  font-size: 29px;
  letter-spacing: 2px;
}

.mentor-title-badge {
  font-size: 12.5px;
  font-weight: 600;
  color: #334155;
  letter-spacing: 0.3px;
}

.vermilion-seal {
  position: absolute;
  right: -2px;
  bottom: 0;
  width: 50px;
  height: 50px;
  border-radius: 6px;
  border: 2.5px solid #b91c1c;
  padding: 2px;
  transform: rotate(-12deg) scale(2.1);
  opacity: 0;
  pointer-events: none;
  background: rgba(254, 242, 242, 0.88);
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
  padding: 10px 0 10px;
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
  font-size: 12px;
  color: #0b2e59;
  font-weight: 700;
}

.formal-tip {
  position: relative;
  z-index: 2;
  margin-bottom: 6px;
}

.seal-cert-footer {
  position: relative;
  z-index: 2;
  border-radius: 9px;
  padding: 9px 10px;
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
.scf-badge { color: #f5df9e; font-weight: 700; }
.scf-note { color: rgba(186, 230, 253, 0.82); }
.scf-code {
  font-size: 11.5px;
  font-weight: 700;
  color: #ffffff;
  letter-spacing: 1px;
  word-break: break-all;
}

.env-front-f {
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
.stage-opening .env-front-f,
.stage-revealed .env-front-f {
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

@property --rim-angle {
  syntax: '<angle>';
  inherits: false;
  initial-value: 0deg;
}
@keyframes rimRotate { to { --rim-angle: 360deg; } }
@keyframes slowSpin { to { transform: rotate(360deg); } }
@keyframes fastSpin { to { transform: rotate(360deg); } }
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

/* ==================== 预演测试场原版 3D 函封样式 ==================== */
.envelope-stage {
  position: relative;
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 20px 0 26px;
  perspective: 1100px;
}

.stage-halo {
  position: absolute;
  width: 280px;
  height: 280px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(229, 199, 130, 0.2) 0%, rgba(14, 165, 233, 0.12) 45%, transparent 72%);
  filter: blur(26px);
  transition: transform 0.9s ease, opacity 0.9s ease;
}

.stage-halo.burst {
  transform: scale(1.65);
  background: radial-gradient(circle, rgba(245, 223, 158, 0.42) 0%, rgba(56, 189, 248, 0.26) 45%, transparent 72%);
}

.envelope-wrap {
  position: relative;
  width: 100%;
  max-width: 344px;
  height: 356px;
}

.envelope-wrap.is-floating {
  animation: gentleFloat 4.6s ease-in-out infinite;
}

@keyframes gentleFloat {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-6px); }
}

.envelope-back {
  position: absolute;
  inset: 0;
  border-radius: 12px;
  background: linear-gradient(160deg, #061831 0%, #030e1f 100%);
  border: 1px solid rgba(229, 199, 130, 0.25);
  box-shadow: 0 26px 56px rgba(0, 0, 0, 0.55);
}

.mentor-slip {
  position: absolute;
  inset: 10px;
  border-radius: 10px;
  padding: 20px 18px 16px;
  background:
    radial-gradient(circle at 50% 0%, rgba(229, 199, 130, 0.16) 0%, transparent 55%),
    linear-gradient(180deg, #fffdf7 0%, #f8f5ec 100%);
  border: 2px solid #c9a661;
  box-shadow: 0 18px 40px rgba(0, 0, 0, 0.35), inset 0 0 0 4px rgba(201, 166, 97, 0.15);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  opacity: 0;
  transform: translateY(44px) rotateX(18deg) scale(0.92);
  transition: transform 0.95s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.6s ease;
  z-index: 2;
  overflow: hidden;
}

.mentor-slip.visible {
  opacity: 1;
  transform: translateY(0) rotateX(0deg) scale(1);
}

.corner {
  position: absolute;
  width: 12px;
  height: 12px;
  border: 2px solid #b58d3d;
}
.corner.tl { top: 8px; left: 8px; border-right: none; border-bottom: none; }
.corner.tr { top: 8px; right: 8px; border-left: none; border-bottom: none; }
.corner.bl { bottom: 8px; left: 8px; border-right: none; border-top: none; }
.corner.br { bottom: 8px; right: 8px; border-left: none; border-top: none; }

.slip-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 11px;
  color: #64748b;
  border-bottom: 1px solid rgba(201, 166, 97, 0.35);
  padding-bottom: 8px;
}

.slip-brand {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  color: #0b2e59;
}

.slip-logo { height: 22px; width: auto; }

.pre-tip {
  margin-top: 6px;
  font-size: 10.5px;
  color: #92400e;
  background: #fef3c7;
  text-align: center;
  padding: 4px 8px;
  border-radius: 4px;
}

.hi-ticket {
  font-size: 10px;
  color: rgba(148, 163, 184, 0.78);
  margin-top: 2px;
}

.mono { font-family: ui-monospace, SFMono-Regular, Consolas, monospace; }
.slip-seq { color: #9c7938; font-weight: 600; }
.slip-body { text-align: center; padding: 12px 0; }
.slip-dir { font-size: 12px; color: #0e6ba8; font-weight: 600; letter-spacing: 1px; }
.slip-name { margin: 10px 0 12px; font-size: 32px; font-weight: 700; color: #0b2e59; letter-spacing: 3px; line-height: 1.2; }
.slip-gold-line { width: 64px; height: 2px; margin: 0 auto; background: linear-gradient(90deg, transparent, #c9a661, transparent); }

.slip-meta {
  border-top: 1px dashed rgba(201, 166, 97, 0.5);
  padding-top: 12px;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px 8px;
}
.meta-item { display: flex; flex-direction: column; gap: 2px; }
.meta-lbl { font-size: 10.5px; color: #64748b; }
.meta-val { font-size: 13px; color: #162233; font-weight: 600; word-break: break-all; }
.meta-val.mono { font-size: 10.5px; color: #334155; }

.replay-tip {
  margin-top: 6px;
  font-size: 11px;
  color: #15803d;
  background: #eef9f2;
  text-align: center;
  padding: 4px 8px;
  border-radius: 4px;
}

.envelope-front {
  position: absolute;
  inset: 0;
  overflow: hidden;
  border-radius: 12px;
  background:
    radial-gradient(circle at 50% 25%, rgba(229, 199, 130, 0.16) 0%, transparent 55%),
    linear-gradient(168deg, #103b72 0%, #092549 60%, #061a34 100%);
  border: 1.5px solid rgba(229, 199, 130, 0.45);
  box-shadow: 0 24px 52px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.2);
  padding: 14px;
  display: flex;
  z-index: 3;
  transition: transform 0.78s cubic-bezier(0.4, 0, 0.2, 1), opacity 0.6s ease;
}

.envelope-flap {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 118px;
  background: linear-gradient(180deg, #1a5496 0%, #0f3a6d 100%);
  clip-path: polygon(0 0, 100% 0, 50% 100%);
  filter: drop-shadow(0 6px 12px rgba(2, 10, 24, 0.55));
  z-index: 3;
  pointer-events: none;
}

.env-border {
  position: relative;
  z-index: 5;
  flex: 1;
  border: 1px solid rgba(229, 199, 130, 0.34);
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #ffffff;
  text-align: center;
  padding: 50px 16px 20px;
}

.env-corner {
  position: absolute;
  width: 10px;
  height: 10px;
  border: 1.5px solid rgba(240, 223, 168, 0.7);
}
.env-corner.tl { top: 6px; left: 6px; border-right: none; border-bottom: none; }
.env-corner.tr { top: 6px; right: 6px; border-left: none; border-bottom: none; }
.env-corner.bl { bottom: 6px; left: 6px; border-right: none; border-top: none; }
.env-corner.br { bottom: 6px; right: 6px; border-left: none; border-top: none; }

.env-seal-wrap {
  position: relative;
  margin-bottom: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.seal-ripple {
  position: absolute;
  width: 78px;
  height: 78px;
  border-radius: 50%;
  border: 1.5px solid rgba(240, 223, 168, 0.5);
  animation: sealPulse 2.4s ease-out infinite;
}
@keyframes sealPulse {
  0% { transform: scale(0.9); opacity: 0.7; }
  100% { transform: scale(1.42); opacity: 0; }
}

.env-seal {
  position: relative;
  z-index: 6;
  width: 78px;
  height: 78px;
  border-radius: 50%;
  border: 2px solid #f0dfa8;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.48), inset 0 0 0 4px rgba(201, 166, 97, 0.28);
  background: radial-gradient(circle at 35% 30%, #ffffff 0%, #f5f2ea 72%, #e8dec5 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 8px;
}
.seal-logo { height: 54px; width: auto; display: block; }

.env-title {
  font-size: 25px;
  font-weight: 700;
  letter-spacing: 1.6px;
  background: linear-gradient(110deg, #ffffff 0%, #f5df9e 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.env-sub { margin-top: 8px; font-size: 13px; color: rgba(203, 213, 225, 0.82); letter-spacing: 0.5px; }
.env-count {
  margin-top: 22px;
  font-size: 12px;
  color: var(--hhu-gold-light);
  background: rgba(6, 20, 40, 0.55);
  border: 1px solid rgba(240, 223, 168, 0.42);
  padding: 5px 14px;
  border-radius: 999px;
}

.envelope-wrap.is-opening .envelope-front,
.envelope-wrap.is-opened .envelope-front {
  transform: translateY(48px) scale(0.95);
  opacity: 0;
  pointer-events: none;
}

.error-box {
  margin-bottom: 14px;
  padding: 10px 12px;
  font-size: 13px;
  color: #fecaca;
  background: rgba(185, 28, 28, 0.25);
  border: 1px solid rgba(248, 113, 113, 0.45);
  border-radius: 8px;
}

.action-area { margin-top: 8px; }
.primary-draw-btn { width: 100%; height: 50px; font-size: 15.5px; }

.history-box {
  margin-top: 22px;
  background: rgba(9, 25, 48, 0.72);
  border: 1px solid rgba(229, 199, 130, 0.26);
  border-radius: 12px;
  padding: 14px 16px;
  backdrop-filter: blur(14px);
}
.history-title { font-size: 13px; font-weight: 600; color: var(--hhu-gold-light); margin-bottom: 8px; }
.history-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 9px 0;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  gap: 8px;
}
.hi-name { font-weight: 700; color: #ffffff; margin-right: 8px; }
.hi-meta { font-size: 12px; color: rgba(203, 213, 225, 0.75); }
.hi-contact {
  margin-top: 3px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 6px;
  font-size: 11px;
  color: rgba(186, 210, 238, 0.8);
}
.hi-mail-link { color: #7dd3fc; text-decoration: none; word-break: break-all; }
.hi-copy-btn, .rcp-copy {
  border: 1px solid rgba(201, 166, 97, 0.45);
  background: rgba(201, 166, 97, 0.14);
  color: #f5df9e;
  border-radius: 4px;
  font-size: 10px;
  padding: 1px 6px;
  cursor: pointer;
}
.reveal-contact-pill {
  margin-top: 8px;
  display: inline-flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 4px 6px;
  padding: 4px 10px;
  border-radius: 999px;
  background: rgba(11, 46, 89, 0.08);
  border: 1px solid rgba(14, 107, 168, 0.25);
  color: #0b4c7a;
  font-size: 11px;
  max-width: 100%;
  word-break: break-all;
}
.reveal-contact-pill a { color: #0e6ba8; text-decoration: none; font-weight: 600; }
.reveal-contact-pill .rcp-copy { color: #0b2e59; background: rgba(201, 166, 97, 0.24); border-color: rgba(156, 121, 56, 0.4); }
.hi-time { font-size: 11.5px; color: #7dd3fc; white-space: nowrap; }
.loading-wrap { padding: 64px 16px; text-align: center; color: #cbd5e1; }
</style>
