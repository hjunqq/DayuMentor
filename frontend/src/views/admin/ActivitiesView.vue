<template>
  <div>
    <div class="page-header">
      <div>
        <h1 class="page-title">活动管理</h1>
        <div class="page-subtitle">创建抽签活动、配置起止时间与规则说明、生成学生统一扫码入口二维码</div>
      </div>
      <el-button type="primary" @click="openCreate">新建活动</el-button>
    </div>

    <el-card>
      <el-table :data="auth.activities" border stripe>
        <el-table-column prop="id" label="ID" width="60" align="center" />
        <el-table-column label="活动名称" min-width="260">
          <template #default="{ row }">
            <div style="font-weight:500;">{{ row.name }}</div>
            <div style="font-size:12px; color:var(--text-muted);">
              标识：{{ row.public_slug }} · 学年：{{ row.academic_year }}
              <span v-if="row.is_demo" class="sim-badge" style="margin-left:6px;">演示</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="起止时间" min-width="220">
          <template #default="{ row }">
            <div style="font-size:12px;">
              起：{{ row.start_at ? fmt(row.start_at) : '不限' }}<br />
              止：{{ row.end_at ? fmt(row.end_at) : '不限' }}
            </div>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="380" fixed="right">
          <template #default="{ row }">
            <el-button size="small" link type="primary" @click="auth.setCurrentActivityId(row.id)">切换查看</el-button>
            <el-button
              v-if="!row.is_demo && (row.status === 'DRAFT' || row.status === 'READY')"
              size="small"
              type="success"
              @click="activateFormal(row)"
            >
              一键切换为正式抽签
            </el-button>
            <el-button size="small" link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button size="small" link type="primary" @click="showQr(row)">扫码海报</el-button>
            <el-button v-if="row.status === 'ACTIVE'" size="small" link type="warning" @click="changeState(row, 'pause', '暂停活动')">暂停</el-button>
            <el-button v-if="row.status === 'PAUSED'" size="small" link type="success" @click="changeState(row, 'resume', '恢复活动')">恢复</el-button>
            <el-button v-if="row.status === 'ACTIVE' || row.status === 'PAUSED'" size="small" link type="danger" @click="changeState(row, 'end', '结束活动')">结束</el-button>
            <el-button v-if="row.status === 'ENDED'" size="small" link @click="changeState(row, 'archive', '归档活动')">归档</el-button>
            <el-button v-if="row.status === 'ARCHIVED'" size="small" link type="primary" @click="changeState(row, 'unarchive', '退回已结束（开放师生查询）')">退回已结束</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 新建/编辑活动弹窗 -->
    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑活动' : '新建活动'" width="560px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="活动名称"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="学年"><el-input v-model="form.academic_year" /></el-form-item>
        <el-form-item v-if="!editingId" label="访问标识">
          <el-input v-model="form.public_slug" placeholder="如 dayu-2026-official" />
        </el-form-item>
        <el-form-item v-if="!editingId" label="演示/正式">
          <el-switch v-model="form.is_demo" active-text="模拟演示活动" inactive-text="正式活动" />
        </el-form-item>
        <el-form-item label="开始时间">
          <el-date-picker v-model="form.start_at" type="datetime" value-format="YYYY-MM-DDTHH:mm:ssZ" placeholder="留空表示发布即开放" style="width:100%;" />
        </el-form-item>
        <el-form-item label="截止时间">
          <el-date-picker v-model="form.end_at" type="datetime" value-format="YYYY-MM-DDTHH:mm:ssZ" placeholder="留空表示不自动截止" style="width:100%;" />
        </el-form-item>
        <el-form-item label="活动说明"><el-input v-model="form.description" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="抽签规则"><el-input v-model="form.rules_text" type="textarea" :rows="4" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveActivity">保存</el-button>
      </template>
    </el-dialog>

    <!-- 典藏版扫码入口与通知海报弹窗 -->
    <QrPosterDialog v-model="qrDialog" :activity-id="qrActivityId" />
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { adminApi, extractErrorMessage } from '@/api/http'
import { useAuthStore } from '@/stores/auth'
import QrPosterDialog from '@/components/QrPosterDialog.vue'

const auth = useAuthStore()
const dialogVisible = ref(false)
const editingId = ref<number | null>(null)
const qrDialog = ref(false)
const qrActivityId = ref<number | null>(null)

const form = reactive({
  name: '',
  academic_year: '2026-2027',
  public_slug: '',
  is_demo: false,
  start_at: null as string | null,
  end_at: null as string | null,
  description: '',
  rules_text: '',
})

function statusLabel(s: string) {
  return ({ DRAFT: '草稿', READY: '待发布', ACTIVE: '进行中', PAUSED: '已暂停', ENDED: '已结束', ARCHIVED: '已归档' } as any)[s] || s
}
function statusType(s: string): any {
  return ({ DRAFT: 'info', READY: 'warning', ACTIVE: 'success', PAUSED: 'warning', ENDED: 'info', ARCHIVED: 'info' } as any)[s] || 'info'
}
function fmt(s: string) {
  return new Date(s).toLocaleString('zh-CN')
}

function openCreate() {
  editingId.value = null
  Object.assign(form, { name: '', academic_year: '2026-2027', public_slug: '', is_demo: false, start_at: null, end_at: null, description: '', rules_text: '' })
  dialogVisible.value = true
}

function openEdit(row: any) {
  editingId.value = row.id
  Object.assign(form, {
    name: row.name, academic_year: row.academic_year, public_slug: row.public_slug,
    is_demo: row.is_demo, start_at: row.start_at, end_at: row.end_at,
    description: row.description, rules_text: row.rules_text,
  })
  dialogVisible.value = true
}

async function saveActivity() {
  try {
    if (editingId.value) {
      await adminApi.put(`/admin/activities/${editingId.value}`, form)
      ElMessage.success('活动已更新')
    } else {
      const { data } = await adminApi.post('/admin/activities', form)
      auth.setCurrentActivityId(data.id)
      ElMessage.success('活动已创建')
    }
    dialogVisible.value = false
    await auth.fetchActivities()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

async function activateFormal(row: any) {
  await ElMessageBox.confirm(
    `即将执行正式切换：\n1. 自动结束并归档当前所有预演测试活动；\n2. 正式发布「${row.name}」（真实导师签池）并锁定规则；\n3. 统一二维码与登录入口将立即切换为正式抽签。\n是否确认切换？`,
    '一键切换为正式抽签（归档预演）',
    { type: 'warning', confirmButtonText: '确认立即切换', cancelButtonText: '取消' }
  )
  try {
    const { data } = await adminApi.post(`/admin/activities/${row.id}/activate-formal`)
    auth.setCurrentActivityId(row.id)
    ElMessage.success(data.message || '已切换为正式抽签并归档预演场次')
    await auth.fetchActivities()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

async function changeState(row: any, action: string, label: string) {
  await ElMessageBox.confirm(`确认对活动「${row.name}」执行「${label}」操作吗？`, '操作确认', { type: 'warning' })
  try {
    await adminApi.post(`/admin/activities/${row.id}/${action}`)
    ElMessage.success(`${label}成功`)
    await auth.fetchActivities()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

function showQr(row: any) {
  qrActivityId.value = row.id
  qrDialog.value = true
}

onMounted(() => auth.fetchActivities())
</script>
