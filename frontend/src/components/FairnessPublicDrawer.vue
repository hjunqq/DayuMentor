<template>
  <Teleport to="body">
    <div v-if="modelValue" class="fp-mask" @click.self="close">
      <section class="fp-sheet" role="dialog" aria-modal="true" aria-label="阳光抽签与签池封存公示">
        <div class="fp-glow"></div>

        <header class="fp-head">
          <div class="fp-head-left">
            <img src="/dayu-logo.png" alt="大禹学院" class="fp-logo" />
            <div>
              <h2>阳光抽签 · 公平公正公开公示</h2>
              <p>{{ data?.activity_name || '签池封存与算法透明度核验' }}</p>
            </div>
          </div>
          <button class="fp-close" @click="close" aria-label="关闭">关闭</button>
        </header>

        <div v-if="loading" class="fp-loading">正在核验签池封存指纹与阳光台账...</div>
        <div v-else-if="errorMsg" class="fp-error">{{ errorMsg }}</div>

        <div v-else-if="data" class="fp-body">
          <!-- SHA-256 签池封存承诺指纹 -->
          <div class="fp-hash-card">
            <div class="hc-top">
              <span class="hc-label">SHA-256 签池封存数字指纹</span>
              <span class="hc-lock" :class="{ locked: data.is_locked }">
                {{ data.is_locked ? '已发布并锁定' : '草稿待锁定' }}
              </span>
            </div>
            <div class="hc-hash mono">{{ data.pool_commitment_hash || '签池尚未全部生成' }}</div>
            <div class="hc-meta">
              <span v-if="data.locked_at" class="tabular-nums">封存锁定时间：{{ formatTime(data.locked_at) }}</span>
              <span v-else>发布后将自动固化时间戳与指纹</span>
              <button
                v-if="data.pool_commitment_hash"
                class="hc-copy"
                @click="copyText(data.pool_commitment_hash)"
              >
                {{ copied ? '已复制' : '复制指纹' }}
              </button>
            </div>
          </div>

          <!-- 总体名额公式 -->
          <div class="fp-totals" :class="{ 'cols-4': data.totals.total_pre_assigned === 0 }">
            <div class="ft-item">
              <strong class="tabular-nums">{{ data.totals.total_mentors }}</strong>
              <span>参与导师</span>
            </div>
            <div class="ft-item">
              <strong class="tabular-nums gold">{{ data.totals.total_base_tickets }}</strong>
              <span>保底签</span>
            </div>
            <div class="ft-item">
              <strong class="tabular-nums cyan">{{ data.totals.total_extra_tickets }}</strong>
              <span>随机额外签</span>
            </div>
            <div v-if="data.totals.total_pre_assigned > 0" class="ft-item">
              <strong class="tabular-nums amber">{{ data.totals.total_pre_assigned }}</strong>
              <span>先行备案</span>
            </div>
            <div class="ft-item">
              <strong class="tabular-nums">{{ data.totals.total_required_tickets }}</strong>
              <span>总席位</span>
            </div>
          </div>

          <!-- 各方向宏观阳光台账（绝不泄露未抽导师个人明细） -->
          <div class="fp-section-title">各方向签池结构与进度（宏观公开）</div>
          <div class="fp-dir-list">
            <div v-for="d in data.directions" :key="d.direction_id" class="fp-dir-card">
              <div class="fd-top">
                <div class="fd-name-row">
                  <span class="fd-name">{{ d.name }}方向</span>
                  <span class="fd-sub tabular-nums">{{ d.mentor_count }} 位导师</span>
                  <span v-if="d.enforce_group_mutex" class="fd-mutex">跨专业分组互斥</span>
                </div>
                <span class="fd-pct tabular-nums">{{ d.drawn_tickets_count }}/{{ d.total_required_tickets }} ({{ d.progress_pct }}%)</span>
              </div>

              <div class="fd-bar">
                <div class="fd-bar-fill" :style="{ width: `${Math.min(100, d.progress_pct)}%` }"></div>
              </div>

              <div class="fd-math tabular-nums">
                <span>保底 <b>{{ d.base_tickets_count }}</b></span>
                <span>+ 额外随机 <b>{{ d.extra_tickets_count }}</b></span>
                <span v-if="d.pre_assigned_count > 0" class="pre-hi">+ 先行备案 <b>{{ d.pre_assigned_count }}</b></span>
                <span>= 总席位 <b>{{ d.total_required_tickets }}</b></span>
              </div>
              <div v-if="d.direction_pool_hash" class="fd-hash mono">
                方向指纹：{{ d.direction_pool_hash.slice(0, 24) }}...
              </div>
            </div>
          </div>

          <!-- 四重公平公正公开承诺 -->
          <div class="fp-section-title">四重公平公正公开技术保障</div>
          <div class="fp-guarantees">
            <div v-for="(g, i) in data.guarantees" :key="i" class="fg-item">
              <div class="fg-num">0{{ i + 1 }}</div>
              <div>
                <div class="fg-title">{{ g.title }}</div>
                <div class="fg-desc">{{ g.desc }}</div>
              </div>
            </div>
          </div>

          <div class="fp-privacy-note">
            说明：为保护隐私与抽签严肃性，本公示仅展示方向级宏观名额守恒数据与签池 SHA-256 承诺指纹，不公开未抽取导师的个人余签明细或其他学生个人信息。
          </div>
        </div>
      </section>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { extractErrorMessage, studentApi } from '@/api/http'

