<template>
  <!-- ============== 深海单屏零滚动大屏模式 ============== -->
  <div v-if="bigScreen" class="bs-shell">
    <!-- 背景沉浸动态层：极光漫游 + 焦散水光束 + 星点呼吸 + 双层丝绸水波 -->
    <div class="bs-ambient" aria-hidden="true">
      <div class="bs-aurora bs-aurora-cyan"></div>
      <div class="bs-aurora bs-aurora-gold"></div>
      <div class="bs-aurora bs-aurora-indigo"></div>
      <div class="bs-caustic-beam"></div>
      <div class="bs-stars"></div>
      <svg class="bs-waves" viewBox="0 0 1440 240" preserveAspectRatio="none">
        <defs>
          <linearGradient id="bsWaveGrad1" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.06" />
            <stop offset="50%" stop-color="#e5c782" stop-opacity="0.18" />
            <stop offset="100%" stop-color="#38bdf8" stop-opacity="0.06" />
          </linearGradient>
          <linearGradient id="bsWaveGrad2" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stop-color="#0ea5e9" stop-opacity="0.05" />
            <stop offset="50%" stop-color="#38bdf8" stop-opacity="0.22" />
            <stop offset="100%" stop-color="#0ea5e9" stop-opacity="0.05" />
          </linearGradient>
        </defs>
        <path
          class="bs-wave-back"
          d="M0,150 C240,90 480,205 720,145 C960,88 1200,202 1440,136 L1440,240 L0,240 Z"
          fill="url(#bsWaveGrad1)"
        />
        <path
          class="bs-wave-front"
          d="M0,178 C220,224 460,122 720,174 C980,226 1220,124 1440,168 L1440,240 L0,240 Z"
          fill="url(#bsWaveGrad2)"
        />
        <path
          class="bs-wave-line"
          d="M0,178 C220,224 460,122 720,174 C980,226 1220,124 1440,168"
          fill="none"
          stroke="url(#bsWaveGrad1)"
          stroke-width="1.6"
        />
      </svg>
    </div>

    <!-- 新中签舞台悬浮喜报流光横幅（脱离文档流，不挤压网格） -->
    <Transition name="bs-toast">
      <div v-if="activeToast" :key="activeToast.record_id" class="bs-celebrate-toast">
        <svg class="toast-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
          <path d="M12 2.6C12 2.6 6 9.3 6 14a6 6 0 0 0 12 0c0-4.7-6-11.4-6-11.4z" />
          <path d="M9.5 14.5a2.5 2.5 0 0 0 2.5 2.5" stroke-linecap="round" />
        </svg>
        <span class="toast-kicker">实时中签</span>
        <span class="toast-dir">{{ activeToast.direction_name }}<template v-if="activeToast.mentor_sub_group">·{{ activeToast.mentor_sub_group }}组</template></span>
        <span class="toast-stu">{{ activeToast.student_name.replace('[模拟]', '') }}</span>
        <span class="toast-verb">抽中</span>
        <strong class="toast-mt">{{ activeToast.mentor_name }}</strong>
      </div>
    </Transition>

    <div class="bs-topbar">
      <!-- 第一行：院徽 + 标题 + 核心指标胶囊 + 控制按钮 -->
      <div class="bs-row1">
        <div class="bs-brand">
          <img src="/dayu-logo.png" alt="大禹学院" class="bs-logo" />
          <div class="bs-title-wrap">
            <h1>大禹学院导师抽签实时态势大屏</h1>
            <span class="bs-live-dot-pill" :class="{ active: autoRefresh }">
              <i></i>{{ autoRefresh ? '3s 实时同步' : '已暂停' }}
            </span>
          </div>
          <span v-if="liveClockText" class="bs-clock tabular-nums">
            {{ liveClockText }}
          </span>
        </div>

        <div v-if="payload" class="bs-kpis-inline tabular-nums">
          <div class="bs-kpi"><span>参与导师</span><strong>{{ payload.summary.total_mentors }}</strong></div>
          <div class="bs-kpi cyan" :class="{ 'kpi-bump': bumpedKpis.has('drawn') }">
            <span>已被抽到</span><strong>{{ animSummary.drawn_mentors }}</strong>
          </div>
          <div v-if="showQuotaCap" class="bs-kpi gold">
            <span>名额已满</span><strong>{{ payload.summary.full_mentors }}</strong>
          </div>
          <div v-else class="bs-kpi gold" :class="{ 'kpi-bump': bumpedKpis.has('rem') }">
            <span>剩余签数</span><strong>{{ animSummary.remaining_tickets }}</strong>
          </div>
          <div class="bs-kpi muted" :class="{ 'kpi-bump': bumpedKpis.has('untouched') }">
            <span>尚未抽到</span><strong>{{ animSummary.untouched_mentors }}</strong>
          </div>
          <div class="bs-kpi prog" :class="{ 'kpi-bump': bumpedKpis.has('tickets') }">
            <span>总签进度</span>
            <strong>{{ animSummary.drawn_tickets }}/{{ payload.summary.total_tickets }}</strong>
          </div>
        </div>

        <div class="bs-actions">
          <el-switch
            v-model="autoRefresh"
            size="small"
            inline-prompt
            active-text="自动"
            inactive-text="手动"
            @change="toggleTimer"
          />
          <button class="bs-btn" @click="fetchLive(true)">刷新</button>
          <button class="bs-btn warn" @click="bigScreen = false">退出大屏</button>
        </div>
      </div>

      <!-- 第二行：方向快速切换 + 状态筛选 + 搜索 -->
      <div v-if="payload" class="bs-row2">
        <div class="bs-dir-pills">
          <button class="bs-dp" :class="{ active: selectedDir === 0 }" @click="selectedDir = 0">
            全部 <b class="tabular-nums">{{ payload.summary.drawn_mentors }}/{{ payload.summary.total_mentors }}</b>
          </button>
          <button
            v-for="d in payload.directions"
            :key="d.direction_id"
            class="bs-dp"
            :class="{ active: selectedDir === d.direction_id }"
            @click="selectedDir = d.direction_id"
          >
            {{ shortDir(d.direction_name) }} <b class="tabular-nums">{{ d.drawn_mentors }}/{{ d.total_mentors }}</b>
          </button>
        </div>

        <div class="bs-st-row">
          <button
            v-for="tab in statusTabs"
            :key="tab.value"
            class="bs-st"
            :class="{ active: statusFilter === tab.value }"
            @click="statusFilter = tab.value"
          >
            {{ tab.label }}({{ tab.count }})
          </button>
          <input
            v-model="keyword"
            class="bs-search"
            placeholder="搜导师/分组"
          />
        </div>
      </div>

      <!-- 顶栏底边内嵌液态流光进度条（绝不增加额外高度） -->
      <div v-if="payload" class="bs-liquid-bar" aria-hidden="true">
        <div class="bs-liquid-fill" :style="{ width: `${overallProgressPct}%` }">
          <span class="bs-liquid-head"></span>
        </div>
      </div>
    </div>

    <!-- 主舞台：严格 flex:1 min-height:0 零滚动 -->
    <div v-if="payload" class="bs-stage">
      <div
        class="bs-grid"
        :class="`density-${gridPlan.density}`"
        :style="{
          gridTemplateColumns: `repeat(${gridPlan.cols}, minmax(0, 1fr))`,
          gridTemplateRows: `repeat(${gridPlan.rows}, minmax(0, 1fr))`,
        }"
      >
        <div v-if="filteredMentors.length === 0" class="bs-empty">当前筛选条件下暂无导师记录</div>
        <div
          v-for="m in filteredMentors"
          :key="m.id"
          class="bs-cell"
          :class="[
            cardStatusClass(m),
            {
              'is-flash': flashingIds.has(m.id),
              'is-spotlight': spotlightIds.has(m.id),
            },
          ]"
          :style="{ '--cell-delay': `${(m.id % 11) * 0.45}s` }"
          :title="cellTooltip(m)"
        >
          <div class="bc-line1">
            <span class="bc-name">{{ m.name }}</span>
            <span class="bc-cnt tabular-nums">
              {{ showQuotaCap ? `${m.drawn_count}/${m.allocated_tickets}` : (m.drawn_count > 0 ? `${m.drawn_count}人` : '待抽') }}
            </span>
          </div>
          <div class="bc-line2">
            <span class="bc-tag">
              {{ shortDir(m.direction_name) }}<template v-if="m.sub_group">·{{ m.sub_group }}组</template>
            </span>
            <span v-if="showQuotaCap" class="bc-dots">
              <i
                v-for="idx in m.allocated_tickets"
                :key="idx"
                :class="{ filled: idx <= m.drawn_count, full: m.draw_status === 'FULL' }"
              ></i>
            </span>
            <span v-else-if="m.drawn_count > 0" class="bc-dots">
              <i v-for="idx in m.drawn_count" :key="idx" class="filled"></i>
            </span>
          </div>
          <div v-if="gridPlan.density === 'regular' || gridPlan.density === 'spacious'" class="bc-extra">
            <template v-if="m.students.length > 0">
              <span
                v-for="(st, i) in m.students.slice(0, gridPlan.density === 'spacious' ? 4 : 2)"
                :key="i"
                class="bc-stu"
                :class="{ 'is-pre': st.source === 'PRE_ASSIGNED' }"
              >
                {{ st.student_name.replace('[模拟]', '') }}<em v-if="st.source === 'PRE_ASSIGNED'">备</em>
              </span>
              <span v-if="m.students.length > (gridPlan.density === 'spacious' ? 4 : 2)" class="bc-more">
                +{{ m.students.length - (gridPlan.density === 'spacious' ? 4 : 2) }}
              </span>
            </template>
            <span v-else class="bc-wait">{{ m.title || '待抽取' }}</span>
          </div>
          <div v-if="gridPlan.density === 'spacious'" class="bc-foot">
            {{ m.college }} · {{ m.title }}
          </div>
        </div>
      </div>

      <!-- 右侧固定零滚动最新中签播报栏：置顶聚焦卡 + 无缝自动滚播流 -->
      <aside class="bs-feed">
        <div class="bf-head">
          <span class="bf-head-title">
            <span class="eq-bars" :class="{ active: autoRefresh }" aria-hidden="true">
              <i></i><i></i><i></i>
            </span>
            实时中签播报
          </span>
          <b class="tabular-nums">{{ payload.recent_draws.length }}条</b>
        </div>
        <div v-if="payload.recent_draws.length === 0" class="bf-empty">暂未产生抽签记录</div>
        <template v-else>
          <!-- 最新一笔置顶高亮聚焦卡 -->
          <Transition name="bf-flip" mode="out-in">
            <div v-if="latestDraw" :key="latestDraw.record_id" class="bf-latest">
              <div class="bfl-top">
                <span class="bfl-new">NEW</span>
                <span class="bfi-dir">{{ latestDraw.direction_name }}<template v-if="latestDraw.mentor_sub_group">·{{ latestDraw.mentor_sub_group }}组</template></span>
                <span class="bfi-time tabular-nums">{{ formatClock(latestDraw.drawn_at) }}</span>
              </div>
              <div class="bfl-body">
                <span class="bfi-stu">{{ latestDraw.student_name.replace('[模拟]', '') }}</span>
                <span class="bfi-act" :class="{ pre: latestDraw.source === 'PRE_ASSIGNED' }">
                  {{ latestDraw.source === 'PRE_ASSIGNED' ? '备案' : '抽中' }}
                </span>
                <strong class="bfl-mt">{{ latestDraw.mentor_name }}</strong>
              </div>
            </div>
          </Transition>

          <!-- 其余记录无缝自动垂直滚播（鼠标悬停自动暂停） -->
          <div class="bf-marquee-viewport">
            <div
              class="bf-marquee-track"
              :class="{ 'is-scrolling': shouldMarquee }"
            >
              <div
                v-for="(r, idx) in marqueeDraws"
                :key="`${r.record_id}-${idx}`"
                class="bf-item"
              >
                <div class="bfi-top">
                  <span class="bfi-dir">{{ r.direction_name }}<template v-if="r.mentor_sub_group">·{{ r.mentor_sub_group }}组</template></span>
                  <span class="bfi-time tabular-nums">{{ formatClock(r.drawn_at) }}</span>
                </div>
                <div class="bfi-body">
                  <span class="bfi-stu">{{ r.student_name.replace('[模拟]', '') }}</span>
                  <span class="bfi-act" :class="{ pre: r.source === 'PRE_ASSIGNED' }">
                    {{ r.source === 'PRE_ASSIGNED' ? '备案' : '抽中' }}
                  </span>
                  <strong class="bfi-mt">{{ r.mentor_name }}</strong>
                </div>
              </div>
            </div>
          </div>
        </template>
      </aside>
    </div>
    <div v-else class="bs-loading">正在同步实时态势大屏...</div>
  </div>

  <!-- ============== 普通管理后台视图 ============== -->
  <div v-else class="live-page">
    <div class="live-header">
      <div>
        <div class="live-title-row">
          <h1 class="live-title">导师实时动态监控墙</h1>
          <span class="live-pill" :class="{ active: autoRefresh }">
            <span class="pulse-dot"></span>
            {{ autoRefresh ? '实时监听中 · 3s' : '已暂停刷新' }}
          </span>
        </div>
        <div class="live-sub">
          动态呈现每位导师实时中签状态、已分配学生与最新抽签播报
          <span v-if="payload?.summary?.server_time" class="tabular-nums">
            · 更新于 {{ formatClock(payload.summary.server_time) }}
          </span>
        </div>
      </div>

      <div class="live-controls">
        <el-switch
          v-model="autoRefresh"
          inline-prompt
          active-text="自动"
          inactive-text="手动"
          @change="toggleTimer"
        />
        <el-button size="small" @click="fetchLive(true)">立即刷新</el-button>
        <el-button size="small" type="primary" @click="enterBigScreen">
          深海大屏模式（单屏全览）
        </el-button>
      </div>
    </div>

    <div v-if="payload" class="live-kpis">
      <div class="lk-card total">
        <div class="lk-label">参与导师总数</div>
        <div class="lk-num tabular-nums">{{ payload.summary.total_mentors }}</div>
        <div class="lk-meta">总签数 {{ payload.summary.total_tickets }} · 已抽 {{ payload.summary.drawn_tickets }}</div>
      </div>

      <div class="lk-card drawn">
        <div class="lk-label">已被抽到导师</div>
        <div class="lk-num tabular-nums">{{ payload.summary.drawn_mentors }}</div>
        <div class="lk-meta">
          <template v-if="showQuotaCap">
            占比 {{ pct(payload.summary.drawn_mentors, payload.summary.total_mentors) }}%
            （余签待抽 {{ payload.summary.partial_mentors }} 位）
          </template>
          <template v-else>
            占参与导师总数 {{ pct(payload.summary.drawn_mentors, payload.summary.total_mentors) }}%
          </template>
        </div>
      </div>

      <div v-if="showQuotaCap" class="lk-card full">
        <div class="lk-label">名额已满导师</div>
        <div class="lk-num tabular-nums">{{ payload.summary.full_mentors }}</div>
        <div class="lk-meta">
          已达签池上限 · 占全部 {{ pct(payload.summary.full_mentors, payload.summary.total_mentors) }}%
        </div>
      </div>
      <div v-else class="lk-card full">
        <div class="lk-label">总签池抽取进度</div>
        <div class="lk-num tabular-nums">{{ pct(payload.summary.drawn_tickets, payload.summary.total_tickets) }}%</div>
        <div class="lk-meta">
          已抽 {{ payload.summary.drawn_tickets }} / 总签 {{ payload.summary.total_tickets }} · 剩余 {{ payload.summary.remaining_tickets }} 张
        </div>
      </div>

      <div class="lk-card untouched">
        <div class="lk-label">尚未被抽到导师</div>
        <div class="lk-num tabular-nums">{{ payload.summary.untouched_mentors }}</div>
        <div class="lk-meta">
          占比 {{ pct(payload.summary.untouched_mentors, payload.summary.total_mentors) }}%
          · 剩余签池 {{ payload.summary.remaining_tickets }} 张
        </div>
      </div>
    </div>

    <div v-if="payload" class="filter-panel">
      <div class="dir-pills">
        <button class="dir-pill" :class="{ active: selectedDir === 0 }" @click="selectedDir = 0">
          全部方向
          <span class="dp-cnt tabular-nums">{{ payload.summary.drawn_mentors }}/{{ payload.summary.total_mentors }}</span>
        </button>
        <button
          v-for="d in payload.directions"
          :key="d.direction_id"
          class="dir-pill"
          :class="{ active: selectedDir === d.direction_id }"
          @click="selectedDir = d.direction_id"
        >
          {{ d.direction_name }}
          <span class="dp-cnt tabular-nums">{{ d.drawn_mentors }}/{{ d.total_mentors }}</span>
        </button>
      </div>

      <div class="status-filter-row">
        <div class="status-tabs">
          <button
            v-for="tab in statusTabs"
            :key="tab.value"
            class="st-tab"
            :class="{ active: statusFilter === tab.value }"
            @click="statusFilter = tab.value"
          >
            {{ tab.label }}
            <span class="st-num tabular-nums">({{ tab.count }})</span>
          </button>
        </div>

        <el-input
          v-model="keyword"
          placeholder="搜索导师姓名 / 编号 / 学院 / 分组"
          clearable
          size="small"
          style="width: 240px;"
        />
      </div>
    </div>

    <div v-if="payload" class="live-body">
      <section class="matrix-area">
        <div v-if="filteredMentors.length === 0" class="empty-tip">当前筛选条件下暂无导师记录</div>
        <div v-else class="mentor-grid">
          <div
            v-for="m in filteredMentors"
            :key="m.id"
            class="m-card"
            :class="[cardStatusClass(m), { 'is-flash': flashingIds.has(m.id) }]"
          >
            <div class="m-top">
              <div class="m-identity">
                <div class="m-name">
                  {{ m.name }}
                  <span v-if="m.sub_group" class="m-grp">{{ m.sub_group }}组</span>
                  <span v-if="m.is_simulated" class="m-sim">模拟</span>
                </div>
                <div class="m-sub">{{ m.direction_name }} · {{ m.title || '导师' }} · {{ m.college }}</div>
              </div>
              <span class="m-badge" :class="cardStatusClass(m)">
                {{ statusBadgeText(m) }}
              </span>
            </div>

            <div class="m-slots-row">
              <div v-if="showQuotaCap" class="slot-dots">
                <span
                  v-for="idx in m.allocated_tickets"
                  :key="idx"
                  class="slot-dot"
                  :class="{ filled: idx <= m.drawn_count, full: m.draw_status === 'FULL' }"
                ></span>
              </div>
              <div v-else class="slot-dots">
                <template v-if="m.drawn_count > 0">
                  <span v-for="idx in m.drawn_count" :key="idx" class="slot-dot filled"></span>
                </template>
                <span v-else class="waiting-text">待抽取</span>
              </div>
              <span class="slot-text tabular-nums">
                {{ showQuotaCap ? `${m.drawn_count} / ${m.allocated_tickets}` : (m.drawn_count > 0 ? `已抽中 ${m.drawn_count} 人` : '0 人') }}
              </span>
            </div>

            <div class="m-students">
              <template v-if="m.students.length > 0">
                <span
                  v-for="(st, i) in m.students"
                  :key="i"
                  class="stu-chip"
                  :class="{ 'is-pre': st.source === 'PRE_ASSIGNED' }"
                  :title="`${st.student_name} (${st.student_no}) · ${st.major_name}${st.source === 'PRE_ASSIGNED' ? ' [定向备案]' : ''}`"
                >
                  {{ st.student_name.replace('[模拟]', '') }}<em v-if="st.source === 'PRE_ASSIGNED'" class="pre-mini">备</em>
                </span>
              </template>
              <span v-else class="waiting-text">待学生抽取</span>
            </div>
          </div>
        </div>
      </section>

      <aside class="feed-panel">
        <div class="feed-head">
          <span>实时中签播报</span>
          <span class="feed-cnt tabular-nums">最新 {{ payload.recent_draws.length }} 条</span>
        </div>
        <div v-if="payload.recent_draws.length === 0" class="feed-empty">暂未产生抽签记录</div>
        <div v-else class="feed-list">
          <div v-for="r in payload.recent_draws" :key="r.record_id" class="feed-item">
            <div class="fi-top">
              <span class="fi-dir">{{ r.direction_name }}<template v-if="r.mentor_sub_group">·{{ r.mentor_sub_group }}组</template></span>
              <span class="fi-time tabular-nums">{{ formatClock(r.drawn_at) }}</span>
            </div>
            <div class="fi-body">
              <span class="fi-student">{{ r.student_name }}</span>
              <span class="fi-arrow">{{ r.source === 'PRE_ASSIGNED' ? '备案' : '抽中' }}</span>
              <strong class="fi-mentor">{{ r.mentor_name }}</strong>
              <span class="fi-title">{{ r.mentor_title }}</span>
            </div>
          </div>
        </div>
      </aside>
    </div>

    <div v-else class="loading-box">正在加载导师实时状态...</div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { adminApi, extractErrorMessage } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const payload = ref<any>(null)
