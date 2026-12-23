<template>
  <div>
    <div class="page-header">
      <div>
        <h1 class="page-title">学生管理</h1>
        <div class="page-subtitle">支持直接导入教务 .xls/.xlsx 学生名单（自动匹配班级所属专业并提取手机号后四位作为登录码）、单独覆盖抽签次数及进度查询</div>
      </div>
      <div style="display:flex; gap:8px; flex-wrap:wrap;">
        <el-button @click="downloadTpl">下载导入模板</el-button>
        <el-upload :show-file-list="false" accept=".xlsx,.xls" :http-request="uploadStudents">
          <el-button>导入学生名单</el-button>
        </el-upload>
        <el-button @click="genCodes(false)">批量补全验证码</el-button>
        <el-button @click="exportCodes">导出凭证分发单</el-button>
        <el-button type="primary" @click="openAdd">新增学生</el-button>
      </div>
    </div>

    <el-card>
      <div class="toolbar">
        <el-select v-model="filters.major_id" clearable placeholder="全部专业" style="width:150px;" @change="loadData">
          <el-option v-for="m in majors" :key="m.id" :label="m.name" :value="m.id" />
        </el-select>
        <el-select v-model="filters.status_filter" clearable placeholder="全部状态" style="width:140px;" @change="loadData">
          <el-option label="已完成" value="COMPLETED" />
          <el-option label="部分完成" value="PARTIAL" />
          <el-option label="未开始" value="NOT_STARTED" />
        </el-select>
        <el-input v-model="filters.keyword" placeholder="搜索学号 / 姓名 / 班级" clearable style="width:230px;" @keyup.enter="loadData" @clear="loadData" />
        <el-button type="primary" @click="loadData">查询</el-button>
        <el-button style="margin-left:auto;" @click="exportIncomplete">导出未完成名单</el-button>
      </div>

      <el-table :data="items" border stripe size="small">
        <el-table-column prop="student_no" label="学号" width="120" />
        <el-table-column label="姓名" width="150">
          <template #default="{ row }">
            <span>{{ row.name }}</span>
            <span v-if="row.is_simulated" class="sim-badge" style="margin-left:4px;">模拟</span>
          </template>
        </el-table-column>
        <el-table-column prop="major_name" label="专业" width="110" />
        <el-table-column prop="class_name" label="班级" width="130" />
        <el-table-column label="各方向任务进度" min-width="230">
          <template #default="{ row }">
            <el-tag
              v-for="t in row.tasks"
              :key="t.direction_id"
              size="small"
              :type="t.completed_count >= t.required_count ? 'success' : (t.completed_count > 0 ? 'warning' : 'info')"
              style="margin-right:6px; margin-bottom:2px;"
            >
              {{ t.direction_name }} {{ t.completed_count }}/{{ t.required_count }}
              <span v-if="t.override_type !== 'DEFAULT'">*</span>
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="row.status === 'COMPLETED' ? 'success' : (row.status === 'PARTIAL' ? 'warning' : 'info')">
              {{ row.status === 'COMPLETED' ? '已完成' : (row.status === 'PARTIAL' ? '部分' : '未开始') }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button size="small" link type="primary" @click="openTaskOverride(row)">调整次数</el-button>
            <el-button size="small" link type="danger" @click="removeStudent(row)">删除</el-button>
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

    <!-- 新增学生 -->
    <el-dialog v-model="addDialog" title="新增学生" width="440px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="专业">
          <el-select v-model="form.major_id" style="width:100%;">
            <el-option v-for="m in majors" :key="m.id" :label="m.name" :value="m.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="学号"><el-input v-model="form.student_no" /></el-form-item>
        <el-form-item label="姓名"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="班级"><el-input v-model="form.class_name" /></el-form-item>
        <el-form-item label="模拟数据"><el-switch v-model="form.is_simulated" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="addDialog = false">取消</el-button>
        <el-button type="primary" @click="saveStudent">确定</el-button>
      </template>
    </el-dialog>

    <!-- 学生 Excel 导入预览确认弹窗 -->
    <el-dialog v-model="previewDialog" title="学生名单导入预览与校验" width="680px">
      <div v-if="previewData">
        <el-alert
          :title="`预计新增 ${previewData.created} 条，更新 ${previewData.updated} 条${previewData.duplicate_in_file ? `，文件内检测到重复 ${previewData.duplicate_in_file} 条` : ''}`"
          :type="previewData.errors?.length ? 'warning' : 'success'"
          show-icon
          :closable="false"
          style="margin-bottom:12px;"
        />
        <div v-if="previewData.majors && Object.keys(previewData.majors).length" style="margin-bottom:10px; font-size:12.5px;">
          专业分布：
          <el-tag v-for="(cnt, mname) in previewData.majors" :key="mname" size="small" style="margin-right:6px;">
            {{ mname }} {{ cnt }} 人
          </el-tag>
        </div>
        <div v-if="previewData.errors?.length" style="margin-bottom:12px; padding:8px 12px; background:#fef2f2; border:1px solid #fecaca; border-radius:6px; font-size:12px; color:#991b1b; max-height:110px; overflow:auto;">
          <div v-for="(e, i) in previewData.errors" :key="i">{{ e }}</div>
        </div>
        <el-table :data="previewData.preview_rows || []" border stripe size="small" max-height="260">
          <el-table-column prop="action" label="动作" width="60" align="center" />
          <el-table-column prop="student_no" label="学号" width="120" />
          <el-table-column prop="name" label="姓名" width="120" />
          <el-table-column prop="major_name" label="专业" width="120" />
          <el-table-column prop="class_name" label="班级" min-width="120" />
        </el-table>
      </div>
      <template #footer>
        <el-button @click="previewDialog = false">取消</el-button>
        <el-button type="primary" :loading="importingConfirm" @click="confirmUploadStudents">确认正式导入</el-button>
      </template>
    </el-dialog>

    <!-- 覆盖抽签次数 -->
    <el-dialog v-model="overrideDialog" title="覆盖学生方向抽签次数" width="420px">
      <div v-if="activeStudent" style="margin-bottom:12px; font-size:13px;">
        学生：<strong>{{ activeStudent.name }}</strong>（{{ activeStudent.student_no }}）
      </div>
      <div v-for="t in overrideTasks" :key="t.direction_id" style="display:flex; align-items:center; justify-content:space-between; margin-bottom:10px;">
        <span>{{ t.direction_name }}方向</span>
        <el-input-number v-model="t.required_count" :min="t.completed_count" :max="10" />
      </div>
      <template #footer>
        <el-button @click="overrideDialog = false">取消</el-button>
        <el-button type="primary" @click="saveOverride">保存覆盖</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { adminApi, extractErrorMessage, triggerBlobDownload } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const majors = ref<any[]>([])
const items = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const filters = reactive({ major_id: undefined as number | undefined, status_filter: '', keyword: '' })

const addDialog = ref(false)
const form = reactive({ major_id: undefined as number | undefined, student_no: '', name: '', class_name: '', is_simulated: false })

const overrideDialog = ref(false)
const activeStudent = ref<any>(null)
const overrideTasks = ref<any[]>([])

const previewDialog = ref(false)
const previewData = ref<any>(null)
const pendingFile = ref<File | null>(null)
const importingConfirm = ref(false)

async function loadData() {
  if (!auth.currentActivityId) return
  const [mRes, sRes] = await Promise.all([
    adminApi.get(`/admin/activities/${auth.currentActivityId}/majors`),
    adminApi.get(`/admin/activities/${auth.currentActivityId}/students`, {
      params: { ...filters, page: page.value, page_size: pageSize.value },
    }),
  ])
  majors.value = mRes.data
  items.value = sRes.data.items
  total.value = sRes.data.total
}

function openAdd() {
  form.major_id = majors.value[0]?.id
  form.student_no = ''
  form.name = ''
  form.class_name = ''
  form.is_simulated = false
  addDialog.value = true
}

async function saveStudent() {
  try {
    const { data } = await adminApi.post(`/admin/activities/${auth.currentActivityId}/students`, form)
    ElMessage.success(`新增成功，专属验证码：${data.access_code}`)
    addDialog.value = false
    await loadData()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

async function removeStudent(row: any) {
  await ElMessageBox.confirm(`确认删除学生「${row.name} (${row.student_no})」吗？`, '确认', { type: 'warning' })
  try {
    await adminApi.delete(`/admin/students/${row.id}`)
    ElMessage.success('已删除')
    await loadData()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

async function downloadTpl() {
  const res = await adminApi.get('/admin/templates/students', { responseType: 'blob' })
  triggerBlobDownload(res.data, '学生名单导入模板.xlsx')
}

async function uploadStudents(opts: any) {
  const fd = new FormData()
  fd.append('file', opts.file)
  try {
    const { data } = await adminApi.post(`/admin/activities/${auth.currentActivityId}/students/import`, fd, {
      params: { dry_run: true },
    })
    pendingFile.value = opts.file
    previewData.value = data
    previewDialog.value = true
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

async function confirmUploadStudents() {
  if (!pendingFile.value) return
  importingConfirm.value = true
  const fd = new FormData()
  fd.append('file', pendingFile.value)
  try {
    const { data } = await adminApi.post(`/admin/activities/${auth.currentActivityId}/students/import`, fd, {
      params: { dry_run: false },
    })
    ElMessage.success(`导入完成：新增 ${data.created}，更新 ${data.updated}${data.errors?.length ? `，错误 ${data.errors.length}` : ''}`)
    previewDialog.value = false
    pendingFile.value = null
    await loadData()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  } finally {
    importingConfirm.value = false
  }
}

async function genCodes(overwrite: boolean) {
  await ElMessageBox.confirm(overwrite ? '将重置所有学生验证码，确定继续？' : '将为尚未拥有验证码的学生批量生成 8 位专属验证码，确定继续？', '生成登录凭证')
  try {
    const { data } = await adminApi.post(`/admin/activities/${auth.currentActivityId}/students/generate-codes`, { overwrite })
    ElMessage.success(data.message)
    await loadData()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

async function exportCodes() {
  const res = await adminApi.get(`/admin/activities/${auth.currentActivityId}/students/export-codes`, { responseType: 'blob' })
  triggerBlobDownload(res.data, '学生登录凭证分发单.xlsx')
}

async function exportIncomplete() {
  const res = await adminApi.get(`/admin/activities/${auth.currentActivityId}/exports/incomplete-students`, { responseType: 'blob' })
  triggerBlobDownload(res.data, '未完成抽签学生名单.xlsx')
}

function openTaskOverride(row: any) {
  activeStudent.value = row
  overrideTasks.value = row.tasks.map((t: any) => ({ ...t }))
  overrideDialog.value = true
}

async function saveOverride() {
  try {
    for (const t of overrideTasks.value) {
      await adminApi.put(`/admin/students/${activeStudent.value.id}/tasks/${t.direction_id}`, { required_count: t.required_count })
    }
    ElMessage.success('已保存抽签次数覆盖')
    overrideDialog.value = false
    await loadData()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

onMounted(loadData)
</script>
