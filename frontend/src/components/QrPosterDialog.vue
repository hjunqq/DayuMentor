<template>
  <el-dialog
    :model-value="modelValue"
    width="560px"
    top="4vh"
    :show-close="true"
    class="qr-poster-dialog"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <template #header>
      <div class="dlg-head">
        <div class="dlg-title">学生统一扫码入口与通知海报</div>
        <div class="dlg-sub">一套二维码贯穿测试预演与正式抽签 · 支持一键导出高清微信通知海报</div>
      </div>
    </template>

    <div v-loading="loading" class="dlg-body">
      <div v-if="qrData" class="mode-switch-bar">
        <el-radio-group v-model="posterMode" size="small">
          <el-radio-button value="rehearsal">今晚学生测试预演版</el-radio-button>
          <el-radio-button value="formal">正式抽签通用通知版</el-radio-button>
        </el-radio-group>
      </div>

      <!-- 实时典藏通知海报预览 -->
      <div v-if="qrData" class="poster-frame">
        <div class="poster-inner">
          <span class="corner tl"></span>
          <span class="corner tr"></span>
          <span class="corner bl"></span>
          <span class="corner br"></span>

          <div class="poster-head">
            <img src="/dayu-logo.png" alt="河海大学大禹学院院徽" class="poster-logo" />
            <div class="poster-kicker">DAYU COLLEGE OF HOHAI UNIVERSITY</div>
            <h2 class="poster-title">河海大学大禹学院</h2>
            <div class="poster-subtitle">本科生导师在线抽签系统</div>
            <div class="poster-badge" :class="posterMode">
              {{ posterMode === 'rehearsal' ? '开放体验测试 · 导师姓名已脱敏' : '官方统一扫码抽签入口' }}
            </div>
          </div>

          <div class="poster-qr-section">
            <div class="qr-card">
              <img :src="qrData.qr_png_base64" alt="大禹学院导师抽签院徽二维码" class="qr-img" />
            </div>
            <div class="qr-scan-cta">微信扫一扫 · 进入统一抽签入口</div>
            <div class="qr-url">{{ qrData.entry_url }}</div>
          </div>

          <div class="poster-guide">
            <div class="guide-heading">
              <span class="g-line"></span>
              <span>使用说明</span>
              <span class="g-line"></span>
            </div>
            <div class="guide-step">
              <span class="step-num">1</span>
              <p><strong>身份登录：</strong>输入<strong>本人学号</strong> ＋ <strong>本人手机号后 4 位</strong>登录系统（自动识别所属专业与应抽名额，请勿使用他人学号）。</p>
            </div>
            <div class="guide-step">
              <span class="step-num">2</span>
              <p><strong>在线抽签：</strong>按页面提示依次完成各导师方向抽签（水利类 3 名 / 电子信息类 2 名 / 土木、力学、环境按跨专业分组互斥规则随机抽取）。</p>
            </div>
            <div class="guide-step">
              <span class="step-num">3</span>
              <p><strong>结果存证：</strong>全部方向抽签完成后自动生成<strong>电子分配确认单</strong>，可一键保存高清结果图片至手机相册留存。</p>
            </div>
          </div>

          <div class="poster-notice" :class="posterMode">
            <template v-if="posterMode === 'rehearsal'">
              <strong>测试说明：</strong>即日起至明日 11:30 前为系统开放测试时段（展示脱敏假名导师，测试记录不计入正式结果，切换后自动归档清零）。明日 11:30 切换正式导师库后，仍扫描本二维码登录完成正式抽签。
            </template>
            <template v-else>
              <strong>公平机制：</strong>签池已通过 SHA-256 哈希指纹封存公示，抽签由服务端密码学安全随机数实时产生并落库锁定；每人各方向限抽规定次数，一经抽出永久有效、不可更改或重抽。
            </template>
          </div>

          <div class="poster-foot">
            <span>河海大学大禹学院</span>
            <span class="f-dot">·</span>
            <span>CSPRNG 密码学随机</span>
            <span class="f-dot">·</span>
            <span>{{ hostLabel }}</span>
          </div>
        </div>
      </div>

      <div v-if="qrData" class="action-bar">
        <el-button type="primary" :loading="exporting" @click="downloadPoster">
          下载带说明通知海报 (高清 PNG)
        </el-button>
        <el-button @click="downloadQrOnly">仅下载院徽二维码 PNG</el-button>
        <el-button @click="copyUrl">复制入口链接</el-button>
      </div>
    </div>
  </el-dialog>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { adminApi, extractErrorMessage } from '@/api/http'