const autoRefresh = ref(true)
const bigScreen = ref(false)
const revealCap = ref(false)
const selectedDir = ref(0)
const statusFilter = ref<'ALL' | 'DRAWN' | 'UNTOUCHED' | 'PARTIAL' | 'FULL'>('ALL')
const keyword = ref('')

const flashingIds = ref<Set<number>>(new Set())
const spotlightIds = ref<Set<number>>(new Set())
const bumpedKpis = ref<Set<string>>(new Set())
const serverTimeOffsetMs = ref(0)
const nowTick = ref(Date.now())
const animSummary = reactive({
  drawn_mentors: 0,
  untouched_mentors: 0,
  remaining_tickets: 0,
  drawn_tickets: 0,
})
const activeToast = ref<any>(null)
const toastQueue: any[] = []
let lastTopRecordId: number | null = null
let toastTimer: number | null = null
let clockTimer: number | null = null
let spotlightTimer: number | null = null
let rafId: number | null = null
let animInitialized = false
const lastCounts = new Map<number, number>()
let timer: number | null = null

const liveClockText = computed(() => {
  if (!payload.value) return ''
  return new Date(nowTick.value + serverTimeOffsetMs.value).toLocaleTimeString('zh-CN', { hour12: false })
})

const overallProgressPct = computed(() => {
  const s = payload.value?.summary
  if (!s || !s.total_tickets) return 0
  return Math.min(100, Number(((s.drawn_tickets * 100) / s.total_tickets).toFixed(2)))
})

