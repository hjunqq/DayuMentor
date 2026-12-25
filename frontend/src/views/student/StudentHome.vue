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
      <button class="glass-pill-btn" @click="onLogout">退出</button>
    </header>

    <main v-if="overview" class="home-body">
      <div class="activity-strip">
        <span class="act-name">{{ overview.activity.name }}</span>
        <span v-if="overview.student.is_simulated" class="sim-badge-dark">模拟测试账号</span>
      </div>

      <!-- 黑金流光学生礼宾卡 + 发光渐变进度环 -->
      <section class="concierge-card">
        <div class="card-foil-line"></div>
        <div class="cc-top">
          <div class="cc-info">
            <div class="cc-status-badge" :class="statusChipClass">
              <span class="badge-dot"></span>
              {{ statusChipText }}
            </div>
            <div class="cc-name">{{ overview.student.name }}</div>
            <div class="cc-no tabular-nums">学号：{{ overview.student.student_no }}</div>
            <div class="cc-major">{{ overview.student.major_full_name }}</div>
          </div>

          <!-- 发光环形完成度仪表盘 -->
          <div class="ring-wrap">
            <svg viewBox="0 0 100 100" class="progress-ring">
              <defs>
                <linearGradient id="ringGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                  <stop offset="0%" stop-color="#38bdf8" />
                  <stop offset="100%" stop-color="#f0dfa8" />
                </linearGradient>
              </defs>
              <circle cx="50" cy="50" r="41" class="ring-track" />
              <circle
                cx="50"
                cy="50"
                r="41"
                class="ring-fill"
                :stroke-dasharray="CIRCUMFERENCE"
                :stroke-dashoffset="ringOffset"
              />
            </svg>
            <div class="ring-center">
              <div class="ring-pct tabular-nums">{{ progressPct }}%</div>
              <div class="ring-lbl">完成进度</div>
            </div>
          </div>
        </div>

        <div class="cc-kpis">
          <div class="kpi-cell">
            <div class="kpi-num tabular-nums">{{ overview.summary.total_required }}</div>
            <div class="kpi-lbl">应抽总次数</div>
          </div>
          <div class="kpi-sep"></div>
          <div class="kpi-cell">
            <div class="kpi-num tabular-nums gold">{{ overview.summary.total_completed }}</div>
            <div class="kpi-lbl">已落定</div>
          </div>
          <div class="kpi-sep"></div>
          <div class="kpi-cell">
            <div class="kpi-num tabular-nums cyan">{{ overview.summary.total_remaining }}</div>
            <div class="kpi-lbl">待开启</div>
          </div>
        </div>

        <div v-if="overview.activity.end_at" class="deadline-row tabular-nums">
          截止时间：{{ formatTime(overview.activity.end_at) }}
        </div>
      </section>

      <!-- 状态横幅 -->
      <div v-if="overview.activity.status === 'PAUSED'" class="notice-bar warn">
        活动当前已暂停，请等待教务管理员恢复后再进行抽签。
      </div>
      <div v-else-if="overview.summary.all_completed" class="notice-bar ok">
        恭喜您已完成全部导师抽签任务，可随时查阅或典藏您的专属确认书。
      </div>

      <!-- 方向任务舱列表 -->
      <section class="section-block">
        <div class="section-header">
          <h2>导师抽签席位</h2>
          <span class="section-tip">各方向独立随机揭晓</span>
        </div>

        <div class="dir-list">
          <div
            v-for="dir in overview.directions"
            :key="dir.direction_id"
            class="dir-card"
            :class="{ 'is-done': dir.is_completed }"
          >
            <div class="dir-accent"></div>
            <div class="dir-icon-box" :class="{ done: dir.is_completed }">
              <!-- 按方向渲染专属精致线性矢量图标 -->
              <svg v-if="dir.direction_name.includes('水文')" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
                <path d="M3 10c2.5-2.5 5-2.5 7.5 0s5 2.5 7.5 0 2.5-1.5 3-2" stroke-linecap="round" />
                <path d="M3 15c2.5-2.5 5-2.5 7.5 0s5 2.5 7.5 0 2.5-1.5 3-2" stroke-linecap="round" />
                <path d="M12 3l2.2 3.1a2.5 2.5 0 1 1-4.4 0L12 3z" />
              </svg>
              <svg v-else-if="dir.direction_name.includes('水电')" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
                <path d="M13 2L5 14h6l-1 8 8-12h-6l1-8z" stroke-linejoin="round" />
              </svg>
              <svg v-else-if="dir.direction_name.includes('港航')" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
                <circle cx="12" cy="5" r="2.2" />
                <path d="M12 7.2V21M7 11h10M5 14a7 7 0 0 0 14 0" stroke-linecap="round" />
              </svg>
              <svg v-else-if="dir.direction_name.includes('智能')" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
                <circle cx="12" cy="12" r="3" />
                <circle cx="5" cy="7" r="1.6" />
                <circle cx="19" cy="7" r="1.6" />
                <circle cx="5" cy="17" r="1.6" />
                <circle cx="19" cy="17" r="1.6" />
                <path d="M6.4 8l3.2 2.2M17.6 8l-3.2 2.2M6.4 16l3.2-2.2M17.6 16l-3.2-2.2" />
              </svg>
              <svg v-else-if="dir.direction_name.includes('通信')" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
                <circle cx="12" cy="14" r="2" />
                <path d="M8.5 10.5a5 5 0 0 1 7 0M5.5 7.5a9.2 9.2 0 0 1 13 0M12 16v5" stroke-linecap="round" />
              </svg>
              <svg v-else-if="dir.direction_name.includes('力学')" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
                <path d="M4 18L12 5l8 13H4z" stroke-linejoin="round" />
                <path d="M12 5v13M8 12h8" stroke-linecap="round" />
              </svg>
              <svg v-else-if="dir.direction_name.includes('环境')" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
                <path d="M19 5c-7 0-12 4.2-13 11 6.8-1 13-4.6 13-11z" stroke-linejoin="round" />
                <path d="M6 16c2.5-3.2 5.6-5.6 9.5-7.2M5 19l2-3" stroke-linecap="round" />
              </svg>
              <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
                <path d="M2 18h20M4 18V9l8-4 8 4v9M7 18a5 5 0 0 1 10 0" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </div>

            <div class="dir-main">
              <div class="dir-title-row">
                <span class="dir-name">{{ dir.direction_name }}方向</span>
                <span class="dir-progress tabular-nums" :class="{ completed: dir.is_completed }">
                  {{ dir.completed_count }} / {{ dir.required_count }}
                </span>
              </div>

              <div v-if="dir.records.length > 0" class="drawn-list">
                <div v-for="r in dir.records" :key="r.record_id" class="drawn-chip">
                  <span class="drawn-mentor">{{ r.mentor_name }}</span>
                  <span v-if="r.mentor_sub_group" class="grp-tag">第{{ r.mentor_sub_group }}组</span>
                  <span v-if="r.source === 'PRE_ASSIGNED'" class="pre-assign-tag">学院先行备案</span>
                  <span class="drawn-meta">{{ r.mentor_title }} · {{ r.mentor_college }}</span>
                  <div v-if="r.mentor_email || r.mentor_phone || r.mentor_office" class="drawn-contact-bar">
                    <div v-if="r.mentor_email" class="dcb-row">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" class="dcb-ico">
                        <rect x="3" y="5" width="18" height="14" rx="2" />
                        <path d="M3 7l9 6 9-6" stroke-linecap="round" stroke-linejoin="round" />
                      </svg>
                      <span class="dcb-lbl">联系邮箱：</span>
                      <a :href="`mailto:${primaryEmail(r.mentor_email)}`" class="drawn-mail-link">{{ r.mentor_email }}</a>
                      <button type="button" class="dcb-copy-btn" @click="copyText(r.mentor_email, `${r.mentor_name}老师邮箱`)">复制</button>
                    </div>
                    <div v-if="r.mentor_phone" class="dcb-row">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" class="dcb-ico">
                        <path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z" stroke-linejoin="round" />
                      </svg>
                      <span class="dcb-lbl">联系电话：</span>
                      <a :href="`tel:${r.mentor_phone}`" class="drawn-mail-link tabular-nums">{{ r.mentor_phone }}</a>
                    </div>
                    <div v-if="r.mentor_office" class="dcb-row">
                      <span class="dcb-lbl">办公地点：</span>
                      <span class="dcb-text">{{ r.mentor_office }}</span>
                    </div>
                  </div>
                </div>
              </div>
              <div v-else class="dir-placeholder">
                {{ dir.enforce_group_mutex ? `随机抽取 ${dir.required_count} 名不同专业分组指导教师` : `随机抽取 ${dir.required_count} 名指导教师（不重复）` }}
              </div>
            </div>

            <div class="dir-action">
              <button
                v-if="!dir.is_completed && overview.activity.status === 'ACTIVE'"
                class="entry-btn"
                @click="router.push(`/draw/${dir.direction_id}`)"
              >
                {{ dir.completed_count > 0 ? '继续' : '开启' }}
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2">
                  <path d="M9 6l6 6-6 6" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
              </button>
              <span v-else-if="dir.is_completed" class="done-badge">已落定</span>
              <span v-else class="paused-tag">未开放</span>
            </div>
          </div>
        </div>
      </section>

      <!-- 指导教师联系方式汇总卡片 -->
      <section v-if="assignedContacts.length > 0" class="mentor-contacts-card">
        <div class="mcc-head">
          <div>
            <h3>指导教师联系方式</h3>
            <p>可直接点击发邮件或复制邮箱，主动联系您的指导教师</p>
          </div>
          <span class="mcc-count tabular-nums">{{ assignedContacts.length }} 位</span>
        </div>
        <div class="mcc-list">
          <div v-for="r in assignedContacts" :key="r.record_id" class="mcc-item">
            <div class="mcc-main">
              <div class="mcc-top-line">
                <span class="mcc-dir">{{ r.direction_name }}</span>
                <strong class="mcc-name">{{ r.mentor_name }}</strong>
                <span class="mcc-meta">{{ r.mentor_title }} · {{ r.mentor_college }}</span>
              </div>
              <div v-if="r.mentor_email" class="mcc-mail-line">
                <span class="mcc-mail-text">{{ r.mentor_email }}</span>
              </div>
              <div v-if="r.mentor_phone || r.mentor_office" class="mcc-extra-line">
                <span v-if="r.mentor_phone">电话：{{ r.mentor_phone }}</span>
                <span v-if="r.mentor_office">{{ r.mentor_office }}</span>
              </div>
            </div>
            <div v-if="r.mentor_email" class="mcc-actions">
              <a :href="`mailto:${primaryEmail(r.mentor_email)}`" class="mcc-btn is-mail">发邮件</a>
              <button type="button" class="mcc-btn" @click="copyText(r.mentor_email, `${r.mentor_name}老师邮箱`)">复制</button>
            </div>
          </div>
        </div>
        <button type="button" class="mcc-copy-all-btn" @click="copyAllMentorContacts">
          一键复制全部指导教师联系方式
        </button>
      </section>

      <!-- 查看最终典藏确认书按钮 -->
      <div v-if="overview.summary.all_completed" class="final-cta-wrap">
        <button class="gold-shimmer-btn final-cta-btn" @click="props.demoOverview ? emit('open-result') : router.push('/result')">
          查看典藏版导师分配荣誉确认书
        </button>
      </div>

      <div v-if="toastText" class="home-toast">{{ toastText }}</div>

      <!-- 阳光抽签 · 公平公正公开透明存证卡 -->
      <section class="fairness-card">
        <div class="fc-head">
          <div>
            <div class="fc-title">阳光抽签 · 公平公正公开透明存证</div>
            <div class="fc-sub">
              CSPRNG 安全随机 · 签池前置封存 · 先行备案公开扣减
            </div>
          </div>
          <span class="fc-badge">{{ overview.activity.pool_commitment_hash ? '已封存' : '待封存' }}</span>
        </div>
        <div v-if="overview.activity.pool_commitment_hash" class="fc-hash mono">
          SHA-256 指纹：{{ overview.activity.pool_commitment_hash.slice(0, 26) }}...
        </div>
        <button class="fc-btn" @click="fairnessOpen = true">
          打开阳光公示与签池核验台账
        </button>
      </section>

      <!-- 规则说明折叠 -->
      <section class="rules-card">
        <button class="rules-toggle" @click="rulesExpanded = !rulesExpanded">
          <span>抽签规则说明</span>
          <span class="rules-arrow">{{ rulesExpanded ? '收起' : '展开' }}</span>
        </button>
        <div v-if="rulesExpanded" class="rules-content">
          <p v-for="(line, i) in ruleLines" :key="i">{{ line }}</p>
        </div>
      </section>
    </main>

    <div v-else class="loading-wrap">
      {{ errorMsg || '正在为您准备专属抽签席位...' }}
    </div>

    <FairnessPublicDrawer
      v-model="fairnessOpen"
      :slug="overview?.activity?.public_slug || ''"
      :initial-data="overview?.fairness || null"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import StarlightWaterBg from '@/components/StarlightWaterBg.vue'
