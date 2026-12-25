<template>
  <StarlightWaterBg />
  <div class="luxury-mobile-shell">
    <header class="luxury-topbar">
      <button class="glass-pill-btn" @click="props.demoResult ? emit('back-home') : router.push('/home')">返回首页</button>
      <span class="nav-title">典藏分配确认书</span>
      <button class="glass-pill-btn" @click="onLogout">退出</button>
    </header>

    <main v-if="result" class="result-body">
      <!-- 外层深海鎏金画框 + 内层高定象牙白证书芯 -->
      <div class="cert-outer-frame">
        <article class="cert-card">
          <span class="corner tl"></span>
          <span class="corner tr"></span>
          <span class="corner bl"></span>
          <span class="corner br"></span>

          <header class="cert-head">
            <img src="/dayu-logo.png" alt="河海大学大禹学院" class="cert-logo" />
            <div class="cert-gold-kicker">DAYU COLLEGE OF HOHAI UNIVERSITY</div>
            <h1 class="cert-title">大禹学院本科生指导教师<br />分配结果确认单</h1>
            <div class="cert-activity">{{ result.activity.name }}</div>
            <div v-if="result.student.is_simulated" style="margin-top: 8px;">
              <span class="sim-badge">脱敏测试结果 · 非正式名单</span>
            </div>
          </header>

          <section class="cert-info-grid">
            <div class="info-cell">
              <span class="il">学生姓名</span>
              <span class="iv">{{ result.student.name }}</span>
            </div>
            <div class="info-cell">
              <span class="il">学号</span>
              <span class="iv tabular-nums">{{ result.student.student_no }}</span>
            </div>
            <div class="info-cell full">
              <span class="il">所属专业</span>
              <span class="iv">{{ result.student.major_full_name }}</span>
            </div>
            <div class="info-cell full">
              <span class="il">完成时间</span>
              <span class="iv tabular-nums">{{ formatTime(result.student.completed_all_at) }}</span>
            </div>
          </section>

          <section class="cert-seats">
            <div v-for="r in result.records" :key="r.record_id" class="seat-card">
              <span class="seat-dir">{{ r.direction_name }}</span>
              <div class="seat-mid">
                <div class="seat-name-row">
                  <span class="seat-mentor">{{ r.mentor_name }}</span>
                  <span class="seat-src" :class="r.source === 'PRE_ASSIGNED' ? 'is-pre' : (r.source === 'ADMIN_MAKEUP' ? 'is-mk' : 'is-rnd')">
                    {{ sourceText(r.source) }}
                  </span>
                </div>
                <div class="seat-meta">{{ r.mentor_title }} · {{ r.mentor_college }}<template v-if="r.mentor_sub_group"> · 第{{ r.mentor_sub_group }}组</template></div>
                <div class="seat-contact-box">
                  <div v-if="r.mentor_email" class="scb-row">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" class="scb-ico">
                      <rect x="3" y="5" width="18" height="14" rx="2" />
                      <path d="M3 7l9 6 9-6" stroke-linecap="round" stroke-linejoin="round" />
                    </svg>
                    <span class="scb-lbl">联系邮箱：</span>
                    <span class="scb-val">{{ r.mentor_email }}</span>
                    <div class="scb-btns">
                      <a :href="`mailto:${primaryEmail(r.mentor_email)}`" class="seat-copy-btn is-mail">发邮件</a>
                      <button type="button" class="seat-copy-btn" @click="copyText(r.mentor_email, `${r.mentor_name}老师邮箱`)">复制邮箱</button>
                    </div>
                  </div>
                  <div v-else class="scb-row">
                    <span class="seat-mail-pending">联系邮箱：待学院公布</span>
                  </div>
                  <div v-if="r.mentor_phone" class="scb-row">
                    <span class="scb-lbl">联系电话：</span>
                    <span class="scb-val tabular-nums">{{ r.mentor_phone }}</span>
                    <a :href="`tel:${r.mentor_phone}`" class="seat-copy-btn is-mail">拨打</a>
                  </div>
                  <div v-if="r.mentor_office" class="scb-row">
                    <span class="scb-lbl">办公地点：</span>
                    <span class="scb-val">{{ r.mentor_office }}</span>
                  </div>
                </div>
                <div v-if="r.ticket_code" class="seat-ticket mono">签号：{{ r.ticket_code }}</div>
              </div>
              <span class="seat-seq tabular-nums">#{{ r.draw_seq }}</span>
            </div>
          </section>

          <footer class="cert-foot">
            <div class="stamp-box">
              <div class="stamp-title">数字存证</div>
              <div class="stamp-sub">阳光固化</div>
            </div>
            <div class="foot-right">
              <div>个人防伪编码：<strong class="mono">{{ result.verify_code || '—' }}</strong></div>
              <div v-if="result.activity.pool_commitment_hash" class="hash-line mono">
                签池指纹：{{ result.activity.pool_commitment_hash.slice(0, 18) }}...
              </div>
              <div class="cert-note">由服务端安全事务唯一生成，来源公开可追溯，不支持重抽。</div>
            </div>
          </footer>
        </article>
      </div>

      <div class="btn-group">
        <button class="gold-shimmer-btn primary-save-btn" :disabled="saving" @click="generateImage">
          {{ saving ? '正在渲染高清海报...' : '保存典藏版结果海报图片' }}
        </button>
        <button
          v-if="hasAnyMentorContact"
          type="button"
          class="copy-contacts-btn"
          @click="copyAllMentorContacts"
        >
          一键复制全部指导教师邮箱与联系方式
        </button>
        <button class="verify-pool-btn" @click="fairnessOpen = true">
          核验本次活动阳光签池公示与封存指纹
        </button>
        <p class="save-tip">
          微信内置浏览器中可点击保存后长按弹出的高清海报保存到手机相册。
        </p>
      </div>

      <!-- 学生补充本人联系方式（供指导教师在导师端查看） -->
      <section class="student-contact-card">
        <div class="sc-head">
          <div>
            <h3>我的联系方式（供指导教师联系您）</h3>
            <p>保存后，您抽中的导师可在导师端同步看到您的手机号与邮箱</p>
          </div>
          <span v-if="contactSaved" class="sc-saved-pill">已保存</span>
        </div>
        <form class="sc-form" @submit.prevent="saveMyContact">
          <input v-model.trim="contactForm.phone" type="tel" placeholder="本人手机号" />
          <input v-model.trim="contactForm.email" type="email" placeholder="本人常用电子邮箱（选填）" />
          <button type="submit" class="sc-submit" :disabled="savingContact">
            {{ savingContact ? '保存中...' : '保存联系方式' }}
          </button>
        </form>
      </section>
      <div v-if="toastText" class="result-toast">{{ toastText }}</div>
    </main>

    <FairnessPublicDrawer
      v-model="fairnessOpen"
      :slug="result?.activity?.public_slug || ''"
      :initial-data="result?.fairness || null"
    />

    <!-- 高清海报长按保存预览弹窗 -->
    <div v-if="previewUrl" class="img-modal" @click.self="previewUrl = ''">
      <div class="img-modal-box">
        <div class="img-modal-head">
          <span>长按海报可保存至手机相册</span>
          <button class="close-btn" @click="previewUrl = ''">关闭</button>
        </div>
        <img :src="previewUrl" alt="导师分配典藏确认海报" class="preview-img" />
        <a :href="previewUrl" :download="downloadName" class="download-link">下载 3× 超清 PNG 海报</a>
      </div>
    </div>

    <div v-if="!result && !errorMsg" class="loading-wrap">正在加载您的典藏确认书...</div>
    <div v-if="errorMsg" class="loading-wrap">{{ errorMsg }}</div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import StarlightWaterBg from '@/components/StarlightWaterBg.vue'