const latestDraw = computed(() => payload.value?.recent_draws?.[0] || null)
const restDraws = computed(() => (payload.value?.recent_draws || []).slice(1))
const shouldMarquee = computed(() => restDraws.value.length >= 8)
const marqueeDraws = computed(() =>
  shouldMarquee.value ? [...restDraws.value, ...restDraws.value] : restDraws.value
)

function animateSummaryTo(target: any) {
  const keys = ['drawn_mentors', 'untouched_mentors', 'remaining_tickets', 'drawn_tickets'] as const
  if (!animInitialized) {
    for (const k of keys) animSummary[k] = Number(target[k] || 0)
    animInitialized = true
    return
  }
  const startVals: Record<string, number> = {}
  const changed: string[] = []
  for (const k of keys) {
    startVals[k] = animSummary[k]
    if (animSummary[k] !== Number(target[k] || 0)) changed.push(k)
  }
  if (!changed.length) return

  const bumpMap: Record<string, string> = {
    drawn_mentors: 'drawn',
    untouched_mentors: 'untouched',
    remaining_tickets: 'rem',
    drawn_tickets: 'tickets',
  }
  const nextBump = new Set(bumpedKpis.value)
  changed.forEach((k) => nextBump.add(bumpMap[k]))
  bumpedKpis.value = nextBump
  window.setTimeout(() => {
    const clr = new Set(bumpedKpis.value)
    changed.forEach((k) => clr.delete(bumpMap[k]))
    bumpedKpis.value = clr
  }, 1250)

  if (rafId !== null) cancelAnimationFrame(rafId)
  const startedAt = performance.now()
  const duration = 600
  const step = (ts: number) => {
    const p = Math.min(1, (ts - startedAt) / duration)
    const eased = 1 - Math.pow(1 - p, 3)
    for (const k of keys) {
      const from = startVals[k]
      const to = Number(target[k] || 0)
      animSummary[k] = Math.round(from + (to - from) * eased)
    }
    if (p < 1) rafId = requestAnimationFrame(step)
    else rafId = null
  }
  rafId = requestAnimationFrame(step)
}