import FairnessPublicDrawer from '@/components/FairnessPublicDrawer.vue'
import { extractErrorMessage, studentApi } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const props = defineProps<{
  demoOverview?: any
}>()

const emit = defineEmits<{
  (e: 'open-result'): void
  (e: 'exit-demo'): void
}>()

const router = useRouter()
const auth = useAuthStore()
const overview = ref<any>(null)
const errorMsg = ref('')
const rulesExpanded = ref(false)
const fairnessOpen = ref(false)
const toastText = ref('')

const assignedContacts = computed(() => {
  if (!overview.value?.directions) return []
  const list: any[] = []
  for (const d of overview.value.directions) {
    for (const r of d.records || []) {
      if (r.mentor_email || r.mentor_phone || r.mentor_office) {
        list.push(r)
      }
    }
  }
  return list
})

function primaryEmail(raw?: string): string {
  return (raw || '').split(/[;；,，\s]+/).map((s) => s.trim()).filter(Boolean)[0] || ''
}

function showToast(msg: string) {
  toastText.value = msg
  setTimeout(() => {
    if (toastText.value === msg) toastText.value = ''
  }, 2200)
}

async function copyText(val: string, label = '内容') {
  try {
    await navigator.clipboard.writeText(val)
    showToast(`已复制${label}`)
  } catch {
    showToast(`请手动复制：${val}`)
  }
}

