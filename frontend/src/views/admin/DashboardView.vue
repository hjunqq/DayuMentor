<template>
  <div v-if="data">
    <div class="page-header">
      <div>
        <h1 class="page-title">工作台</h1>
        <div class="page-subtitle">实时掌握当前抽签活动整体进度、各专业完成率与各方向签池执行情况</div>
      </div>
      <div style="display:flex; gap:8px;">
        <el-button @click="loadData">刷新数据</el-button>
        <el-button type="primary" plain @click="qrDialog = true">扫码通知海报</el-button>
        <el-button type="primary" plain @click="$router.push('/admin/live-mentors')">导师实时动态大屏</el-button>
        <el-button type="primary" @click="$router.push('/admin/results')">查看结果与导出</el-button>
      </div>
    </div>

    <!-- 核心 KPI 指标行 -->
    <div class="kpi-grid">
      <div class="kpi-box">
        <div class="k-label">学生总人数</div>
        <div class="k-val tabular-nums">{{ data.overview.total_students }}</div>
        <div class="k-sub" v-if="data.overview.simulated_students">含模拟数据 {{ data.overview.simulated_students }} 人</div>
      </div>
      <div class="kpi-box">
        <div class="k-label">参与导师总数</div>
        <div class="k-val tabular-nums">{{ data.overview.total_mentors }}</div>
        <div class="k-sub" v-if="data.overview.simulated_mentors">含模拟数据 {{ data.overview.simulated_mentors }} 人</div>
      </div>
      <div class="kpi-box">
        <div class="k-label">应抽签总次数</div>
        <div class="k-val tabular-nums">{{ data.overview.total_required_draws }}</div>
        <div class="k-sub">整体完成率 {{ data.overview.overall_rate }}%</div>
      </div>
      <div class="kpi-box">
        <div class="k-label">已抽签 / 待抽签</div>
        <div class="k-val tabular-nums">
          <span style="color:var(--success)">{{ data.overview.total_completed_draws }}</span>
          <span style="color:#94a3b8; margin:0 4px;">/</span>
          <span style="color:var(--hhu-cyan)">{{ data.overview.total_remaining_draws }}</span>
        </div>
        <div class="k-sub">实时事务落库计数</div>
      </div>
    </div>

    <!-- 学生参与状态条 -->
    <el-card style="margin-bottom: 16px;">
      <div class="student-status-row">
        <div class="ss-item">
          <span class="ss-dot ok"></span>
          <span>已全部完成：</span>
          <strong class="tabular-nums">{{ data.overview.completed_students }} 人</strong>
        </div>
        <div class="ss-item">
          <span class="ss-dot mid"></span>
          <span>部分完成：</span>
          <strong class="tabular-nums">{{ data.overview.partial_students }} 人</strong>
        </div>
        <div class="ss-item">
          <span class="ss-dot wait"></span>
          <span>尚未参与：</span>
          <strong class="tabular-nums">{{ data.overview.not_started_students }} 人</strong>
        </div>
        <div style="flex:1; min-width:220px;">
          <el-progress :percentage="data.overview.overall_rate" :stroke-width="10" color="#0B2E59" />
        </div>
      </div>
    </el-card>

    <!-- 各专业进度 -->
    <el-card style="margin-bottom: 16px;">
      <template #header><span style="font-weight:600; color:var(--hhu-navy);">各专业抽签完成进度</span></template>
      <el-table :data="data.major_progress" border stripe size="small">
        <el-table-column prop="major_name" label="专业名称" min-width="150" />
        <el-table-column prop="student_count" label="学生人数" width="100" align="center" />
        <el-table-column prop="completed_students" label="已完成人数" width="110" align="center" />
        <el-table-column prop="required_draws" label="应抽总次数" width="110" align="center" />
        <el-table-column prop="completed_draws" label="已抽次数" width="100" align="center" />
        <el-table-column label="完成进度" min-width="180">
          <template #default="{ row }">
            <el-progress :percentage="row.rate" :stroke-width="8" color="#0E6BA8" />
          </template>
        </el-table-column>
        <el-table-column label="多抽配置" width="160" align="center">
          <template #default="{ row }">
            <span v-if="row.extra_quota_count > 0">
              {{ row.extra_quota_count }}人多抽{{ row.extra_draw_per_student || 1 }}次
              <el-tag size="small" :type="row.extra_quota_locked ? 'success' : 'warning'" style="margin-left:4px;">
                {{ row.extra_quota_locked ? '已锁' : '未锁' }}
              </el-tag>
            </span>
            <span v-else style="color:var(--text-muted)">—</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 各方向进度 -->
    <el-card>
      <template #header><span style="font-weight:600; color:var(--hhu-navy);">各导师方向供需与签池进度</span></template>
      <el-table :data="data.direction_progress" border stripe size="small">
        <el-table-column prop="direction_name" label="导师方向" min-width="92" />
        <el-table-column prop="mentor_count" label="导师数" width="70" align="center" />
        <el-table-column prop="min_sum" label="保底 L" width="72" align="center" />
        <el-table-column prop="max_sum" label="最高 U" width="72" align="center" />
        <el-table-column prop="required_draws" label="需求 T" width="72" align="center" />
        <el-table-column prop="base_tickets" label="保底签" width="70" align="center" />
        <el-table-column prop="extra_tickets" label="额外签" width="70" align="center" />
        <el-table-column prop="completed_draws" label="已抽" width="60" align="center" />
        <el-table-column prop="remaining_tickets" label="剩余签" width="70" align="center" />
        <el-table-column label="签池状态" width="84" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="row.pool_generated ? 'success' : 'warning'">
              {{ row.pool_generated ? '已生成' : '未生成' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="完成进度" min-width="150">
          <template #default="{ row }">
            <el-progress :percentage="row.rate" :stroke-width="8" color="#1A7A4F" />
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <QrPosterDialog v-model="qrDialog" :activity-id="auth.currentActivityId" />
  </div>
  <el-empty v-else description="请先在顶部选择或创建一个抽签活动" />
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { adminApi, extractErrorMessage } from '@/api/http'
import { useAuthStore } from '@/stores/auth'
import QrPosterDialog from '@/components/QrPosterDialog.vue'

const auth = useAuthStore()
const data = ref<any>(null)
const qrDialog = ref(false)

async function loadData() {
  if (!auth.currentActivityId) return
  try {
    const res = await adminApi.get(`/admin/activities/${auth.currentActivityId}/dashboard`)
    data.value = res.data
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

onMounted(loadData)
</script>

<style scoped>
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 14px;
  margin-bottom: 16px;
}

.kpi-box {
  background: linear-gradient(180deg, #ffffff 0%, #f9fbfd 100%);
  border: 1px solid var(--border-color);
  border-top: 3px solid var(--hhu-navy);
  border-radius: 10px;
  padding: 18px 20px;
  box-shadow: var(--shadow-sm);
}

.k-label {
  font-size: 12px;
  color: var(--text-secondary);
}

.k-val {
  font-size: 28px;
  font-weight: 600;
  color: var(--hhu-navy);
  margin: 4px 0;
  line-height: 1.2;
}

.k-sub {
  font-size: 12px;
  color: var(--text-muted);
}

.student-status-row {
  display: flex;
  align-items: center;
  gap: 24px;
  flex-wrap: wrap;
}

.ss-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--text-secondary);
}

.ss-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}
.ss-dot.ok { background: var(--success); }
.ss-dot.mid { background: var(--hhu-cyan); }
.ss-dot.wait { background: #94a3b8; }
</style>
