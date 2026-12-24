<template>
  <StarlightWaterBg />
  <!-- 全屏轻量常驻金青星尘粒子层 -->
  <canvas ref="dustCanvas" class="mentor-dust-layer" aria-hidden="true"></canvas>

  <div class="mentor-stage-shell">
    <!-- 顶部半透明星澜导航栏 -->
    <header class="luxury-topbar mentor-topbar">
      <div class="luxury-brand">
        <img src="/dayu-logo.png" alt="河海大学大禹学院" class="dayu-nav-logo" />
        <div class="nav-brand-text">
          <span class="luxury-college">大禹学院 · 导师礼聘厅</span>
          <span class="nav-sub">{{ overview?.activity?.name || '河海大学本科生导师计划' }}</span>
        </div>
      </div>
      <div class="topbar-right-actions">
        <span v-if="isDemo" class="demo-chip">预览示例</span>
        <button class="glass-pill-btn" @click="emit('logout')">
          {{ isDemo ? '前往登录' : '退出' }}
        </button>
      </div>
    </header>

    <main v-if="overview" class="mentor-stage-body">
      <!-- ================= 第一幕：3D 鎏金流光 · 导师荣任礼聘主卡 ================= -->
      <section
        ref="heroRef"
        class="crest-card-outer"
        @mousemove="onTiltMove"
        @mouseleave="onTiltReset"
      >
        <div class="crest-card" :style="tiltStyle">
          <!-- 动态丝绸流光扫光 + 大禹院徽暗纹 -->
          <div class="crest-sheen" aria-hidden="true"></div>
          <img src="/dayu-logo.png" alt="" class="crest-watermark" aria-hidden="true" />
          <svg class="crest-wave-bg" viewBox="0 0 800 160" preserveAspectRatio="none" aria-hidden="true">
            <path d="M0 120 Q 140 60 280 110 T 560 95 T 800 118 L 800 160 L 0 160 Z" fill="rgba(56,189,248,0.06)" />
            <path d="M0 135 Q 190 85 380 128 T 800 112 L 800 160 L 0 160 Z" fill="rgba(229,199,130,0.05)" />
          </svg>

          <!-- 四角古典金丝角花 -->
          <span class="c-ornament tl"></span>
          <span class="c-ornament tr"></span>
          <span class="c-ornament bl"></span>
          <span class="c-ornament br"></span>

          <div class="crest-grid">
            <!-- 左区：礼聘铭文与导师尊姓 -->
            <div class="crest-left">
              <div class="crest-emblem-row">
                <div class="crest-logo-ring">
                  <svg class="mini-astrolabe" viewBox="0 0 96 96" aria-hidden="true">
                    <circle cx="48" cy="48" r="44" fill="none" stroke="rgba(245,223,158,0.52)" stroke-width="1" stroke-dasharray="4 5" />
                    <circle cx="48" cy="48" r="38" fill="none" stroke="rgba(56,189,248,0.34)" stroke-width="0.8" />
                  </svg>
                  <img src="/dayu-logo.png" alt="大禹学院" class="crest-logo-img" />
                </div>
                <div class="crest-kicker-wrap">
                  <div class="crest-kicker">DAYU COLLEGE · HOHAI UNIVERSITY</div>
                  <div class="crest-doc-title">本科生指导教师荣任礼聘</div>
                </div>
              </div>

              <div class="crest-ribbons">
                <span class="ribbon-pill gold">{{ overview.mentor.direction_name }}方向 · 指导教师</span>
                <span v-if="overview.mentor.sub_group" class="ribbon-pill cyan">第 {{ overview.mentor.sub_group }} 组</span>
                <span class="ribbon-pill code mono">{{ overview.mentor.mentor_code }}</span>
              </div>

              <div class="mentor-name-laurel">
                <svg class="laurel-branch" viewBox="0 0 34 54" fill="none" aria-hidden="true">
                  <path d="M27 48C12 39 9 22 17 5" stroke="#d8b66f" stroke-width="1.5" stroke-linecap="round" />
                  <path d="M15 37C9 35 5 30 5 24C11 24 15 29 15 37Z" fill="rgba(216,182,111,0.34)" stroke="#f5df9e" stroke-width="0.9" />
                  <path d="M12 24C6 21 4 16 6 10C12 11 14 16 12 24Z" fill="rgba(216,182,111,0.28)" stroke="#f5df9e" stroke-width="0.9" />
                  <path d="M21 42C22 36 27 32 32 32C31 38 27 42 21 42Z" fill="rgba(216,182,111,0.24)" stroke="#f5df9e" stroke-width="0.9" />
                </svg>
                <h1 class="mentor-hero-name">{{ overview.mentor.name }}</h1>
                <svg class="laurel-branch is-right" viewBox="0 0 34 54" fill="none" aria-hidden="true">
                  <path d="M27 48C12 39 9 22 17 5" stroke="#d8b66f" stroke-width="1.5" stroke-linecap="round" />
                  <path d="M15 37C9 35 5 30 5 24C11 24 15 29 15 37Z" fill="rgba(216,182,111,0.34)" stroke="#f5df9e" stroke-width="0.9" />
                  <path d="M12 24C6 21 4 16 6 10C12 11 14 16 12 24Z" fill="rgba(216,182,111,0.28)" stroke="#f5df9e" stroke-width="0.9" />
                  <path d="M21 42C22 36 27 32 32 32C31 38 27 42 21 42Z" fill="rgba(216,182,111,0.24)" stroke="#f5df9e" stroke-width="0.9" />
                </svg>
              </div>

              <div class="mentor-title-line">
                <span>{{ overview.mentor.title || '指导教师' }}</span>
                <span class="sep-dot">·</span>
                <span>{{ overview.mentor.college }}</span>
              </div>

              <p class="appoint-motto">
                谨聘请您担任河海大学大禹学院拔尖创新人才本科生指导教师，悉心启迪、薪火相传。
              </p>

              <div v-if="overview.activity?.pool_commitment_hash" class="seal-hash-strip mono">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" class="strip-ico">
                  <path d="M12 3l7 3v5c0 5-3.2 8.8-7 10-3.8-1.2-7-5-7-10V6l7-3z" />
                  <path d="M9 12l2 2 4-4" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
                <span>签池 SHA-256 存证：{{ overview.activity.pool_commitment_hash.slice(0, 18) }}...</span>
              </div>
            </div>

            <!-- 右区：发光指导勋章 + 动态朱红礼聘印章 -->
            <div class="crest-right">
              <div class="medal-ring-box">
                <svg viewBox="0 0 132 132" class="medal-svg" aria-hidden="true">
                  <defs>
                    <linearGradient id="medalGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                      <stop offset="0%" stop-color="#f5df9e" />
                      <stop offset="52%" stop-color="#38bdf8" />
                      <stop offset="100%" stop-color="#c9a661" />
                    </linearGradient>
                  </defs>
                  <circle cx="66" cy="66" r="56" fill="none" stroke="rgba(255,255,255,0.08)" stroke-width="5" />
                  <circle
                    cx="66"
                    cy="66"
                    r="56"
                    fill="none"
                    stroke="url(#medalGrad)"
                    stroke-width="5"
                    stroke-linecap="round"
                    stroke-dasharray="310 50"
                    class="medal-arc"
                  />
                </svg>
                <div class="medal-inner">
                  <span class="medal-kicker">指导学生</span>
                  <strong class="medal-num tabular-nums">{{ overview.students.length }}</strong>
                  <span class="medal-unit">位本科生</span>
                </div>
              </div>

              <div class="cinnabar-stamp" :class="{ 'is-stamped': stamped }">
                <span>大禹学院</span>
                <span class="stamp-line">正式礼聘</span>
              </div>
            </div>
          </div>

          <!-- 底部快捷操作栏 -->
          <div class="crest-action-bar">
            <button
              type="button"
              class="gold-shimmer-btn crest-primary-btn"
              :disabled="generatingPoster"
              @click="generateAppointmentPoster"
            >
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="btn-ico">
                <rect x="3" y="4" width="18" height="16" rx="2" />
                <path d="M8 10h8M8 14h5" stroke-linecap="round" />
              </svg>
              <span>{{ generatingPoster ? '正在渲染典藏海报...' : '生成导师聘书暨指导学生名单海报' }}</span>
            </button>
            <button
              type="button"
              class="xmas-festive-btn"
              :disabled="generatingXmas"
              @click="openChristmasModal"
            >
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" class="btn-ico">
                <path d="M12 2v20M3.34 7l17.32 10M20.66 7L3.34 17" stroke-linecap="round" />
                <path d="M12 5.5l2-1.8M12 5.5l-2-1.8M12 18.5l2 1.8M12 18.5l-2 1.8" stroke-linecap="round" stroke-linejoin="round" />
                <circle cx="12" cy="12" r="1.8" fill="currentColor" stroke="none" />
              </svg>
              <span>{{ generatingXmas ? '正在绘制圣诞贺卡...' : '生成圣诞节专属贺卡' }}</span>
            </button>
            <button
              v-if="overview.students.length"
              type="button"
              class="ghost-gold-btn"
              @click="exportCsv"
            >
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" class="btn-ico">
                <path d="M12 4v11m0 0l-4-4m4 4l4-4M5 19h14" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
              <span>导出名单 (.csv)</span>
            </button>
            <button
              v-if="overview.students.length"
              type="button"
              class="ghost-gold-btn"
              @click="copyAllContacts"
            >
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" class="btn-ico">
                <rect x="9" y="9" width="11" height="11" rx="2" />
                <path d="M5 15V6a2 2 0 0 1 2-2h9" stroke-linecap="round" />
              </svg>
              <span>复制全部联系方式</span>
            </button>
          </div>
        </div>
      </section>

      <!-- ================= 第二幕：指导本科生名单（双栏流光档案卡） ================= -->
      <section class="dossier-section">
        <div class="block-heading">
          <div class="bh-left">
            <span class="bh-bar"></span>
            <div>
              <h2>指导本科生名单</h2>
              <p>共 {{ overview.students.length }} 位本科生 · 经阳光纯随机抽签事务唯一锁定，仅您本人与教务可见</p>
            </div>
          </div>
          <span class="bh-badge tabular-nums">{{ overview.students.length }} / {{ overview.students.length }} 已落定</span>
        </div>

        <div v-if="overview.students.length" class="scholar-grid">
          <article
            v-for="(s, idx) in overview.students"
            :key="s.record_id"
            class="scholar-card"
            :style="{ '--stagger': `${idx * 90}ms` }"
          >
            <div class="sc-top-glow"></div>
            <div class="scholar-head">
              <div class="scholar-id-group">
                <span class="scholar-num tabular-nums">{{ String(idx + 1).padStart(2, '0') }}</span>
                <div>
                  <div class="scholar-name-row">
                    <h3>{{ s.name }}</h3>
                    <span class="scholar-major">{{ s.major_name }}</span>
                  </div>
                  <div class="scholar-class">
                    <span class="tabular-nums">{{ s.student_no }}</span>
                    <template v-if="s.class_name"> · {{ s.class_name }}</template>
                  </div>
                </div>
              </div>
              <span class="scholar-src-pill">{{ sourceText(s.source) }}</span>
            </div>

            <!-- 联系操作坞（纯线性矢量图标） -->
            <div class="contact-dock">
              <div class="dock-row">
                <div class="dock-info">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" class="dock-ico">
                    <path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z" stroke-linejoin="round" />
                  </svg>
                  <span v-if="s.phone" class="dock-val tabular-nums">{{ s.phone }}</span>
                  <span v-else class="dock-empty">暂未填写手机号</span>
                </div>
                <div v-if="s.phone" class="dock-btns">
                  <a :href="`tel:${s.phone}`" class="dock-btn is-accent">拨打</a>
                  <button type="button" class="dock-btn" @click="copyText(s.phone, '手机号')">复制</button>
                </div>
              </div>

              <div class="dock-row">
                <div class="dock-info">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" class="dock-ico">
                    <rect x="3" y="5" width="18" height="14" rx="2" />
                    <path d="M3 7l9 6 9-6" stroke-linecap="round" stroke-linejoin="round" />
                  </svg>
                  <span v-if="s.email" class="dock-val mail-val">{{ s.email }}</span>
                  <span v-else class="dock-empty">待学生补充邮箱</span>
                </div>
                <div v-if="s.email" class="dock-btns">
                  <a :href="`mailto:${s.email}`" class="dock-btn is-accent">发信</a>
                  <button type="button" class="dock-btn" @click="copyText(s.email, '邮箱')">复制</button>
                </div>
              </div>
            </div>

            <div class="scholar-foot">
              <div class="sf-meta tabular-nums">
                <span>签号：{{ s.ticket_code || '—' }}</span>
                <span>{{ formatTime(s.drawn_at) }}</span>
              </div>
              <button type="button" class="sf-copy-card" @click="copyStudentCard(s)">
                复制联系名片
              </button>
            </div>
          </article>
        </div>

        <div v-else class="empty-panel">
          暂未分配到学生记录
        </div>
      </section>

      <!-- ================= 第三幕：我的导师名片与联系邮箱（学生端实时同步） ================= -->
      <section class="profile-card">
        <div class="block-heading compact">
          <div class="bh-left">
            <span class="bh-bar cyan"></span>
            <div>
              <h2>我的导师名片与联系邮箱</h2>
              <p>保存后实时同步至所指导学生的《分配结果确认单》页面，方便学生主动联系您</p>
            </div>
          </div>
          <span class="sync-status-pill" :class="overview.mentor.email ? 'is-synced' : 'is-pending'">
            <i class="s-dot"></i>
            {{ overview.mentor.email ? '已向学生同步展示' : '待完善邮箱' }}
          </span>
        </div>

        <!-- 已录入邮箱时的精致名片预览态 -->
        <div v-if="overview.mentor.email && !editingContact" class="namecard-preview">
          <div class="nc-items">
            <div class="nc-item">
              <span class="nc-lbl">电子邮箱</span>
              <strong class="nc-val mail">{{ overview.mentor.email }}</strong>
            </div>
            <div class="nc-item">
              <span class="nc-lbl">联系电话</span>
              <strong class="nc-val tabular-nums">{{ overview.mentor.phone || '未公开' }}</strong>
            </div>
            <div class="nc-item wide">
              <span class="nc-lbl">办公地点 / 联系说明</span>
              <strong class="nc-val">{{ overview.mentor.office || '建议先通过邮件联系预约见面时间' }}</strong>
            </div>
          </div>
          <button type="button" class="ghost-gold-btn nc-edit-btn" @click="editingContact = true">
            修改名片 / 查询码
          </button>
        </div>

        <!-- 编辑态（未填邮箱默认展开） -->
        <form v-else class="profile-form" @submit.prevent="handleSaveContact">
          <div class="pf-field">
            <label for="mp-email">电子邮箱（推荐填写，学生可直接一键发信）</label>
            <input id="mp-email" v-model.trim="form.email" type="email" placeholder="例如 teacher@hhu.edu.cn" />
          </div>
          <div class="pf-field">
            <label for="mp-phone">联系电话（选填）</label>
            <input id="mp-phone" v-model.trim="form.phone" type="tel" placeholder="办公电话或手机号码" />
          </div>
          <div class="pf-field full">
            <label for="mp-office">办公地点 / 指导联系说明（选填）</label>
            <input id="mp-office" v-model.trim="form.office" type="text" placeholder="如：闻天馆 301 / 建议先发送邮件附简要自我介绍" />
          </div>
          <div class="pf-field full">
            <label for="mp-code">修改个人查询码（选填，留空不修改）</label>
            <input id="mp-code" v-model.trim="form.new_access_code" type="text" placeholder="4～32 位字母或数字" maxlength="32" />
          </div>
          <div class="pf-actions full">
            <button type="submit" class="gold-shimmer-btn pf-submit" :disabled="saving">
              {{ saving ? '正在保存同步...' : '保存并实时同步给学生' }}
            </button>
            <button
              v-if="overview.mentor.email"
              type="button"
              class="ghost-cancel-btn"
              @click="cancelEdit"
            >
              取消
            </button>
          </div>
        </form>
      </section>

      <footer class="stage-footer">
        <span>河海大学大禹学院</span>
        <span class="f-dot">·</span>
        <span>本科生导师指导礼聘与联系平台</span>
      </footer>
    </main>

    <!-- 高清荣任聘书海报预览弹窗 -->
    <div v-if="posterUrl" class="poster-modal" @click.self="posterUrl = ''">
      <div class="poster-modal-box">
        <div class="pm-head">
          <span>长按海报可保存至手机相册，或点击下方按钮下载超清 PNG</span>
          <button type="button" class="pm-close" @click="posterUrl = ''">关闭</button>
        </div>
        <img :src="posterUrl" alt="大禹学院本科生指导教师聘书暨指导学生名单海报" class="pm-img" />
        <a :href="posterUrl" :download="posterFilename" class="gold-shimmer-btn pm-dl">
          下载 3× 超清荣任聘书海报
        </a>
      </div>
    </div>

    <!-- 圣诞节专属贺卡定制与预览弹窗 -->
    <div v-if="xmasModalOpen" class="poster-modal" @click.self="xmasModalOpen = false">
      <div class="poster-modal-box xmas-modal-box">
        <div class="pm-head">
          <span>冬日星河 · 圣诞节专属贺卡（长按图片可保存至手机）</span>
          <button type="button" class="pm-close xmas-close" @click="xmasModalOpen = false">关闭</button>
        </div>

        <div class="xmas-editor">
          <div class="xmas-preset-row">
            <button
              v-for="preset in XMAS_PRESETS"
              :key="preset.label"
              type="button"
              class="xmas-preset-btn"
              :class="{ active: xmasGreeting === preset.text }"
              @click="selectXmasPreset(preset.text)"
            >
              {{ preset.label }}
            </button>
          </div>
          <textarea
            v-model="xmasGreeting"
            rows="3"
            maxlength="220"
            class="xmas-textarea"
            placeholder="填写您想送给指导本科生的圣诞与新年祝福..."
          ></textarea>
          <div class="xmas-editor-foot">
            <span class="xmas-hint">贺卡自动隐去学生手机号与学号，适合直接发至微信群</span>
            <button
              type="button"
              class="xmas-refresh-btn"
              :disabled="generatingXmas"
              @click="generateChristmasCard"
            >
              {{ generatingXmas ? '绘制中...' : '更新贺卡寄语' }}
            </button>
          </div>
        </div>

        <img
          v-if="xmasCardUrl"
          :src="xmasCardUrl"
          alt="大禹学院圣诞节专属贺卡"
          class="pm-img xmas-pm-img"
        />
        <div v-else class="xmas-loading">正在渲染 3× 超清圣诞贺卡...</div>

        <a
          v-if="xmasCardUrl"
          :href="xmasCardUrl"
          :download="xmasFilename"
          class="xmas-dl-btn"
        >
          下载 3× 超清圣诞节专属贺卡 (.png)
        </a>
      </div>
    </div>

    <div v-if="toastMsg" class="stage-toast">{{ toastMsg }}</div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import StarlightWaterBg from '@/components/StarlightWaterBg.vue'

