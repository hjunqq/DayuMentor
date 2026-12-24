<template>
  <div>
    <div class="page-header">
      <div>
        <h1 class="page-title">结果管理与规范导出</h1>
        <div class="page-subtitle">支持按学生、按导师、按专业方向统计三种视图，以及 6 类学术公文级排版 Excel 报表导出</div>
      </div>
    </div>

    <!-- 导出按钮条 -->
    <el-card style="margin-bottom:16px;">
      <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
        <span style="font-size:13px; color:var(--text-secondary); margin-right:6px;">Excel 报表导出：</span>
        <el-button size="small" type="primary" plain @click="dl('students-summary', '学生导师分配总表.xlsx')">学生导师分配总表</el-button>
        <el-button size="small" type="primary" plain @click="dl('by-major', '各专业导师分配表.xlsx')">各专业导师分配表</el-button>
        <el-button size="small" type="primary" plain @click="dl('mentor-students', '导师指导学生名单.xlsx')">导师指导学生名单</el-button>
        <el-button size="small" type="primary" plain @click="dl('mentor-workload', '导师工作量统计表.xlsx')">导师工作量统计表</el-button>
        <el-button size="small" @click="dl('incomplete-students', '未完成抽签学生名单.xlsx')">未完成抽签学生名单</el-button>
        <el-button size="small" @click="dl('draw-records', '抽签记录明细表.xlsx')">抽签记录明细</el-button>
      </div>
    </el-card>

    <el-card>
      <el-tabs v-model="activeTab" @tab-change="onTabChange">
        <el-tab-pane label="按学生查看" name="student">
          <div class="toolbar">
            <el-input v-model="stuKw" placeholder="搜索学号 / 姓名" clearable style="width:220px;" @keyup.enter="loadStudents" @clear="loadStudents" />
            <el-button type="primary" @click="loadStudents">查询</el-button>
          </div>
          <el-table :data="stuRows" border stripe size="small">
            <el-table-column prop="student_no" label="学号" width="120" />
            <el-table-column prop="name" label="姓名" width="140" />
            <el-table-column prop="major_name" label="专业" width="110" />
            <el-table-column label="进度" width="85" align="center">
              <template #default="{ row }">{{ row.completed_count }}/{{ row.required_count }}</template>
            </el-table-column>
            <el-table-column label="已分配导师" min-width="340">
              <template #default="{ row }">
                <el-tag
                  v-for="(m, idx) in row.mentors"
                  :key="idx"
                  size="small"
                  :type="m.source === 'PRE_ASSIGNED' ? 'warning' : 'primary'"
                  style="margin-right:6px; margin-bottom:2px;"
                >
                  [{{ m.direction_name }}] {{ m.mentor_name }}（{{ m.title }}<template v-if="m.mentor_email"> · {{ m.mentor_email }}</template>）{{ m.source === 'PRE_ASSIGNED' ? '·备案' : '' }}
                </el-tag>
                <span v-if="!row.mentors.length" style="color:var(--text-muted)">尚未抽签</span>
              </template>
            </el-table-column>
          </el-table>
          <div style="margin-top:12px; display:flex; justify-content:flex-end;">
            <el-pagination v-model:current-page="stuPage" :page-size="20" :total="stuTotal" layout="total, prev, pager, next" @current-change="loadStudents" />
          </div>
        </el-tab-pane>

        <el-tab-pane label="按导师查看" name="mentor">
          <div class="toolbar">
            <el-input v-model="menKw" placeholder="搜索导师编号 / 姓名 / 学院" clearable style="width:240px;" @keyup.enter="loadMentors" @clear="loadMentors" />
            <el-button type="primary" @click="loadMentors">查询</el-button>
          </div>
          <el-table :data="menRows" border stripe size="small">
            <el-table-column prop="mentor_code" label="编号" width="115" />
            <el-table-column prop="name" label="导师姓名" width="140" />
            <el-table-column prop="direction_name" label="方向" width="95" align="center" />
            <el-table-column prop="college" label="学院" width="100" />
            <el-table-column prop="email" label="导师邮箱" min-width="160">
              <template #default="{ row }">
                <span v-if="row.email" style="font-size:12px;">{{ row.email }}</span>
                <span v-else style="color:var(--text-muted); font-size:12px;">待录入</span>
              </template>
            </el-table-column>
            <el-table-column label="上限 / 实配" width="110" align="center">
              <template #default="{ row }">{{ row.min_students }}~{{ row.max_students }} / <strong>{{ row.drawn_count }}</strong></template>
            </el-table-column>
            <el-table-column label="指导学生名单" min-width="300">
              <template #default="{ row }">
                <span v-if="row.students.length">
                  {{ row.students.map((s: any) => `${s.student_name}(${s.student_no}${s.phone ? '/' + s.phone : ''})${s.source === 'PRE_ASSIGNED' ? '[备案]' : ''}`).join('、') }}
                </span>
                <span v-else style="color:var(--text-muted)">暂无</span>
              </template>
            </el-table-column>
          </el-table>
          <div style="margin-top:12px; display:flex; justify-content:flex-end;">
            <el-pagination v-model:current-page="menPage" :page-size="20" :total="menTotal" layout="total, prev, pager, next" @current-change="loadMentors" />
          </div>
        </el-tab-pane>

        <el-tab-pane label="按方向统计分布" name="stats">
          <div v-if="stats">
            <el-alert
              :title="`已建立师生指导关系总数：${stats.total_relations} 组  |  参与导师：${stats.total_mentors} 位  |  全局人数分布：${Object.entries(stats.global_distribution).map(([k,v]) => `指导${k}人:${v}位`).join('，')}`"
              type="info"
              :closable="false"
              style="margin-bottom:14px;"
            />
            <el-table :data="stats.directions" border stripe size="small">
              <el-table-column prop="direction_name" label="方向" width="120" />
              <el-table-column prop="mentor_count" label="导师人数" width="90" align="center" />
              <el-table-column prop="base_tickets" label="保底签" width="85" align="center" />
              <el-table-column prop="extra_tickets" label="额外签" width="85" align="center" />
              <el-table-column prop="drawn_count" label="已分配" width="85" align="center" />
              <el-table-column prop="remaining_tickets" label="剩余签" width="85" align="center" />
              <el-table-column label="实际人数分布">
                <template #default="{ row }">
                  <el-tag v-for="(v, k) in row.distribution" :key="k" size="small" style="margin-right:8px;">
                    指导 {{ k }} 人：{{ v }} 位
                  </el-tag>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { adminApi, extractErrorMessage, triggerBlobDownload } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const activeTab = ref('student')