function drainToastQueue() {
  if (activeToast.value || !toastQueue.length) return
  activeToast.value = toastQueue.shift()
  if (toastTimer !== null) clearTimeout(toastTimer)
  toastTimer = window.setTimeout(() => {
    activeToast.value = null
    toastTimer = window.setTimeout(drainToastQueue, 350)
  }, 3600)
}

function rotateSpotlight() {
  if (!bigScreen.value || !filteredMentors.value.length) return
  const list = filteredMentors.value
  const drawn = list.filter((m: any) => m.drawn_count > 0)
  const pool = drawn.length >= 3 ? drawn : list
  const pickCount = Math.min(3, pool.length)
  const chosen = new Set<number>()
  let guard = 0
  while (chosen.size < pickCount && guard < 24) {
    guard++
    const candidate = pool[Math.floor(Math.random() * pool.length)]
    if (candidate) chosen.add(candidate.id)
  }
  // 若全量为已抽则偶尔点亮 1 个待抽席位制造巡航层次
  const waiting = list.filter((m: any) => m.drawn_count === 0)
  if (waiting.length && drawn.length >= 3 && Math.random() < 0.45) {
    const w = waiting[Math.floor(Math.random() * waiting.length)]
    if (w) chosen.add(w.id)
  }
  spotlightIds.value = chosen
}

const isAllCompleted = computed(() => {
  if (!payload.value) return false
  const s = payload.value.summary
  const st = payload.value.activity?.status
  return (
    (s.total_tickets > 0 && s.drawn_tickets >= s.total_tickets) ||
    st === 'ENDED' ||
    st === 'ARCHIVED'
  )
})
const showQuotaCap = computed(() => isAllCompleted.value || revealCap.value)

watch(showQuotaCap, (shown) => {
  if (!shown && (statusFilter.value === 'PARTIAL' || statusFilter.value === 'FULL')) {
    statusFilter.value = 'ALL'
  }
})

watch(bigScreen, (on) => {
  document.documentElement.style.overflow = on ? 'hidden' : ''
  document.body.style.overflow = on ? 'hidden' : ''
})

function enterBigScreen() {
  revealCap.value = false
  bigScreen.value = true
  window.setTimeout(rotateSpotlight, 250)
}

function cardStatusClass(m: any) {
  if (!showQuotaCap.value) {
    return m.drawn_count > 0 ? 'st-partial' : 'st-untouched'
  }
  return `st-${m.draw_status.toLowerCase()}`
}

function pct(a: number, b: number) {
  if (!b) return '0.0'
  return ((a * 100) / b).toFixed(1)
}

function formatClock(iso?: string) {
  if (!iso) return ''
  return new Date(iso).toLocaleTimeString('zh-CN', { hour12: false })
}

function shortDir(name: string) {
  if (name === '人工智能') return '智能'
  return name
}

function statusBadgeText(m: any) {
  if (!showQuotaCap.value) {
    return m.drawn_count > 0 ? `已抽 ${m.drawn_count} 人` : '未抽到'
  }
  if (m.draw_status === 'FULL') return `已抽满 ${m.drawn_count}/${m.allocated_tickets}`
  if (m.draw_status === 'PARTIAL') return `已被抽到 ${m.drawn_count}/${m.allocated_tickets}`
  return '未抽到'
}

function cellTooltip(m: any) {
  const grp = m.sub_group ? ` / 第${m.sub_group}组` : ''
  const stus = m.students?.length
    ? `\n已抽学生：${m.students.map((s: any) => `${s.student_name}${s.source === 'PRE_ASSIGNED' ? '[备案]' : ''}`).join('、')}`
    : '\n状态：待学生抽取'
  const progressText = showQuotaCap.value
    ? `进度：${m.drawn_count}/${m.allocated_tickets}`
    : `已抽人数：${m.drawn_count} 人`
  return `${m.name}（${m.mentor_code}）\n${m.direction_name}${grp} · ${m.title} · ${m.college}\n${progressText}${stus}`
}

const dirScopedMentors = computed(() => {
  if (!payload.value) return []
  return payload.value.mentors.filter((m: any) =>
    selectedDir.value === 0 ? true : m.direction_id === selectedDir.value
  )
})

const statusTabs = computed(() => {
  const list = dirScopedMentors.value
  const base = [
    { value: 'ALL' as const, label: '全部', count: list.length },
    { value: 'DRAWN' as const, label: '已抽', count: list.filter((x: any) => x.drawn_count > 0).length },
    { value: 'UNTOUCHED' as const, label: '未抽', count: list.filter((x: any) => x.drawn_count === 0).length },
  ]
  if (!showQuotaCap.value) return base
  return [
    ...base,
    { value: 'PARTIAL' as const, label: '有余签', count: list.filter((x: any) => x.draw_status === 'PARTIAL').length },
    { value: 'FULL' as const, label: '已满', count: list.filter((x: any) => x.draw_status === 'FULL').length },
  ]
})

const filteredMentors = computed(() => {
  const kw = keyword.value.trim().toLowerCase()
  return dirScopedMentors.value.filter((m: any) => {
    if (statusFilter.value === 'DRAWN' && m.drawn_count <= 0) return false
    if (statusFilter.value === 'UNTOUCHED' && m.draw_status !== 'UNTOUCHED') return false
    if (statusFilter.value === 'PARTIAL' && m.draw_status !== 'PARTIAL') return false
    if (statusFilter.value === 'FULL' && m.draw_status !== 'FULL') return false
    if (kw) {
      const hay = `${m.name} ${m.mentor_code} ${m.college} ${m.title} ${m.sub_group ? `${m.sub_group}组` : ''}`.toLowerCase()
      if (!hay.includes(kw)) return false
    }
    return true
  })
})

/** 大屏自适应零滚动满格行列规划：16×18=288 完美单屏容纳全部 288 位导师 */
const gridPlan = computed(() => {
  const n = Math.max(1, filteredMentors.value.length)
  if (n > 180) {
    const cols = 16
    return { cols, rows: Math.ceil(n / cols), density: 'compact' as const }
  }
  if (n > 95) {
    const cols = 12
    return { cols, rows: Math.ceil(n / cols), density: 'compact' as const }
  }
  if (n > 50) {
    const cols = 10
    return { cols, rows: Math.ceil(n / cols), density: 'medium' as const }
  }
  if (n > 25) {
    const cols = 8
    return { cols, rows: Math.ceil(n / cols), density: 'regular' as const }
  }
  const cols = Math.min(5, n)
  return { cols, rows: Math.ceil(n / cols), density: 'spacious' as const }
})