import FairnessPublicDrawer from '@/components/FairnessPublicDrawer.vue'
import { extractErrorMessage, studentApi } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const props = defineProps<{
  demoResult?: any
}>()

const emit = defineEmits<{
  (e: 'back-home'): void
  (e: 'exit-demo'): void
}>()

const router = useRouter()
const auth = useAuthStore()
const result = ref<any>(null)
const errorMsg = ref('')
const saving = ref(false)
const previewUrl = ref('')
const fairnessOpen = ref(false)
const contactForm = reactive({ phone: '', email: '' })
const savingContact = ref(false)
const contactSaved = ref(false)
const toastText = ref('')

const hasAnyMentorContact = computed(() =>
  (result.value?.records || []).some((r: any) => r.mentor_email || r.mentor_phone || r.mentor_office)
)

function primaryEmail(raw?: string): string {
  return (raw || '').split(/[;；,，\s]+/).map((s) => s.trim()).filter(Boolean)[0] || ''
}

function showToast(msg: string) {
  toastText.value = msg
  setTimeout(() => {
    if (toastText.value === msg) toastText.value = ''
  }, 2200)
}

async function copyText(val: string, label = '邮箱') {
  try {
    await navigator.clipboard.writeText(val)
    showToast(`已复制${label}：${val}`)
  } catch {
    showToast(`请手动复制：${val}`)
  }
}

