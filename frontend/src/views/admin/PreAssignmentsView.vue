<template>
  <div>
    <div class="page-header">
      <div>
        <h1 class="page-title">先行定向备案管理</h1>
        <div class="page-subtitle">
          针对经学院审核确认的特殊师生结对（如土木工程导师提前指定学生），在发布锁定前录入备案并自动扣减双方名额，严禁发布后暗箱修改。
        </div>
      </div>
      <div style="display:flex; gap:8px; align-items:center;">
        <el-button @click="loadData">刷新</el-button>
        <el-button
          type="primary"
          :disabled="isLocked"
          @click="openAdd"
        >
          新增师生定向备案
        </el-button>
      </div>
    </div>

    <!-- 阳光公平机制说明卡片 -->
    <el-alert
      type="info"
      show-icon
      :closable="false"
      style="margin-bottom: 14px;"
    >
      <template #title>
        为什么采用「发布前先行备案 + 名额自动扣减」而非暗箱内定？
      </template>
      <div style="font-size:12.5px; line-height:1.65; margin-top:4px;">
        ① <strong>不欺骗学生</strong>：被备案导师不再进入随机签池，避免其他学生误以为仍有抽取机会；<br />
        ② <strong>数学严密守恒</strong>：导师剩余可抽上限减 1（土木 1→0 直接移出随机池），学生剩余应抽次数减 1（如 2→1 仍须随机抽另一位不同导师）；<br />
        ③ <strong>全程公开留痕</strong>：备案关系在学生确认单、管理台监控墙、导出 Excel 与审计日志中统一标注为「定向备案」并附事由，发布后彻底锁死。
      </div>
    </el-alert>

    <!-- 已锁定活动只读提示 + 快捷切换演练草稿 -->
    <el-alert
      v-if="isLocked"
      type="warning"
      show-icon
      :closable="false"
      style="margin-bottom: 14px;"
    >
      <template #title>
        当前活动已正式发布锁定（状态：{{ activityStatusLabel }}），定向备案列表处于只读封存状态，禁止新增或撤销。
      </template>
      <div v-if="draftActivity" style="margin-top:8px;">
        <el-button size="small" type="warning" plain @click="switchToDraft">
          切换至未锁定演练草稿「{{ draftActivity.name }}」体验备案操作
        </el-button>
      </div>
    </el-alert>

    <el-card>
      <div class="toolbar">
        <el-select v-model="dirFilter" clearable placeholder="全部方向" style="width:150px;" @change="loadData">
          <el-option v-for="d in directions" :key="d.id" :label="d.name" :value="d.id" />
        </el-select>
        <span style="font-size:12.5px; color:var(--text-muted);">
          当前共 <strong>{{ items.length }}</strong> 组先行定向备案
        </span>
      </div>

      <el-table :data="items" border stripe size="small">
        <el-table-column prop="direction_name" label="导师方向" width="95" align="center" />
        <el-table-column label="学生" min-width="180">
          <template #default="{ row }">
            <strong>{{ row.student_name }}</strong>
            <div style="font-size:11.5px; color:var(--text-muted);">{{ row.student_no }} · {{ row.major_name }}</div>
          </template>
        </el-table-column>
        <el-table-column label="定向备案导师" min-width="200">
          <template #default="{ row }">
            <strong>{{ row.mentor_name }}</strong>
            <div style="font-size:11.5px; color:var(--text-muted);">{{ row.mentor_code }} · {{ row.mentor_title }} · {{ row.mentor_college }}</div>
          </template>
        </el-table-column>
        <el-table-column prop="remark" label="备案事由 / 审核说明" min-width="220" show-overflow-tooltip />
        <el-table-column label="备案时间" width="160">
          <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="来源标记" width="95" align="center">
          <template #default>
            <el-tag size="small" type="warning">定向备案</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="90" align="center" fixed="right">
          <template #default="{ row }">
            <el-button
              size="small"
              link
              type="danger"
              :disabled="isLocked"
              @click="removeItem(row)"
            >
              撤销
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 新增定向备案对话框 -->
    <el-dialog v-model="dialog" title="新增师生先行定向备案（发布前）" width="520px">
      <el-form :model="form" label-width="96px">
        <el-form-item label="导师方向">
          <el-select v-model="form.direction_id" style="width:100%;" @change="onDirectionChange">
            <el-option v-for="d in directions" :key="d.id" :label="d.name" :value="d.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="选择导师">
          <el-select v-model="form.mentor_id" filterable placeholder="搜索导师姓名或编号" style="width:100%;">
            <el-option
              v-for="m in candidateMentors"
              :key="m.id"
              :label="`${m.name}（${m.mentor_code} · ${m.title} · 上限${m.min_students}~${m.max_students}）`"
              :value="m.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="指定学生">
          <el-select v-model="form.student_id" filterable placeholder="搜索学号或姓名" style="width:100%;">
            <el-option
              v-for="s in candidateStudents"
              :key="s.id"
              :label="`${s.name}（${s.student_no} · ${s.major_name} · 本方向应抽${s.dir_req}次）`"
              :value="s.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="备案事由">
          <el-input
            v-model="form.remark"
            type="textarea"
            :rows="3"
            maxlength="255"
            show-word-limit
            placeholder="请填写公开可查的备案依据，如：科研训练项目师生双向延续确认，经学院审核备案"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitAdd">确认备案并同步签池</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { adminApi, extractErrorMessage } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const directions = ref<any[]>([])