async function fetchLive(showToast = false) {
  if (!auth.currentActivityId) return
  try {
    const { data } = await adminApi.get(`/admin/activities/${auth.currentActivityId}/live-mentors`)
    if (data.summary?.server_time) {
      serverTimeOffsetMs.value = new Date(data.summary.server_time).getTime() - Date.now()
    }
    if (data.recent_draws?.length) {
      const topId = Number(data.recent_draws[0].record_id || 0)
      if (lastTopRecordId === null) {
        lastTopRecordId = topId
      } else if (topId > lastTopRecordId) {
        const fresh = data.recent_draws
          .filter((r: any) => Number(r.record_id || 0) > (lastTopRecordId as number))
          .slice(0, 4)
          .reverse()
        lastTopRecordId = topId
        if (bigScreen.value) {
          toastQueue.push(...fresh)
          drainToastQueue()
        }
      }
    }
    if (lastCounts.size > 0) {
      const newlyHit: number[] = []
      for (const m of data.mentors) {
        const prev = lastCounts.get(m.id)
        if (prev !== undefined && m.drawn_count > prev) newlyHit.push(m.id)
      }
      if (newlyHit.length) {
        const nextSet = new Set(flashingIds.value)
        newlyHit.forEach((id) => nextSet.add(id))
        flashingIds.value = nextSet
        setTimeout(() => {
          const cleared = new Set(flashingIds.value)
          newlyHit.forEach((id) => cleared.delete(id))
          flashingIds.value = cleared
        }, 4500)
      }
    }
    for (const m of data.mentors) lastCounts.set(m.id, m.drawn_count)
    payload.value = data
    if (data.summary) animateSummaryTo(data.summary)
    if (bigScreen.value && spotlightIds.value.size === 0) rotateSpotlight()
    if (showToast) ElMessage.success('已同步最新导师状态')
  } catch (err) {
    if (showToast) ElMessage.error(extractErrorMessage(err))
  }
}

function startTimer() {
  stopTimer()
  timer = window.setInterval(() => {
    if (autoRefresh.value) fetchLive(false)
  }, 3000)
}

function stopTimer() {
  if (timer !== null) {
    clearInterval(timer)
    timer = null
  }
}

function toggleTimer(val: any) {
  if (val) startTimer()
  else stopTimer()
}

onMounted(async () => {
  await fetchLive(false)
  startTimer()
  clockTimer = window.setInterval(() => {
    nowTick.value = Date.now()
  }, 1000)
  spotlightTimer = window.setInterval(rotateSpotlight, 2400)
})

onBeforeUnmount(() => {
  stopTimer()
  if (clockTimer !== null) {
    clearInterval(clockTimer)
    clockTimer = null
  }
  if (spotlightTimer !== null) {
    clearInterval(spotlightTimer)
    spotlightTimer = null
  }
  if (toastTimer !== null) {
    clearTimeout(toastTimer)
    toastTimer = null
  }
  if (rafId !== null) {
    cancelAnimationFrame(rafId)
    rafId = null
  }
  document.documentElement.style.overflow = ''
  document.body.style.overflow = ''
})
</script>

<style scoped>
/* =================================================================
   深海单屏零滚动大屏模式（100vw × 100vh，严禁出现滚动条）
   ================================================================= */
