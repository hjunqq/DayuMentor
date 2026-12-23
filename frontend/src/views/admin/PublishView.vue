<template>
  <div>
    <div class="page-header">
      <div>
        <h1 class="page-title">正式发布与统一补抽</h1>
        <div class="page-subtitle">发布前自动执行 7 项完整性与可行性预检查；发布后规则与签池锁定；支持对截止后未抽签学生统一随机补抽</div>
      </div>
      <div style="display:flex; gap:8px;">
        <el-button type="primary" plain :disabled="!auth.currentActivityId" @click="qrDialog = true">扫码通知海报</el-button>
        <el-button @click="runPrecheck">重新执行预检查</el-button>
      </div>
    </div>

    <el-card v-if="check" style="margin-bottom:16px;">
      <template #header>
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <span style="font-weight:600; color:var(--hhu-navy);">发布前自动预检查结果（7 项）</span>
          <el-tag :type="check.can_publish ? 'success' : 'warning'">
            {{ check.can_publish ? '满足发布条件' : '请先处理未通过项或生成签池' }}
          </el-tag>
        </div>
      </template>

      <el-table :data="check.checks" border stripe size="small">
        <el-table-column prop="title" label="检查项" width="200" />
        <el-table-column label="状态" width="90" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="row.passed ? 'success' : 'danger'">{{ row.passed ? '通过' : '未通过' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="说明" min-width="320">
          <template #default="{ row }">
            <div>{{ row.detail }}</div>
            <div v-if="row.warning" style="color:var(--warning); font-size:12px; margin-top:2px;">提示：{{ row.warning }}</div>
          </template>
        </el-table-column>
      </el-table>

      <div style="margin-top:16px; display:flex; gap:12px; align-items:center; flex-wrap:wrap;">
        <el-button
          v-if="currentAct && !currentAct.is_demo && (currentAct.status === 'DRAFT' || currentAct.status === 'READY')"
          type="success"
          :disabled="!check.can_publish"
          @click="doActivateFormal"
        >
          一键切换为正式抽签（归档预演）
        </el-button>
        <el-button
          v-if="currentAct && currentAct.is_demo && (currentAct.status === 'DRAFT' || currentAct.status === 'READY')"
          type="primary"
          :disabled="!check.can_publish"
          @click="doPublish"
        >
          正式发布并锁定签池
        </el-button>
        <el-tag v-if="currentAct && currentAct.status === 'ACTIVE'" type="success">活动进行中 · 规则与签池已锁定</el-tag>
        <el-button v-if="currentAct?.status === 'ACTIVE'" type="warning" plain @click="doAction('pause', '暂停活动')">暂停活动</el-button>
        <el-button v-if="currentAct?.status === 'PAUSED'" type="success" @click="doAction('resume', '恢复活动')">恢复活动</el-button>
        <el-button v-if="currentAct?.status === 'ACTIVE' || currentAct?.status === 'PAUSED'" type="danger" plain @click="doAction('end', '结束活动')">结束活动</el-button>
      </div>
    </el-card>

    <el-card>
      <template #header><span style="font-weight:600; color:var(--hhu-navy);">截止后未完成学生统一随机补抽</span></template>
      <p style="font-size:13px; color:var(--text-secondary); margin-top:0;">
        说明：系统对所有尚未完成规定抽签次数的学生，沿用同一剩余签池与完全相同的安全随机算法执行补抽；补抽记录明确标记来源为「管理员补抽」，并写入审计日志。不允许指定任何导师。
      </p>
      <div
        v-if="makeupPreview"
        style="margin-bottom:12px; padding:10px 12px; border-radius:6px; background:var(--surface-muted, #f4f6f9); font-size:13px; color:var(--text-primary);"
      >
        待补抽学生 <strong>{{ makeupPreview.pending_students }}</strong> 人，合计待补抽 <strong>{{ makeupPreview.pending_draws }}</strong> 次
        <span style="color:var(--text-secondary);"> · {{ makeupPreview.reason }}</span>
      </div>
      <el-button
        type="primary"
        :disabled="!makeupPreview?.can_execute"
        @click="doMakeup"
      >
        执行统一随机补抽
      </el-button>

      <div v-if="makeupResult" style="margin-top:14px;">
        <el-alert
          :title="`补抽完成：本次共补抽 ${makeupResult.drawn_count} 次，异常 ${makeupResult.error_count} 条`"
          :type="makeupResult.error_count ? 'warning' : 'success'"
          show-icon
          :closable="false"
        />
      </div>
    </el-card>

    <QrPosterDialog v-model="qrDialog" :activity-id="auth.currentActivityId" />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { adminApi, extractErrorMessage } from '@/api/http'
import { useAuthStore } from '@/stores/auth'
import QrPosterDialog from '@/components/QrPosterDialog.vue'

const auth = useAuthStore()
const check = ref<any>(null)
const makeupPreview = ref<any>(null)
const makeupResult = ref<any>(null)
const qrDialog = ref(false)
const currentAct = computed(() => auth.activities.find((a) => a.id === auth.currentActivityId) || null)

async function loadMakeupPreview() {
  if (!auth.currentActivityId) return
  try {
    const { data } = await adminApi.get(`/admin/activities/${auth.currentActivityId}/makeup-draw/preview`)
    makeupPreview.value = data
  } catch (err) {
    makeupPreview.value = null
    ElMessage.error(extractErrorMessage(err))
  }
}

async function runPrecheck() {
  if (!auth.currentActivityId) return
  try {
    const { data } = await adminApi.post(`/admin/activities/${auth.currentActivityId}/precheck`)
    check.value = data
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
  await loadMakeupPreview()
}

async function doActivateFormal() {
  if (!currentAct.value) return
  await ElMessageBox.confirm(
    `即将自动归档当前所有预演测试活动，并正式发布「${currentAct.value.name}」（真实导师签池）。学生使用原链接或二维码重新登录即可参与正式抽签，是否立即切换？`,
    '一键切换为正式抽签（归档预演）',
    { type: 'warning', confirmButtonText: '确认立即切换', cancelButtonText: '取消' }
  )
  try {
    const { data } = await adminApi.post(`/admin/activities/${auth.currentActivityId}/activate-formal`)
    ElMessage.success(data.message || '已切换为正式抽签并归档预演场次')
    await auth.fetchActivities()
    await runPrecheck()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

async function doPublish() {
  await ElMessageBox.confirm('发布后将锁定专业方向配置、多抽学生名单、导师上下限及签池，防止随意修改，是否确认正式发布？', '正式发布确认', { type: 'warning' })
  try {
    await adminApi.post(`/admin/activities/${auth.currentActivityId}/publish`)
    ElMessage.success('活动已正式发布并锁定')
    await auth.fetchActivities()
    await runPrecheck()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

async function doAction(action: string, label: string) {
  await ElMessageBox.confirm(`确认执行「${label}」吗？`, '操作确认', { type: 'warning' })
  try {
    await adminApi.post(`/admin/activities/${auth.currentActivityId}/${action}`)
    ElMessage.success(`${label}成功`)
    await auth.fetchActivities()
    await loadMakeupPreview()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

async function doMakeup() {
  const aid = auth.currentActivityId
  const aname = currentAct.value?.name || `#${aid}`
  if (!aid) return
  let preview: any = null
  try {
    const { data } = await adminApi.get(`/admin/activities/${aid}/makeup-draw/preview`)
    preview = data
    if (auth.currentActivityId === aid) {
      makeupPreview.value = data
    }
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
    return
  }
  if (auth.currentActivityId !== aid || !preview || preview.activity_id !== aid) {
    ElMessage.warning('活动已切换，请确认目标场次后重新点击补抽')
    return
  }
  if (!preview.can_execute) {
    ElMessage.warning(preview.reason || '当前不满足统一随机补抽条件')
    return
  }
  await ElMessageBox.confirm(
    `将对「${aname}」（ID: ${aid}）当前尚未完成抽签的 ${preview.pending_students} 名学生统一执行随机补抽（共 ${preview.pending_draws} 次抽签，执行后不可撤销），是否继续？`,
    '统一随机补抽确认',
    { type: 'warning', confirmButtonText: '确认补抽', cancelButtonText: '取消' }
  )
  if (auth.currentActivityId !== aid) {
    ElMessage.warning('活动已切换，已中止补抽操作')
    return
  }
  try {
    const { data } = await adminApi.post(`/admin/activities/${aid}/makeup-draw`)
    if (auth.currentActivityId === aid) {
      makeupResult.value = data
    }
    ElMessage.success(`「${aname}」补抽完成，共 ${data.drawn_count} 次`)
    await loadMakeupPreview()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

watch(() => auth.currentActivityId, () => {
  makeupResult.value = null
  runPrecheck()
})

onMounted(runPrecheck)
</script>