function copyAllMentorContacts() {
  const recs = result.value?.records || []
  if (!recs.length) return
  const lines = [
    `【${result.value?.activity?.name || '大禹学院导师分配'} — 我的指导教师联系方式】`,
    ...recs.map((r: any, idx: number) => [
      `${idx + 1}. [${r.direction_name}] ${r.mentor_name}（${r.mentor_title || ''} · ${r.mentor_college || ''}）`,
      r.mentor_email ? `邮箱：${r.mentor_email}` : '',
      r.mentor_phone ? `电话：${r.mentor_phone}` : '',
      r.mentor_office ? `地点：${r.mentor_office}` : '',
    ].filter(Boolean).join(' | ')),
  ]
  copyText(lines.join('\n'), '全部导师联系方式')
}

async function saveMyContact() {
  if (props.demoResult) {
    contactSaved.value = true
    showToast('（预览模式）联系方式已保存，指导教师可同步查看')
    return
  }
  savingContact.value = true
  contactSaved.value = false
  try {
    const { data } = await studentApi.put('/student/me/contact', {
      phone: contactForm.phone,
      email: contactForm.email,
    })
    contactForm.phone = data.phone || ''
    contactForm.email = data.email || ''
    contactSaved.value = true
    showToast('联系方式已保存，指导教师可同步查看')
  } catch (err) {
    showToast(extractErrorMessage(err, '保存失败'))
  } finally {
    savingContact.value = false
  }
}

function sourceText(src?: string) {
  if (src === 'PRE_ASSIGNED') return '定向备案'
  if (src === 'ADMIN_MAKEUP') return '统一补抽'
  return '随机抽取'
}

const downloadName = computed(() => `大禹学院导师分配典藏确认书_${result.value?.student?.student_no || ''}.png`)

function formatTime(s?: string | null) {
  if (!s) return '尚未全部完成'
  return new Date(s).toLocaleString('zh-CN', {
    year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit',
  })
}

