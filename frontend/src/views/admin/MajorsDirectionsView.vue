<template>
  <div>
    <div class="page-header">
      <div>
        <h1 class="page-title">专业与方向管理</h1>
        <div class="page-subtitle">配置专业、导师方向、各方向默认抽签次数及土木工程等多抽名额分配与锁定</div>
      </div>
      <div style="display:flex; gap:8px;">
        <el-button @click="dirDialog = true">新增方向</el-button>
        <el-button type="primary" @click="majorDialog = true">新增专业</el-button>
      </div>
    </div>

    <el-card style="margin-bottom:16px;">
      <template #header><span style="font-weight:600; color:var(--hhu-navy);">导师方向列表</span></template>
      <el-table :data="directions" border stripe size="small">
        <el-table-column prop="code" label="编码" width="100" align="center" />
        <el-table-column prop="name" label="方向名称" width="140" />
        <el-table-column prop="sheet_aliases" label="Excel 工作表识别别名" min-width="220" />
        <el-table-column prop="mentor_count" label="参与导师" width="90" align="center" />
        <el-table-column label="分组互斥" width="105" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="row.enforce_group_mutex ? 'warning' : 'info'">
              {{ row.enforce_group_mutex ? '跨组互斥' : '不限' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="签池状态" width="110" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="row.pool_generated ? 'success' : 'info'">
              {{ row.pool_generated ? '已生成' : '待生成' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="130" align="center">
          <template #default="{ row }">
            <el-button size="small" link type="primary" :disabled="isActivityLocked" @click="openEditDirection(row)">编辑</el-button>
            <el-button size="small" link type="danger" :disabled="isActivityLocked" @click="removeDirection(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-card>
      <template #header><span style="font-weight:600; color:var(--hhu-navy);">专业与抽签方向配置</span></template>
      <el-table :data="majors" border stripe size="small">
        <el-table-column prop="code" label="编码" width="90" align="center" />
        <el-table-column label="专业名称" min-width="210">
          <template #default="{ row }">
            <strong>{{ row.name }}</strong>
            <div style="font-size:12px; color:var(--text-muted);">{{ row.full_name }}</div>
          </template>
        </el-table-column>
        <el-table-column prop="student_count" label="学生数" width="85" align="center" />
        <el-table-column label="对应方向与默认抽签次数" min-width="260">
          <template #default="{ row }">
            <el-tag
              v-for="d in row.directions"
              :key="d.direction_id"
              size="small"
              effect="plain"
              style="margin-right:6px; margin-bottom:4px;"
            >
              {{ d.direction_name }}：{{ d.default_draw_count }}次
            </el-tag>
            <span v-if="!row.directions.length" style="color:var(--text-muted)">未配置</span>
          </template>
        </el-table-column>
        <el-table-column label="多抽名额配置（如土木2人多抽1次）" min-width="250">
          <template #default="{ row }">
            <template v-if="row.extra_quota_count > 0">
              <div>
                {{ row.extra_quota_count }}人多抽{{ row.extra_draw_per_student || 1 }}次（{{ row.extra_quota_mode === 'RANDOM' ? '随机' : '指定' }}）
                <el-tag size="small" :type="row.extra_quota_locked ? 'success' : 'warning'">
                  {{ row.extra_quota_locked ? '已锁定' : '未锁定' }}
                </el-tag>
              </div>
              <div style="font-size:11px; color:var(--text-muted); margin-top:2px;">
                {{ row.extra_students.map((s: any) => `${s.name}(${s.student_no})`).join('、') || '尚未抽取' }}
              </div>
            </template>
            <span v-else style="color:var(--text-muted)">无</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button size="small" link type="primary" :disabled="isActivityLocked" @click="openConfigDirs(row)">配置方向</el-button>
            <el-button size="small" link type="primary" :disabled="isActivityLocked || row.extra_quota_locked" @click="openExtraDialog(row)">多抽设置</el-button>
            <el-button
              v-if="row.extra_quota_count > 0"
              size="small"
              link
              :disabled="isActivityLocked"
              :type="row.extra_quota_locked ? 'warning' : 'success'"
              @click="toggleLock(row)"
            >
              {{ row.extra_quota_locked ? '解锁' : '锁定' }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 新增/编辑方向 -->
    <el-dialog v-model="dirDialog" :title="editingDirId ? '编辑导师方向' : '新增导师方向'" width="440px">
      <el-form :model="dirForm" label-width="110px">
        <el-form-item v-if="!editingDirId" label="方向编码"><el-input v-model="dirForm.code" placeholder="如 HJ" /></el-form-item>
        <el-form-item label="方向名称"><el-input v-model="dirForm.name" placeholder="如 环境" /></el-form-item>
        <el-form-item label="工作表别名"><el-input v-model="dirForm.sheet_aliases" placeholder="逗号分隔，如 环境,环境院" /></el-form-item>
        <el-form-item label="跨组互斥"><el-switch v-model="dirForm.enforce_group_mutex" active-text="同生不同专业分组" /></el-form-item>
        <el-form-item label="排序"><el-input-number v-model="dirForm.sort_order" :min="0" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dirDialog = false">取消</el-button>
        <el-button type="primary" @click="saveDirection">保存</el-button>
      </template>
    </el-dialog>

    <!-- 新增专业 -->
    <el-dialog v-model="majorDialog" title="新增专业" width="420px">
      <el-form :model="majorForm" label-width="100px">
        <el-form-item label="专业编码"><el-input v-model="majorForm.code" placeholder="如 HJ" /></el-form-item>
        <el-form-item label="专业简称"><el-input v-model="majorForm.name" placeholder="如 环境工程" /></el-form-item>
        <el-form-item label="专业全称"><el-input v-model="majorForm.full_name" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="majorDialog = false">取消</el-button>
        <el-button type="primary" @click="saveMajor">保存</el-button>
      </template>
    </el-dialog>

    <!-- 配置专业方向 -->
    <el-dialog v-model="cfgDialog" title="配置专业对应导师方向" width="520px">
      <div v-for="(item, idx) in cfgItems" :key="idx" style="display:flex; gap:10px; margin-bottom:10px; align-items:center;">
        <el-select v-model="item.direction_id" placeholder="选择方向" style="flex:1;">
          <el-option v-for="d in directions" :key="d.id" :label="d.name" :value="d.id" />
        </el-select>
        <span>默认抽</span>
        <el-input-number v-model="item.default_draw_count" :min="1" :max="10" style="width:110px;" />
        <span>次</span>
        <el-button type="danger" link @click="cfgItems.splice(idx, 1)">移除</el-button>
      </div>
      <el-button size="small" @click="cfgItems.push({ direction_id: directions[0]?.id, default_draw_count: 1 })">添加方向</el-button>
      <template #footer>
        <el-button @click="cfgDialog = false">取消</el-button>
        <el-button type="primary" @click="saveConfigDirs">保存配置</el-button>
      </template>
    </el-dialog>

    <!-- 多抽学生名单配置 -->
    <el-dialog v-model="extraDialog" title="配置额外抽签资格学生名单" width="520px">
      <el-alert
        title="仅允许配置获得额外抽签次数的学生资格，不允许指定具体导师；正式活动发布后结果将自动锁定，不可重新随机或修改。"
        type="info"
        :closable="false"
        style="margin-bottom:14px;"
      />
      <el-form :model="extraForm" label-width="126px">
        <el-form-item label="目标方向">
          <el-select v-model="extraForm.direction_id" style="width:100%;">
            <el-option v-for="d in activeMajorDirs" :key="d.direction_id" :label="d.direction_name" :value="d.direction_id" />
          </el-select>
        </el-form-item>
        <el-form-item label="额外抽签人数">
          <el-input-number v-model="extraForm.extra_count" :min="0" :max="majorStudents.length || 50" />
        </el-form-item>
        <el-form-item label="每人额外增加次数">
          <el-input-number v-model="extraForm.extra_draw_per_student" :min="1" :max="5" />
        </el-form-item>
        <el-form-item label="产生方式">
          <el-radio-group v-model="extraForm.mode">
            <el-radio value="RANDOM">系统等概率随机产生（默认）</el-radio>
            <el-radio value="MANUAL">管理员指定</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="extraForm.mode === 'MANUAL'" label="选择指定学生">
          <el-select v-model="extraForm.manual_student_ids" multiple filterable :multiple-limit="extraForm.extra_count" style="width:100%;">
            <el-option v-for="s in majorStudents" :key="s.id" :label="`${s.name} (${s.student_no})`" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="activeExtraStudents.length" label="当前已获资格名单">
          <div style="font-size:12px; color:var(--text-secondary);">
            {{ activeExtraStudents.map((s: any) => `${s.name}(${s.student_no})`).join('、') }}
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="extraDialog = false">取消</el-button>
        <el-button type="primary" @click="submitExtraQuota">执行并持久化保存</el-button>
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
const isActivityLocked = computed(() => {
  const act = auth.activities.find((a) => a.id === auth.currentActivityId)
  return !!act && ['ACTIVE', 'PAUSED', 'ENDED', 'ARCHIVED'].includes(act.status)
})
const directions = ref<any[]>([])
const majors = ref<any[]>([])

const dirDialog = ref(false)
const editingDirId = ref<number | null>(null)
const dirForm = reactive({ code: '', name: '', sheet_aliases: '', sort_order: 10, enforce_group_mutex: false })

const majorDialog = ref(false)
const majorForm = reactive({ code: '', name: '', full_name: '' })

const cfgDialog = ref(false)
const activeMajorId = ref<number>(0)
const cfgItems = ref<any[]>([])

const extraDialog = ref(false)
const activeMajorDirs = ref<any[]>([])
const activeExtraStudents = ref<any[]>([])
const majorStudents = ref<any[]>([])
const extraForm = reactive({
  direction_id: 0,
  extra_count: 2,
  extra_draw_per_student: 1,
  mode: 'RANDOM',
  manual_student_ids: [] as number[],
})

async function loadAll() {
  if (!auth.currentActivityId) return
  const [dRes, mRes] = await Promise.all([
    adminApi.get(`/admin/activities/${auth.currentActivityId}/directions`),
    adminApi.get(`/admin/activities/${auth.currentActivityId}/majors`),
  ])
  directions.value = dRes.data
  majors.value = mRes.data
}

function openEditDirection(row: any) {
  editingDirId.value = row.id
  Object.assign(dirForm, {
    code: row.code,
    name: row.name,
    sheet_aliases: row.sheet_aliases || '',
    sort_order: row.sort_order ?? 10,
    enforce_group_mutex: !!row.enforce_group_mutex,
  })
  dirDialog.value = true
}

async function saveDirection() {
  try {
    if (editingDirId.value) {
      await adminApi.put(`/admin/directions/${editingDirId.value}`, {
        name: dirForm.name,
        sheet_aliases: dirForm.sheet_aliases,
        sort_order: dirForm.sort_order,
        enforce_group_mutex: dirForm.enforce_group_mutex,
      })
      ElMessage.success('方向已更新')
    } else {
      await adminApi.post(`/admin/activities/${auth.currentActivityId}/directions`, dirForm)
      ElMessage.success('方向已添加')
    }
    editingDirId.value = null
    dirDialog.value = false
    await loadAll()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

async function removeDirection(row: any) {
  await ElMessageBox.confirm(`确定删除方向「${row.name}」吗？`, '确认', { type: 'warning' })
  try {
    await adminApi.delete(`/admin/directions/${row.id}`)
    ElMessage.success('已删除')
    await loadAll()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

async function saveMajor() {
  try {
    await adminApi.post(`/admin/activities/${auth.currentActivityId}/majors`, majorForm)
    ElMessage.success('专业已添加')
    majorDialog.value = false
    await loadAll()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

function openConfigDirs(row: any) {
  activeMajorId.value = row.id
  cfgItems.value = row.directions.map((d: any) => ({ direction_id: d.direction_id, default_draw_count: d.default_draw_count }))
  cfgDialog.value = true
}

async function saveConfigDirs() {
  try {
    await adminApi.put(`/admin/majors/${activeMajorId.value}/directions`, { items: cfgItems.value })
    ElMessage.success('配置已保存')
    cfgDialog.value = false
    await loadAll()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

async function openExtraDialog(row: any) {
  activeMajorId.value = row.id
  activeMajorDirs.value = row.directions
  activeExtraStudents.value = row.extra_students || []
  extraForm.direction_id = row.extra_quota_direction_id || row.directions[0]?.direction_id || 0
  extraForm.extra_count = row.extra_quota_count || 2
  extraForm.extra_draw_per_student = row.extra_draw_per_student || 1
  extraForm.mode = row.extra_quota_mode || 'RANDOM'
  extraForm.manual_student_ids = (row.extra_students || []).map((s: any) => s.student_id)
  const { data } = await adminApi.get(`/admin/activities/${auth.currentActivityId}/students`, {
    params: { major_id: row.id, page_size: 200 },
  })
  majorStudents.value = data.items
  extraDialog.value = true
}

async function submitExtraQuota() {
  try {
    await adminApi.post(`/admin/majors/${activeMajorId.value}/assign-extra-quota`, extraForm)
    ElMessage.success('多抽名单已更新')
    extraDialog.value = false
    await loadAll()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

async function toggleLock(row: any) {
  const target = !row.extra_quota_locked
  try {
    await adminApi.post(`/admin/majors/${row.id}/lock-extra-quota`, { locked: target })
    ElMessage.success(target ? '已锁定' : '已解锁')
    await loadAll()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

onMounted(loadAll)
</script>