const props = defineProps<{
  modelValue: boolean
  activityId: number | null
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', v: boolean): void
}>()

const loading = ref(false)
const exporting = ref(false)
const qrData = ref<any>(null)
const posterMode = ref<'rehearsal' | 'formal'>('rehearsal')

const hostLabel = computed(() => {
  if (!qrData.value?.entry_url) return 'dayumentor.hydrosim.cn'
  try {
    return new URL(qrData.value.entry_url).host
  } catch {
    return qrData.value.entry_url
  }
})

async function fetchQr() {
  if (!props.activityId) return
  loading.value = true
  try {
    const { data } = await adminApi.get(`/admin/activities/${props.activityId}/qrcode`)
    qrData.value = data
    posterMode.value = data.is_demo ? 'rehearsal' : 'formal'
  } catch (err) {
    ElMessage.error(extractErrorMessage(err, '获取二维码失败'))
  } finally {
    loading.value = false
  }
}

watch(
  () => [props.modelValue, props.activityId] as const,
  ([open, id]) => {
    if (open && id) {
      fetchQr()
    }
  },
  { immediate: true }
)

function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.crossOrigin = 'anonymous'
    img.onload = () => resolve(img)
    img.onerror = () => reject(new Error(`图片加载失败: ${src.slice(0, 48)}`))
    img.src = src
  })
}

function drawRoundedRect(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number
) {
  ctx.beginPath()
  ctx.moveTo(x + r, y)
  ctx.arcTo(x + w, y, x + w, y + h, r)
  ctx.arcTo(x + w, y + h, x, y + h, r)
  ctx.arcTo(x, y + h, x, y, r)
  ctx.arcTo(x, y, x + w, y, r)
  ctx.closePath()
}

function wrapTextLines(
  ctx: CanvasRenderingContext2D,
  text: string,
  maxWidth: number
): string[] {
  const lines: string[] = []
  let line = ''
  for (let i = 0; i < text.length; i++) {
    const ch = text[i]
    const testLine = line + ch
    if (ctx.measureText(testLine).width > maxWidth && line.length > 0) {
      lines.push(line)
      line = ch
    } else {
      line = testLine
    }
  }
  if (line) lines.push(line)
  return lines
}

function triggerDownload(dataUrl: string, filename: string) {
  const a = document.createElement('a')
  a.href = dataUrl
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
}

