<template>
  <StarlightWaterBg />
  <div class="luxury-mobile-shell mentor-home-shell">
    <header class="luxury-topbar">
      <div class="luxury-brand">
        <img src="/dayu-logo.png" alt="河海大学大禹学院" class="dayu-nav-logo" />
        <div class="nav-brand-text">
          <span class="luxury-college">大禹学院 · 导师查询端</span>
          <span class="nav-sub">{{ overview?.activity?.name || '河海大学' }}</span>
        </div>
      </div>
      <button class="glass-pill-btn" @click="onLogout">退出</button>
    </header>

    <main v-if="overview" class="mentor-body">
      <!-- 导师身份与统计卡 -->
      <section class="panel-card identity-card">
        <div class="id-top">
          <div>
            <div class="id-kicker">
              <span>{{ overview.mentor.direction_name }}方向</span>
              <span v-if="overview.mentor.sub_group"> · 第 {{ overview.mentor.sub_group }} 组</span>
              <span class="code-tag mono">{{ overview.mentor.mentor_code }}</span>
            </div>
            <h1 class="id-name">
              {{ overview.mentor.name }}
              <span class="id-title">{{ overview.mentor.title }}</span>
            </h1>
            <div class="id-college">{{ overview.mentor.college }}</div>
          </div>
          <div class="stat-pill">
            <strong class="tabular-nums">{{ overview.students.length }}</strong>
            <span>分配学生(人)</span>
          </div>
        </div>
      </section>

      <!-- 导师联系信息维护卡（保存后学生端即刻同步显示） -->
      <section class="panel-card">
        <div class="section-head">
          <div>
            <h2>我的联系邮箱与办公信息</h2>
            <p>保存后将实时同步至所指导学生的确认书页面，方便学生联系您</p>
          </div>
          <span v-if="saveHint" class="saved-badge">{{ saveHint }}</span>
        </div>
        <form class="contact-grid" @submit.prevent="saveContact">
          <div class="c-field">
            <label for="mt-email">电子邮箱（推荐填写）</label>
            <input id="mt-email" v-model.trim="form.email" type="email" placeholder="例如 teacher@hhu.edu.cn" />
          </div>
          <div class="c-field">
            <label for="mt-phone">联系电话（选填）</label>
            <input id="mt-phone" v-model.trim="form.phone" type="tel" placeholder="办公电话或手机" />
          </div>
          <div class="c-field full">
            <label for="mt-office">办公地点 / 联系说明（选填）</label>
            <input id="mt-office" v-model.trim="form.office" type="text" placeholder="如：闻天馆 301 / 建议先发邮件预约" />
          </div>
          <div class="c-field full">
            <label for="mt-new-code">修改个人查询码（选填，留空不修改）</label>
            <input id="mt-new-code" v-model.trim="form.new_access_code" type="text" placeholder="4～32 位字母或数字" maxlength="32" />
          </div>
          <div class="c-actions full">
            <button type="submit" class="gold-shimmer-btn save-btn" :disabled="saving">
              {{ saving ? '正在保存...' : '保存并同步给学生' }}
            </button>
          </div>
        </form>
      </section>

      <!-- 已分配学生名单 -->
      <section class="panel-card">
        <div class="section-head">
          <div>
            <h2>本人指导本科生名单（共 {{ overview.students.length }} 人）</h2>
            <p>以下名单来自正式抽签锁定结果，仅您本人与学院教务可见</p>
          </div>
          <button v-if="overview.students.length" type="button" class="export-btn" @click="exportCsv">
            导出名单 (.csv)
          </button>
        </div>

        <div v-if="overview.students.length" class="stu-list">
          <article v-for="(s, idx) in overview.students" :key="s.record_id" class="stu-card">
            <div class="stu-top">
              <div class="stu-main">
                <span class="stu-idx tabular-nums">{{ idx + 1 }}</span>
                <div>
                  <div class="stu-name-row">
                    <strong>{{ s.name }}</strong>
                    <span class="stu-major">{{ s.major_name }}</span>
                  </div>
                  <div class="stu-sub tabular-nums">
                    学号：{{ s.student_no }}
                    <template v-if="s.class_name"> · {{ s.class_name }}</template>
                  </div>
                </div>
              </div>
              <span class="src-tag">{{ sourceText(s.source) }}</span>
            </div>

            <div class="stu-contact-row">
              <div class="sc-item">
                <span class="sc-label">手机：</span>
                <template v-if="s.phone">
                  <a :href="`tel:${s.phone}`" class="sc-link tabular-nums">{{ s.phone }}</a>
                  <button type="button" class="copy-mini" @click="copyText(s.phone, '手机号')">复制</button>
                </template>
                <span v-else class="sc-empty">学生尚未填写</span>
              </div>
              <div class="sc-item">
                <span class="sc-label">邮箱：</span>
                <template v-if="s.email">
                  <a :href="`mailto:${s.email}`" class="sc-link">{{ s.email }}</a>
                  <button type="button" class="copy-mini" @click="copyText(s.email, '邮箱')">复制</button>
                </template>
                <span v-else class="sc-empty">学生尚未填写</span>
              </div>
            </div>

            <div class="stu-foot tabular-nums">
              <span>签号：{{ s.ticket_code || '—' }}</span>
              <span>抽签时间：{{ formatTime(s.drawn_at) }}</span>
            </div>
          </article>
        </div>
        <div v-else class="empty-box">暂未分配到学生记录</div>
      </section>

      <div v-if="toastMsg" class="toast-float">{{ toastMsg }}</div>
    </main>

    <div v-else class="loading-wrap">{{ errorMsg || '正在加载指导学生名单...' }}</div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import StarlightWaterBg from '@/components/StarlightWaterBg.vue'