const props = defineProps<{
  overview: any
  saving?: boolean
  isDemo?: boolean
}>()

const emit = defineEmits<{
  (e: 'save-contact', payload: { email: string; phone: string; office: string; new_access_code?: string }, done: (ok: boolean, msg?: string) => void): void
  (e: 'logout'): void
}>()

const XMAS_PRESETS = [
  {
    label: '温情寄语',
    text: '冬至阳生，圣诞钟鸣。值此岁末温情时刻，很高兴成为大家在大禹学院的本科生指导教师！愿同学们在新的一年里心怀热忱、学业精进、平安喜乐，期待与大家开启一段充实而温暖的科研与成长之旅。',
  },
  {
    label: '治水求真',
    text: '星河长明，新岁将启。祝同学们圣诞快乐、冬日安康！愿大家秉承“艰苦朴素、实事求是、严格要求、勇于探索”的校训精神，在大禹学院涵养学术志趣，勇攀科研高峰，我们携手同行！',
  },
  {
    label: '新岁勉励',
    text: '岁末冬安，喜迎圣诞。很高兴与各位同学在阳光抽签中确定师生指导关系！愿这枚冬日贺卡伴随大家度过温暖充实的期末时光，祝愿新的一年学有所成、万事顺遂，随时欢迎大家来信交流。',
  },
]