async function renderPosterDataUrl(): Promise<string> {
  const d = qrData.value
  const isRehearsal = posterMode.value === 'rehearsal'
  const W = 440
  const pad = 16
  const cw = W - pad * 2
  const gx = pad + 24
  const gw = cw - 48
  const fontStack = '"Microsoft YaHei", "PingFang SC", "Noto Sans SC", sans-serif'

  // 先加载图片，并借助离屏测量准确算出动态总高度，杜绝任何文字重叠/溢出
  const [logoImg, qrImg] = await Promise.all([
    loadImage('/dayu-logo.png').catch(() => null),
    loadImage(d.qr_png_base64),
  ])

  const steps = [
    {
      num: '1',
      text: '身份登录：输入本人学号 ＋ 本人手机号后 4 位登录系统（自动识别所属专业与应抽名额，请勿使用他人学号）。',
    },
    {
      num: '2',
      text: '在线抽签：按页面提示依次完成各导师方向抽签（水利类 3 名 / 电子信息类 2 名 / 土木、力学、环境按跨专业分组互斥规则随机抽取）。',
    },
    {
      num: '3',
      text: '结果存证：全部方向抽签完成后自动生成电子分配确认单，可一键保存高清结果图片至手机相册留存。',
    },
  ]

  const noticeText = isRehearsal
    ? '测试说明：即日起至明日 11:30 前为系统开放测试时段（展示脱敏假名导师，测试记录不计入正式结果，切换后自动归档清零）。明日 11:30 切换正式导师库后，仍扫描本二维码登录完成正式抽签。'
    : '公平机制：签池已通过 SHA-256 哈希指纹封存公示，抽签由服务端密码学安全随机数实时产生并落库锁定；每人各方向限抽规定次数，一经抽出永久有效、不可更改或重抽。'

  const measureCtx = document.createElement('canvas').getContext('2d')!
  measureCtx.font = `10px ${fontStack}`
  const stepLineHeight = 15.5
  const stepGap = 9
  const stepLinesList = steps.map((st) => wrapTextLines(measureCtx, st.text, gw - 48))
  const guidePadY = 14
  const guideBoxH =
    guidePadY * 2 +
    stepLinesList.reduce((sum, lines) => sum + lines.length * stepLineHeight, 0) +
    stepGap * (steps.length - 1)

  measureCtx.font = `9.6px ${fontStack}`
  const noticeLineHeight = 15
  const noticeLines = wrapTextLines(measureCtx, noticeText, gw - 26)
  const noticePadY = 11
  const noticeBoxH = noticePadY * 2 + noticeLines.length * noticeLineHeight

  const logoH = logoImg ? 56 : 16
  const qrBoxSize = 214
  const topToGuideBox =
    pad +
    22 + // 顶部内边距
    (logoImg ? logoH + 12 : 16) +
    22 + // kicker
    22 + // title
    16 + // subtitle
    22 + 18 + // badge + gap
    qrBoxSize + 20 + // QR + gap
    16 + // scan cta
    22 + // url
    14 // 「使用说明」标题 + gap

  const footerSpace = 44 // notice 与 footer 间距 + footer 文本 + 底边距
  const H = Math.ceil(topToGuideBox + guideBoxH + 14 + noticeBoxH + footerSpace + pad)
  const ch = H - pad * 2

  const scale = 3
  const canvas = document.createElement('canvas')
  canvas.width = W * scale
  canvas.height = H * scale
  const ctx = canvas.getContext('2d')!
  ctx.scale(scale, scale)

  // 深海星澜底纹外框
  const bg = ctx.createLinearGradient(0, 0, W, H)
  bg.addColorStop(0, '#0a2549')
  bg.addColorStop(0.5, '#061730')
  bg.addColorStop(1, '#040e1f')
  ctx.fillStyle = bg
  ctx.fillRect(0, 0, W, H)

  // 顶部柔和极光光晕
  const halo = ctx.createRadialGradient(W * 0.5, 42, 10, W * 0.5, 42, 220)
  halo.addColorStop(0, 'rgba(229, 199, 130, 0.28)')
  halo.addColorStop(0.55, 'rgba(56, 189, 248, 0.12)')
  halo.addColorStop(1, 'rgba(4, 14, 31, 0)')
  ctx.fillStyle = halo
  ctx.fillRect(0, 0, W, 260)

  // 内层象牙白双金线角花内页
  drawRoundedRect(ctx, pad, pad, cw, ch, 8)
  ctx.fillStyle = '#fffdf7'
  ctx.fill()
  ctx.strokeStyle = '#c9a661'
  ctx.lineWidth = 2.2
  ctx.stroke()

  drawRoundedRect(ctx, pad + 6, pad + 6, cw - 12, ch - 12, 5)
  ctx.strokeStyle = 'rgba(201, 166, 97, 0.45)'
  ctx.lineWidth = 1
  ctx.stroke()

  // 四角古典金角花
  const drawCorner = (x: number, y: number, sx: number, sy: number) => {
    ctx.strokeStyle = '#9c7938'
    ctx.lineWidth = 1.8
    ctx.beginPath()
    ctx.moveTo(x + sx * 13, y)
    ctx.lineTo(x, y)
    ctx.lineTo(x, y + sy * 13)
    ctx.stroke()
  }
  drawCorner(pad + 11, pad + 11, 1, 1)
  drawCorner(W - pad - 11, pad + 11, -1, 1)
  drawCorner(pad + 11, H - pad - 11, 1, -1)
  drawCorner(W - pad - 11, H - pad - 11, -1, -1)

  let y = pad + 22
  if (logoImg) {
    const lw = logoH * ((logoImg.naturalWidth || 401) / (logoImg.naturalHeight || 512))
    ctx.drawImage(logoImg, (W - lw) / 2, y, lw, logoH)
    y += logoH + 12
  } else {
    y += 16
  }

  ctx.textAlign = 'center'
  ctx.fillStyle = '#9c7938'
  ctx.font = `bold 8.5px ${fontStack}`
  ctx.fillText('DAYU COLLEGE OF HOHAI UNIVERSITY', W / 2, y)
  y += 22

  ctx.fillStyle = '#0B2E59'
  ctx.font = `bold 21px ${fontStack}`
  ctx.fillText('河海大学大禹学院', W / 2, y)
  y += 22

  ctx.fillStyle = '#1E3A5F'
  ctx.font = `600 13.5px ${fontStack}`
  ctx.fillText('本科生导师在线抽签系统', W / 2, y)
  y += 16

  // 模式徽章
  const badgeText = isRehearsal ? '开放体验测试 · 导师姓名已脱敏' : '官方统一扫码抽签入口'
  ctx.font = `600 10.5px ${fontStack}`
  const bw = ctx.measureText(badgeText).width + 26
  const bh = 22
  drawRoundedRect(ctx, (W - bw) / 2, y, bw, bh, 11)
  ctx.fillStyle = isRehearsal ? '#fef3c7' : '#e0f2fe'
  ctx.fill()
  ctx.strokeStyle = isRehearsal ? '#d9a441' : '#3b82b6'
  ctx.lineWidth = 1
  ctx.stroke()
  ctx.fillStyle = isRehearsal ? '#8a5200' : '#0b4a7a'
  ctx.fillText(badgeText, W / 2, y + 14.8)
  y += bh + 18

  // 居中香槟金细框二维码底座
  const qrBoxX = (W - qrBoxSize) / 2
  drawRoundedRect(ctx, qrBoxX, y, qrBoxSize, qrBoxSize, 14)
  ctx.fillStyle = '#ffffff'
  ctx.fill()
  ctx.shadowColor = 'rgba(11, 46, 89, 0.14)'
  ctx.shadowBlur = 18
  ctx.shadowOffsetY = 6
  ctx.strokeStyle = 'rgba(201, 166, 97, 0.72)'
  ctx.lineWidth = 1.4
  ctx.stroke()
  ctx.shadowColor = 'transparent'
  ctx.shadowBlur = 0
  ctx.shadowOffsetY = 0

  const qrPad = 8
  ctx.drawImage(qrImg, qrBoxX + qrPad, y + qrPad, qrBoxSize - qrPad * 2, qrBoxSize - qrPad * 2)
  y += qrBoxSize + 20

  ctx.fillStyle = '#0B2E59'
  ctx.font = `bold 13px ${fontStack}`
  ctx.fillText('微信扫一扫 · 进入统一抽签入口', W / 2, y)
  y += 16

  ctx.fillStyle = '#5c728a'
  ctx.font = `10px "Consolas", "SFMono-Regular", monospace`
  ctx.fillText(d.entry_url, W / 2, y)
  y += 22

  // 使用说明分隔标题
  const lineGradL = ctx.createLinearGradient(gx, y, W / 2 - 42, y)
  lineGradL.addColorStop(0, 'rgba(201,166,97,0.1)')
  lineGradL.addColorStop(1, 'rgba(201,166,97,0.8)')
  ctx.strokeStyle = lineGradL
  ctx.lineWidth = 1
  ctx.beginPath()
  ctx.moveTo(gx, y - 4)
  ctx.lineTo(W / 2 - 38, y - 4)
  ctx.stroke()

  const lineGradR = ctx.createLinearGradient(W / 2 + 38, y, gx + gw, y)
  lineGradR.addColorStop(0, 'rgba(201,166,97,0.8)')
  lineGradR.addColorStop(1, 'rgba(201,166,97,0.1)')
  ctx.strokeStyle = lineGradR
  ctx.beginPath()
  ctx.moveTo(W / 2 + 38, y - 4)
  ctx.lineTo(gx + gw, y - 4)
  ctx.stroke()

  ctx.fillStyle = '#9c7938'
  ctx.font = `bold 11.5px ${fontStack}`
  ctx.fillText('使用说明', W / 2, y)
  y += 14

  // 3 步使用说明卡片（精确动态高度）
  drawRoundedRect(ctx, gx, y, gw, guideBoxH, 8)
  ctx.fillStyle = '#f8f5ec'
  ctx.fill()
  ctx.strokeStyle = 'rgba(201, 166, 97, 0.42)'
  ctx.lineWidth = 1
  ctx.stroke()

  let sy = y + guidePadY
  for (let idx = 0; idx < steps.length; idx++) {
    const st = steps[idx]
    const lines = stepLinesList[idx]

    ctx.beginPath()
    ctx.arc(gx + 19, sy + 7.5, 8.5, 0, Math.PI * 2)
    ctx.fillStyle = '#0B2E59'
    ctx.fill()

    ctx.textAlign = 'center'
    ctx.fillStyle = '#f5e2ad'
    ctx.font = `bold 9.5px ${fontStack}`
    ctx.fillText(st.num, gx + 19, sy + 11)

    ctx.textAlign = 'left'
    ctx.fillStyle = '#243b53'
    ctx.font = `10px ${fontStack}`
    for (let li = 0; li < lines.length; li++) {
      ctx.fillText(lines[li], gx + 36, sy + 11 + li * stepLineHeight)
    }
    sy += lines.length * stepLineHeight + stepGap
  }
  y += guideBoxH + 14

  // 底部重点提示栏（精确动态高度）
  drawRoundedRect(ctx, gx, y, gw, noticeBoxH, 7)
  ctx.fillStyle = isRehearsal ? '#fff8e7' : '#eef6fc'
  ctx.fill()
  ctx.strokeStyle = isRehearsal ? 'rgba(217, 164, 65, 0.5)' : 'rgba(14, 107, 168, 0.35)'
  ctx.lineWidth = 1
  ctx.stroke()

  ctx.textAlign = 'left'
  ctx.fillStyle = isRehearsal ? '#7c4a03' : '#0b3c61'
  ctx.font = `9.6px ${fontStack}`
  for (let li = 0; li < noticeLines.length; li++) {
    ctx.fillText(noticeLines[li], gx + 13, y + noticePadY + 10.5 + li * noticeLineHeight)
  }

  // 页脚（绝对不会与提示栏重叠）
  ctx.textAlign = 'center'
  ctx.fillStyle = '#78889b'
  ctx.font = `9.2px ${fontStack}`
  ctx.fillText(`河海大学大禹学院  ·  CSPRNG 密码学随机  ·  ${hostLabel.value}`, W / 2, H - pad - 18)

  return canvas.toDataURL('image/png')
}