import { extractErrorMessage, mentorApi } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const auth = useAuthStore()

const overview = ref<any>(null)
const errorMsg = ref('')
const saving = ref(false)
const saveHint = ref('')
const toastMsg = ref('')
let toastTimer: number | null = null

const form = reactive({
  email: '',
  phone: '',
  office: '',
  new_access_code: '',
})

function showToast(msg: string) {
  toastMsg.value = msg
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = window.setTimeout(() => {
    toastMsg.value = ''
  }, 2400)
}

function sourceText(src?: string) {
  if (src === 'PRE_ASSIGNED') return '定向备案'
  if (src === 'ADMIN_MAKEUP') return '统一补抽'
  return '随机抽签'
}

function formatTime(s?: string) {
  if (!s) return '—'
  return new Date(s).toLocaleString('zh-CN', {
    year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit',
  })
}

async function copyText(val: string, label: string) {
  try {
    await navigator.clipboard.writeText(val)
    showToast(`已复制${label}：${val}`)
  } catch {
    showToast(`请手动复制${label}：${val}`)
  }
}

async function loadData() {
  try {
    const { data } = await mentorApi.get('/mentor/me/overview')
    overview.value = data
    form.email = data.mentor.email || ''
    form.phone = data.mentor.phone || ''
    form.office = data.mentor.office || ''
  } catch (err) {
    errorMsg.value = extractErrorMessage(err, '加载失败，请重新登录')
  }
}

async function saveContact() {
  saving.value = true
  saveHint.value = ''
  try {
    const { data } = await mentorApi.put('/mentor/me/contact', {
      email: form.email,
      phone: form.phone,
      office: form.office,
      new_access_code: form.new_access_code || undefined,
    })
    overview.value.mentor.email = data.email
    overview.value.mentor.phone = data.phone
    overview.value.mentor.office = data.office
    form.new_access_code = ''
    saveHint.value = '已同步'
    showToast(data.code_updated ? '联系信息与新查询码已保存' : '联系信息已保存并同步给学生')
  } catch (err) {
    showToast(extractErrorMessage(err, '保存失败'))
  } finally {
    saving.value = false
  }
}