async function generateImage() {
  if (!result.value) return
  saving.value = true
  try {
    const r = result.value
    const recs = r.records || []
    const scale = 3
    const W = 440
    const hasAnyMail = recs.some((rec: any) => Boolean(rec.mentor_email))
    const rowH = hasAnyMail ? 82 : 68
    const H = 448 + recs.length * (rowH + 10) + 112
    const canvas = document.createElement('canvas')
    canvas.width = W * scale
    canvas.height = H * scale
    const ctx = canvas.getContext('2d')!
    ctx.scale(scale, scale)

    // 深海星澜海报背景
    const bgGrad = ctx.createLinearGradient(0, 0, W, H)
    bgGrad.addColorStop(0, '#0a2448')
    bgGrad.addColorStop(0.5, '#06162e')
    bgGrad.addColorStop(1, '#040e1f')
    ctx.fillStyle = bgGrad
    ctx.fillRect(0, 0, W, H)

    // 柔和极光晕影
    const halo = ctx.createRadialGradient(W * 0.5, 60, 20, W * 0.5, 60, 260)
    halo.addColorStop(0, 'rgba(229, 199, 130, 0.25)')
    halo.addColorStop(1, 'rgba(229, 199, 130, 0)')
    ctx.fillStyle = halo
    ctx.fillRect(0, 0, W, 320)

    // 内层象牙白镶金证书芯
    const pad = 20
    const cw = W - pad * 2
    const ch = H - pad * 2
    ctx.fillStyle = '#fffdf7'
    ctx.fillRect(pad, pad, cw, ch)
    ctx.strokeStyle = '#c9a661'
    ctx.lineWidth = 2.5
    ctx.strokeRect(pad, pad, cw, ch)
    ctx.strokeStyle = 'rgba(201, 166, 97, 0.45)'
    ctx.lineWidth = 1
    ctx.strokeRect(pad + 7, pad + 7, cw - 14, ch - 14)

    // 四角古典金角花
    const drawCorner = (x: number, y: number, sx: number, sy: number) => {
      ctx.strokeStyle = '#9c7938'
      ctx.lineWidth = 2
      ctx.beginPath()
      ctx.moveTo(x + sx * 14, y)
      ctx.lineTo(x, y)
      ctx.lineTo(x, y + sy * 14)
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
      const lh = 66
      const lw = lh * ((img.naturalWidth || 401) / (img.naturalHeight || 512))
      ctx.drawImage(img, (W - lw) / 2, y, lw, lh)
      y += lh + 16
    } catch {
      ctx.fillStyle = '#0B2E59'
      ctx.font = 'bold 16px "Microsoft YaHei", sans-serif'
      ctx.textAlign = 'center'
      ctx.fillText('河海大学大禹学院', W / 2, y + 18)
      y += 38
    }

    ctx.textAlign = 'center'
    ctx.fillStyle = '#9c7938'
    ctx.font = 'bold 8.5px "Microsoft YaHei", sans-serif'
    ctx.fillText('DAYU COLLEGE OF HOHAI UNIVERSITY', W / 2, y)
    y += 22

    ctx.fillStyle = '#0B2E59'
    ctx.font = 'bold 20px "Microsoft YaHei", sans-serif'
    ctx.fillText('大禹学院本科生指导教师', W / 2, y)
    y += 27
    ctx.fillText('分配结果确认单', W / 2, y)
    y += 20

    ctx.fillStyle = '#64748B'
    ctx.font = '11px "Microsoft YaHei", sans-serif'
    ctx.fillText(r.activity.name, W / 2, y)
    y += 18

    if (r.student.is_simulated) {
      ctx.fillStyle = '#925400'
      ctx.font = 'bold 10.5px "Microsoft YaHei", sans-serif'
      ctx.fillText('[ 脱敏测试结果 · 非正式名单 ]', W / 2, y)
      y += 16
    }

    // 烫金分割线
    const lineGrad = ctx.createLinearGradient(pad + 30, y, W - pad - 30, y)
    lineGrad.addColorStop(0, 'rgba(201,166,97,0)')
    lineGrad.addColorStop(0.5, 'rgba(201,166,97,0.9)')
    lineGrad.addColorStop(1, 'rgba(201,166,97,0)')
    ctx.strokeStyle = lineGrad
    ctx.lineWidth = 1.2
    ctx.beginPath()
    ctx.moveTo(pad + 30, y)
    ctx.lineTo(W - pad - 30, y)
    ctx.stroke()
    y += 22

    // 学生信息
    ctx.textAlign = 'left'
    const lx = pad + 26
    ctx.fillStyle = '#64748B'
    ctx.font = '10.5px "Microsoft YaHei", sans-serif'
    ctx.fillText('学生姓名', lx, y)
    ctx.fillText('学号', lx + 185, y)
    y += 18
    ctx.fillStyle = '#0B2E59'
    ctx.font = 'bold 14.5px "Microsoft YaHei", sans-serif'
    ctx.fillText(r.student.name, lx, y)
    ctx.fillText(r.student.student_no, lx + 185, y)
    y += 24

    ctx.fillStyle = '#64748B'
    ctx.font = '10.5px "Microsoft YaHei", sans-serif'
    ctx.fillText('所属专业', lx, y)
    y += 18
    ctx.fillStyle = '#1E293B'
    ctx.font = 'bold 13px "Microsoft YaHei", sans-serif'
    ctx.fillText(r.student.major_full_name, lx, y)
    y += 24

    ctx.fillStyle = '#64748B'
    ctx.font = '10.5px "Microsoft YaHei", sans-serif'
    ctx.fillText('完成时间', lx, y)
    y += 18
    ctx.fillStyle = '#334155'
    ctx.font = '12px "Microsoft YaHei", sans-serif'
    ctx.fillText(formatTime(r.student.completed_all_at), lx, y)
    y += 24

    // 导师镶金席位卡
    const tx = pad + 22
    const tw = cw - 44
    recs.forEach((rec: any) => {
      ctx.fillStyle = '#f8f5ec'
      ctx.fillRect(tx, y, tw, rowH)
      ctx.strokeStyle = 'rgba(201, 166, 97, 0.55)'
      ctx.lineWidth = 1
      ctx.strokeRect(tx, y, tw, rowH)

      ctx.fillStyle = '#0B2E59'
      ctx.fillRect(tx, y, 4, rowH)

      ctx.fillStyle = '#0E6BA8'
      ctx.font = 'bold 11.5px "Microsoft YaHei", sans-serif'
      ctx.textAlign = 'left'
      ctx.fillText(`${rec.direction_name}方向`, tx + 14, y + 34)

      ctx.fillStyle = '#0B2E59'
      ctx.font = 'bold 15.5px "Microsoft YaHei", sans-serif'
      ctx.fillText(`${rec.mentor_name}  [${sourceText(rec.source)}]`, tx + 92, y + 25)

      ctx.fillStyle = '#475569'
      ctx.font = '11px "Microsoft YaHei", sans-serif'
      const grpSuffix = rec.mentor_sub_group ? ` · 第${rec.mentor_sub_group}组` : ''
      ctx.fillText(`${rec.mentor_title || ''} · ${rec.mentor_college || ''}${grpSuffix}`, tx + 92, y + 43)

      let nextLineY = y + 58
      if (rec.mentor_email) {
        ctx.fillStyle = '#0E6BA8'
        const mailStr = `联系邮箱: ${rec.mentor_email}`
        const maxMailW = tw - 104
        ctx.font = '10px "Microsoft YaHei", sans-serif'
        if (ctx.measureText(mailStr).width > maxMailW) {
          ctx.font = '8.5px "Microsoft YaHei", sans-serif'
        }
        ctx.fillText(mailStr, tx + 92, nextLineY, maxMailW)
        nextLineY += 14
      }

      ctx.fillStyle = '#64748B'
      ctx.font = '9.5px Consolas, monospace'
      ctx.fillText(`签号: ${rec.ticket_code || '—'}`, tx + 92, nextLineY)

      ctx.textAlign = 'right'
      ctx.fillStyle = '#9c7938'
      ctx.font = 'bold 11px "Microsoft YaHei", sans-serif'
      ctx.fillText(`#${rec.draw_seq}`, tx + tw - 12, y + 34)

      y += rowH + 10
    })

    // 底部篆刻风数字存证印记
    y += 14
    const sx = tx
    ctx.strokeStyle = '#9c7938'
    ctx.lineWidth = 1.5
    ctx.strokeRect(sx, y, 52, 54)
    ctx.fillStyle = '#9c7938'
    ctx.textAlign = 'center'
    ctx.font = 'bold 10px "Microsoft YaHei", sans-serif'
    ctx.fillText('数字存证', sx + 26, y + 22)
    ctx.fillText('阳光固化', sx + 26, y + 40)

    ctx.textAlign = 'left'
    ctx.fillStyle = '#0B2E59'
    ctx.font = 'bold 11px "Microsoft YaHei", sans-serif'
    ctx.fillText(`个人防伪编码：${r.verify_code || '—'}`, sx + 66, y + 18)
    ctx.fillStyle = '#0E6BA8'
    ctx.font = '9.5px Consolas, monospace'
    const ph = r.activity.pool_commitment_hash ? `${r.activity.pool_commitment_hash.slice(0, 22)}...` : '—'
    ctx.fillText(`签池指纹: ${ph}`, sx + 66, y + 35)
    ctx.fillStyle = '#64748B'
    ctx.font = '9.5px "Microsoft YaHei", sans-serif'
    ctx.fillText('由服务端安全事务唯一生成 · 来源公开可追溯', sx + 66, y + 50)

    previewUrl.value = canvas.toDataURL('image/png')
  } finally {
    saving.value = false
  }
}

