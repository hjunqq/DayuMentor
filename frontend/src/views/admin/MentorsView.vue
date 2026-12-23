<template>
  <div>
    <div class="page-header">
      <div>
        <h1 class="page-title">导师管理</h1>
        <div class="page-subtitle">支持直接导入学院原始多工作表 Excel（自动识别水文/水电/港航/通信/智能/土木/力学/环境）及标准模板，导入前自动预览校验</div>
      </div>
      <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
        <el-checkbox v-model="anonymizeOnImport" size="small" border>测试脱敏（假名）</el-checkbox>
        <el-button @click="downloadTpl">下载导师模板</el-button>
        <el-upload :show-file-list="false" accept=".xlsx,.xls" :http-request="uploadRaw">
          <el-button type="primary" plain>导入原始 Excel</el-button>
        </el-upload>
        <el-upload :show-file-list="false" accept=".xlsx,.xls" :http-request="uploadTemplate">
          <el-button>导入标准模板</el-button>
        </el-upload>
        <el-button type="primary" @click="openAdd">新增导师</el-button>
      </div>
    </div>

    <el-card>
      <div class="toolbar">
        <el-select v-model="filters.direction_id" clearable placeholder="全部方向" style="width:140px;" @change="loadData">
          <el-option v-for="d in directions" :key="d.id" :label="d.name" :value="d.id" />
        </el-select>
        <el-select v-model="filters.draw_status" clearable placeholder="全部被抽状态" style="width:150px;" @change="loadData">
          <el-option label="已被抽到" value="DRAWN" />
          <el-option label="尚未被抽到" value="UNTOUCHED" />
          <el-option label="有余签待抽" value="PARTIAL" />
          <el-option label="名额已满" value="FULL" />
        </el-select>
        <el-input v-model="filters.keyword" placeholder="搜索编号 / 姓名 / 学院 / 职称" clearable style="width:240px;" @keyup.enter="loadData" @clear="loadData" />
        <el-button type="primary" @click="loadData">查询</el-button>
        <el-button style="margin-left:auto;" @click="$router.push('/admin/live-mentors')">进入实时动态墙</el-button>
      </div>

      <el-table :data="items" border stripe size="small">
        <el-table-column prop="mentor_code" label="唯一编号" width="120" />
        <el-table-column label="姓名" width="150">
          <template #default="{ row }">
            <span>{{ row.name }}</span>
            <span v-if="row.is_simulated" class="sim-badge" style="margin-left:4px;">模拟</span>
          </template>
        </el-table-column>
        <el-table-column prop="direction_name" label="导师方向" width="100" align="center" />
        <el-table-column prop="college" label="所属学院" min-width="120" />
        <el-table-column prop="title" label="职称" width="96" />
        <el-table-column label="分组" width="68" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.sub_group" size="small" effect="plain">{{ row.sub_group }}组</el-tag>
            <span v-else style="color:var(--text-muted)">—</span>
          </template>
        </el-table-column>
        <el-table-column label="指导上下限" width="110" align="center">
          <template #default="{ row }">
            <span class="tabular-nums">{{ row.min_students }} ~ {{ row.max_students }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="weight" label="权重" width="75" align="center" />
        <el-table-column prop="allocated_tickets" label="签池获签" width="80" align="center" />
        <el-table-column prop="drawn_count" label="已分配" width="70" align="center" />
        <el-table-column label="被抽状态" width="128" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.draw_status === 'FULL'" size="small" type="warning">已抽满 {{ row.drawn_count }}/{{ row.drawn_count + row.remaining_tickets }}</el-tag>
            <el-tag v-else-if="row.draw_status === 'PARTIAL'" size="small" type="primary">已被抽到 {{ row.drawn_count }}/{{ row.drawn_count + row.remaining_tickets }}</el-tag>
            <el-tag v-else size="small" type="info">未抽到</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="参与" width="75" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="row.is_participating ? 'success' : 'info'">{{ row.is_participating ? '是' : '否' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button size="small" link type="primary" @click="viewStudents(row)">已分学生</el-button>
            <el-button size="small" link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button size="small" link type="danger" @click="removeMentor(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div style="margin-top:14px; display:flex; justify-content:flex-end;">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[20, 50, 100]"
          layout="total, sizes, prev, pager, next"
          @current-change="loadData"
          @size-change="loadData"
        />
      </div>
    </el-card>

    <!-- 新增/编辑导师 -->
    <el-dialog v-model="dialog" :title="editingId ? '编辑导师' : '新增导师'" width="460px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="导师方向">
          <el-select v-model="form.direction_id" style="width:100%;">
            <el-option v-for="d in directions" :key="d.id" :label="d.name" :value="d.id" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="!editingId" label="唯一编号"><el-input v-model="form.mentor_code" placeholder="如 TM-001" /></el-form-item>
        <el-form-item label="姓名"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="所属学院"><el-input v-model="form.college" /></el-form-item>
        <el-form-item label="职称"><el-input v-model="form.title" /></el-form-item>
        <el-form-item label="专业分组"><el-input v-model="form.sub_group" placeholder="如 1 / 2 / 3（留空表示不分组）" /></el-form-item>
        <el-form-item label="最低人数"><el-input-number v-model="form.min_students" :min="0" :max="50" /></el-form-item>
        <el-form-item label="最高人数"><el-input-number v-model="form.max_students" :min="0" :max="50" /></el-form-item>
        <el-form-item label="抽签权重">
          <el-input-number v-model="form.weight" :min="0.1" :max="100" :step="0.5" :precision="2" />
          <div style="font-size:11px; color:var(--text-muted);">仅影响额外名额生成概率，学生抽签不重复加权</div>
        </el-form-item>
        <el-form-item label="参与活动"><el-switch v-model="form.is_participating" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog = false">取消</el-button>
        <el-button type="primary" @click="saveMentor">保存</el-button>
      </template>
    </el-dialog>

    <!-- 导师 Excel 导入预览确认弹窗 -->
    <el-dialog v-model="previewDialog" title="导师名单导入预览与校验" width="780px">
      <div v-if="previewData">
        <el-alert
          :title="`预计新增 ${previewData.created} 条，更新 ${previewData.updated} 条${previewData.duplicate_in_file ? `，文件内检测到重复 ${previewData.duplicate_in_file} 条` : ''}${anonymizeOnImport ? '（已开启假名脱敏）' : ''}`"
          :type="previewData.errors?.length ? 'warning' : 'success'"
          show-icon
          :closable="false"
          style="margin-bottom:12px;"
        />
        <div v-if="previewData.directions && Object.keys(previewData.directions).length" style="margin-bottom:10px; font-size:12.5px;">
          识别方向：
          <el-tag v-for="(cnt, dname) in previewData.directions" :key="dname" size="small" style="margin-right:6px;">
            {{ dname }} {{ cnt }} 人
          </el-tag>
        </div>
        <div v-if="previewData.errors?.length" style="margin-bottom:12px; padding:8px 12px; background:#fef2f2; border:1px solid #fecaca; border-radius:6px; font-size:12px; color:#991b1b; max-height:110px; overflow:auto;">
          <div v-for="(e, i) in previewData.errors" :key="i">{{ e }}</div>
        </div>
        <el-table :data="previewData.preview_rows || []" border stripe size="small" max-height="280">
          <el-table-column prop="action" label="动作" width="60" align="center" />
          <el-table-column prop="mentor_code" label="唯一编号" width="110" />
          <el-table-column prop="direction_name" label="方向" width="85" />
          <el-table-column prop="name" label="姓名" width="110" />
          <el-table-column prop="college" label="学院" min-width="110" />
          <el-table-column prop="title" label="职称" width="85" />
          <el-table-column prop="sub_group" label="分组" width="65" align="center" />
          <el-table-column prop="quota" label="上下限" width="75" align="center" />
        </el-table>
      </div>
      <template #footer>
        <el-button @click="previewDialog = false">取消</el-button>
        <el-button type="primary" :loading="importingConfirm" @click="confirmImport">确认正式导入</el-button>
      </template>
    </el-dialog>

    <!-- 已分配学生抽屉 -->
    <el-dialog v-model="stuDialog" :title="`导师「${activeMentorName}」已分配学生`" width="520px">
      <el-table :data="assignedStudents" border stripe size="small">
        <el-table-column prop="student_no" label="学号" width="120" />
        <el-table-column prop="name" label="姓名" width="140" />
        <el-table-column prop="major_name" label="专业" />
        <el-table-column label="来源" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.source === 'PRE_ASSIGNED'" size="small" type="warning">定向备案</el-tag>
            <el-tag v-else-if="row.source === 'ADMIN_MAKEUP'" size="small" type="info">管理员补抽</el-tag>
            <el-tag v-else size="small" type="success">学生在线</el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { adminApi, extractErrorMessage, triggerBlobDownload } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const directions = ref<any[]>([])
const items = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const filters = reactive({ direction_id: undefined as number | undefined, draw_status: '', keyword: '' })
const anonymizeOnImport = ref(
  Boolean(auth.activities.find((a) => a.id === auth.currentActivityId)?.is_demo)
)

const dialog = ref(false)
const editingId = ref<number | null>(null)
const form = reactive({
  direction_id: 0, mentor_code: '', name: '', college: '', title: '', sub_group: '',
  min_students: 1, max_students: 2, weight: 1, is_participating: true, is_simulated: false,
})

const stuDialog = ref(false)
const activeMentorName = ref('')
const assignedStudents = ref<any[]>([])

const previewDialog = ref(false)
const previewData = ref<any>(null)
const pendingFile = ref<File | null>(null)
const pendingMode = ref<'raw' | 'template'>('raw')
const importingConfirm = ref(false)

async function loadData() {
  if (!auth.currentActivityId) return
  const [dRes, mRes] = await Promise.all([
    adminApi.get(`/admin/activities/${auth.currentActivityId}/directions`),
    adminApi.get(`/admin/activities/${auth.currentActivityId}/mentors`, {
      params: { ...filters, page: page.value, page_size: pageSize.value },
    }),
  ])
  directions.value = dRes.data
  items.value = mRes.data.items
  total.value = mRes.data.total
}

function openAdd() {
  editingId.value = null
  Object.assign(form, {
    direction_id: directions.value[0]?.id || 0, mentor_code: '', name: '', college: '', title: '', sub_group: '',
    min_students: 1, max_students: 1, weight: 1, is_participating: true, is_simulated: false,
  })
  dialog.value = true
}

function openEdit(row: any) {
  editingId.value = row.id
  Object.assign(form, { ...row })
  dialog.value = true
}

async function saveMentor() {
  try {
    if (editingId.value) {
      await adminApi.put(`/admin/mentors/${editingId.value}`, form)
    } else {
      await adminApi.post(`/admin/activities/${auth.currentActivityId}/mentors`, form)
    }
    ElMessage.success('保存成功')
    dialog.value = false
    await loadData()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

async function removeMentor(row: any) {
  await ElMessageBox.confirm(`确认删除导师「${row.name} (${row.mentor_code})」吗？`, '确认', { type: 'warning' })
  try {
    await adminApi.delete(`/admin/mentors/${row.id}`)
    ElMessage.success('已删除')
    await loadData()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

async function viewStudents(row: any) {
  const { data } = await adminApi.get(`/admin/mentors/${row.id}/students`)
  activeMentorName.value = data.mentor_name
  assignedStudents.value = data.students
  stuDialog.value = true
}

async function downloadTpl() {
  const res = await adminApi.get('/admin/templates/mentors', { responseType: 'blob' })
  triggerBlobDownload(res.data, '导师名单导入模板.xlsx')
}

async function runPreview(file: File, mode: 'raw' | 'template') {
  const fd = new FormData()
  fd.append('file', file)
  const endpoint = mode === 'raw' ? 'import-raw' : 'import-template'
  try {
    const { data } = await adminApi.post(`/admin/activities/${auth.currentActivityId}/mentors/${endpoint}`, fd, {
      params: { anonymize_names: anonymizeOnImport.value, is_simulated: anonymizeOnImport.value, dry_run: true },
    })
    pendingFile.value = file
    pendingMode.value = mode
    previewData.value = data
    previewDialog.value = true
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

async function uploadRaw(opts: any) {
  await runPreview(opts.file, 'raw')
}

async function uploadTemplate(opts: any) {
  await runPreview(opts.file, 'template')
}

async function confirmImport() {
  if (!pendingFile.value) return
  importingConfirm.value = true
  const fd = new FormData()
  fd.append('file', pendingFile.value)
  const endpoint = pendingMode.value === 'raw' ? 'import-raw' : 'import-template'
  try {
    const { data } = await adminApi.post(`/admin/activities/${auth.currentActivityId}/mentors/${endpoint}`, fd, {
      params: { anonymize_names: anonymizeOnImport.value, is_simulated: anonymizeOnImport.value, dry_run: false },
    })
    ElMessage.success(`导入完成：新增 ${data.created}，更新 ${data.updated}${anonymizeOnImport.value ? '（已自动脱敏为假名）' : ''}`)
    previewDialog.value = false
    pendingFile.value = null
    await loadData()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  } finally {
    importingConfirm.value = false
  }
}

onMounted(loadData)
</script>