function copyAllMentorContacts() {
  if (!assignedContacts.value.length) return
  const lines = [
    `【${overview.value?.activity?.name || '大禹学院导师分配'} — 我的指导教师联系方式】`,
    ...assignedContacts.value.map((r: any, idx: number) => {
      const parts = [
        `${idx + 1}. [${r.direction_name}] ${r.mentor_name}（${r.mentor_title || '指导教师'} · ${r.mentor_college || ''}）`,
        r.mentor_email ? `邮箱：${r.mentor_email}` : '',
        r.mentor_phone ? `电话：${r.mentor_phone}` : '',
        r.mentor_office ? `地点：${r.mentor_office}` : '',
      ].filter(Boolean)
      return parts.join(' | ')
    }),
  ]
  copyText(lines.join('\n'), '全部指导教师联系方式')
}

const CIRCUMFERENCE = 2 * Math.PI * 41

const progressPct = computed(() => {
  if (!overview.value || !overview.value.summary.total_required) return 0
  return Math.round((overview.value.summary.total_completed / overview.value.summary.total_required) * 100)
})

const ringOffset = computed(() => CIRCUMFERENCE * (1 - progressPct.value / 100))

const statusChipText = computed(() => {
  if (!overview.value) return ''
  if (overview.value.summary.all_completed) return '全部完成'
  if (overview.value.summary.total_completed > 0) return '抽取中'
  return '待开启'
})