function applyDemoResult(data: any) {
  result.value = data
  contactForm.phone = data.student?.phone || ''
  contactForm.email = data.student?.email || ''
}

watch(() => props.demoResult, (v) => {
  if (v) applyDemoResult(v)
})

function onLogout() {
  if (props.demoResult) {
    emit('exit-demo')
    return
  }
  auth.setStudentToken('')
  router.replace('/login')
}

onMounted(async () => {
  if (props.demoResult) {
    applyDemoResult(props.demoResult)
    return
  }
  try {
    const { data } = await studentApi.get('/student/me/result')
    result.value = data
    contactForm.phone = data.student?.phone || ''
    contactForm.email = data.student?.email || ''
  } catch (err) {
    errorMsg.value = extractErrorMessage(err, '无法加载最终结果')
  }
})
</script>

<style scoped>
.nav-title {
  font-size: 14.5px;
  font-weight: 600;
  letter-spacing: 0.8px;
  color: var(--hhu-gold-light);
}

.result-body {
  padding: 18px 16px 32px;
  flex: 1;
}

.cert-outer-frame {
  padding: 8px;
  border-radius: 14px;
  background: linear-gradient(145deg, rgba(229, 199, 130, 0.45), rgba(14, 165, 233, 0.25), rgba(201, 166, 97, 0.45));
  box-shadow: 0 26px 60px rgba(0, 0, 0, 0.55);
}

