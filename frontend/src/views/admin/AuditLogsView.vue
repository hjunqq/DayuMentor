<template>
  <div>
    <div class="page-header">
      <div>
        <h1 class="page-title">审计日志</h1>
        <div class="page-subtitle">只追加、不可编辑、不可删除。完整追溯配置变更、名单导入、签池生成、发布锁定、每一次抽签及异常登录。</div>
      </div>
    </div>

    <el-card>
      <div class="toolbar">
        <el-select v-model="actionFilter" clearable placeholder="全部操作类型" style="width:200px;" @change="loadLogs">
          <el-option label="在线抽签 (LOTTERY_DRAW)" value="LOTTERY_DRAW" />
          <el-option label="统一补抽 (MAKEUP_DRAW_BATCH)" value="MAKEUP_DRAW_BATCH" />
          <el-option label="签池生成 (POOL_GENERATE)" value="POOL_GENERATE" />
          <el-option label="活动发布 (ACTIVITY_PUBLISH)" value="ACTIVITY_PUBLISH" />
          <el-option label="模拟抽签 (SIMULATION_RUN)" value="SIMULATION_RUN" />
          <el-option label="学生导入 (STUDENTS_IMPORT)" value="STUDENTS_IMPORT" />
          <el-option label="导师导入 (MENTORS_IMPORT_RAW)" value="MENTORS_IMPORT_RAW" />
          <el-option label="管理员登录 (ADMIN_LOGIN)" value="ADMIN_LOGIN" />
          <el-option label="登录失败 (ADMIN_LOGIN_FAILED)" value="ADMIN_LOGIN_FAILED" />
        </el-select>
        <el-input v-model="keyword" placeholder="搜索操作人 / 请求编号 / 详情" clearable style="width:260px;" @keyup.enter="loadLogs" @clear="loadLogs" />
        <el-button type="primary" @click="loadLogs">查询</el-button>
      </div>

      <el-table :data="rows" border stripe size="small">
        <el-table-column prop="id" label="ID" width="70" align="center" />
        <el-table-column label="时间" width="165">
          <template #default="{ row }">{{ new Date(row.created_at).toLocaleString('zh-CN') }}</template>
        </el-table-column>
        <el-table-column prop="actor_type" label="角色" width="85" align="center" />
        <el-table-column prop="actor_name" label="操作者" width="140" />
        <el-table-column prop="action" label="动作" width="175" />
        <el-table-column prop="request_id" label="请求编号" width="170" />
        <el-table-column prop="ip_address" label="来源 IP" width="125" />
        <el-table-column label="详情摘要" min-width="260">
          <template #default="{ row }">
            <code style="font-size:11px; color:var(--text-secondary); word-break:break-all;">
              {{ JSON.stringify(row.detail) }}
            </code>
          </template>
        </el-table-column>
      </el-table>

      <div style="margin-top:14px; display:flex; justify-content:flex-end;">
        <el-pagination
          v-model:current-page="page"
          :page-size="30"
          :total="total"
          layout="total, prev, pager, next"
          @current-change="loadLogs"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { adminApi } from '@/api/http'

const actionFilter = ref('')
const keyword = ref('')
const page = ref(1)
const total = ref(0)
const rows = ref<any[]>([])

async function loadLogs() {
  const { data } = await adminApi.get('/admin/audit-logs', {
    params: { action: actionFilter.value, keyword: keyword.value, page: page.value, page_size: 30 },
  })
  rows.value = data.items
  total.value = data.total
}

onMounted(loadLogs)
</script>