const items = ref<any[]>([])
const isLocked = ref(false)
const activityStatus = ref('')
const dirFilter = ref<number | undefined>(undefined)

const dialog = ref(false)
const saving = ref(false)
const candidateMentors = ref<any[]>([])
const candidateStudents = ref<any[]>([])
const form = reactive({
  direction_id: 0,
  mentor_id: undefined as number | undefined,
  student_id: undefined as number | undefined,
  remark: '',
})

const statusLabelMap: Record<string, string> = {
  DRAFT: '草稿', READY: '待发布', ACTIVE: '进行中', PAUSED: '已暂停', ENDED: '已结束', ARCHIVED: '已归档',
}
const activityStatusLabel = computed(() => statusLabelMap[activityStatus.value] || activityStatus.value)
const draftActivity = computed(() =>
  auth.activities.find((a) => a.id !== auth.currentActivityId && (a.status === 'DRAFT' || a.status === 'READY')) || null
)

function formatTime(s?: string) {
  if (!s) return '—'
  return new Date(s).toLocaleString('zh-CN', { hour12: false })
}

function switchToDraft() {
  if (draftActivity.value) {
    auth.setCurrentActivityId(draftActivity.value.id)
  }
}

async function loadData() {
  if (!auth.currentActivityId) return
  const [dRes, pRes] = await Promise.all([
    adminApi.get(`/admin/activities/${auth.currentActivityId}/directions`),
    adminApi.get(`/admin/activities/${auth.currentActivityId}/pre-assignments`, {
      params: dirFilter.value ? { direction_id: dirFilter.value } : {},
    }),
  ])
  directions.value = dRes.data
  items.value = pRes.data.items
  isLocked.value = pRes.data.is_locked
  activityStatus.value = pRes.data.activity_status
}

async function onDirectionChange(did: number) {
  form.mentor_id = undefined
  form.student_id = undefined
  if (!auth.currentActivityId || !did) return
  const [mRes, sRes] = await Promise.all([
    adminApi.get(`/admin/activities/${auth.currentActivityId}/mentors`, {
      params: { direction_id: did, page: 1, page_size: 200 },
    }),
    adminApi.get(`/admin/activities/${auth.currentActivityId}/students`, {
      params: { page: 1, page_size: 200 },
    }),
  ])
  candidateMentors.value = mRes.data.items.filter((m: any) => m.is_participating)
  candidateStudents.value = sRes.data.items
    .map((s: any) => {
      const t = (s.tasks || []).find((x: any) => x.direction_id === did && x.required_count > 0)
      return t ? { ...s, dir_req: t.required_count } : null
    })
    .filter(Boolean)
}

async function openAdd() {
  const civilDir = directions.value.find((d) => d.name.includes('土木')) || directions.value[0]
  form.direction_id = civilDir?.id || 0
  form.remark = ''
  dialog.value = true
  if (form.direction_id) {
    await onDirectionChange(form.direction_id)
  }
}

async function submitAdd() {
  if (!form.mentor_id || !form.student_id) {
    ElMessage.warning('请选择导师与指定学生')
    return
  }
  saving.value = true
  try {
    await adminApi.post(`/admin/activities/${auth.currentActivityId}/pre-assignments`, {
      mentor_id: form.mentor_id,
      student_id: form.student_id,
      remark: form.remark,
    })
    ElMessage.success('已写入先行定向备案并同步签池指纹')
    dialog.value = false
    await loadData()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  } finally {
    saving.value = false
  }
}

async function removeItem(row: any) {
  await ElMessageBox.confirm(
    `确认撤销「${row.student_name}」与导师「${row.mentor_name}」的先行定向备案吗？若已生成签池将自动重新计算。`,
    '撤销定向备案',
    { type: 'warning' }
  )
  try {
    await adminApi.delete(`/admin/pre-assignments/${row.id}`)
    ElMessage.success('已撤销并同步签池')
    await loadData()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

onMounted(loadData)
</script>