.cert-card {
  position: relative;
  border-radius: 9px;
  padding: 24px 18px 20px;
  background:
    radial-gradient(circle at 50% 0%, rgba(229, 199, 130, 0.16) 0%, transparent 50%),
    linear-gradient(180deg, #fffdf7 0%, #f8f5ec 100%);
  border: 1.5px solid #c9a661;
  box-shadow: inset 0 0 0 4px rgba(201, 166, 97, 0.16);
  color: #1a2433;
}

.corner {
  position: absolute;
  width: 12px;
  height: 12px;
  border: 2px solid #9c7938;
}
.corner.tl { top: 8px; left: 8px; border-right: none; border-bottom: none; }
.corner.tr { top: 8px; right: 8px; border-left: none; border-bottom: none; }
.corner.bl { bottom: 8px; left: 8px; border-right: none; border-top: none; }
.corner.br { bottom: 8px; right: 8px; border-left: none; border-top: none; }

.cert-head {
  text-align: center;
  padding-bottom: 16px;
  border-bottom: 1px solid rgba(201, 166, 97, 0.45);
}

.cert-logo {
  height: 62px;
  width: auto;
  margin-bottom: 6px;
}

.seat-name-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.seat-src {
  font-size: 9.5px;
  font-weight: 600;
  padding: 1px 5px;
  border-radius: 3px;
}
.seat-src.is-rnd {
  background: #e0f2fe;
  color: #0369a1;
}
.seat-src.is-pre {
  background: #fef3c7;
  color: #92400e;
  border: 1px solid #f59e0b;
}
.seat-src.is-mk {
  background: #f1f5f9;
  color: #475569;
}

.seat-ticket {
  margin-top: 2px;
  font-size: 9.5px;
  color: #64748b;
}

.hash-line {
  font-size: 10px;
  color: #0e6ba8;
  margin-top: 2px;
}

.verify-pool-btn {
  margin-top: 10px;
  width: 100%;
  height: 40px;
  border-radius: 10px;
  border: 1px solid rgba(229, 199, 130, 0.45);
  background: rgba(11, 31, 60, 0.72);
  color: var(--hhu-gold-light);
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}

.cert-gold-kicker {
  font-size: 8.5px;
  letter-spacing: 1.6px;
  color: #9c7938;
  font-weight: 700;
  margin-bottom: 6px;
}

.cert-title {
  margin: 0;
  font-size: 20px;
  line-height: 1.35;
  color: #0b2e59;
  font-weight: 700;
}

.cert-activity {
  margin-top: 6px;
  font-size: 12px;
  color: #64748b;
}

.cert-info-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  padding: 15px 0;
  border-bottom: 1px dashed rgba(201, 166, 97, 0.5);
}

