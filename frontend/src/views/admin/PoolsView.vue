<template>
  <div>
    <div class="page-header">
      <div>
        <h1 class="page-title">签池管理</h1>
        <div class="page-subtitle">各方向独立计算保底签与额外随机签（L ≤ T ≤ U），正式活动发布后签池自动锁定。不对学生端公开剩余明细。</div>
      </div>
      <div style="display:flex; gap:8px;">
        <el-button @click="loadData">刷新</el-button>
        <el-button type="primary" @click="generateAll">一键生成全部方向签池</el-button>
      </div>
    </div>

    <!-- 活动签池封存 SHA-256 指纹条 -->
    <el-alert
      v-if="activityHash"
      type="success"
      :closable="false"
      style="margin-bottom: 14px;"
    >
      <template #title>
        <span style="font-size:12.5px;">
          当前活动签池 SHA-256 承诺指纹：
          <code style="font-family:Consolas,monospace; margin-left:6px; user-select:all;">{{ activityHash }}</code>
        </span>
      </template>
    </el-alert>

    <el-card>
      <el-table :data="pools" border stripe size="small">
        <el-table-column prop="name" label="方向" min-width="92" />
        <el-table-column label="专业分组" min-width="124">
          <template #default="{ row }">
            <template v-if="row.group_summary?.length">
              <span v-for="g in row.group_summary" :key="g.group" style="margin-right:6px; font-size:11.5px;">
                {{ g.group }}组:{{ g.mentors }}
              </span>
              <el-tag v-if="row.enforce_group_mutex" size="small" effect="plain" type="warning" style="margin-left:2px;">互斥</el-tag>
            </template>
            <span v-else style="color:var(--text-muted)">—</span>
          </template>
        </el-table-column>
        <el-table-column prop="mentor_count" label="导师" width="58" align="center" />
        <el-table-column prop="required_tickets" label="需求 T" width="66" align="center" />
        <el-table-column prop="min_capacity_sum" label="保底 L" width="66" align="center" />
        <el-table-column prop="max_capacity_sum" label="最高 U" width="66" align="center" />
        <el-table-column label="可行" width="68" align="center">
          <template #default="{ row }">
            <el-tooltip v-if="!row.feasible && row.infeasible_reason" :content="row.infeasible_reason" placement="top">
              <el-tag size="small" type="danger">否</el-tag>
            </el-tooltip>
            <el-tag v-else size="small" :type="row.feasible ? 'success' : 'danger'">{{ row.feasible ? '是' : '否' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column v-if="hasAnyPreAssigned" prop="pre_assigned_count" label="备案" width="58" align="center" />
        <el-table-column label="保底签" width="76" align="center">
          <template #default="{ row }">
            <span v-if="row.pool_generated">{{ row.base_tickets_count }}</span>
            <span v-else style="color:var(--text-muted)">预计 {{ row.expected_base }}</span>
          </template>
        </el-table-column>
        <el-table-column label="额外签" width="76" align="center">
          <template #default="{ row }">
            <span v-if="row.pool_generated">{{ row.extra_tickets_count }}</span>
            <span v-else style="color:var(--text-muted)">{{ row.expected_extra !== null ? `预计 ${row.expected_extra}` : '—' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="drawn_tickets_count" label="已抽" width="58" align="center" />
        <el-table-column prop="remaining_tickets_count" label="剩余" width="58" align="center" />
        <el-table-column label="状态" width="72" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="row.pool_generated ? 'success' : 'warning'">
              {{ row.pool_generated ? '已生成' : '待生成' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="156" align="center">
          <template #default="{ row }">
            <el-button size="small" link type="primary" @click="viewDetail(row)">名额明细</el-button>
            <el-button size="small" link type="primary" @click="generateOne(row)">重新生成</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="detailDialog" :title="`${detailTitle} — 导师签池名额明细`" width="880px">
      <el-table :data="detailMentors" border stripe size="small" max-height="460">
        <el-table-column prop="mentor_code" label="编号" width="110" />
        <el-table-column label="导师姓名" width="140">
          <template #default="{ row }">
            {{ row.name }}
            <span v-if="row.is_simulated" class="sim-badge">模拟</span>
          </template>
        </el-table-column>
        <el-table-column prop="college" label="学院" width="115" show-overflow-tooltip />
        <el-table-column prop="title" label="职称" width="85" />
        <el-table-column label="上下限" width="76" align="center">
          <template #default="{ row }">{{ row.min_students }}~{{ row.max_students }}</template>
        </el-table-column>
        <el-table-column prop="pre_assigned_tickets" label="备案占签" width="74" align="center" />
        <el-table-column prop="base_tickets" label="保底签" width="66" align="center" />
        <el-table-column prop="extra_tickets" label="额外签" width="66" align="center" />
        <el-table-column prop="allocated_tickets" label="合计签" width="66" align="center" />
        <el-table-column prop="drawn_count" label="已抽" width="58" align="center" />
        <el-table-column prop="available_count" label="剩余" width="58" align="center" />
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { adminApi, extractErrorMessage } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const pools = ref<any[]>([])
const detailDialog = ref(false)
const detailTitle = ref('')
const detailMentors = ref<any[]>([])
const hasAnyPreAssigned = computed(() => pools.value.some((p) => (p.pre_assigned_count || 0) > 0))
const activityHash = computed(() => {
  const act = auth.activities.find((a) => a.id === auth.currentActivityId)
  return act?.pool_commitment_hash || ''
})

async function loadData() {
  if (!auth.currentActivityId) return
  const { data } = await adminApi.get(`/admin/activities/${auth.currentActivityId}/pools`)
  pools.value = data
  await auth.fetchActivities()
}

async function generateAll() {
  await ElMessageBox.confirm('将为当前活动全部方向重新生成签池（发布锁定后不可更改），是否继续？', '生成签池确认', { type: 'warning' })
  try {
    await adminApi.post(`/admin/activities/${auth.currentActivityId}/pools/generate`, {})
    ElMessage.success('全部方向签池生成成功')
    await loadData()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

async function generateOne(row: any) {
  await ElMessageBox.confirm(`确认重新生成「${row.name}」方向的签池吗？`, '确认', { type: 'warning' })
  try {
    await adminApi.post(`/admin/activities/${auth.currentActivityId}/pools/generate`, { direction_id: row.direction_id })
    ElMessage.success(`${row.name}签池已重新生成`)
    await loadData()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

async function viewDetail(row: any) {
  const { data } = await adminApi.get(`/admin/activities/${auth.currentActivityId}/pools/${row.direction_id}/tickets`)
  detailTitle.value = data.direction_name
  detailMentors.value = data.mentors
  detailDialog.value = true
}

onMounted(loadData)
</script>