const statusChipClass = computed(() => {
  if (!overview.value) return ''
  if (overview.value.summary.all_completed) return 'is-ok'
  if (overview.value.summary.total_completed > 0) return 'is-mid'
  return 'is-wait'
})

const ruleLines = computed(() => {
  const txt = overview.value?.activity?.rules_text || ''
  return txt.split('\n').map((s: string) => s.trim()).filter(Boolean)
})

function formatTime(s: string) {
  return new Date(s).toLocaleString('zh-CN', {
    year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit',
  })
}

watch(() => props.demoOverview, (v) => {
  if (v) overview.value = v
})

async function loadOverview() {
  if (props.demoOverview) {
    overview.value = props.demoOverview
    return
  }
  try {
    const { data } = await studentApi.get('/student/me/overview')
    overview.value = data
  } catch (err: any) {
    if (err?.response?.status === 401) {
      auth.setStudentToken('')
      router.replace('/login')
      return
    }
    errorMsg.value = extractErrorMessage(err, '加载失败，请刷新重试')
  }
}

function onLogout() {
  if (props.demoOverview) {
    emit('exit-demo')
    return
  }
  auth.setStudentToken('')
  router.replace('/login')
}

onMounted(loadOverview)
</script>

<style scoped>
.home-body {
  padding: 16px 16px 32px;
  flex: 1;
}