async function downloadPoster() {
  if (!qrData.value) return
  exporting.value = true
  try {
    const dataUrl = await renderPosterDataUrl()
    const filename =
      posterMode.value === 'rehearsal'
        ? '大禹学院导师抽签-学生测试扫码通知海报.png'
        : '大禹学院导师抽签-正式扫码通知海报.png'
    triggerDownload(dataUrl, filename)
    ElMessage.success('高清扫码通知海报已开始下载')
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '生成海报失败')
  } finally {
    exporting.value = false
  }
}

function downloadQrOnly() {
  if (!qrData.value) return
  triggerDownload(qrData.value.qr_png_base64, '大禹学院导师抽签-院徽二维码.png')
  ElMessage.success('院徽二维码已开始下载')
}

async function copyUrl() {
  if (!qrData.value?.entry_url) return
  try {
    await navigator.clipboard.writeText(qrData.value.entry_url)
    ElMessage.success('统一入口链接已复制')
  } catch {
    ElMessage.info(`请手动复制：${qrData.value.entry_url}`)
  }
}
</script>

<style scoped>
.dlg-head {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.dlg-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--hhu-navy);
}

.dlg-sub {
  font-size: 12px;
  color: var(--text-muted);
}

.dlg-body {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}

.mode-switch-bar {
  width: 100%;
  display: flex;
  justify-content: center;
}

