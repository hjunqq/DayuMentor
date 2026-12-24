<template>
  <div class="admin-shell">
    <!-- 左侧固定深海蓝导航 -->
    <aside class="admin-sidebar">
      <div class="sidebar-brand">
        <img src="/dayu-logo.png" alt="大禹学院" class="sidebar-logo" />
        <div class="sidebar-title">
          <strong>DayuMentor</strong>
          <span>大禹学院导师抽签</span>
        </div>
      </div>

      <nav class="sidebar-nav">
        <router-link
          v-for="item in navItems"
          :key="item.path"
          :to="item.path"
          class="nav-item"
          active-class="is-active"
        >
          <el-icon class="nav-icon"><component :is="item.icon" /></el-icon>
          <span>{{ item.label }}</span>
        </router-link>
      </nav>

      <div class="sidebar-footer" style="display:flex; flex-direction:column; gap:6px;">
        <a href="/login" target="_blank" class="student-preview-link">打开学生端页面</a>
        <a href="/mentor/login" target="_blank" class="student-preview-link">打开导师端页面</a>
      </div>
    </aside>

    <!-- 右侧主区域 -->
    <div class="admin-main">
      <header class="admin-topbar">
        <div class="topbar-left">
          <span class="act-label">当前活动：</span>
          <el-select
            v-model="auth.currentActivityId"
            placeholder="请选择活动"
            style="width: 340px; max-width: 52vw;"
            @change="onActivityChange"
          >
            <el-option
              v-for="a in auth.activities"
              :key="a.id"
              :label="`${a.name}${a.is_demo ? ' [演示]' : ''}`"
              :value="a.id"
            >
              <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
                <span>{{ a.name }}</span>
                <el-tag size="small" :type="statusTagType(a.status)">{{ statusLabel(a.status) }}</el-tag>
              </div>
            </el-option>
          </el-select>
          <el-tag v-if="currentActivity" size="small" :type="statusTagType(currentActivity.status)" effect="plain">
            {{ statusLabel(currentActivity.status) }}
          </el-tag>
          <span v-if="currentActivity?.is_demo" class="sim-badge">模拟/演示数据</span>
        </div>

        <div class="topbar-right">
          <span class="user-name">{{ auth.adminUser?.display_name || auth.adminUser?.username }}</span>
          <el-button link type="primary" @click="pwdDialog = true">修改密码</el-button>
          <el-button link @click="onLogout">退出</el-button>
        </div>
      </header>

      <main class="admin-content">
        <router-view :key="`${route.path}-${auth.currentActivityId || 0}`" />
      </main>
    </div>

    <!-- 修改密码对话框 -->
    <el-dialog v-model="pwdDialog" title="修改管理员密码" width="400px">
      <el-form :model="pwdForm" label-position="top">
        <el-form-item label="原密码">
          <el-input v-model="pwdForm.old_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="新密码（至少 8 位）">
          <el-input v-model="pwdForm.new_password" type="password" show-password />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="pwdDialog = false">取消</el-button>
        <el-button type="primary" @click="onChangePassword">确认修改</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { adminApi, extractErrorMessage } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const navItems = [
  { path: '/admin/dashboard', label: '工作台', icon: 'DataBoard' },
  { path: '/admin/live-mentors', label: '导师实时动态', icon: 'Monitor' },
  { path: '/admin/activities', label: '活动管理', icon: 'Calendar' },
  { path: '/admin/majors', label: '专业与方向', icon: 'Collection' },
  { path: '/admin/students', label: '学生管理', icon: 'User' },
  { path: '/admin/mentors', label: '导师管理', icon: 'Avatar' },
  { path: '/admin/pools', label: '签池管理', icon: 'Tickets' },
  { path: '/admin/simulation', label: '模拟抽签', icon: 'DataAnalysis' },
  { path: '/admin/publish', label: '发布与补抽', icon: 'CircleCheck' },
  { path: '/admin/results', label: '结果与导出', icon: 'Document' },
  { path: '/admin/audit', label: '审计日志', icon: 'List' },
]

const currentActivity = computed(() =>
  auth.activities.find((a) => a.id === auth.currentActivityId) || null
)