const dustCanvas = ref<HTMLCanvasElement | null>(null)
const heroRef = ref<HTMLElement | null>(null)
const stamped = ref(false)
const editingContact = ref(false)
const generatingPoster = ref(false)
const posterUrl = ref('')
const xmasModalOpen = ref(false)
const generatingXmas = ref(false)
const xmasCardUrl = ref('')
const xmasGreeting = ref(XMAS_PRESETS[0].text)
const toastMsg = ref('')
const tiltX = ref(0)
const tiltY = ref(0)

let dustFrame = 0
let stampTimer: number | null = null
let toastTimer: number | null = null

const form = reactive({
  email: '',
  phone: '',
  office: '',
  new_access_code: '',
})

const tiltStyle = computed(() =>
  tiltX.value || tiltY.value
    ? { transform: `perspective(1200px) rotateX(${tiltX.value}deg) rotateY(${tiltY.value}deg)` }
    : undefined
)

const posterFilename = computed(() =>
  `大禹学院导师荣任聘书_${props.overview?.mentor?.name || ''}_${props.overview?.mentor?.mentor_code || ''}.png`
)

const xmasFilename = computed(() =>
  `大禹学院2026圣诞专属贺卡_${props.overview?.mentor?.name || '大禹学院'}.png`
)

function syncFormFromProps() {
  const m = props.overview?.mentor
  if (!m) return
  form.email = m.email || ''
  form.phone = m.phone || ''
  form.office = m.office || ''
  if (!m.email) editingContact.value = true
}

watch(() => props.overview, syncFormFromProps, { immediate: true, deep: false })

function showToast(msg: string) {
  toastMsg.value = msg
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = window.setTimeout(() => {
    toastMsg.value = ''
  }, 2600)
}

function sourceText(src?: string) {
  if (src === 'PRE_ASSIGNED') return '学院先行备案'
  if (src === 'ADMIN_MAKEUP') return '统一随机补抽'
  return '阳光随机中签'
}

function formatTime(s?: string) {
  if (!s) return '—'
  return new Date(s).toLocaleString('zh-CN', {
    year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit',
  })
}

function onTiltMove(e: MouseEvent) {
  if (window.innerWidth < 768 || !heroRef.value) return
  const r = heroRef.value.getBoundingClientRect()
  const px = (e.clientX - r.left) / r.width - 0.5
  const py = (e.clientY - r.top) / r.height - 0.5
  tiltY.value = Number((px * 4.2).toFixed(2))
  tiltX.value = Number((-py * 3.2).toFixed(2))
}

function onTiltReset() {
  tiltX.value = 0
  tiltY.value = 0
}

async function copyText(val: string, label = '内容') {
  try {
    await navigator.clipboard.writeText(val)
    showToast(`已复制${label}：${val}`)
  } catch {
    showToast(`请长按手动复制${label}：${val}`)
  }
}

function copyStudentCard(s: any) {
  const parts = [
    `${s.name}（${s.student_no} · ${s.major_name}${s.class_name ? ' ' + s.class_name : ''}）`,
    s.phone ? `手机：${s.phone}` : '',
    s.email ? `邮箱：${s.email}` : '',
  ].filter(Boolean)
  copyText(parts.join(' | '), '学生联系名片')
}

function copyAllContacts() {
  if (!props.overview?.students?.length) return
  const m = props.overview.mentor
  const lines = [
    `【河海大学大禹学院 · ${m.name} 导师指导本科生名单】`,
    ...props.overview.students.map((s: any, i: number) =>
      `${i + 1}. ${s.name} | ${s.student_no} | ${s.major_name}${s.class_name ? ' ' + s.class_name : ''} | 手机:${s.phone || '未填'} | 邮箱:${s.email || '未填'}`
    ),
  ]
  copyText(lines.join('\n'), '全部学生联系方式')
}

function handleSaveContact() {
  emit(
    'save-contact',
    {
      email: form.email,
      phone: form.phone,
      office: form.office,
      new_access_code: form.new_access_code || undefined,
    },
    (ok, msg) => {
      if (ok) {
        form.new_access_code = ''
        if (form.email) editingContact.value = false
        showToast(msg || '导师名片已保存并同步给学生')
      } else {
        showToast(msg || '保存失败，请检查输入')
      }
    }
  )
}

function cancelEdit() {
  syncFormFromProps()
  form.new_access_code = ''
  editingContact.value = false
}