function exportCsv() {
  if (!overview.value) return
  const m = overview.value.mentor
  const header = ['序号', '学号', '姓名', '专业', '班级', '手机号', '电子邮箱', '抽签来源', '签号', '抽签时间']
  const esc = (v: any) => `"${String(v ?? '').replace(/"/g, '""')}"`
  const lines = [header.map(esc).join(',')]
  overview.value.students.forEach((s: any, idx: number) => {
    lines.push([
      idx + 1,
      s.student_no,
      s.name,
      s.major_name,
      s.class_name,
      s.phone,
      s.email,
      sourceText(s.source),
      s.ticket_code,
      formatTime(s.drawn_at),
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

function onLogout() {
  auth.setMentorToken('')
  router.replace('/mentor/login')
}

onMounted(loadData)
</script>

<style scoped>
.mentor-home-shell {
  max-width: 820px;
}

.mentor-body {
  padding: 16px 16px 40px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.panel-card {
  border-radius: 14px;
  padding: 18px;
  background: linear-gradient(165deg, rgba(9, 28, 56, 0.9), rgba(5, 17, 36, 0.95));
  border: 1px solid rgba(229, 199, 130, 0.28);
  box-shadow: 0 12px 30px rgba(0, 0, 0, 0.32);
}

.id-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}

.id-kicker {
  font-size: 12px;
  color: #f5df9e;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
}

.code-tag {
  padding: 1px 7px;
  border-radius: 4px;
  font-size: 11px;
  color: #bae6fd;
  background: rgba(56, 189, 248, 0.14);
  border: 1px solid rgba(125, 211, 252, 0.28);
}

.id-name {
  margin: 6px 0 4px;
  font-size: 24px;
  color: #ffffff;
  display: flex;
  align-items: baseline;
  gap: 10px;
}

.id-title {
  font-size: 14px;
  font-weight: 500;
  color: rgba(240, 223, 168, 0.92);
}

.id-college {
  font-size: 13px;
  color: rgba(196, 218, 242, 0.86);
}

.stat-pill {
  flex-shrink: 0;
  min-width: 92px;
  padding: 10px 14px;
  border-radius: 12px;
  text-align: center;
  background: linear-gradient(145deg, rgba(201, 166, 97, 0.22), rgba(14, 165, 233, 0.12));
  border: 1px solid rgba(245, 223, 158, 0.44);
}

.stat-pill strong {
  display: block;
  font-size: 26px;
  line-height: 1.1;
  color: #f5df9e;
}

.stat-pill span {
  font-size: 11px;
  color: rgba(226, 238, 255, 0.82);
}

.section-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}

.section-head h2 {
  margin: 0 0 3px;
  font-size: 16px;
  color: #f8fbff;
}

.section-head p {
  margin: 0;
  font-size: 12px;
  color: rgba(186, 210, 238, 0.78);
}

.saved-badge {
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 11.5px;
  color: #bbf7d0;
  background: rgba(22, 163, 74, 0.24);
  border: 1px solid rgba(74, 222, 128, 0.42);
  white-space: nowrap;
}

.contact-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.c-field.full,
.c-actions.full {
  grid-column: 1 / -1;
}

.c-field label {
  display: block;
  margin-bottom: 5px;
  font-size: 12px;
  color: rgba(226, 238, 255, 0.88);
}

.c-field input {
  width: 100%;
  height: 40px;
  padding: 0 12px;
  border-radius: 8px;
  border: 1px solid rgba(148, 197, 255, 0.28);
  background: rgba(3, 14, 30, 0.72);
  color: #f8fbff;
  font-size: 13.5px;
  box-sizing: border-box;
  outline: none;
}

.c-field input:focus {
  border-color: rgba(245, 223, 158, 0.76);
}

.save-btn {
  width: 100%;
  height: 42px;
  border-radius: 9px;
  font-size: 14px;
  font-weight: 600;
}

.export-btn {
  flex-shrink: 0;
  padding: 7px 12px;
  border-radius: 8px;
  border: 1px solid rgba(125, 211, 252, 0.42);
  background: rgba(14, 165, 233, 0.14);
  color: #bae6fd;
  font-size: 12px;
  cursor: pointer;
}

.stu-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.stu-card {
  padding: 13px 14px;
  border-radius: 10px;
  background: rgba(3, 14, 30, 0.62);
  border: 1px solid rgba(148, 197, 255, 0.2);
}

.stu-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.stu-main {
  display: flex;
  align-items: center;
  gap: 10px;
}

.stu-idx {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 700;
  color: #0b2e59;
  background: linear-gradient(135deg, #f5df9e, #c9a661);
}

.stu-name-row {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #f8fbff;
  font-size: 15px;
}

.stu-major {
  font-size: 11px;
  padding: 1px 7px;
  border-radius: 999px;
  color: #bae6fd;
  background: rgba(56, 189, 248, 0.15);
}

.stu-sub {
  font-size: 12px;
  color: rgba(186, 210, 238, 0.78);
  margin-top: 2px;
}

.src-tag {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 999px;
  color: #f5df9e;
  border: 1px solid rgba(229, 199, 130, 0.35);
  background: rgba(201, 166, 97, 0.12);
}

.stu-contact-row {
  margin-top: 10px;
  padding-top: 9px;
  border-top: 1px dashed rgba(148, 197, 255, 0.16);
  display: flex;
  flex-wrap: wrap;
  gap: 8px 18px;
  font-size: 12.5px;
}

.sc-item {
  display: flex;
  align-items: center;
  gap: 5px;
}

.sc-label {
  color: rgba(186, 210, 238, 0.74);
}

.sc-link {
  color: #7dd3fc;
  text-decoration: none;
}

.sc-empty {
  color: rgba(148, 163, 184, 0.72);
}

.copy-mini {
  border: 1px solid rgba(125, 211, 252, 0.3);
  background: transparent;
  color: #bae6fd;
  font-size: 11px;
  border-radius: 4px;
  padding: 1px 6px;
  cursor: pointer;
}

.stu-foot {
  margin-top: 8px;
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 6px;
  font-size: 11px;
  color: rgba(148, 180, 218, 0.72);
}

.empty-box,
.loading-wrap {
  padding: 28px 12px;
  text-align: center;
  color: rgba(196, 218, 242, 0.8);
}

.toast-float {
  position: fixed;
  left: 50%;
  bottom: 24px;
  transform: translateX(-50%);
  padding: 9px 16px;
  border-radius: 999px;
  background: rgba(8, 28, 56, 0.96);
  border: 1px solid rgba(245, 223, 158, 0.55);
  color: #f8fbff;
  font-size: 13px;
  z-index: 999;
}

@media (max-width: 560px) {
  .contact-grid {
    grid-template-columns: 1fr;
  }
}
</style>