.activity-strip {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
  font-size: 12px;
  color: rgba(203, 213, 225, 0.85);
}

.act-name {
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 黑金流光礼宾卡 */
.concierge-card {
  position: relative;
  overflow: hidden;
  border-radius: 16px;
  padding: 20px 18px 16px;
  background:
    radial-gradient(circle at 88% 12%, rgba(229, 199, 130, 0.22) 0%, transparent 48%),
    radial-gradient(circle at 10% 90%, rgba(14, 165, 233, 0.26) 0%, transparent 55%),
    linear-gradient(145deg, rgba(16, 44, 84, 0.92) 0%, rgba(7, 21, 44, 0.95) 100%);
  border: 1px solid rgba(229, 199, 130, 0.4);
  box-shadow: 0 20px 44px rgba(0, 0, 0, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.16);
}

.card-foil-line {
  position: absolute;
  inset: 0;
  background: linear-gradient(115deg, transparent 30%, rgba(240, 223, 168, 0.08) 48%, transparent 62%);
  pointer-events: none;
  animation: foilSweep 7s ease-in-out infinite;
}

@keyframes foilSweep {
  0% { transform: translateX(-120%); }
  55%, 100% { transform: translateX(120%); }
}

.cc-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 14px;
  padding-bottom: 16px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.12);
}

.cc-info {
  min-width: 0;
  flex: 1;
}

.cc-status-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
  font-weight: 600;
  padding: 2px 9px;
  border-radius: 999px;
  margin-bottom: 8px;
}

.badge-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
}

.cc-status-badge.is-ok {
  color: #86efac;
  background: rgba(21, 128, 61, 0.28);
  border: 1px solid rgba(134, 239, 172, 0.45);
}

.cc-status-badge.is-mid {
  color: #7dd3fc;
  background: rgba(14, 165, 233, 0.24);
  border: 1px solid rgba(125, 211, 252, 0.42);
}

.cc-status-badge.is-wait {
  color: var(--hhu-gold-light);
  background: rgba(201, 166, 97, 0.2);
  border: 1px solid rgba(240, 223, 168, 0.35);
}

.cc-name {
  font-size: 20px;
  font-weight: 700;
  color: #ffffff;
  line-height: 1.3;
  letter-spacing: 0.4px;
}

.cc-no {
  font-size: 12px;
  color: rgba(203, 213, 225, 0.8);
  margin-top: 3px;
}

.cc-major {
  margin-top: 6px;
  font-size: 12.5px;
  color: #e0f2fe;
}

/* 环形进度仪表盘 */
.ring-wrap {
  position: relative;
  width: 84px;
  height: 84px;
  flex-shrink: 0;
}

.progress-ring {
  width: 100%;
  height: 100%;
  transform: rotate(-90deg);
}

.ring-track {
  fill: none;
  stroke: rgba(255, 255, 255, 0.12);
  stroke-width: 7;
}