.bs-shell {
  position: fixed;
  inset: 0;
  z-index: 2500;
  width: 100vw;
  height: 100vh;
  overflow: hidden;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  padding: 8px 12px 10px;
  gap: 7px;
  background: linear-gradient(160deg, #040e1f 0%, #071b37 55%, #041022 100%);
  color: #f1f5f9;
}

/* 第 1 层：深海极光、焦散水光束、呼吸星点与双层丝绸水波 */
.bs-ambient {
  position: absolute;
  inset: 0;
  z-index: 0;
  overflow: hidden;
  pointer-events: none;
}

.bs-aurora {
  position: absolute;
  border-radius: 50%;
  filter: blur(76px);
  will-change: transform, opacity;
}

.bs-aurora-cyan {
  width: 560px;
  height: 560px;
  top: -180px;
  left: -120px;
  background: radial-gradient(circle, rgba(14, 165, 233, 0.30) 0%, rgba(14, 165, 233, 0) 70%);
  animation: bsDriftCyan 16s ease-in-out infinite alternate;
}

.bs-aurora-gold {
  width: 480px;
  height: 480px;
  top: -100px;
  right: -130px;
  background: radial-gradient(circle, rgba(229, 199, 130, 0.20) 0%, rgba(212, 175, 55, 0) 72%);
  animation: bsDriftGold 20s ease-in-out infinite alternate;
}

.bs-aurora-indigo {
  width: 540px;
  height: 540px;
  bottom: -160px;
  left: 16%;
  background: radial-gradient(circle, rgba(37, 99, 235, 0.22) 0%, rgba(37, 99, 235, 0) 72%);
  animation: bsDriftCyan 22s ease-in-out infinite alternate-reverse;
}

.bs-caustic-beam {
  position: absolute;
  top: -30%;
  left: -40%;
  width: 34%;
  height: 160%;
  background: linear-gradient(
    90deg,
    transparent 0%,
    rgba(125, 211, 252, 0.06) 45%,
    rgba(240, 223, 168, 0.08) 52%,
    transparent 100%
  );
  transform: rotate(18deg);
  animation: bsCausticSweep 14s ease-in-out infinite;
  will-change: transform;
}

.bs-stars {
  position: absolute;
  inset: 0;
  background-image:
    radial-gradient(1.4px 1.4px at 10% 22%, rgba(255, 255, 255, 0.65), transparent),
    radial-gradient(1.2px 1.2px at 28% 9%, rgba(229, 199, 130, 0.78), transparent),
    radial-gradient(1.5px 1.5px at 56% 14%, rgba(186, 230, 253, 0.72), transparent),
    radial-gradient(1.2px 1.2px at 78% 18%, rgba(255, 255, 255, 0.6), transparent),
    radial-gradient(1.4px 1.4px at 90% 42%, rgba(229, 199, 130, 0.62), transparent),
    radial-gradient(1.2px 1.2px at 18% 68%, rgba(125, 211, 252, 0.56), transparent),
    radial-gradient(1.4px 1.4px at 46% 74%, rgba(255, 255, 255, 0.48), transparent),
    radial-gradient(1.2px 1.2px at 72% 84%, rgba(229, 199, 130, 0.54), transparent);
  animation: bsStarTwinkle 5s ease-in-out infinite alternate;
}

.bs-waves {
  position: absolute;
  left: -10%;
  bottom: 0;
  width: 120%;
  height: 150px;
  opacity: 0.9;
}

.bs-wave-back {
  animation: bsWaveSlide 19s ease-in-out infinite alternate;
}

.bs-wave-front,
.bs-wave-line {
  animation: bsWaveSlide 14s ease-in-out infinite alternate-reverse;
}

/* 第 4 层：舞台悬浮鎏金喜报横幅 */
.bs-celebrate-toast {
  position: absolute;
  top: 76px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 30;
  pointer-events: none;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 7px 18px;
  border-radius: 999px;
  background: linear-gradient(120deg, rgba(8, 30, 61, 0.95), rgba(14, 52, 99, 0.95));
  border: 1px solid rgba(240, 223, 168, 0.85);
  box-shadow:
    0 12px 32px rgba(0, 0, 0, 0.48),
    0 0 24px rgba(56, 189, 248, 0.32),
    inset 0 1px 0 rgba(255, 255, 255, 0.2);
  font-size: 13px;
  white-space: nowrap;
}
.toast-icon { width: 16px; height: 16px; color: #f0dfa8; flex-shrink: 0; }
.toast-kicker {
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.8px;
  color: #061529;
  background: linear-gradient(120deg, #e5c782, #f5e2ad);
  padding: 1px 7px;
  border-radius: 999px;
}
.toast-dir { color: #7dd3fc; font-weight: 600; }
.toast-stu { color: #f8fafc; font-weight: 600; }
.toast-verb { color: rgba(203, 213, 225, 0.8); font-size: 12px; }
.toast-mt { color: #f5e2ad; font-size: 14px; }

.bs-toast-enter-active {
  transition: opacity 0.35s ease, transform 0.45s cubic-bezier(0.22, 1, 0.36, 1);
}
.bs-toast-leave-active {
  transition: opacity 0.3s ease, transform 0.35s ease;
}
.bs-toast-enter-from {
  opacity: 0;
  transform: translate(-50%, -14px) scale(0.95);
}
.bs-toast-leave-to {
  opacity: 0;
  transform: translate(-50%, -10px) scale(0.96);
}

.bs-topbar {
  position: relative;
  z-index: 2;
  overflow: hidden;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 6px 10px 8px;
  border-radius: 8px;
  background: rgba(8, 24, 48, 0.82);
  border: 1px solid rgba(125, 211, 252, 0.24);
  backdrop-filter: blur(10px);
}

/* 第 2 层：顶栏底边内嵌液态流光进度条 */
.bs-liquid-bar {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 3px;
  background: rgba(148, 163, 184, 0.16);
  overflow: hidden;
}

.bs-liquid-fill {
  position: relative;
  height: 100%;
  background: linear-gradient(90deg, #0ea5e9 0%, #38bdf8 55%, #f0dfa8 100%);
  transition: width 0.75s cubic-bezier(0.22, 1, 0.36, 1);
  overflow: hidden;
}

.bs-liquid-fill::after {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(90deg, transparent 0%, rgba(255, 255, 255, 0.65) 50%, transparent 100%);
  animation: bsShimmerRun 2.2s linear infinite;
}

.bs-liquid-head {
  position: absolute;
  right: 0;
  top: 50%;
  transform: translateY(-50%);
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: #fff7d6;
  box-shadow: 0 0 10px 2px rgba(240, 223, 168, 0.9);
}

.bs-row1 {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  min-width: 0;
}

.bs-brand {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
  flex-shrink: 0;
}

.bs-logo {
  height: 30px;
  width: auto;
  flex-shrink: 0;
}

.bs-title-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
}

.bs-title-wrap h1 {
  margin: 0;
  font-size: 16px;
  font-weight: 700;
  white-space: nowrap;
  background: linear-gradient(90deg, #ffffff 0%, #f0dfa8 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.bs-live-dot-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 2px 7px;
  border-radius: 999px;
  font-size: 10.5px;
  background: rgba(148, 163, 184, 0.18);
  color: #cbd5e1;
  white-space: nowrap;
}
.bs-live-dot-pill i {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
}
.bs-live-dot-pill.active {
  background: rgba(22, 163, 74, 0.24);
  border: 1px solid rgba(134, 239, 172, 0.42);
  color: #86efac;
}
.bs-live-dot-pill.active i {
  position: relative;
  animation: livePulse 1.6s infinite;
}
.bs-live-dot-pill.active i::after {
  content: '';
  position: absolute;
  inset: -3px;
  border-radius: 50%;
  border: 1px solid #86efac;
  animation: bsRadarPing 1.8s ease-out infinite;
}

.bs-clock {
  font-size: 11px;
  color: rgba(186, 230, 253, 0.72);
  white-space: nowrap;
}

.bs-kpis-inline {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: nowrap;
}

.bs-kpi {
  display: flex;
  align-items: baseline;
  gap: 5px;
  padding: 3px 9px;
  border-radius: 6px;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.12);
  white-space: nowrap;
  transition: border-color 0.4s ease, box-shadow 0.4s ease, background-color 0.4s ease;
}
.bs-kpi.kpi-bump {
  border-color: rgba(240, 223, 168, 0.85);
  background: rgba(14, 165, 233, 0.22);
  box-shadow: 0 0 16px rgba(56, 189, 248, 0.38);
}
.bs-kpi span {
  font-size: 10.5px;
  color: rgba(203, 213, 225, 0.76);
}
.bs-kpi strong {
  font-size: 15px;
  color: #ffffff;
}
.bs-kpi.cyan strong { color: #38bdf8; }
.bs-kpi.gold strong { color: #f0dfa8; }
.bs-kpi.muted strong { color: #cbd5e1; }
.bs-kpi.prog strong { color: #86efac; }

.bs-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}

.bs-btn {
  padding: 3px 10px;
  border-radius: 5px;
  border: 1px solid rgba(125, 211, 252, 0.35);
  background: rgba(14, 165, 233, 0.16);
  color: #e0f2fe;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}
.bs-btn.warn {
  border-color: rgba(245, 198, 102, 0.65);
  background: linear-gradient(120deg, #b89143, #e5c782);
  color: #061529;
}

.bs-row2 {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding-top: 4px;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  min-width: 0;
}

.bs-dir-pills {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-wrap: nowrap;
  overflow: hidden;
}

.bs-dp {
  padding: 2px 8px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  background: rgba(255, 255, 255, 0.05);
  color: #cbd5e1;
  font-size: 11px;
  cursor: pointer;
  white-space: nowrap;
}
.bs-dp b {
  font-weight: 600;
  opacity: 0.86;
  margin-left: 2px;
}
.bs-dp.active {
  background: linear-gradient(120deg, #0ea5e9, #0284c7);
  border-color: #38bdf8;
  color: #fff;
}

.bs-st-row {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}

.bs-st {
  padding: 2px 6px;
  border-radius: 4px;
  border: 1px solid transparent;
  background: transparent;
  color: #94a3b8;
  font-size: 11px;
  cursor: pointer;
  white-space: nowrap;
}
.bs-st.active {
  background: rgba(229, 199, 130, 0.18);
  border-color: rgba(229, 199, 130, 0.45);
  color: #f0dfa8;
  font-weight: 600;
}

.bs-search {
  width: 116px;
  height: 22px;
  padding: 0 7px;
  border-radius: 4px;
  border: 1px solid rgba(148, 163, 184, 0.3);
  background: rgba(4, 13, 27, 0.72);
  color: #f8fafc;
  font-size: 11px;
  outline: none;
}

/* 零滚动主舞台 */
.bs-stage {
  position: relative;
  z-index: 2;
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: minmax(0, 1fr) 226px;
  gap: 8px;
  overflow: hidden;
}

.bs-grid {
  height: 100%;
  min-height: 0;
  min-width: 0;
  display: grid;
  gap: 3px;
  overflow: hidden;
}

.bs-grid.density-medium { gap: 5px; }
.bs-grid.density-regular { gap: 7px; }
.bs-grid.density-spacious { gap: 10px; }

.bs-cell {
  position: relative;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
  border-radius: 4px;
  padding: 2px 4px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  border: 1px solid rgba(148, 163, 184, 0.16);
  background: rgba(15, 23, 42, 0.56);
  line-height: 1.15;
  transition: border-color 0.8s ease, box-shadow 0.8s ease, background-color 0.8s ease;
}

.bs-grid.density-medium .bs-cell { padding: 4px 6px; border-radius: 6px; }
.bs-grid.density-regular .bs-cell { padding: 7px 9px; border-radius: 7px; justify-content: space-between; }
.bs-grid.density-spacious .bs-cell { padding: 11px 12px; border-radius: 10px; justify-content: space-between; }

.bs-cell.st-partial {
  background: linear-gradient(155deg, rgba(14, 165, 233, 0.24), rgba(10, 28, 56, 0.88));
  border-color: rgba(56, 189, 248, 0.65);
}

.bs-cell.st-partial::after,
.bs-cell.st-full::after {
  content: '';
  position: absolute;
  top: 0;
  left: -120%;
  width: 65%;
  height: 100%;
  background: linear-gradient(105deg, transparent 0%, rgba(186, 230, 253, 0.16) 50%, transparent 100%);
  transform: skewX(-18deg);
  animation: bsCellGlint 7.5s ease-in-out infinite;
  animation-delay: var(--cell-delay, 0s);
  pointer-events: none;
}

.bs-cell.st-full {
  background: linear-gradient(155deg, rgba(201, 166, 97, 0.26), rgba(21, 128, 61, 0.22));
  border-color: rgba(240, 223, 168, 0.72);
}

.bs-cell.is-spotlight {
  border-color: rgba(240, 223, 168, 0.88);
  box-shadow: 0 0 12px rgba(56, 189, 248, 0.42), inset 0 0 8px rgba(240, 223, 168, 0.18);
  z-index: 3;
}

.bs-cell.is-flash {
  animation: hitFlash 1.1s ease-in-out 4;
  z-index: 5;
}

.bc-line1 {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 2px;
  min-width: 0;
}

.bc-name {
  font-size: 11px;
  font-weight: 700;
  color: #f8fafc;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.density-medium .bc-name { font-size: 12px; }
.density-regular .bc-name { font-size: 13.5px; }
.density-spacious .bc-name { font-size: 17px; }

.bc-cnt {
  font-size: 9.5px;
  font-weight: 600;
  color: #cbd5e1;
  flex-shrink: 0;
}
.st-partial .bc-cnt { color: #7dd3fc; }
.st-full .bc-cnt { color: #f0dfa8; }
.density-regular .bc-cnt { font-size: 11.5px; }
.density-spacious .bc-cnt { font-size: 13px; }

.bc-line2 {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 2px;
  margin-top: 1px;
  min-width: 0;
}

.bc-tag {
  font-size: 9px;
  color: rgba(148, 163, 184, 0.88);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.density-medium .bc-tag { font-size: 10px; }
.density-regular .bc-tag { font-size: 11px; color: #bae6fd; }
.density-spacious .bc-tag { font-size: 12px; color: #bae6fd; }

.bc-dots {
  display: inline-flex;
  gap: 2px;
  flex-shrink: 0;
}
.bc-dots i {
  width: 4.5px;
  height: 4.5px;
  border-radius: 50%;
  background: rgba(148, 163, 184, 0.3);
}
.density-regular .bc-dots i { width: 6px; height: 6px; }
.density-spacious .bc-dots i { width: 8px; height: 8px; }
.bc-dots i.filled {
  background: #38bdf8;
  box-shadow: 0 0 5px rgba(56, 189, 248, 0.75);
  animation: bsDotBreath 2.8s ease-in-out infinite alternate;
  animation-delay: var(--cell-delay, 0s);
}
.bc-dots i.filled.full {
  background: #f0dfa8;
  box-shadow: 0 0 6px rgba(240, 223, 168, 0.85);
}

.bc-extra {
  display: flex;
  flex-wrap: wrap;
  gap: 3px;
  margin-top: 4px;
  overflow: hidden;
}
.bc-stu {
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 3px;
  background: rgba(56, 189, 248, 0.2);
  color: #e0f2fe;
}
.bc-stu.is-pre {
  background: rgba(245, 158, 11, 0.28);
  color: #fde68a;
  border: 1px solid rgba(251, 191, 36, 0.5);
}
.bc-stu em { font-style: normal; font-weight: 700; margin-left: 2px; }
.bc-more, .bc-wait { font-size: 10px; color: rgba(148, 163, 184, 0.8); }
.bc-foot { font-size: 11px; color: rgba(203, 213, 225, 0.68); margin-top: 2px; }

/* 第 5 层：右侧实时播报台（置顶聚焦卡 + 无缝自动滚播，严格零滚动） */
.bs-feed {
  height: 100%;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  border-radius: 8px;
  background: rgba(9, 25, 48, 0.84);
  border: 1px solid rgba(229, 199, 130, 0.32);
  backdrop-filter: blur(8px);
}

.bf-head {
  flex-shrink: 0;
  padding: 7px 10px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  font-weight: 600;
  background: linear-gradient(90deg, #0b2e59, #134680);
  color: #fff;
}
.bf-head-title {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.bf-head b { font-size: 10.5px; color: #f0dfa8; }

.eq-bars {
  display: inline-flex;
  align-items: flex-end;
  gap: 2px;
  height: 11px;
}
.eq-bars i {
  width: 2px;
  height: 4px;
  border-radius: 1px;
  background: #7dd3fc;
}
.eq-bars.active i:nth-child(1) { animation: bsEqBounce 0.9s ease-in-out infinite 0s; }
.eq-bars.active i:nth-child(2) { animation: bsEqBounce 0.9s ease-in-out infinite 0.25s; }
.eq-bars.active i:nth-child(3) { animation: bsEqBounce 0.9s ease-in-out infinite 0.45s; }

.bf-latest {
  position: relative;
  flex-shrink: 0;
  padding: 8px 10px;
  background: linear-gradient(135deg, rgba(14, 165, 233, 0.24) 0%, rgba(11, 35, 68, 0.9) 100%);
  border-left: 3px solid #f0dfa8;
  border-bottom: 1px solid rgba(229, 199, 130, 0.34);
  overflow: hidden;
}
.bfl-top {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 9.5px;
}
.bfl-new {
  font-size: 8.5px;
  font-weight: 700;
  letter-spacing: 0.4px;
  padding: 0 4px;
  border-radius: 3px;
  background: #f0dfa8;
  color: #061529;
  animation: livePulse 1.8s infinite;
}
.bfl-top .bfi-time { margin-left: auto; }
.bfl-body {
  margin-top: 3px;
  font-size: 12px;
  display: flex;
  align-items: baseline;
  gap: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.bfl-mt { color: #f5e2ad; font-size: 12.5px; }

.bf-flip-enter-active {
  transition: opacity 0.3s ease, transform 0.35s cubic-bezier(0.22, 1, 0.36, 1);
}
.bf-flip-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}
.bf-flip-enter-from { opacity: 0; transform: translateY(-8px); }
.bf-flip-leave-to { opacity: 0; transform: translateY(8px); }

.bf-marquee-viewport {
  flex: 1;
  min-height: 0;
  overflow: hidden;
  position: relative;
}

.bf-marquee-track {
  will-change: transform;
}
.bf-marquee-track.is-scrolling {
  animation: bsFeedScroll 34s linear infinite;
}
.bs-feed:hover .bf-marquee-track.is-scrolling {
  animation-play-state: paused;
}

.bf-item {
  padding: 5px 10px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}
.bfi-top {
  display: flex;
  justify-content: space-between;
  font-size: 9.5px;
}
.bfi-dir { color: #38bdf8; font-weight: 600; }
.bfi-time { color: rgba(148, 163, 184, 0.8); }
.bfi-body {
  font-size: 11px;
  margin-top: 1px;
  display: flex;
  gap: 3px;
  align-items: baseline;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.bfi-stu { color: #e2e8f0; }
.bfi-act { color: #7dd3fc; font-size: 10px; }
.bfi-act.pre { color: #fcd34d; }
.bfi-mt { color: #f0dfa8; }

.bs-empty, .bf-empty, .bs-loading {
  grid-column: 1 / -1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: rgba(148, 163, 184, 0.85);
  font-size: 13px;
  padding: 24px;
}

/* =================================================================
   普通管理后台视图
   ================================================================= */
.live-page {
  min-height: 100%;
}

.live-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}

.live-title-row { display: flex; align-items: center; gap: 10px; }
.live-title { margin: 0; font-size: 20px; font-weight: 700; color: var(--hhu-navy); }
.live-sub { margin-top: 3px; font-size: 12.5px; color: var(--text-muted); }

.live-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 11.5px;
  background: #e2e8f0;
  color: #475569;
  font-weight: 500;
}
.live-pill.active { background: #dcfce7; color: #15803d; }
.pulse-dot { width: 7px; height: 7px; border-radius: 50%; background: currentColor; }
.live-pill.active .pulse-dot { animation: livePulse 1.6s infinite; }

@keyframes livePulse {
  0%, 100% { transform: scale(1); opacity: 1; }
  50% { transform: scale(1.4); opacity: 0.45; }
}

.live-controls { display: flex; align-items: center; gap: 10px; }

.live-kpis {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 14px;
  margin-bottom: 16px;
}
.lk-card {
  background: #fff;
  border: 1px solid var(--border-color);
  border-top: 3px solid var(--hhu-navy);
  border-radius: 10px;
  padding: 15px 18px;
  box-shadow: var(--shadow-sm);
}
.lk-card.drawn { border-top-color: #0ea5e9; }
.lk-card.full { border-top-color: #c9a661; }
.lk-card.untouched { border-top-color: #94a3b8; }
.lk-label { font-size: 12.5px; color: var(--text-secondary); }
.lk-num { font-size: 30px; font-weight: 700; color: var(--hhu-navy); line-height: 1.2; margin: 4px 0; }
.lk-card.drawn .lk-num { color: #0284c7; }
.lk-card.full .lk-num { color: #9c7938; }
.lk-card.untouched .lk-num { color: #475569; }
.lk-meta { font-size: 12px; color: var(--text-muted); }

.filter-panel {
  background: #fff;
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 12px 14px;
  margin-bottom: 16px;
}
.dir-pills { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 10px; }
.dir-pill {
  display: inline-flex; align-items: center; gap: 6px; padding: 5px 12px;
  border-radius: 999px; border: 1px solid var(--border-color); background: #f8fafc;
  color: var(--text-secondary); font-size: 12.5px; cursor: pointer;
}
.dir-pill.active { background: var(--hhu-navy); border-color: var(--hhu-navy); color: #fff; }
.dp-cnt { font-size: 11px; opacity: 0.85; }

.status-filter-row { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; }
.status-tabs { display: flex; gap: 6px; flex-wrap: wrap; }
.st-tab {
  padding: 4px 10px; border-radius: 6px; border: 1px solid transparent;
  background: transparent; color: var(--text-secondary); font-size: 12.5px; cursor: pointer;
}
.st-tab.active { background: var(--hhu-cyan-tint); border-color: #b7d7ec; color: var(--hhu-navy); font-weight: 600; }

.live-body {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 290px;
  gap: 16px;
  align-items: start;
}
@media (max-width: 1180px) { .live-body { grid-template-columns: 1fr; } }

.mentor-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(215px, 1fr)); gap: 10px; }
.m-card { border-radius: 9px; padding: 12px 12px 10px; background: #fff; border: 1px solid var(--border-color); }
.m-card.st-untouched { background: #f8fafc; border-color: #e2e8f0; }
.m-card.st-partial { background: linear-gradient(155deg, #f0f9ff 0%, #fff 100%); border-color: #38bdf8; }
.m-card.st-full { background: linear-gradient(155deg, #fefaf0 0%, #f0fdf4 100%); border-color: #c9a661; }
.m-card.is-flash { animation: hitFlash 1.1s ease-in-out 4; }

@keyframes hitFlash {
  0%, 100% {
    box-shadow: 0 0 0 0 rgba(229, 199, 130, 0.85), 0 0 0 0 rgba(56, 189, 248, 0.5);
  }
  50% {
    box-shadow: 0 0 0 6px rgba(229, 199, 130, 0), 0 0 22px rgba(240, 223, 168, 0.92), inset 0 0 12px rgba(56, 189, 248, 0.45);
  }
}

@keyframes bsDriftCyan {
  0% { transform: translate(0, 0) scale(1); }
  100% { transform: translate(70px, 50px) scale(1.16); }
}

@keyframes bsDriftGold {
  0% { transform: translate(0, 0) scale(1); }
  100% { transform: translate(-64px, 42px) scale(1.18); }
}

@keyframes bsCausticSweep {
  0% { transform: translateX(-10%) rotate(18deg); opacity: 0; }
  20% { opacity: 0.9; }
  80% { opacity: 0.9; }
  100% { transform: translateX(480%) rotate(18deg); opacity: 0; }
}

@keyframes bsStarTwinkle {
  0% { opacity: 0.45; }
  100% { opacity: 0.95; }
}

@keyframes bsWaveSlide {
  0% { transform: translateX(-2.5%); }
  100% { transform: translateX(2.5%); }
}

@keyframes bsShimmerRun {
  0% { transform: translateX(-100%); }
  100% { transform: translateX(100%); }
}

@keyframes bsRadarPing {
  0% { transform: scale(0.9); opacity: 0.85; }
  100% { transform: scale(2.4); opacity: 0; }
}

@keyframes bsCellGlint {
  0%, 72% { left: -120%; opacity: 0; }
  78% { opacity: 1; }
  92%, 100% { left: 165%; opacity: 0; }
}

@keyframes bsDotBreath {
  0% { opacity: 0.65; transform: scale(0.92); }
  100% { opacity: 1; transform: scale(1.12); }
}

@keyframes bsEqBounce {
  0%, 100% { height: 3px; opacity: 0.6; }
  50% { height: 11px; opacity: 1; }
}

@keyframes bsFeedScroll {
  0% { transform: translateY(0); }
  100% { transform: translateY(-50%); }
}

.m-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 6px; }
.m-identity { min-width: 0; }
.m-name { font-size: 14.5px; font-weight: 700; color: var(--hhu-navy); display: flex; align-items: center; gap: 4px; flex-wrap: wrap; }
.m-grp { font-size: 10px; font-weight: 600; padding: 0 5px; border-radius: 3px; background: #e0f2fe; color: #0369a1; }
.m-sim { font-size: 10px; font-weight: 500; padding: 0 4px; border-radius: 3px; background: #fef6e4; color: #925400; border: 1px solid #efd39a; }
.m-sub { font-size: 11px; color: var(--text-muted); margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

.m-badge { font-size: 10.5px; font-weight: 600; padding: 2px 7px; border-radius: 999px; white-space: nowrap; flex-shrink: 0; }
.m-badge.st-untouched { background: #e2e8f0; color: #475569; }
.m-badge.st-partial { background: #0ea5e9; color: #fff; }
.m-badge.st-full { background: linear-gradient(120deg, #b89143, #d4af37); color: #061529; }

.m-slots-row { margin-top: 10px; display: flex; justify-content: space-between; align-items: center; }
.slot-dots { display: flex; gap: 5px; }
.slot-dot { width: 9px; height: 9px; border-radius: 50%; border: 1.5px solid #cbd5e1; background: transparent; }
.slot-dot.filled { background: #0ea5e9; border-color: #0ea5e9; }
.slot-dot.filled.full { background: #c9a661; border-color: #c9a661; }
.slot-text { font-size: 11px; color: var(--text-muted); font-weight: 600; }

.m-students { margin-top: 8px; min-height: 22px; display: flex; flex-wrap: wrap; gap: 4px; }
.stu-chip { font-size: 11px; padding: 1px 7px; border-radius: 4px; background: rgba(11, 46, 89, 0.08); color: var(--hhu-navy); font-weight: 500; }
.stu-chip.is-pre { background: #fef3c7; color: #92400e; border: 1px solid #f59e0b; }
.pre-mini { font-style: normal; font-size: 9px; margin-left: 2px; font-weight: 700; }
.waiting-text { font-size: 11px; color: #94a3b8; }

.feed-panel { position: sticky; top: 72px; background: #fff; border: 1px solid var(--border-color); border-radius: 10px; overflow: hidden; box-shadow: var(--shadow-sm); }
.feed-head { padding: 12px 14px; display: flex; justify-content: space-between; align-items: center; font-size: 13.5px; font-weight: 600; background: linear-gradient(90deg, #0b2e59, #134680); color: #fff; }
.feed-cnt { font-size: 11px; color: #f0dfa8; }
.feed-list { max-height: 580px; overflow-y: auto; }
.feed-item { padding: 10px 14px; border-bottom: 1px solid var(--border-subtle); }
.fi-top { display: flex; justify-content: space-between; font-size: 11px; margin-bottom: 4px; }
.fi-dir { color: var(--hhu-cyan); font-weight: 600; }
.fi-time { color: var(--text-muted); }
.fi-body { font-size: 12.5px; line-height: 1.45; display: flex; flex-wrap: wrap; gap: 4px; align-items: baseline; }
.fi-student { color: var(--text-primary); }
.fi-arrow { color: var(--text-muted); font-size: 11.5px; }
.fi-mentor { color: var(--hhu-navy); }
.fi-title { font-size: 11px; color: var(--text-muted); }
.feed-empty, .empty-tip, .loading-box { padding: 36px 16px; text-align: center; color: var(--text-muted); font-size: 13px; }
</style>
