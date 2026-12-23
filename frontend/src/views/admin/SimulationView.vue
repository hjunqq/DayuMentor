<template>
  <div>
    <div class="page-header">
      <div>
        <h1 class="page-title">模拟抽签（隔离沙箱）</h1>
        <div class="page-subtitle">在完全独立的内存中执行单次或批量模拟，检查约束合规性与频数均匀性。严禁也无法将模拟结果转正为正式结果。</div>
      </div>
    </div>

    <el-card style="margin-bottom:16px;">
      <div style="display:flex; align-items:center; gap:14px; flex-wrap:wrap;">
        <span>模拟轮数：</span>
        <el-input-number v-model="rounds" :min="1" :max="1000" />
        <el-button type="primary" :loading="running" @click="runSim(1)">执行单次模拟</el-button>
        <el-button type="primary" plain :loading="running" @click="runSim(rounds)">执行批量模拟 ({{ rounds }} 轮)</el-button>
        <el-tag type="warning" effect="plain">与正式签池严格物理隔离</el-tag>
      </div>
    </el-card>

    <el-card v-if="latest" style="margin-bottom:16px;">
      <template #header>
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <span style="font-weight:600; color:var(--hhu-navy);">
            最近模拟报告（#{{ latest.id }} · {{ latest.rounds }} 轮）
          </span>
          <el-tag :type="latest.all_passed ? 'success' : 'danger'">
            {{ latest.all_passed ? '全部轮次约束通过' : `存在 ${latest.summary.violation_count} 条违规` }}
          </el-tag>
        </div>
      </template>

      <el-alert :title="latest.summary.note" type="info" :closable="false" style="margin-bottom:14px;" />

      <h3 style="font-size:14px; margin:0 0 8px;">各方向平均人数分布</h3>
      <el-table :data="latest.summary.direction_summary" border stripe size="small" style="margin-bottom:16px;">
        <el-table-column prop="direction_name" label="方向" width="140" />
        <el-table-column label="平均导师人数分布（指导人数: 导师数）">
          <template #default="{ row }">
            <el-tag v-for="(val, key) in row.avg_distribution" :key="key" size="small" style="margin-right:8px;">
              指导 {{ key }} 人：{{ val }} 位导师
            </el-tag>
          </template>
        </el-table-column>
      </el-table>

      <h3 style="font-size:14px; margin:0 0 8px;">导师获配频数抽样（前 50 名）</h3>
      <el-table :data="latest.summary.mentor_stats.slice(0, 50)" border stripe size="small" max-height="360">
        <el-table-column prop="mentor_code" label="编号" width="110" />
        <el-table-column prop="name" label="导师" width="140" />
        <el-table-column prop="direction_name" label="方向" width="90" />
        <el-table-column label="上下限" width="80" align="center">
          <template #default="{ row }">{{ row.min_students }}~{{ row.max_students }}</template>
        </el-table-column>
        <el-table-column prop="weight" label="权重" width="75" align="center" />
        <el-table-column prop="avg_students" label="平均获配" width="95" align="center" />
        <el-table-column label="人数频次统计">
          <template #default="{ row }">
            <span v-for="(cnt, k) in row.freq" :key="k" style="margin-right:10px; font-size:12px;">
              {{ k }}人: <strong>{{ cnt }}</strong>次
            </span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-card>
      <template #header><span style="font-weight:600; color:var(--hhu-navy);">历史模拟记录</span></template>
      <el-table :data="history" border stripe size="small">
        <el-table-column prop="id" label="ID" width="70" align="center" />
        <el-table-column prop="mode" label="模式" width="90" align="center" />
        <el-table-column prop="rounds" label="轮数" width="90" align="center" />
        <el-table-column label="校验结果" width="120" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="row.all_passed ? 'success' : 'danger'">{{ row.all_passed ? '全部通过' : '存在异常' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="执行时间">
          <template #default="{ row }">{{ new Date(row.created_at).toLocaleString('zh-CN') }}</template>
        </el-table-column>
        <el-table-column label="操作" width="100" align="center">
          <template #default="{ row }">
            <el-button size="small" link type="primary" @click="latest = row">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { adminApi, extractErrorMessage } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const rounds = ref(100)
const running = ref(false)
const history = ref<any[]>([])
const latest = ref<any>(null)

async function loadHistory() {
  if (!auth.currentActivityId) return
  const { data } = await adminApi.get(`/admin/activities/${auth.currentActivityId}/simulations`)
  history.value = data
  if (!latest.value && data.length) latest.value = data[0]
}

async function runSim(r: number) {
  running.value = true
  try {
    const { data } = await adminApi.post(`/admin/activities/${auth.currentActivityId}/simulations/run`, { rounds: r })
    latest.value = data
    ElMessage.success(`${r} 轮模拟完成：${data.all_passed ? '全部约束校验通过' : '发现违规项'}`)
    await loadHistory()
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  } finally {
    running.value = false
  }
}

onMounted(loadHistory)
</script>