.poster-frame {
  width: 100%;
  max-width: 440px;
  padding: 14px;
  border-radius: 10px;
  background:
    radial-gradient(circle at 50% 6%, rgba(229, 199, 130, 0.28), transparent 46%),
    linear-gradient(155deg, #0a2549 0%, #061730 55%, #040e1f 100%);
  box-shadow: 0 18px 42px rgba(6, 23, 48, 0.34);
}

.poster-inner {
  position: relative;
  background: #fffdf7;
  border: 2px solid #c9a661;
  border-radius: 6px;
  padding: 18px 20px 14px;
  box-shadow: inset 0 0 0 5px #fffdf7, inset 0 0 0 6px rgba(201, 166, 97, 0.42);
  text-align: center;
}

.corner {
  position: absolute;
  width: 12px;
  height: 12px;
  border-color: #9c7938;
  border-style: solid;
  pointer-events: none;
}
.corner.tl { top: 9px; left: 9px; border-width: 2px 0 0 2px; }
.corner.tr { top: 9px; right: 9px; border-width: 2px 2px 0 0; }
.corner.bl { bottom: 9px; left: 9px; border-width: 0 0 2px 2px; }
.corner.br { bottom: 9px; right: 9px; border-width: 0 2px 2px 0; }

.poster-logo {
  height: 50px;
  width: auto;
  display: block;
  margin: 0 auto 8px;
}

.poster-kicker {
  font-size: 8.5px;
  letter-spacing: 1.4px;
  color: #9c7938;
  font-weight: 700;
}

.poster-title {
  margin: 4px 0 2px;
  font-size: 20px;
  color: #0b2e59;
  font-weight: 700;
  letter-spacing: 1px;
}

.poster-subtitle {
  font-size: 13px;
  color: #1e3a5f;
  font-weight: 600;
  letter-spacing: 0.6px;
}

.poster-badge {
  display: inline-block;
  margin-top: 8px;
  padding: 3px 12px;
  border-radius: 999px;
  font-size: 10.5px;
  font-weight: 600;
}

.poster-badge.rehearsal {
  background: #fef3c7;
  color: #8a5200;
  border: 1px solid #d9a441;
}

.poster-badge.formal {
  background: #e0f2fe;
  color: #0b4a7a;
  border: 1px solid #3b82b6;
}

.poster-qr-section {
  margin: 14px 0 12px;
}

.qr-card {
  width: 200px;
  height: 200px;
  margin: 0 auto;
  padding: 6px;
  border-radius: 14px;
  background: #ffffff;
  border: 1.4px solid rgba(201, 166, 97, 0.72);
  box-shadow: 0 8px 20px rgba(11, 46, 89, 0.14);
}

.qr-img {
  width: 100%;
  height: 100%;
  display: block;
  border-radius: 8px;
}

.qr-scan-cta {
  margin-top: 9px;
  font-size: 12.5px;
  font-weight: 700;
  color: #0b2e59;
}

.qr-url {
  margin-top: 2px;
  font-size: 10px;
  color: #5c728a;
  font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
}

.poster-guide {
  text-align: left;
  background: #f8f5ec;
  border: 1px solid rgba(201, 166, 97, 0.42);
  border-radius: 8px;
  padding: 10px 12px 9px;
}

.guide-heading {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  font-size: 11px;
  font-weight: 700;
  color: #9c7938;
  margin-bottom: 7px;
}

.g-line {
  flex: 1;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(201, 166, 97, 0.7), transparent);
}

