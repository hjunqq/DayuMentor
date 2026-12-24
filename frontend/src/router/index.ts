import { createRouter, createWebHistory } from 'vue-router'
import { ADMIN_TOKEN_KEY, MENTOR_TOKEN_KEY, STUDENT_TOKEN_KEY } from '@/api/http'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      redirect: () => (localStorage.getItem(STUDENT_TOKEN_KEY) ? '/home' : '/login'),
    },
    // 学生移动端
    {
      path: '/login',
      name: 'StudentLogin',
      component: () => import('@/views/student/StudentLogin.vue'),
    },
    {
      path: '/home',
      name: 'StudentHome',
      component: () => import('@/views/student/StudentHome.vue'),
      meta: { role: 'student' },
    },
    {
      path: '/draw/:directionId',
      name: 'StudentDraw',
      component: () => import('@/views/student/StudentDraw.vue'),
      meta: { role: 'student' },
    },
    {
      path: '/result',
      name: 'StudentResult',
      component: () => import('@/views/student/StudentResult.vue'),
      meta: { role: 'student' },
    },

    // 正式版绚丽揭晓效果预览（免登录脱敏 Demo，不影响线上学生抽签）
    {
      path: '/demo/draw',
      name: 'StudentDrawDemo',
      component: () => import('@/views/student/StudentDrawDemo.vue'),
    },
    {
      path: '/demo/mentor',
      name: 'MentorDemo',
      component: () => import('@/views/mentor/MentorDemo.vue'),
    },

    // 导师查询端（移动端与桌面端自适应）
    {
      path: '/mentor',
      redirect: () => (localStorage.getItem(MENTOR_TOKEN_KEY) ? '/mentor/home' : '/mentor/login'),
    },
    {
      path: '/mentor/login',
      name: 'MentorLogin',
      component: () => import('@/views/mentor/MentorLogin.vue'),
    },
    {
      path: '/mentor/home',
      name: 'MentorHome',
      component: () => import('@/views/mentor/MentorHome.vue'),
      meta: { role: 'mentor' },
    },

    // 管理员桌面端
    {
      path: '/admin/login',
      name: 'AdminLogin',
      component: () => import('@/views/admin/AdminLogin.vue'),
    },
    {
      path: '/admin',
      component: () => import('@/views/admin/AdminLayout.vue'),
      meta: { role: 'admin' },
      redirect: '/admin/dashboard',
      children: [
        { path: 'dashboard', name: 'AdminDashboard', component: () => import('@/views/admin/DashboardView.vue') },
        { path: 'live-mentors', name: 'AdminLiveMentors', component: () => import('@/views/admin/LiveMentorsView.vue') },
        { path: 'activities', name: 'AdminActivities', component: () => import('@/views/admin/ActivitiesView.vue') },
        { path: 'majors', name: 'AdminMajors', component: () => import('@/views/admin/MajorsDirectionsView.vue') },
        { path: 'students', name: 'AdminStudents', component: () => import('@/views/admin/StudentsView.vue') },
        { path: 'mentors', name: 'AdminMentors', component: () => import('@/views/admin/MentorsView.vue') },
        { path: 'pre-assignments', name: 'AdminPreAssignments', component: () => import('@/views/admin/PreAssignmentsView.vue') },
        { path: 'pools', name: 'AdminPools', component: () => import('@/views/admin/PoolsView.vue') },
        { path: 'simulation', name: 'AdminSimulation', component: () => import('@/views/admin/SimulationView.vue') },
        { path: 'publish', name: 'AdminPublish', component: () => import('@/views/admin/PublishView.vue') },
        { path: 'results', name: 'AdminResults', component: () => import('@/views/admin/ResultsView.vue') },
        { path: 'audit', name: 'AdminAudit', component: () => import('@/views/admin/AuditLogsView.vue') },
      ],
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach((to) => {
  if (to.meta.role === 'student' && !localStorage.getItem(STUDENT_TOKEN_KEY)) {
    return { path: '/login', query: to.query }
  }
  if (to.meta.role === 'mentor' && !localStorage.getItem(MENTOR_TOKEN_KEY)) {
    return { path: '/mentor/login', query: to.query }
  }
  if (to.meta.role === 'admin' && !localStorage.getItem(ADMIN_TOKEN_KEY)) {
    return { path: '/admin/login' }
  }
  return true
})

export default router