const pwdDialog = ref(false)
const pwdForm = reactive({ old_password: '', new_password: '' })

function statusLabel(s: string) {
  const m: Record<string, string> = {
    DRAFT: '草稿', READY: '待发布', ACTIVE: '进行中', PAUSED: '已暂停', ENDED: '已结束', ARCHIVED: '已归档',
  }
  return m[s] || s
}

function statusTagType(s: string): any {
  const m: Record<string, string> = {
    DRAFT: 'info', READY: 'warning', ACTIVE: 'success', PAUSED: 'warning', ENDED: 'info', ARCHIVED: 'info',
  }
  return m[s] || 'info'
}

function onActivityChange(val: number) {
  auth.setCurrentActivityId(val)
}

async function onChangePassword() {
  try {
    await adminApi.post('/auth/admin/change-password', pwdForm)
    ElMessage.success('密码已更新，请牢记新密码')
    pwdDialog.value = false
    pwdForm.old_password = ''
    pwdForm.new_password = ''
  } catch (err) {
    ElMessage.error(extractErrorMessage(err))
  }
}

function onLogout() {
  auth.setAdminSession('', null)
  router.replace('/admin/login')
}

onMounted(async () => {
  try {
    await auth.fetchActivities()
  } catch {
    // 401 handled by interceptor
  }
})
</script>

<style scoped>
.admin-shell {
  display: flex;
  min-height: 100vh;
  background: var(--bg-page);
}

.admin-sidebar {
  width: 224px;
  flex-shrink: 0;
  background: linear-gradient(180deg, #061831 0%, #0b2e59 62%, #082244 100%);
  color: rgba(255, 255, 255, 0.88);
  display: flex;
  flex-direction: column;
  position: sticky;
  top: 0;
  height: 100vh;
  border-right: 1px solid rgba(229, 199, 130, 0.16);
}

.sidebar-brand {
  padding: 16px 14px;
  display: flex;
  align-items: center;
  gap: 10px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.12);
}

.sidebar-logo {
  height: 36px;
  width: auto;
  flex-shrink: 0;
  filter: drop-shadow(0 2px 6px rgba(0, 0, 0, 0.3));
}

.sidebar-title {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
}

.sidebar-title strong {
  font-size: 14px;
  color: #ffffff;
}

.sidebar-title span {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.68);
}

.sidebar-nav {
  flex: 1;
  padding: 10px 8px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 4px;
  color: rgba(255, 255, 255, 0.82);
  text-decoration: none;
  font-size: 13.5px;
  transition: background-color 0.15s;
}

.nav-item:hover {
  background: rgba(255, 255, 255, 0.08);
  color: #ffffff;
}

.nav-item.is-active {
  background: linear-gradient(90deg, rgba(14, 165, 233, 0.92), rgba(14, 107, 168, 0.95));
  color: #ffffff;
  font-weight: 600;
  box-shadow: 0 4px 12px rgba(14, 165, 233, 0.32), inset 2px 0 0 #f0dfa8;
}

.nav-icon {
  font-size: 16px;
}

.sidebar-footer {
  padding: 12px 14px;
  border-top: 1px solid rgba(255, 255, 255, 0.12);
}

.student-preview-link {
  color: rgba(255, 255, 255, 0.78);
  font-size: 12px;
  text-decoration: none;
}

.student-preview-link:hover {
  color: #ffffff;
}

.admin-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.admin-topbar {
  height: 56px;
  background: #ffffff;
  border-bottom: 1px solid var(--border-color);
  padding: 0 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  position: sticky;
  top: 0;
  z-index: 20;
}

.topbar-left {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.act-label {
  font-size: 13px;
  color: var(--text-secondary);
  white-space: nowrap;
}

.topbar-right {
  display: flex;
  align-items: center;
  gap: 12px;
  white-space: nowrap;
}

.user-name {
  font-size: 13px;
  color: var(--text-primary);
  font-weight: 500;
}

.admin-content {
  flex: 1;
  padding: 20px;
  max-width: 1520px;
  width: 100%;
}
</style>