const stuKw = ref('')
const stuPage = ref(1)
const stuTotal = ref(0)
const stuRows = ref<any[]>([])

const menKw = ref('')
const menPage = ref(1)
const menTotal = ref(0)
const menRows = ref<any[]>([])

const stats = ref<any>(null)

async function loadStudents() {
  if (!auth.currentActivityId) return
  const { data } = await adminApi.get(`/admin/activities/${auth.currentActivityId}/results/by-student`, {
    params: { keyword: stuKw.value, page: stuPage.value, page_size: 20 },
  })
  stuRows.value = data.items
  stuTotal.value = data.total
}

async function loadMentors() {
  if (!auth.currentActivityId) return
  const { data } = await adminApi.get(`/admin/activities/${auth.currentActivityId}/results/by-mentor`, {
    params: { keyword: menKw.value, page: menPage.value, page_size: 20 },
  })
  menRows.value = data.items
  menTotal.value = data.total
}

async function loadStats() {
  if (!auth.currentActivityId) return
  const { data } = await adminApi.get(`/admin/activities/${auth.currentActivityId}/results/statistics`)
  stats.value = data
}

function onTabChange(tab: any) {
  if (tab === 'student') loadStudents()
  if (tab === 'mentor') loadMentors()
  if (tab === 'stats') loadStats()
}

async function dl(type: string, filename: string) {
  try {
    const res = await adminApi.get(`/admin/activities/${auth.currentActivityId}/exports/${type}`, { responseType: 'blob' })
    triggerBlobDownload(res.data, filename)
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

onMounted(loadStudents)
</script>