function exportCsv() {
  if (!props.overview) return
  const m = props.overview.mentor
  const header = ['序号', '学号', '姓名', '专业', '班级', '手机号', '电子邮箱', '抽签来源', '签号', '抽签时间']
  const esc = (v: any) => `"${String(v ?? '').replace(/"/g, '""')}"`
  const lines = [header.map(esc).join(',')]
  props.overview.students.forEach((s: any, idx: number) => {
    lines.push([
      idx + 1, s.student_no, s.name, s.major_name, s.class_name, s.phone, s.email,
      sourceText(s.source), s.ticket_code, formatTime(s.drawn_at),
    ].map(esc).join(','))
  })
  const blob = new Blob(['\uFEFF' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `指导本科生名单_${m.name}_${m.mentor_code}.csv`
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

async function generateAppointmentPoster() {
  if (!props.overview) return
  generatingPoster.value = true
  try {
    const m = props.overview.mentor
    const act = props.overview.activity
    const stus = props.overview.students || []
    const scale = 3
    const W = 460
    const rowH = 68
    const H = 430 + Math.max(1, stus.length) * (rowH + 10) + 122
    const canvas = document.createElement('canvas')
    canvas.width = W * scale
    canvas.height = H * scale
    const ctx = canvas.getContext('2d')!
    ctx.scale(scale, scale)

    // 深海星澜背景
    const bg = ctx.createLinearGradient(0, 0, W, H)
    bg.addColorStop(0, '#092244')
    bg.addColorStop(0.55, '#05152c')
    bg.addColorStop(1, '#030c1b')
    ctx.fillStyle = bg
    ctx.fillRect(0, 0, W, H)

    const halo = ctx.createRadialGradient(W * 0.5, 80, 10, W * 0.5, 80, 250)
    halo.addColorStop(0, 'rgba(245, 223, 158, 0.24)')
    halo.addColorStop(1, 'rgba(245, 223, 158, 0)')
    ctx.fillStyle = halo
    ctx.fillRect(0, 0, W, 300)

    // 象牙白鎏金聘书芯
    const pad = 20
    const cw = W - pad * 2
    const ch = H - pad * 2
    ctx.fillStyle = '#fffdf7'
    ctx.fillRect(pad, pad, cw, ch)
    ctx.strokeStyle = '#c9a661'
    ctx.lineWidth = 2.6
    ctx.strokeRect(pad, pad, cw, ch)
    ctx.strokeStyle = 'rgba(201, 166, 97, 0.45)'
    ctx.lineWidth = 1
    ctx.strokeRect(pad + 7, pad + 7, cw - 14, ch - 14)

    const drawCorner = (x: number, y: number, sx: number, sy: number) => {
      ctx.strokeStyle = '#9c7938'
      ctx.lineWidth = 2
      ctx.beginPath()
      ctx.moveTo(x + sx * 15, y)
      ctx.lineTo(x, y)
      ctx.lineTo(x, y + sy * 15)
      ctx.stroke()
    }
    drawCorner(pad + 12, pad + 12, 1, 1)
    drawCorner(W - pad - 12, pad + 12, -1, 1)
    drawCorner(pad + 12, H - pad - 12, 1, -1)
    drawCorner(W - pad - 12, H - pad - 12, -1, -1)

    let y = pad + 26
    try {
      const img = new Image()
      img.src = '/dayu-logo.png'
      await new Promise<void>((resolve, reject) => {
        img.onload = () => resolve()
        img.onerror = () => reject()
      })
      const lh = 64
      const lw = lh * ((img.naturalWidth || 401) / (img.naturalHeight || 512))
      ctx.drawImage(img, (W - lw) / 2, y, lw, lh)
      y += lh + 15
    } catch {
      y += 28
    }

    ctx.textAlign = 'center'
    ctx.fillStyle = '#9c7938'
    ctx.font = 'bold 8.5px "Microsoft YaHei", sans-serif'
    ctx.fillText('DAYU COLLEGE OF HOHAI UNIVERSITY', W / 2, y)
    y += 22

    ctx.fillStyle = '#0B2E59'
    ctx.font = 'bold 20px "Microsoft YaHei", sans-serif'
    ctx.fillText('本科生指导教师荣任聘书', W / 2, y)
    y += 25
    ctx.font = 'bold 13.5px "Microsoft YaHei", sans-serif'
    ctx.fillStyle = '#0E6BA8'
    ctx.fillText(`暨指导本科生名单（共 ${stus.length} 人）`, W / 2, y)
    y += 20

    ctx.fillStyle = '#64748B'
    ctx.font = '10.5px "Microsoft YaHei", sans-serif'
    ctx.fillText(act?.name || '2026年河海大学大禹学院本科生导师抽签', W / 2, y)
    y += 18

    // 金色分隔线
    ctx.strokeStyle = '#c9a661'
    ctx.lineWidth = 1
    ctx.beginPath()
    ctx.moveTo(pad + 26, y)
    ctx.lineTo(W - pad - 26, y)
    ctx.stroke()
    y += 24

    // 导师信息尊享栏
    ctx.textAlign = 'center'
    ctx.fillStyle = '#0B2E59'
    ctx.font = 'bold 24px "Microsoft YaHei", sans-serif'
    ctx.fillText(m.name, W / 2, y)
    y += 20
    ctx.fillStyle = '#334155'
    ctx.font = '12px "Microsoft YaHei", sans-serif'
    const grp = m.sub_group ? ` · 第${m.sub_group}组` : ''
    ctx.fillText(`${m.title || '指导教师'} · ${m.college || ''} · ${m.direction_name}方向${grp}`, W / 2, y)
    y += 18
    ctx.fillStyle = '#0E6BA8'
    ctx.font = '10.5px "Microsoft YaHei", sans-serif'
    const contactLine = [
      m.email ? `邮箱：${m.email}` : '',
      m.phone ? `电话：${m.phone}` : '',
    ].filter(Boolean).join('  |  ') || `导师编号：${m.mentor_code}`
    ctx.fillText(contactLine, W / 2, y)
    y += 20

    ctx.fillStyle = '#64748B'
    ctx.font = '10.5px "Microsoft YaHei", sans-serif'
    ctx.fillText('谨聘请您担任本科生指导教师，指导本科生名单如下：', W / 2, y)
    y += 18

    // 学生名录卡片
    const tx = pad + 22
    const tw = cw - 44
    stus.forEach((s: any, idx: number) => {
      ctx.fillStyle = '#f8f5ec'
      ctx.fillRect(tx, y, tw, rowH)
      ctx.strokeStyle = 'rgba(201, 166, 97, 0.55)'
      ctx.lineWidth = 1
      ctx.strokeRect(tx, y, tw, rowH)

      ctx.fillStyle = '#0B2E59'
      ctx.fillRect(tx, y, 4, rowH)

      ctx.textAlign = 'left'
      ctx.fillStyle = '#9c7938'
      ctx.font = 'bold 14px Consolas, monospace'
      ctx.fillText(String(idx + 1).padStart(2, '0'), tx + 14, y + 38)

      ctx.fillStyle = '#0B2E59'
      ctx.font = 'bold 15px "Microsoft YaHei", sans-serif'
      ctx.fillText(`${s.name}`, tx + 44, y + 24)

      ctx.fillStyle = '#0E6BA8'
      ctx.font = '11px "Microsoft YaHei", sans-serif'
      ctx.fillText(`${s.major_name}${s.class_name ? ' · ' + s.class_name : ''}`, tx + 108, y + 24)

      ctx.fillStyle = '#475569'
      ctx.font = '10.5px Consolas, monospace'
      ctx.fillText(`学号: ${s.student_no}   手机: ${s.phone || '未填'}`, tx + 44, y + 43)

      ctx.fillStyle = '#64748B'
      ctx.font = '9.5px "Microsoft YaHei", sans-serif'
      ctx.fillText(`邮箱: ${s.email || '待学生补充'}   签号: ${s.ticket_code || '—'}`, tx + 44, y + 58)

      y += rowH + 10
    })

    // 底部防伪朱红印章
    y += 14
    const sx = pad + 26
    ctx.strokeStyle = '#b42318'
    ctx.lineWidth = 1.8
    ctx.strokeRect(sx, y + 6, 56, 48)
    ctx.textAlign = 'center'
    ctx.fillStyle = '#b42318'
    ctx.font = 'bold 11px "Microsoft YaHei", sans-serif'
    ctx.fillText('大禹学院', sx + 28, y + 26)
    ctx.fillText('正式礼聘', sx + 28, y + 44)

    ctx.textAlign = 'left'
    ctx.fillStyle = '#334155'
    ctx.font = 'bold 10.5px "Microsoft YaHei", sans-serif'
    ctx.fillText(`导师唯一编号：${m.mentor_code}`, sx + 70, y + 20)
    ctx.fillStyle = '#64748B'
    ctx.font = '9.5px Consolas, monospace'
    const ph = act?.pool_commitment_hash ? `${act.pool_commitment_hash.slice(0, 22)}...` : '—'
    ctx.fillText(`签池指纹: ${ph}`, sx + 70, y + 36)
    ctx.font = '9.5px "Microsoft YaHei", sans-serif'
    ctx.fillText('河海大学大禹学院 · 阳光随机分配唯一数字存证', sx + 70, y + 52)

    posterUrl.value = canvas.toDataURL('image/png')
  } finally {
    generatingPoster.value = false
  }
}

function wrapCanvasParagraphs(
  ctx: CanvasRenderingContext2D,
  text: string,
  maxWidth: number,
  indent = true
): string[] {
  const lines: string[] = []
  const paragraphs = (text || '').replace(/\r\n/g, '\n').split('\n')
  for (const rawPara of paragraphs) {
    const trimmed = rawPara.trim()
    if (!trimmed) {
      if (lines.length && lines[lines.length - 1] !== '') lines.push('')
      continue
    }
    const content = indent && !trimmed.startsWith('\u3000') ? `\u3000\u3000${trimmed}` : trimmed
    let current = ''
    for (const ch of Array.from(content)) {
      const test = current + ch
      if (current && ctx.measureText(test).width > maxWidth) {
        lines.push(current)
        current = ch
      } else {
        current = test
      }
    }
    if (current) lines.push(current)
  }
  return lines
}

function drawSnowflakeVector(
  ctx: CanvasRenderingContext2D,
  cx: number,
  cy: number,
  radius: number,
  alpha: number,
  color = '#f5df9e'
) {
  ctx.save()
  ctx.translate(cx, cy)
  ctx.strokeStyle = color
  ctx.globalAlpha = alpha
  ctx.lineWidth = Math.max(0.7, radius * 0.08)
  ctx.lineCap = 'round'
  for (let i = 0; i < 6; i++) {
    ctx.rotate(Math.PI / 3)
    ctx.beginPath()
    ctx.moveTo(0, 0)
    ctx.lineTo(0, -radius)
    ctx.stroke()
    const b1 = -radius * 0.62
    const bl = radius * 0.28
    ctx.beginPath()
    ctx.moveTo(0, b1)
    ctx.lineTo(-bl * 0.72, b1 - bl * 0.6)
    ctx.moveTo(0, b1)
    ctx.lineTo(bl * 0.72, b1 - bl * 0.6)
    ctx.stroke()
  }
  ctx.restore()
}

function drawHollyCorner(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  sx: number,
  sy: number
) {
  ctx.save()
  ctx.translate(x, y)
  ctx.scale(sx, sy)

  // 金色折角框线
  ctx.strokeStyle = '#9c7938'
  ctx.lineWidth = 1.8
  ctx.beginPath()
  ctx.moveTo(22, 0)
  ctx.lineTo(0, 0)
  ctx.lineTo(0, 22)
  ctx.stroke()

  // 深绿冬青叶片
  const drawLeaf = (angle: number, len: number) => {
    ctx.save()
    ctx.translate(9, 9)
    ctx.rotate(angle)
    ctx.fillStyle = '#14532d'
    ctx.beginPath()
    ctx.moveTo(0, 0)
    ctx.quadraticCurveTo(len * 0.35, -len * 0.36, len, 0)
    ctx.quadraticCurveTo(len * 0.35, len * 0.36, 0, 0)
    ctx.closePath()
    ctx.fill()
    ctx.strokeStyle = 'rgba(229, 199, 130, 0.5)'
    ctx.lineWidth = 0.7
    ctx.beginPath()
    ctx.moveTo(0, 0)
    ctx.lineTo(len * 0.85, 0)
    ctx.stroke()
    ctx.restore()
  }
  drawLeaf(0.28, 17)
  drawLeaf(1.26, 17)

  // 朱红冬青浆果
  const berries = [
    [8.5, 8.5, 3.2],
    [13.8, 10.2, 2.7],
    [10.2, 13.8, 2.7],
  ]
  for (const [bx, by, br] of berries) {
    ctx.fillStyle = '#991b1b'
    ctx.beginPath()
    ctx.arc(bx, by, br, 0, Math.PI * 2)
    ctx.fill()
    ctx.fillStyle = 'rgba(255, 226, 226, 0.65)'
    ctx.beginPath()
    ctx.arc(bx - br * 0.32, by - br * 0.32, br * 0.3, 0, Math.PI * 2)
    ctx.fill()
  }
  ctx.restore()
}

function drawEightPointStar(
  ctx: CanvasRenderingContext2D,
  cx: number,
  cy: number,
  outerR: number,
  innerR: number,
  color: string
) {
  ctx.save()
  ctx.translate(cx, cy)
  ctx.fillStyle = color
  ctx.beginPath()
  for (let i = 0; i < 8; i++) {
    const r = i % 2 === 0 ? outerR : innerR
    const angle = (i * Math.PI) / 4 - Math.PI / 2
    const px = Math.cos(angle) * r
    const py = Math.sin(angle) * r
    if (i === 0) ctx.moveTo(px, py)
    else ctx.lineTo(px, py)
  }
  ctx.closePath()
  ctx.fill()
  ctx.restore()
}

function openChristmasModal() {
  xmasModalOpen.value = true
  generateChristmasCard()
}

function selectXmasPreset(text: string) {
  xmasGreeting.value = text
  generateChristmasCard()
}

async function generateChristmasCard() {
  if (!props.overview) return
  generatingXmas.value = true
  try {
    const m = props.overview.mentor
    const stus = props.overview.students || []
    const scale = 3
    const W = 460
    const pad = 22
    const cw = W - pad * 2
    const innerTextW = cw - 60
    const fontFamily = '"Microsoft YaHei", "PingFang SC", "Hiragino Sans GB", sans-serif'
    const serifFamily = '"Songti SC", "STSong", "Noto Serif SC", "Microsoft YaHei", serif'

    // 预测量文本换行高度
    const measurer = document.createElement('canvas').getContext('2d')!
    measurer.font = `bold 14px ${fontFamily}`
    const salutationText = stus.length
      ? `亲爱的 ${stus.map((s: any) => s.name).join('、')} 同学：`
      : '致河海大学大禹学院全体同学：'
    const salutationLines = wrapCanvasParagraphs(measurer, salutationText, innerTextW, false)

    measurer.font = `13px ${fontFamily}`
    const bodyText = xmasGreeting.value.trim() || XMAS_PRESETS[0].text
    const bodyLines = wrapCanvasParagraphs(measurer, bodyText, innerTextW, true)

    const salH = salutationLines.length * 22
    const bodyH = bodyLines.length * 25
    const stuRowH = 27
    const stuBoxH = stus.length ? 36 + stus.length * stuRowH + 10 : 0
    const headerH = 216
    const footerH = 114
    const H = pad * 2 + headerH + salH + 12 + bodyH + (stuBoxH ? 18 + stuBoxH : 0) + 22 + footerH

    const canvas = document.createElement('canvas')
    canvas.width = W * scale
    canvas.height = H * scale
    const ctx = canvas.getContext('2d')!
    ctx.scale(scale, scale)

    // 1. 外框：深松墨绿 -> 勃艮第暖绒红渐变
    const outerBg = ctx.createLinearGradient(0, 0, W, H)
    outerBg.addColorStop(0, '#07231c')
    outerBg.addColorStop(0.38, '#0d3025')
    outerBg.addColorStop(0.74, '#241017')
    outerBg.addColorStop(1, '#35111a')
    ctx.fillStyle = outerBg
    ctx.fillRect(0, 0, W, H)

    // 顶部香槟金星芒光晕
    const topHalo = ctx.createRadialGradient(W * 0.5, 18, 6, W * 0.5, 18, 260)
    topHalo.addColorStop(0, 'rgba(245, 223, 158, 0.34)')
    topHalo.addColorStop(0.5, 'rgba(245, 223, 158, 0.08)')
    topHalo.addColorStop(1, 'rgba(245, 223, 158, 0)')
    ctx.fillStyle = topHalo
    ctx.fillRect(0, 0, W, 280)

    // 底部暖红壁炉微光
    const botHalo = ctx.createRadialGradient(W * 0.5, H - 20, 10, W * 0.5, H - 20, 240)
    botHalo.addColorStop(0, 'rgba(185, 28, 28, 0.28)')
    botHalo.addColorStop(1, 'rgba(185, 28, 28, 0)')
    ctx.fillStyle = botHalo
    ctx.fillRect(0, H - 260, W, 260)

    // 外框星尘光斑与矢量雪花
    const edgeStars = [
      [12, 58, 1.3], [448, 72, 1.5], [10, 188, 1.1], [450, 240, 1.4],
      [11, 355, 1.2], [449, 412, 1.3], [13, H - 140, 1.4], [448, H - 96, 1.2],
      [68, 11, 1.2], [148, 12, 1.0], [312, 11, 1.3], [392, 12, 1.1],
      [82, H - 11, 1.2], [378, H - 11, 1.2],
    ]
    for (const [sx, sy, sr] of edgeStars) {
      ctx.fillStyle = 'rgba(245, 223, 158, 0.72)'
      ctx.beginPath()
      ctx.arc(sx, sy, sr, 0, Math.PI * 2)
      ctx.fill()
    }
    drawSnowflakeVector(ctx, 11, 115, 7, 0.45)
    drawSnowflakeVector(ctx, 449, 155, 7.5, 0.42)
    drawSnowflakeVector(ctx, 11, H - 220, 6.5, 0.4)
    drawSnowflakeVector(ctx, 449, H - 190, 7, 0.4)

    // 2. 内芯象牙暖宣纸卡片
    const ch = H - pad * 2
    const paperGrad = ctx.createLinearGradient(pad, pad, pad, pad + ch)
    paperGrad.addColorStop(0, '#fffdf7')
    paperGrad.addColorStop(0.55, '#fdf9ef')
    paperGrad.addColorStop(1, '#faf2e1')
    ctx.fillStyle = paperGrad
    ctx.fillRect(pad, pad, cw, ch)

    // 双层金红细框
    ctx.strokeStyle = '#c9a661'
    ctx.lineWidth = 2.4
    ctx.strokeRect(pad, pad, cw, ch)
    ctx.strokeStyle = 'rgba(153, 27, 27, 0.45)'
    ctx.lineWidth = 1.1
    ctx.strokeRect(pad + 6.5, pad + 6.5, cw - 13, ch - 13)

    // 载入大禹学院院徽
    let logoImg: HTMLImageElement | null = null
    try {
      const img = new Image()
      img.src = '/dayu-logo.png'
      await new Promise<void>((resolve, reject) => {
        img.onload = () => resolve()
        img.onerror = () => reject()
      })
      logoImg = img
    } catch {
      logoImg = null
    }

    // 居中暗纹水印
    if (logoImg) {
      ctx.save()
      ctx.globalAlpha = 0.038
      const wmH = 210
      const wmW = wmH * ((logoImg.naturalWidth || 401) / (logoImg.naturalHeight || 512))
      ctx.drawImage(logoImg, (W - wmW) / 2, H * 0.42 - wmH / 2, wmW, wmH)
      ctx.restore()
    }

    // 纸面极淡雪花暗纹
    drawSnowflakeVector(ctx, pad + 42, pad + 112, 16, 0.08, '#14532d')
    drawSnowflakeVector(ctx, W - pad - 42, pad + 112, 16, 0.08, '#991b1b')

    // 四角松叶冬青与浆果
    drawHollyCorner(ctx, pad + 12, pad + 12, 1, 1)
    drawHollyCorner(ctx, W - pad - 12, pad + 12, -1, 1)
    drawHollyCorner(ctx, pad + 12, H - pad - 12, 1, -1)
    drawHollyCorner(ctx, W - pad - 12, H - pad - 12, -1, -1)

    // 3. 顶部冠冕：8 芒伯利恒星 + 对称松枝金弧 + 院徽
    let y = pad + 26
    ctx.strokeStyle = 'rgba(20, 83, 45, 0.5)'
    ctx.lineWidth = 1.2
    ctx.beginPath()
    ctx.moveTo(W / 2 - 78, y)
    ctx.quadraticCurveTo(W / 2 - 42, y - 5, W / 2 - 14, y)
    ctx.moveTo(W / 2 + 14, y)
    ctx.quadraticCurveTo(W / 2 + 42, y - 5, W / 2 + 78, y)
    ctx.stroke()
    for (const dx of [-58, -42, -26, 26, 42, 58]) {
      ctx.fillStyle = dx % 2 === 0 ? '#166534' : '#c9a661'
      ctx.beginPath()
      ctx.arc(W / 2 + dx, y - 2, 1.8, 0, Math.PI * 2)
      ctx.fill()
    }
    drawEightPointStar(ctx, W / 2, y, 8.5, 2.8, '#c9a661')
    drawEightPointStar(ctx, W / 2, y, 4.2, 1.5, '#991b1b')
    y += 18

    if (logoImg) {
      const lh = 58
      const lw = lh * ((logoImg.naturalWidth || 401) / (logoImg.naturalHeight || 512))
      ctx.strokeStyle = 'rgba(201, 166, 97, 0.42)'
      ctx.lineWidth = 1
      ctx.beginPath()
      ctx.arc(W / 2, y + lh / 2, 34, 0, Math.PI * 2)
      ctx.stroke()
      ctx.drawImage(logoImg, (W - lw) / 2, y, lw, lh)
      y += lh + 18
    } else {
      y += 40
    }

    ctx.textAlign = 'center'
    ctx.fillStyle = '#991b1b'
    ctx.font = `bold 8.5px ${fontFamily}`
    ctx.fillText('MERRY CHRISTMAS  &  HAPPY NEW YEAR', W / 2, y)
    y += 26

    ctx.fillStyle = '#0b2e59'
    ctx.font = `bold 21.5px ${serifFamily}`
    ctx.fillText('冬日星河 · 圣诞专属贺卡', W / 2, y)
    y += 20

    // 绶带胶囊
    const pillText = '河海大学大禹学院 · 2026.12.25'
    ctx.font = `bold 10.5px ${fontFamily}`
    const pillW = ctx.measureText(pillText).width + 28
    const pillH = 20
    const pillX = (W - pillW) / 2
    ctx.fillStyle = '#14532d'
    ctx.beginPath()
    ctx.roundRect(pillX, y - 5, pillW, pillH, 10)
    ctx.fill()
    ctx.strokeStyle = '#d8b66f'
    ctx.lineWidth = 0.9
    ctx.stroke()
    ctx.fillStyle = '#fff8e1'
    ctx.fillText(pillText, W / 2, y + 8.8)
    y += 28

    // 金色菱星分隔线
    ctx.strokeStyle = 'rgba(201, 166, 97, 0.65)'
    ctx.lineWidth = 1
    ctx.beginPath()
    ctx.moveTo(pad + 30, y)
    ctx.lineTo(W / 2 - 14, y)
    ctx.moveTo(W / 2 + 14, y)
    ctx.lineTo(W - pad - 30, y)
    ctx.stroke()
    drawEightPointStar(ctx, W / 2, y, 5.5, 1.9, '#b91c1c')
    y += 28

    // 4. 书信称呼与正文
    const tx = pad + 30
    ctx.textAlign = 'left'
    ctx.fillStyle = '#0b2e59'
    ctx.font = `bold 14px ${fontFamily}`
    for (const line of salutationLines) {
      ctx.fillText(line, tx, y)
      y += 22
    }
    y += 10

    ctx.font = `13px ${fontFamily}`
    for (const line of bodyLines) {
      ctx.fillStyle = '#1e293b'
      ctx.fillText(line, tx, y)
      ctx.strokeStyle = 'rgba(201, 166, 97, 0.28)'
      ctx.lineWidth = 0.8
      ctx.beginPath()
      ctx.moveTo(tx, y + 7)
      ctx.lineTo(W - pad - 30, y + 7)
      ctx.stroke()
      y += 25
    }

    // 5. 指导学生纪念名录框（无手机号与学号，保护隐私）
    if (stus.length) {
      y += 16
      const bx = pad + 26
      const bw = cw - 52
      ctx.fillStyle = '#fdf8ec'
      ctx.fillRect(bx, y, bw, stuBoxH)
      ctx.strokeStyle = 'rgba(201, 166, 97, 0.72)'
      ctx.lineWidth = 1
      ctx.strokeRect(bx, y, bw, stuBoxH)
      ctx.fillStyle = '#14532d'
      ctx.fillRect(bx, y, 3.5, stuBoxH)

      ctx.fillStyle = '#14532d'
      ctx.font = `bold 11px ${fontFamily}`
      ctx.fillText('2026 级本科生导师制 · 指导学生纪念名录', bx + 13, y + 21)

      let sy = y + 36
      stus.forEach((s: any, idx: number) => {
        ctx.fillStyle = '#9c7938'
        ctx.font = 'bold 11.5px Consolas, monospace'
        ctx.fillText(String(idx + 1).padStart(2, '0'), bx + 13, sy + 14)

        ctx.fillStyle = '#0b2e59'
        ctx.font = `bold 13px ${fontFamily}`
        ctx.fillText(`${s.name}`, bx + 38, sy + 14)

        ctx.fillStyle = '#475569'
        ctx.font = `11px ${fontFamily}`
        const meta = `${s.major_name}${s.class_name ? ' · ' + s.class_name : ''}`
        ctx.fillText(meta, bx + 104, sy + 14)

        if (idx < stus.length - 1) {
          ctx.strokeStyle = 'rgba(201, 166, 97, 0.25)'
          ctx.lineWidth = 0.7
          ctx.beginPath()
          ctx.moveTo(bx + 13, sy + 23)
          ctx.lineTo(bx + bw - 12, sy + 23)
          ctx.stroke()
        }
        sy += stuRowH
      })
      y += stuBoxH + 20
    } else {
      y += 20
    }

    // 6. 落款与圆形朱红鎏金火漆印章
    const sealX = pad + 64
    const sealY = y + 40
    const sealGrad = ctx.createRadialGradient(sealX - 7, sealY - 8, 4, sealX, sealY, 34)
    sealGrad.addColorStop(0, '#c81e1e')
    sealGrad.addColorStop(0.65, '#991b1b')
    sealGrad.addColorStop(1, '#7f1d1d')
    ctx.fillStyle = sealGrad
    ctx.beginPath()
    ctx.arc(sealX, sealY, 33, 0, Math.PI * 2)
    ctx.fill()

    ctx.strokeStyle = '#e5c782'
    ctx.lineWidth = 1.4
    ctx.beginPath()
    ctx.arc(sealX, sealY, 28, 0, Math.PI * 2)
    ctx.stroke()
    ctx.strokeStyle = 'rgba(229, 199, 130, 0.55)'
    ctx.lineWidth = 0.8
    ctx.beginPath()
    ctx.arc(sealX, sealY, 24.5, 0, Math.PI * 2)
    ctx.stroke()

    drawEightPointStar(ctx, sealX, sealY - 14.5, 3.0, 1.0, '#f5df9e')
    ctx.textAlign = 'center'
    ctx.fillStyle = '#fff3cf'
    ctx.font = `bold 9.5px ${serifFamily}`
    ctx.fillText('大禹学院', sealX, sealY - 2)
    ctx.fillText('冬日祝愿', sealX, sealY + 8.5)
    ctx.font = 'bold 6.2px Consolas, monospace'
    ctx.fillStyle = '#f5df9e'
    ctx.fillText('2026.12.25', sealX, sealY + 17)

    // 右侧导师署名
    const rx = W - pad - 30
    ctx.textAlign = 'right'
    ctx.fillStyle = '#0b2e59'
    ctx.font = `bold 15px ${serifFamily}`
    ctx.fillText(`指导教师：${m.name}`, rx, y + 20)

    ctx.fillStyle = '#475569'
    ctx.font = `11px ${fontFamily}`
    ctx.fillText(`${m.title || '指导教师'} · ${m.college || ''}`, rx, y + 38)

    ctx.fillStyle = '#0e6ba8'
    ctx.font = `10.5px ${fontFamily}`
    if (m.email) {
      ctx.fillText(`邮箱：${m.email}`, rx, y + 55)
    } else {
      ctx.fillText(`${m.direction_name}方向`, rx, y + 55)
    }

    ctx.fillStyle = '#991b1b'
    ctx.font = `bold 10.5px ${fontFamily}`
    ctx.fillText('2026 年 12 月 25 日 · 圣诞节', rx, y + 73)

    // 底部外框铭文
    ctx.textAlign = 'center'
    ctx.fillStyle = 'rgba(245, 223, 158, 0.78)'
    ctx.font = `bold 7.5px ${fontFamily}`
    ctx.fillText('DAYU COLLEGE OF HOHAI UNIVERSITY · CHRISTMAS & NEW YEAR EDITION', W / 2, H - 8.5)

    xmasCardUrl.value = canvas.toDataURL('image/png')
  } finally {
    generatingXmas.value = false
  }
}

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

  const specks = Array.from({ length: 42 }, (_, i) => ({
    x: Math.random() * w,
    y: Math.random() * h,
    r: 0.9 + Math.random() * 2.0,
    vy: -0.16 - Math.random() * 0.34,
    vx: (Math.random() - 0.5) * 0.18,
    phase: Math.random() * Math.PI * 2,
    gold: i % 3 !== 0,
  }))

  const tick = (now: number) => {
    ctx.clearRect(0, 0, w, h)
    for (const s of specks) {
      s.y += s.vy
      s.x += s.vx + Math.sin(now * 0.0008 + s.phase) * 0.12
      if (s.y < -10) {
        s.y = h + 10
        s.x = Math.random() * w
      }
      const twinkle = 0.25 + 0.75 * (0.5 + 0.5 * Math.sin(now * 0.0018 + s.phase))
      ctx.globalAlpha = twinkle * 0.52
      ctx.fillStyle = s.gold ? '#f5df9e' : '#7dd3fc'
      ctx.beginPath()
      ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2)
      ctx.fill()
    }
    dustFrame = requestAnimationFrame(tick)
  }
  dustFrame = requestAnimationFrame(tick)
}

onMounted(() => {
  startDust()
  stampTimer = window.setTimeout(() => {
    stamped.value = true
  }, 420)
})

onBeforeUnmount(() => {
  cancelAnimationFrame(dustFrame)
  if (stampTimer) clearTimeout(stampTimer)
  if (toastTimer) clearTimeout(toastTimer)
})
</script>

<style scoped>
.mentor-dust-layer {
  position: fixed;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 0;
}

.mentor-stage-shell {
  min-height: 100vh;
  max-width: 1020px;
  margin: 0 auto;
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  color: #f1f5f9;
}

.mentor-topbar {
  border-radius: 0 0 14px 14px;
}

.topbar-right-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.demo-chip {
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  color: #061529;
  background: linear-gradient(90deg, #f5df9e, #38bdf8);
  white-space: nowrap;
}

.mentor-stage-body {
  padding: 20px 16px 42px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* ====== 第一幕：3D 鎏金流光荣任礼聘主卡 ====== */
.crest-card-outer {
  position: relative;
  padding: 1.5px;
  border-radius: 20px;
  background: conic-gradient(
    from var(--rim-angle, 0deg),
    rgba(245, 223, 158, 0.85),
    rgba(56, 189, 248, 0.45),
    rgba(201, 166, 97, 0.9),
    rgba(56, 189, 248, 0.25),
    rgba(245, 223, 158, 0.85)
  );
  box-shadow:
    0 24px 64px rgba(0, 0, 0, 0.52),
    0 0 42px rgba(56, 189, 248, 0.14);
  animation: rimSpin 11s linear infinite;
}

@property --rim-angle {
  syntax: '<angle>';
  inherits: false;
  initial-value: 0deg;
}

@keyframes rimSpin {
  to {
    --rim-angle: 360deg;
  }
}

.crest-card {
  position: relative;
  overflow: hidden;
  border-radius: 18.5px;
  padding: 26px 28px 22px;
  background:
    radial-gradient(ellipse at 18% 0%, rgba(56, 189, 248, 0.16), transparent 52%),
    radial-gradient(ellipse at 86% 20%, rgba(229, 199, 130, 0.18), transparent 48%),
    linear-gradient(155deg, rgba(10, 32, 64, 0.96) 0%, rgba(5, 17, 36, 0.98) 65%, rgba(4, 13, 28, 0.99) 100%);
  transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1);
}

.crest-sheen {
  position: absolute;
  inset: 0;
  pointer-events: none;
  background: linear-gradient(
    115deg,
    transparent 20%,
    rgba(255, 242, 194, 0.08) 46%,
    rgba(125, 211, 252, 0.07) 52%,
    transparent 76%
  );
  transform: translateX(-110%);
  animation: sheenSweep 7.5s ease-in-out infinite;
}

@keyframes sheenSweep {
  0%, 55% { transform: translateX(-110%); }
  100% { transform: translateX(115%); }
}

.crest-watermark {
  position: absolute;
  right: -24px;
  bottom: -36px;
  width: 240px;
  opacity: 0.055;
  pointer-events: none;
  filter: saturate(0.2) brightness(1.6);
}

.crest-wave-bg {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  width: 100%;
  height: 110px;
  pointer-events: none;
}

.c-ornament {
  position: absolute;
  width: 18px;
  height: 18px;
  border: 2px solid rgba(245, 223, 158, 0.65);
  pointer-events: none;
}
.c-ornament.tl { top: 12px; left: 12px; border-right: none; border-bottom: none; border-radius: 4px 0 0 0; }
.c-ornament.tr { top: 12px; right: 12px; border-left: none; border-bottom: none; border-radius: 0 4px 0 0; }
.c-ornament.bl { bottom: 12px; left: 12px; border-right: none; border-top: none; border-radius: 0 0 0 4px; }
.c-ornament.br { bottom: 12px; right: 12px; border-left: none; border-top: none; border-radius: 0 0 4px 0; }

.crest-grid {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
}

.crest-left {
  flex: 1;
  min-width: 0;
}

.crest-emblem-row {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 14px;
}

.crest-logo-ring {
  position: relative;
  width: 66px;
  height: 66px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.mini-astrolabe {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  animation: spinSlow 24s linear infinite;
}

@keyframes spinSlow {
  to { transform: rotate(360deg); }
}

.crest-logo-img {
  position: relative;
  height: 46px;
  width: auto;
  filter: drop-shadow(0 4px 12px rgba(0, 0, 0, 0.45));
}

.crest-kicker {
  font-size: 10.5px;
  letter-spacing: 0.16em;
  color: rgba(245, 223, 158, 0.85);
  font-weight: 600;
}

.crest-doc-title {
  margin-top: 2px;
  font-size: 17px;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: #f8fbff;
}

.crest-ribbons {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 14px;
}

.ribbon-pill {
  padding: 4px 11px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 500;
}
.ribbon-pill.gold {
  color: #f5df9e;
  background: rgba(201, 166, 97, 0.18);
  border: 1px solid rgba(245, 223, 158, 0.42);
}
.ribbon-pill.cyan {
  color: #bae6fd;
  background: rgba(56, 189, 248, 0.15);
  border: 1px solid rgba(125, 211, 252, 0.36);
}
.ribbon-pill.code {
  color: #e2e8f0;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.18);
}

.mentor-name-laurel {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 4px;
}

.laurel-branch {
  width: 26px;
  height: 44px;
  flex-shrink: 0;
}
.laurel-branch.is-right {
  transform: scaleX(-1);
}

.mentor-hero-name {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 40px;
  line-height: 1.15;
  font-weight: 700;
  letter-spacing: 0.12em;
  background: linear-gradient(115deg, #ffffff 8%, #fff1c2 52%, #e0c078 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  filter: drop-shadow(0 4px 18px rgba(245, 223, 158, 0.25));
}

.mentor-title-line {
  font-size: 15px;
  color: rgba(226, 238, 255, 0.92);
  margin-bottom: 10px;
  letter-spacing: 0.04em;
}
.sep-dot {
  margin: 0 8px;
  color: rgba(245, 223, 158, 0.72);
}

.appoint-motto {
  margin: 0 0 12px;
  font-size: 13px;
  color: rgba(186, 210, 238, 0.84);
  line-height: 1.65;
  max-width: 560px;
}

.seal-hash-strip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 6px;
  background: rgba(3, 14, 30, 0.56);
  border: 1px solid rgba(125, 211, 252, 0.22);
  font-size: 11px;
  color: #7dd3fc;
}

.strip-ico {
  width: 14px;
  height: 14px;
  flex-shrink: 0;
  color: #f5df9e;
}

.crest-right {
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 14px;
}

.medal-ring-box {
  position: relative;
  width: 132px;
  height: 132px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.medal-svg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  transform: rotate(-90deg);
}

.medal-arc {
  animation: arcGlow 3.2s ease-in-out infinite alternate;
}

@keyframes arcGlow {
  from { filter: drop-shadow(0 0 3px rgba(245, 223, 158, 0.45)); }
  to { filter: drop-shadow(0 0 10px rgba(56, 189, 248, 0.72)); }
}

.medal-inner {
  position: relative;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.medal-kicker {
  font-size: 11px;
  color: rgba(203, 213, 225, 0.85);
}

.medal-num {
  font-size: 40px;
  line-height: 1.08;
  font-weight: 800;
  background: linear-gradient(180deg, #fff5d1 0%, #e2b85f 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.medal-unit {
  font-size: 11px;
  color: #bae6fd;
}

.cinnabar-stamp {
  border: 2px solid #dc2626;
  color: #fca5a5;
  background: rgba(180, 35, 24, 0.16);
  border-radius: 6px;
  padding: 5px 12px;
  font-family: var(--font-serif);
  font-size: 12.5px;
  font-weight: 700;
  letter-spacing: 0.16em;
  display: flex;
  flex-direction: column;
  align-items: center;
  line-height: 1.3;
  opacity: 0;
  transform: scale(1.6) rotate(-12deg);
  transition: transform 0.36s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.25s ease;
  box-shadow: 0 0 18px rgba(220, 38, 38, 0.22) inset;
}

.cinnabar-stamp.is-stamped {
  opacity: 1;
  transform: scale(1) rotate(-6deg);
}

.stamp-line {
  border-top: 1px solid rgba(252, 165, 165, 0.55);
  margin-top: 2px;
  padding-top: 2px;
}

.crest-action-bar {
  position: relative;
  z-index: 1;
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid rgba(245, 223, 158, 0.18);
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: center;
}

.crest-primary-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  height: 44px;
  padding: 0 22px;
  font-size: 14px;
}

.xmas-festive-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  height: 44px;
  padding: 0 18px;
  border-radius: 10px;
  border: 1px solid rgba(245, 223, 158, 0.72);
  background: linear-gradient(135deg, #881322 0%, #6b1220 52%, #0f3d2e 100%);
  color: #fff6db;
  font-size: 13.5px;
  font-weight: 600;
  cursor: pointer;
  box-shadow: 0 8px 22px rgba(136, 19, 34, 0.34);
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
  white-space: nowrap;
}

.xmas-festive-btn:hover:not(:disabled) {
  transform: translateY(-1px);
  border-color: #fde68a;
  box-shadow: 0 12px 26px rgba(153, 27, 27, 0.44);
}

.xmas-festive-btn:disabled {
  opacity: 0.7;
  cursor: wait;
}

.ghost-gold-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  height: 44px;
  padding: 0 16px;
  border-radius: 10px;
  border: 1px solid rgba(229, 199, 130, 0.38);
  background: rgba(8, 28, 56, 0.66);
  color: #f5df9e;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s ease;
}

.ghost-gold-btn:hover {
  background: rgba(201, 166, 97, 0.18);
  border-color: rgba(245, 223, 158, 0.72);
}

.btn-ico {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
}

/* ====== 第二幕：指导本科生名单 ====== */
.dossier-section,
.profile-card {
  border-radius: 18px;
  padding: 22px;
  background: linear-gradient(165deg, rgba(9, 28, 56, 0.88), rgba(5, 16, 34, 0.94));
  border: 1px solid rgba(148, 197, 255, 0.22);
  box-shadow: 0 16px 42px rgba(0, 0, 0, 0.34);
  backdrop-filter: blur(18px);
}

.block-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}

.block-heading.compact {
  margin-bottom: 14px;
}

.bh-left {
  display: flex;
  align-items: center;
  gap: 11px;
}

.bh-bar {
  width: 4px;
  height: 30px;
  border-radius: 99px;
  background: linear-gradient(180deg, #f5df9e, #c9a661);
  flex-shrink: 0;
}

.bh-bar.cyan {
  background: linear-gradient(180deg, #38bdf8, #0e6ba8);
}

.bh-left h2 {
  margin: 0;
  font-size: 18px;
  color: #f8fbff;
  letter-spacing: 0.04em;
}

.bh-left p {
  margin: 2px 0 0;
  font-size: 12.5px;
  color: rgba(186, 210, 238, 0.78);
}

.bh-badge {
  padding: 4px 12px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
  color: #f5df9e;
  background: rgba(201, 166, 97, 0.14);
  border: 1px solid rgba(245, 223, 158, 0.38);
}

.scholar-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.scholar-card {
  position: relative;
  overflow: hidden;
  border-radius: 14px;
  padding: 16px 16px 13px;
  background:
    radial-gradient(ellipse at 100% 0%, rgba(56, 189, 248, 0.12), transparent 55%),
    rgba(3, 14, 30, 0.76);
  border: 1px solid rgba(229, 199, 130, 0.24);
  animation: cardRise 0.52s cubic-bezier(0.22, 1, 0.36, 1) both;
  animation-delay: var(--stagger, 0ms);
  transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
}

.scholar-card:hover {
  transform: translateY(-2px);
  border-color: rgba(245, 223, 158, 0.55);
  box-shadow: 0 12px 28px rgba(0, 0, 0, 0.35);
}

@keyframes cardRise {
  from { opacity: 0; transform: translateY(14px); }
  to { opacity: 1; transform: translateY(0); }
}

.sc-top-glow {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 2px;
  background: linear-gradient(90deg, rgba(245, 223, 158, 0.8), rgba(56, 189, 248, 0.65), transparent);
}

.scholar-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 10px;
}

.scholar-id-group {
  display: flex;
  align-items: center;
  gap: 11px;
  min-width: 0;
}

.scholar-num {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-size: 13.5px;
  font-weight: 800;
  color: #061529;
  background: linear-gradient(135deg, #fff1c2, #c9a661);
  box-shadow: 0 4px 12px rgba(201, 166, 97, 0.28);
}

.scholar-name-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.scholar-name-row h3 {
  margin: 0;
  font-size: 17px;
  color: #ffffff;
}

.scholar-major {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 999px;
  color: #bae6fd;
  background: rgba(14, 165, 233, 0.16);
  border: 1px solid rgba(125, 211, 252, 0.28);
}

.scholar-class {
  margin-top: 2px;
  font-size: 12px;
  color: rgba(186, 210, 238, 0.78);
}

.scholar-src-pill {
  flex-shrink: 0;
  font-size: 10.5px;
  padding: 2px 8px;
  border-radius: 999px;
  color: #f5df9e;
  border: 1px solid rgba(229, 199, 130, 0.34);
  background: rgba(201, 166, 97, 0.12);
  white-space: nowrap;
}

.contact-dock {
  margin-top: 12px;
  padding: 10px 12px;
  border-radius: 10px;
  background: rgba(8, 25, 50, 0.72);
  border: 1px solid rgba(148, 197, 255, 0.14);
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.dock-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.dock-info {
  display: flex;
  align-items: center;
  gap: 7px;
  min-width: 0;
  font-size: 13px;
}

.dock-ico {
  width: 15px;
  height: 15px;
  flex-shrink: 0;
  color: #7dd3fc;
}

.dock-val {
  color: #f1f5f9;
  font-weight: 500;
}

.dock-val.mail-val {
  word-break: break-all;
  color: #bae6fd;
}

.dock-empty {
  color: rgba(148, 163, 184, 0.72);
  font-size: 12px;
}

.dock-btns {
  display: flex;
  gap: 5px;
  flex-shrink: 0;
}

.dock-btn {
  padding: 3px 9px;
  border-radius: 6px;
  border: 1px solid rgba(148, 197, 255, 0.3);
  background: rgba(255, 255, 255, 0.05);
  color: #e2e8f0;
  font-size: 11.5px;
  text-decoration: none;
  cursor: pointer;
  white-space: nowrap;
}

.dock-btn.is-accent {
  border-color: rgba(245, 223, 158, 0.45);
  background: rgba(201, 166, 97, 0.16);
  color: #f5df9e;
}

.scholar-foot {
  margin-top: 10px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: 11px;
  color: rgba(148, 180, 218, 0.72);
}

.sf-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 10px;
}

.sf-copy-card {
  border: none;
  background: transparent;
  color: #7dd3fc;
  font-size: 11.5px;
  cursor: pointer;
  padding: 0;
  white-space: nowrap;
}

/* ====== 第三幕：导师联系名片 ====== */
.sync-status-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 11px;
  border-radius: 999px;
  font-size: 11.5px;
  white-space: nowrap;
}
.sync-status-pill .s-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
}
.sync-status-pill.is-synced {
  color: #bbf7d0;
  background: rgba(22, 163, 74, 0.2);
  border: 1px solid rgba(74, 222, 128, 0.42);
}
.sync-status-pill.is-synced .s-dot {
  background: #4ade80;
  box-shadow: 0 0 8px #4ade80;
}
.sync-status-pill.is-pending {
  color: #fef08a;
  background: rgba(161, 98, 7, 0.22);
  border: 1px solid rgba(250, 204, 21, 0.4);
}
.sync-status-pill.is-pending .s-dot {
  background: #facc15;
}

.namecard-preview {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  padding: 16px 18px;
  border-radius: 12px;
  background: rgba(3, 14, 30, 0.65);
  border: 1px solid rgba(229, 199, 130, 0.24);
}

.nc-items {
  display: grid;
  grid-template-columns: repeat(2, minmax(180px, 1fr));
  gap: 10px 24px;
  flex: 1;
}

.nc-item.wide {
  grid-column: 1 / -1;
}

.nc-lbl {
  display: block;
  font-size: 11.5px;
  color: rgba(186, 210, 238, 0.72);
}

.nc-val {
  color: #f8fbff;
  font-size: 14px;
}

.nc-val.mail {
  color: #7dd3fc;
  word-break: break-all;
}

.nc-edit-btn {
  height: 38px;
  font-size: 12.5px;
}

.profile-form {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.pf-field.full,
.pf-actions.full {
  grid-column: 1 / -1;
}

.pf-field label {
  display: block;
  margin-bottom: 5px;
  font-size: 12px;
  color: rgba(226, 238, 255, 0.88);
}

.pf-field input {
  width: 100%;
  height: 42px;
  padding: 0 13px;
  border-radius: 9px;
  border: 1px solid rgba(148, 197, 255, 0.28);
  background: rgba(3, 14, 30, 0.78);
  color: #f8fbff;
  font-size: 13.5px;
  outline: none;
}

.pf-field input:focus {
  border-color: rgba(245, 223, 158, 0.78);
  box-shadow: 0 0 0 3px rgba(201, 166, 97, 0.14);
}

.pf-actions {
  display: flex;
  gap: 10px;
}

.pf-submit {
  flex: 1;
  height: 44px;
  font-size: 14px;
}

.ghost-cancel-btn {
  height: 44px;
  padding: 0 18px;
  border-radius: 10px;
  border: 1px solid rgba(148, 197, 255, 0.3);
  background: transparent;
  color: #cbd5e1;
  cursor: pointer;
}

.empty-panel {
  padding: 36px 16px;
  text-align: center;
  color: rgba(186, 210, 238, 0.76);
}

.stage-footer {
  text-align: center;
  font-size: 12px;
  color: rgba(148, 163, 184, 0.72);
  padding: 6px 0 12px;
}
.f-dot {
  margin: 0 8px;
  color: rgba(229, 199, 130, 0.55);
}

/* 海报预览弹窗 */
.poster-modal {
  position: fixed;
  inset: 0;
  z-index: 900;
  background: rgba(2, 8, 20, 0.82);
  backdrop-filter: blur(10px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
}

.poster-modal-box {
  width: min(440px, 100%);
  max-height: 92vh;
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 16px;
  border-radius: 16px;
  background: rgba(7, 24, 48, 0.96);
  border: 1px solid rgba(245, 223, 158, 0.45);
}

.pm-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  font-size: 12px;
  color: #e2e8f0;
}

.pm-close {
  border: 1px solid rgba(245, 223, 158, 0.4);
  background: transparent;
  color: #f5df9e;
  border-radius: 6px;
  padding: 3px 10px;
  cursor: pointer;
  flex-shrink: 0;
}

.pm-img {
  width: 100%;
  max-height: 68vh;
  object-fit: contain;
  border-radius: 8px;
}

.pm-dl {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 42px;
  text-decoration: none;
  font-size: 14px;
}

/* 圣诞节专属贺卡弹窗 */
.xmas-modal-box {
  width: min(460px, 100%);
  background: linear-gradient(170deg, rgba(10, 38, 29, 0.98), rgba(44, 15, 23, 0.98));
  border-color: rgba(245, 223, 158, 0.62);
}

.xmas-close {
  border-color: rgba(245, 223, 158, 0.48);
  color: #fde68a;
}

.xmas-editor {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 10px 12px;
  border-radius: 10px;
  background: rgba(5, 18, 14, 0.56);
  border: 1px solid rgba(245, 223, 158, 0.28);
}

.xmas-preset-row {
  display: flex;
  gap: 7px;
  flex-wrap: wrap;
}

.xmas-preset-btn {
  padding: 3px 11px;
  border-radius: 999px;
  border: 1px solid rgba(245, 223, 158, 0.38);
  background: rgba(255, 255, 255, 0.05);
  color: #fde68a;
  font-size: 11.5px;
  cursor: pointer;
  transition: all 0.18s ease;
}

.xmas-preset-btn.active {
  background: linear-gradient(90deg, #f5df9e, #e5c782);
  color: #143326;
  font-weight: 700;
  border-color: #f5df9e;
}

.xmas-textarea {
  width: 100%;
  resize: vertical;
  min-height: 62px;
  max-height: 110px;
  padding: 8px 10px;
  border-radius: 8px;
  border: 1px solid rgba(245, 223, 158, 0.32);
  background: rgba(255, 252, 245, 0.08);
  color: #fffdf5;
  font-size: 12.5px;
  line-height: 1.55;
  outline: none;
  font-family: inherit;
}

.xmas-textarea:focus {
  border-color: rgba(245, 223, 158, 0.8);
}

.xmas-editor-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.xmas-hint {
  font-size: 11px;
  color: rgba(245, 223, 158, 0.72);
}

.xmas-refresh-btn {
  flex-shrink: 0;
  padding: 4px 12px;
  border-radius: 7px;
  border: 1px solid rgba(245, 223, 158, 0.56);
  background: rgba(153, 27, 27, 0.55);
  color: #fff7df;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
}

.xmas-refresh-btn:disabled {
  opacity: 0.65;
  cursor: wait;
}

.xmas-pm-img {
  max-height: 48vh;
}

.xmas-loading {
  padding: 42px 16px;
  text-align: center;
  font-size: 13px;
  color: #fde68a;
}

.xmas-dl-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 42px;
  border-radius: 10px;
  border: 1px solid rgba(245, 223, 158, 0.75);
  background: linear-gradient(135deg, #991b1b 0%, #7f1d1d 55%, #14532d 100%);
  color: #fff8e1;
  text-decoration: none;
  font-size: 13.5px;
  font-weight: 600;
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.35);
}

.stage-toast {
  position: fixed;
  left: 50%;
  bottom: 26px;
  transform: translateX(-50%);
  padding: 9px 18px;
  border-radius: 999px;
  background: rgba(7, 25, 52, 0.96);
  border: 1px solid rgba(245, 223, 158, 0.62);
  color: #f8fbff;
  font-size: 13px;
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.45);
  z-index: 999;
}

.mono {
  font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
}

@media (max-width: 760px) {
  .crest-card {
    padding: 20px 18px 18px;
  }
  .crest-grid {
    flex-direction: column;
    align-items: flex-start;
  }
  .crest-right {
    width: 100%;
    flex-direction: row;
    justify-content: space-between;
    padding-top: 8px;
    border-top: 1px dashed rgba(245, 223, 158, 0.2);
  }
  .medal-ring-box {
    width: 106px;
    height: 106px;
  }
  .medal-num {
    font-size: 32px;
  }
  .mentor-hero-name {
    font-size: 32px;
  }
  .crest-action-bar .crest-primary-btn,
  .crest-action-bar .xmas-festive-btn {
    width: 100%;
  }
  .crest-action-bar .ghost-gold-btn {
    flex: 1;
    padding: 0 8px;
    font-size: 12px;
    white-space: nowrap;
  }
  .dock-val.mail-val {
    font-size: 11.5px;
  }
  .dock-btn {
    padding: 3px 7px;
    font-size: 11px;
  }
  .namecard-preview {
    flex-direction: column;
    align-items: stretch;
  }
  .nc-edit-btn {
    width: 100%;
  }
  .scholar-grid,
  .profile-form,
  .nc-items {
    grid-template-columns: 1fr;
  }
  .dossier-section,
  .profile-card {
    padding: 16px 14px;
  }
}
</style>