const props = defineProps<{
  modelValue: boolean
  slug?: string
  initialData?: any
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', v: boolean): void
}>()

const data = ref<any>(props.initialData || null)
const loading = ref(false)
const errorMsg = ref('')
const copied = ref(false)

function close() {
  emit('update:modelValue', false)
}

function formatTime(s?: string | null) {
  if (!s) return '—'
  return new Date(s).toLocaleString('zh-CN', {
    year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit',
  })
}

async function copyText(txt: string) {
  try {
    await navigator.clipboard.writeText(txt)
    copied.value = true
    setTimeout(() => (copied.value = false), 2000)
  } catch {
    copied.value = false
  }
}

async function load() {
  if (props.initialData) {
    data.value = props.initialData
  }
  loading.value = !data.value
  errorMsg.value = ''
  try {
    const res = await studentApi.get('/public/fairness', { params: props.slug ? { slug: props.slug } : {} })
    data.value = res.data
  } catch (err) {
    if (!data.value) {
      errorMsg.value = extractErrorMessage(err, '暂无法读取签池公示信息')
    }
  } finally {
    loading.value = false
  }
}

watch(
  () => props.modelValue,
  (open) => {
    if (open) load()
  }
)
</script>

<style scoped>
.fp-mask {
  position: fixed;
  inset: 0;
  z-index: 1200;
  background: rgba(2, 9, 20, 0.78);
  backdrop-filter: blur(8px);
  display: flex;
  align-items: flex-end;
  justify-content: center;
  padding: 0;
}

@media (min-width: 560px) {
  .fp-mask {
    align-items: center;
    padding: 20px;
  }
}

.fp-sheet {
  position: relative;
  overflow: hidden;
  width: 100%;
  max-width: 520px;
  max-height: 88vh;
  display: flex;
  flex-direction: column;
  border-radius: 18px 18px 0 0;
  background: linear-gradient(165deg, #0c2344 0%, #07172e 55%, #051123 100%);
  border: 1px solid rgba(229, 199, 130, 0.42);
  color: #f1f5f9;
  box-shadow: 0 -10px 50px rgba(0, 0, 0, 0.65);
}

@media (min-width: 560px) {
  .fp-sheet {
    border-radius: 18px;
  }
}

.fp-glow {
  position: absolute;
  top: 0;
  left: 12%;
  right: 12%;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(245, 223, 158, 0.95), transparent);
}

.fp-head {
  padding: 16px 18px 14px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  border-bottom: 1px solid rgba(229, 199, 130, 0.2);
}

.fp-head-left {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  flex: 1;
}

.fp-head-left > div {
  min-width: 0;
  flex: 1;
}

.fp-logo {
  height: 36px;
  width: auto;
  flex-shrink: 0;
  filter: drop-shadow(0 2px 8px rgba(56, 189, 248, 0.28));
}

.fp-head h2 {
  margin: 0;
  font-size: 15px;
  font-weight: 700;
  color: var(--hhu-gold-light);
}

.fp-head p {
  margin: 2px 0 0;
  font-size: 11.5px;
  color: rgba(203, 213, 225, 0.78);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 100%;
}

.fp-close {
  border: 1px solid rgba(229, 199, 130, 0.36);
  background: rgba(255, 255, 255, 0.08);
  color: #f1f5f9;
  font-size: 12px;
  padding: 5px 12px;
  border-radius: 999px;
  cursor: pointer;
  flex-shrink: 0;
}

.fp-body {
  padding: 16px 18px 22px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.fp-loading, .fp-error {
  padding: 36px 20px;
  text-align: center;
  font-size: 13px;
  color: #cbd5e1;
}

.fp-hash-card {
  padding: 13px 14px;
  border-radius: 12px;
  background: rgba(4, 13, 27, 0.76);
  border: 1px solid rgba(229, 199, 130, 0.38);
}

.hc-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}