.ring-fill {
  fill: none;
  stroke: url(#ringGrad);
  stroke-width: 7;
  stroke-linecap: round;
  transition: stroke-dashoffset 0.8s cubic-bezier(0.22, 1, 0.36, 1);
  filter: drop-shadow(0 0 6px rgba(56, 189, 248, 0.45));
}

.ring-center {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.ring-pct {
  font-size: 18px;
  font-weight: 700;
  color: #ffffff;
  line-height: 1.1;
}

.ring-lbl {
  font-size: 9.5px;
  color: rgba(203, 213, 225, 0.78);
  margin-top: 2px;
}

.cc-kpis {
  display: flex;
  align-items: center;
  padding-top: 14px;
}

.kpi-cell {
  flex: 1;
  text-align: center;
}

.kpi-num {
  font-size: 24px;
  font-weight: 700;
  color: #ffffff;
  line-height: 1.15;
}

.kpi-num.gold { color: var(--hhu-gold-light); }
.kpi-num.cyan { color: #7dd3fc; }

.kpi-lbl {
  font-size: 11px;
  color: rgba(203, 213, 225, 0.75);
  margin-top: 3px;
}

.kpi-sep {
  width: 1px;
  height: 28px;
  background: rgba(255, 255, 255, 0.12);
}

.deadline-row {
  margin-top: 12px;
  padding-top: 9px;
  border-top: 1px dashed rgba(229, 199, 130, 0.25);
  font-size: 11.5px;
  color: rgba(240, 223, 168, 0.85);
  text-align: center;
}

.notice-bar {
  margin-top: 14px;
  padding: 11px 14px;
  border-radius: 10px;
  font-size: 12.5px;
  backdrop-filter: blur(12px);
}

.notice-bar.warn {
  background: rgba(161, 98, 7, 0.28);
  border: 1px solid rgba(250, 204, 21, 0.4);
  color: #fef08a;
}

.notice-bar.ok {
  background: rgba(21, 128, 61, 0.28);
  border: 1px solid rgba(134, 239, 172, 0.42);
  color: #bbf7d0;
}

.section-block {
  margin-top: 22px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 12px;
}

.section-header h2 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 0.6px;
  color: #f8fafc;
}

.section-tip {
  font-size: 12px;
  color: rgba(186, 230, 253, 0.72);
}

.dir-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.dir-card {
  position: relative;
  overflow: hidden;
  border-radius: 14px;
  padding: 15px 14px 15px 14px;
  background: rgba(10, 28, 56, 0.78);
  border: 1px solid rgba(125, 211, 252, 0.22);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  display: flex;
  align-items: center;
  gap: 12px;
  box-shadow: 0 10px 26px rgba(0, 0, 0, 0.28);
  transition: transform 0.2s, border-color 0.2s;
}

.dir-card.is-done {
  background: linear-gradient(135deg, rgba(11, 38, 62, 0.85) 0%, rgba(16, 48, 56, 0.8) 100%);
  border-color: rgba(229, 199, 130, 0.45);
}

.dir-accent {
  position: absolute;
  left: 0;
  top: 12px;
  bottom: 12px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: linear-gradient(180deg, #38bdf8, #0284c7);
}

.dir-card.is-done .dir-accent {
  background: linear-gradient(180deg, #f0dfa8, #22c55e);
}

.dir-icon-box {
  width: 42px;
  height: 42px;
  border-radius: 10px;
  flex-shrink: 0;
  background: rgba(14, 165, 233, 0.16);
  border: 1px solid rgba(56, 189, 248, 0.32);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #7dd3fc;
}

.dir-icon-box.done {
  background: rgba(201, 166, 97, 0.18);
  border-color: rgba(240, 223, 168, 0.45);
  color: var(--hhu-gold-light);
}

.dir-icon-box svg {
  width: 22px;
  height: 22px;
}

.dir-main {
  flex: 1;
  min-width: 0;
}

.dir-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.dir-name {
  font-size: 15.5px;
  font-weight: 600;
  color: #f8fafc;
}

.dir-progress {
  font-size: 11px;
  color: #7dd3fc;
  background: rgba(14, 165, 233, 0.2);
  padding: 1px 7px;
  border-radius: 999px;
  font-weight: 600;
}

.dir-progress.completed {
  color: #86efac;
  background: rgba(21, 128, 61, 0.3);
}

.drawn-list {
  margin-top: 7px;
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.drawn-chip {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 6px;
}

.drawn-mentor {
  font-size: 13.5px;
  font-weight: 700;
  color: var(--hhu-gold-light);
}

.drawn-meta {
  font-size: 11.5px;
  color: rgba(203, 213, 225, 0.78);
}

.dayu-nav-logo {
  height: 30px;
  width: auto;
  flex-shrink: 0;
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

.pre-assign-tag {
  font-size: 10px;
  font-weight: 600;
  color: #fde68a;
  background: rgba(180, 130, 32, 0.28);
  border: 1px solid rgba(251, 191, 36, 0.5);
  border-radius: 4px;
  padding: 0 5px;
  line-height: 1.5;
}

.grp-tag {
  font-size: 10px;
  font-weight: 600;
  color: #7dd3fc;
  background: rgba(14, 165, 233, 0.2);
  border: 1px solid rgba(56, 189, 248, 0.4);
  border-radius: 4px;
  padding: 0 5px;
  line-height: 1.5;
}

.fairness-card {
  margin-top: 20px;
  padding: 14px 15px;
  border-radius: 13px;
  background: linear-gradient(155deg, rgba(11, 36, 68, 0.84) 0%, rgba(6, 20, 42, 0.88) 100%);
  border: 1px solid rgba(229, 199, 130, 0.36);
  box-shadow: 0 10px 26px rgba(0, 0, 0, 0.28);
}

.fc-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 8px;
}

.fc-title {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--hhu-gold-light);
}

.fc-sub {
  font-size: 11px;
  color: rgba(203, 213, 225, 0.74);
  margin-top: 2px;
}

.fc-badge {
  font-size: 10.5px;
  padding: 2px 8px;
  border-radius: 999px;
  color: #86efac;
  background: rgba(21, 128, 61, 0.28);
  border: 1px solid rgba(134, 239, 172, 0.42);
  white-space: nowrap;
}

.fc-hash {
  margin-top: 10px;
  padding: 7px 10px;
  border-radius: 8px;
  background: rgba(14, 165, 233, 0.1);
  border: 1px dashed rgba(56, 189, 248, 0.3);
  font-size: 10.5px;
  color: #bae6fd;
  word-break: break-all;
}

.fc-btn {
  margin-top: 10px;
  width: 100%;
  padding: 9px 12px;
  border-radius: 8px;
  border: 1px solid rgba(229, 199, 130, 0.48);
  background: rgba(229, 199, 130, 0.14);
  color: var(--hhu-gold-light);
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
}

.mono {
  font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
}

.dir-placeholder {
  margin-top: 4px;
  font-size: 12px;
  color: rgba(148, 163, 184, 0.85);
}

.dir-action {
  flex-shrink: 0;
}

.entry-btn {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  border: none;
  border-radius: 999px;
  padding: 9px 14px;
  background: linear-gradient(120deg, #0ea5e9 0%, #0284c7 100%);
  color: #ffffff;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  box-shadow: 0 6px 16px rgba(14, 165, 233, 0.38);
}

.entry-btn svg {
  width: 14px;
  height: 14px;
}

.done-badge {
  display: inline-block;
  font-size: 11.5px;
  font-weight: 600;
  color: #86efac;
  background: rgba(21, 128, 61, 0.28);
  border: 1px solid rgba(134, 239, 172, 0.38);
  padding: 4px 10px;
  border-radius: 999px;
}

.paused-tag {
  font-size: 12px;
  color: rgba(148, 163, 184, 0.8);
}

.final-cta-wrap {
  margin-top: 20px;
}

.final-cta-btn {
  width: 100%;
  height: 48px;
  font-size: 15px;
}

.rules-card {
  margin-top: 20px;
  border-radius: 12px;
  overflow: hidden;
  background: rgba(8, 22, 44, 0.65);
  border: 1px solid rgba(255, 255, 255, 0.12);
}

.rules-toggle {
  width: 100%;
  padding: 13px 16px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: transparent;
  border: none;
  font-size: 13px;
  font-weight: 500;
  color: #cbd5e1;
  cursor: pointer;
}

.rules-arrow {
  color: var(--hhu-gold-light);
  font-size: 12px;
}

.rules-content {
  padding: 0 16px 14px;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  font-size: 12px;
  color: rgba(203, 213, 225, 0.78);
  line-height: 1.75;
}

.rules-content p {
  margin: 8px 0 0;
}

.loading-wrap {
  padding: 64px 16px;
  text-align: center;
  color: #cbd5e1;
  font-size: 13.5px;
}
.drawn-contact-bar {
  width: 100%;
  margin-top: 6px;
  padding: 7px 9px;
  border-radius: 8px;
  background: rgba(6, 22, 46, 0.72);
  border: 1px solid rgba(56, 189, 248, 0.24);
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.dcb-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px 5px;
  font-size: 11px;
  line-height: 1.4;
}

.dcb-ico {
  width: 13px;
  height: 13px;
  flex-shrink: 0;
  color: #7dd3fc;
}

.dcb-lbl {
  color: rgba(186, 210, 238, 0.8);
  flex-shrink: 0;
}

.drawn-mail-link {
  color: #7dd3fc;
  text-decoration: none;
  word-break: break-all;
}

.dcb-text {
  color: #cbd5e1;
}

.dcb-copy-btn {
  margin-left: auto;
  border: 1px solid rgba(229, 199, 130, 0.42);
  background: rgba(201, 166, 97, 0.14);
  color: #f5df9e;
  border-radius: 4px;
  padding: 1px 7px;
  font-size: 10.5px;
  cursor: pointer;
  flex-shrink: 0;
}

.mentor-contacts-card {
  margin-top: 18px;
  padding: 14px;
  border-radius: 14px;
  background: linear-gradient(160deg, rgba(10, 32, 64, 0.9), rgba(5, 17, 36, 0.94));
  border: 1px solid rgba(229, 199, 130, 0.34);
  box-shadow: 0 12px 28px rgba(0, 0, 0, 0.28);
}

.mcc-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 8px;
  margin-bottom: 10px;
}

.mcc-head h3 {
  margin: 0 0 2px;
  font-size: 14.5px;
  color: #f5df9e;
  letter-spacing: 0.04em;
}

.mcc-head p {
  margin: 0;
  font-size: 11.5px;
  color: rgba(186, 210, 238, 0.78);
}

.mcc-count {
  padding: 2px 9px;
  border-radius: 999px;
  font-size: 11px;
  color: #061529;
  font-weight: 700;
  background: linear-gradient(90deg, #f5df9e, #38bdf8);
  flex-shrink: 0;
}

.mcc-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.mcc-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  padding: 10px 11px;
  border-radius: 10px;
  background: rgba(3, 14, 30, 0.72);
  border: 1px solid rgba(148, 197, 255, 0.18);
}

.mcc-main {
  min-width: 0;
  flex: 1;
}

.mcc-top-line {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 5px;
}

.mcc-dir {
  font-size: 10.5px;
  padding: 1px 6px;
  border-radius: 4px;
  color: #f5df9e;
  background: rgba(201, 166, 97, 0.16);
  border: 1px solid rgba(229, 199, 130, 0.3);
}

.mcc-name {
  font-size: 13.5px;
  color: #f8fbff;
}

.mcc-meta {
  font-size: 11px;
  color: rgba(186, 210, 238, 0.76);
}

.mcc-mail-line {
  margin-top: 3px;
}

.mcc-mail-text {
  font-size: 11.5px;
  color: #7dd3fc;
  word-break: break-all;
}

.mcc-extra-line {
  margin-top: 2px;
  display: flex;
  flex-wrap: wrap;
  gap: 4px 10px;
  font-size: 11px;
  color: rgba(203, 213, 225, 0.8);
}

.mcc-actions {
  display: flex;
  flex-direction: column;
  gap: 5px;
  flex-shrink: 0;
}

.mcc-btn {
  padding: 3px 9px;
  border-radius: 6px;
  border: 1px solid rgba(148, 197, 255, 0.32);
  background: rgba(255, 255, 255, 0.05);
  color: #e2e8f0;
  font-size: 11px;
  text-decoration: none;
  text-align: center;
  cursor: pointer;
  white-space: nowrap;
}

.mcc-btn.is-mail {
  border-color: rgba(229, 199, 130, 0.5);
  background: rgba(201, 166, 97, 0.18);
  color: #f5df9e;
}

.mcc-copy-all-btn {
  width: 100%;
  margin-top: 10px;
  height: 36px;
  border-radius: 8px;
  border: 1px solid rgba(56, 189, 248, 0.42);
  background: rgba(14, 107, 168, 0.22);
  color: #bae6fd;
  font-size: 12.5px;
  font-weight: 500;
  cursor: pointer;
}

.home-toast {
  position: fixed;
  left: 50%;
  bottom: 24px;
  transform: translateX(-50%);
  padding: 8px 16px;
  border-radius: 999px;
  background: rgba(7, 25, 52, 0.96);
  border: 1px solid rgba(245, 223, 158, 0.62);
  color: #f8fbff;
  font-size: 12.5px;
  box-shadow: 0 10px 26px rgba(0, 0, 0, 0.45);
  z-index: 999;
}
</style>