.info-cell {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.info-cell.full {
  grid-column: span 2;
}

.il {
  font-size: 11px;
  color: #64748b;
}

.iv {
  font-size: 14px;
  color: #0b2e59;
  font-weight: 600;
}

.cert-seats {
  margin-top: 14px;
  display: flex;
  flex-direction: column;
  gap: 9px;
}

.seat-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 11px 12px;
  background: #f5f1e4;
  border: 1px solid rgba(201, 166, 97, 0.48);
  border-left: 4px solid #0b2e59;
  border-radius: 6px;
}

.seat-dir {
  font-size: 12px;
  font-weight: 700;
  color: #0e6ba8;
  min-width: 56px;
}

.seat-mid {
  flex: 1;
  min-width: 0;
}

.seat-mentor {
  font-size: 15.5px;
  font-weight: 700;
  color: #0b2e59;
}

.seat-meta {
  font-size: 11.5px;
  color: #475569;
  margin-top: 1px;
}

.seat-contact-box {
  margin-top: 6px;
  padding: 6px 8px;
  border-radius: 6px;
  background: rgba(11, 46, 89, 0.05);
  border: 1px solid rgba(14, 107, 168, 0.18);
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.scb-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 3px 6px;
  font-size: 11px;
  line-height: 1.4;
}

.scb-ico {
  width: 12px;
  height: 12px;
  color: #0e6ba8;
  flex-shrink: 0;
}

.scb-lbl {
  color: #475569;
  font-weight: 500;
  flex-shrink: 0;
}

.scb-val {
  color: #0b2e59;
  word-break: break-all;
}

.scb-btns {
  display: inline-flex;
  gap: 4px;
  margin-left: auto;
}

.seat-copy-btn {
  border: 1px solid rgba(14, 107, 168, 0.38);
  background: rgba(14, 107, 168, 0.08);
  color: #0b4c7a;
  border-radius: 4px;
  font-size: 10px;
  padding: 1px 6px;
  cursor: pointer;
  text-decoration: none;
  white-space: nowrap;
}

.seat-copy-btn.is-mail {
  border-color: rgba(11, 46, 89, 0.34);
  background: #0b2e59;
  color: #fffdf7;
}

.copy-contacts-btn {
  width: 100%;
  height: 40px;
  border-radius: 10px;
  border: 1px solid rgba(56, 189, 248, 0.45);
  background: rgba(14, 107, 168, 0.24);
  color: #bae6fd;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
}

.seat-mail-pending {
  color: #94a3b8;
}

.seat-extra {
  color: #475569;
}

.student-contact-card {
  margin-top: 14px;
  padding: 14px;
  border-radius: 12px;
  background: rgba(7, 24, 48, 0.88);
  border: 1px solid rgba(229, 199, 130, 0.32);
}