.guide-step {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  margin-bottom: 5px;
}
.guide-step:last-child {
  margin-bottom: 0;
}

.step-num {
  flex-shrink: 0;
  width: 16px;
  height: 16px;
  line-height: 16px;
  text-align: center;
  border-radius: 50%;
  background: #0b2e59;
  color: #f5e2ad;
  font-size: 9.5px;
  font-weight: 700;
  margin-top: 1px;
}

.guide-step p {
  margin: 0;
  font-size: 10.5px;
  line-height: 1.48;
  color: #243b53;
}

.poster-notice {
  margin-top: 9px;
  text-align: left;
  padding: 7px 10px;
  border-radius: 7px;
  font-size: 9.8px;
  line-height: 1.48;
}

.poster-notice.rehearsal {
  background: #fff8e7;
  border: 1px solid rgba(217, 164, 65, 0.5);
  color: #7c4a03;
}

.poster-notice.formal {
  background: #eef6fc;
  border: 1px solid rgba(14, 107, 168, 0.35);
  color: #0b3c61;
}

.poster-foot {
  margin-top: 9px;
  font-size: 9.5px;
  color: #78889b;
}

.f-dot {
  margin: 0 5px;
  color: #c9a661;
}

.action-bar {
  width: 100%;
  display: flex;
  justify-content: center;
  gap: 8px;
  flex-wrap: wrap;
}
</style>