.hc-label {
  font-size: 11.5px;
  font-weight: 600;
  color: var(--hhu-gold-light);
}

.hc-lock {
  font-size: 10.5px;
  padding: 2px 8px;
  border-radius: 999px;
  background: rgba(148, 163, 184, 0.2);
  color: #cbd5e1;
}

.hc-lock.locked {
  background: rgba(21, 128, 61, 0.32);
  border: 1px solid rgba(134, 239, 172, 0.45);
  color: #86efac;
}

.hc-hash {
  margin: 9px 0 8px;
  font-size: 11.5px;
  line-height: 1.5;
  color: #bae6fd;
  word-break: break-all;
  padding: 8px 10px;
  border-radius: 8px;
  background: rgba(14, 165, 233, 0.1);
  border: 1px dashed rgba(56, 189, 248, 0.3);
}

.hc-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  font-size: 11px;
  color: rgba(148, 163, 184, 0.9);
}

.hc-copy {
  border: 1px solid rgba(229, 199, 130, 0.42);
  background: rgba(229, 199, 130, 0.14);
  color: var(--hhu-gold-light);
  padding: 2px 10px;
  border-radius: 999px;
  font-size: 11px;
  cursor: pointer;
}

.fp-totals {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 6px;
}

.fp-totals.cols-4 {
  grid-template-columns: repeat(4, 1fr);
}

.ft-item {
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 10px;
  padding: 9px 4px;
  text-align: center;
}

.ft-item strong {
  display: block;
  font-size: 16px;
  color: #ffffff;
}

.ft-item strong.gold { color: var(--hhu-gold-light); }
.ft-item strong.cyan { color: #7dd3fc; }
.ft-item strong.amber { color: #fcd34d; }

.ft-item span {
  display: block;
  font-size: 10px;
  color: rgba(203, 213, 225, 0.72);
  margin-top: 2px;
}

.fp-section-title {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--hhu-gold-light);
  letter-spacing: 0.4px;
}

.fp-dir-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.fp-dir-card {
  padding: 10px 12px;
  border-radius: 10px;
  background: rgba(11, 31, 60, 0.7);
  border: 1px solid rgba(125, 211, 252, 0.2);
}

.fd-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}

.fd-name-row {
  display: flex;
  align-items: baseline;
  gap: 7px;
}

.fd-name {
  font-size: 13.5px;
  font-weight: 600;
  color: #ffffff;
}

.fd-sub {
  font-size: 11px;
  color: rgba(148, 163, 184, 0.9);
}

.fd-mutex {
  font-size: 9.5px;
  padding: 1px 5px;
  border-radius: 4px;
  background: rgba(14, 165, 233, 0.22);
  border: 1px solid rgba(56, 189, 248, 0.4);
  color: #7dd3fc;
}

.fd-pct {
  font-size: 11.5px;
  font-weight: 600;
  color: #7dd3fc;
}

.fd-bar {
  margin: 7px 0;
  height: 5px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.1);
  overflow: hidden;
}

.fd-bar-fill {
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, #38bdf8 0%, #f0dfa8 100%);
}

.fd-math {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  font-size: 11px;
  color: rgba(203, 213, 225, 0.85);
}

.fd-math b {
  color: #ffffff;
}

.fd-math .pre-hi b {
  color: #fcd34d;
}

.fd-hash {
  margin-top: 5px;
  font-size: 10px;
  color: rgba(148, 163, 184, 0.72);
}

.fp-guarantees {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.fg-item {
  display: flex;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.09);
}

.fg-num {
  width: 24px;
  height: 24px;
  border-radius: 6px;
  flex-shrink: 0;
  background: rgba(229, 199, 130, 0.18);
  border: 1px solid rgba(229, 199, 130, 0.4);
  color: var(--hhu-gold-light);
  font-size: 11px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}

.fg-title {
  font-size: 12.5px;
  font-weight: 600;
  color: #f8fafc;
}

.fg-desc {
  margin-top: 2px;
  font-size: 11.5px;
  line-height: 1.55;
  color: rgba(203, 213, 225, 0.76);
}

.fp-privacy-note {
  font-size: 11px;
  line-height: 1.6;
  color: rgba(148, 163, 184, 0.8);
  padding: 8px 10px;
  border-radius: 8px;
  background: rgba(4, 12, 24, 0.5);
  border: 1px dashed rgba(148, 163, 184, 0.25);
}

.mono {
  font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
}
</style>