.sc-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 8px;
  margin-bottom: 10px;
}

.sc-head h3 {
  margin: 0 0 2px;
  font-size: 13.5px;
  color: #f8fbff;
}

.sc-head p {
  margin: 0;
  font-size: 11.5px;
  color: rgba(186, 210, 238, 0.78);
}

.sc-saved-pill {
  font-size: 11px;
  color: #bbf7d0;
  background: rgba(22, 163, 74, 0.25);
  border: 1px solid rgba(74, 222, 128, 0.4);
  border-radius: 999px;
  padding: 2px 8px;
  white-space: nowrap;
}

.sc-form {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.sc-form input {
  width: 100%;
  height: 38px;
  padding: 0 11px;
  border-radius: 8px;
  border: 1px solid rgba(148, 197, 255, 0.28);
  background: rgba(3, 14, 30, 0.72);
  color: #f8fbff;
  font-size: 13px;
  box-sizing: border-box;
}

.sc-submit {
  height: 38px;
  border-radius: 8px;
  border: 1px solid rgba(125, 211, 252, 0.42);
  background: rgba(14, 165, 233, 0.18);
  color: #e0f2fe;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}

.result-toast {
  position: fixed;
  left: 50%;
  bottom: 24px;
  transform: translateX(-50%);
  padding: 8px 16px;
  border-radius: 999px;
  background: rgba(8, 28, 56, 0.96);
  border: 1px solid rgba(245, 223, 158, 0.55);
  color: #f8fbff;
  font-size: 12.5px;
  z-index: 999;
}

.seat-seq {
  font-size: 11px;
  font-weight: 700;
  color: #9c7938;
}

.cert-foot {
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px solid rgba(201, 166, 97, 0.35);
  display: flex;
  align-items: center;
  gap: 12px;
}

.stamp-box {
  width: 54px;
  height: 48px;
  border: 1.5px solid #9c7938;
  border-radius: 4px;
  color: #9c7938;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  font-size: 10px;
  font-weight: 700;
  line-height: 1.3;
  flex-shrink: 0;
}

.foot-right {
  font-size: 12px;
  color: #334155;
}

.mono {
  font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
  color: #0b2e59;
}

.cert-note {
  margin-top: 3px;
  font-size: 10.5px;
  color: #64748b;
}

.btn-group {
  margin-top: 18px;
  text-align: center;
}

.primary-save-btn {
  width: 100%;
  height: 48px;
  font-size: 15px;
}

.save-tip {
  margin-top: 9px;
  font-size: 12px;
  color: rgba(203, 213, 225, 0.72);
}

.img-modal {
  position: fixed;
  inset: 0;
  background: rgba(3, 11, 24, 0.82);
  backdrop-filter: blur(8px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  z-index: 1000;
}

.img-modal-box {
  background: #0d213d;
  border: 1px solid rgba(229, 199, 130, 0.45);
  border-radius: 12px;
  max-width: 390px;
  width: 100%;
  max-height: 92vh;
  overflow-y: auto;
  padding: 14px;
  color: #e2e8f0;
}

.img-modal-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12.5px;
  margin-bottom: 10px;
}

.close-btn {
  border: 1px solid rgba(229, 199, 130, 0.4);
  background: rgba(255, 255, 255, 0.08);
  color: #f1f5f9;
  padding: 4px 12px;
  border-radius: 999px;
  cursor: pointer;
  font-size: 12px;
}

.preview-img {
  width: 100%;
  height: auto;
  display: block;
  border-radius: 6px;
}

.download-link {
  display: block;
  text-align: center;
  margin-top: 12px;
  padding: 10px;
  background: linear-gradient(115deg, #b89143 0%, #e5c782 100%);
  color: #061529;
  font-weight: 700;
  text-decoration: none;
  border-radius: 8px;
  font-size: 13.5px;
}

.loading-wrap {
  padding: 64px 16px;
  text-align: center;
  color: #cbd5e1;
}
</style>
