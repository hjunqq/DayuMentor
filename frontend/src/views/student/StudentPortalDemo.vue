<template>
  <div>
    <!-- 免登录实景预览控制条（与正式学生端复用同一组件） -->
    <div class="demo-toolbar">
      <span class="dt-label">学生端实景预览（脱敏示例数据，与正式登录页面复用同一组件）</span>
      <div class="dt-btns">
        <button :class="{ active: tab === 'home' }" @click="tab = 'home'">学生首页（导师联系方式卡）</button>
        <button :class="{ active: tab === 'result' }" @click="tab = 'result'">分配结果确认书（含邮箱与海报）</button>
        <button class="dt-login-btn" @click="router.push('/login')">前往正式学生登录 →</button>
      </div>
    </div>

    <StudentHome
      v-if="tab === 'home'"
      :demo-overview="demoOverview"
      @open-result="tab = 'result'"
      @exit-demo="router.push('/login')"
    />
    <StudentResult
      v-else
      :demo-result="demoResult"
      @back-home="tab = 'home'"
      @exit-demo="router.push('/login')"
    />
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import StudentHome from '@/views/student/StudentHome.vue'
import StudentResult from '@/views/student/StudentResult.vue'

const router = useRouter()
const tab = ref<'home' | 'result'>('home')

const demoActivity = {
  id: 0,
  name: '2026年河海大学大禹学院本科生导师抽签',
  public_slug: 'dayu-2026-formal',
  academic_year: '2026-2027',
  description: '',
  rules_text: '1. 本次抽签采用纯随机方式，各方向独立抽取。\n2. 签池由服务端安全随机数前置生成并封存 SHA-256 指纹。\n3. 分配结果生成后可随时查看联系邮箱并主动联系指导教师。',
  status: 'ENDED',
  is_demo: false,
  start_at: '2026-12-24T03:30:00Z',
  end_at: '2026-12-24T08:00:00Z',
  published_at: '2026-12-24T03:30:00Z',
  locked_at: '2026-12-24T03:30:00Z',
  pool_commitment_hash: 'D64197084F4CD7E35449C441773FFAB553DB26E6D570EBCB1187677464C60DD1',
}

const demoStudent = {
  id: 0,
  student_no: '2026001001',
  name: '苏明远',
  class_name: '大禹（水利）26_1',
  major_name: '水利类',
  major_full_name: '水利类（大禹拔尖人才培养班）',
  phone: '138-0000-1001',
  email: 'sumingyuan@hhu.edu.cn',
  is_simulated: false,
  completed_all_at: '2026-12-24T03:34:18Z',
}

const recSw = {
  record_id: 1001,
  request_id: 'REQ-DEMO-SW-01',
  ticket_code: 'DY-2026-SW-018',
  draw_seq: 1,
  direction_id: 1,
  direction_name: '水文',
  mentor_code: 'SW-DEMO-01',
  mentor_name: '林远山',
  mentor_college: '水文院',
  mentor_title: '教授',
  mentor_sub_group: '',
  mentor_email: 'linyuanshan@hhu.edu.cn',
  mentor_phone: '',
  mentor_office: '',
  source: 'STUDENT_ONLINE',
  remark: '',
  drawn_at: '2026-12-24T03:31:12Z',
}

const recSd = {
  record_id: 1002,
  request_id: 'REQ-DEMO-SD-01',
  ticket_code: 'DY-2026-SD-042',
  draw_seq: 1,
  direction_id: 2,
  direction_name: '水电',
  mentor_code: 'SD-DEMO-01',
  mentor_name: '顾怀澈',
  mentor_college: '水电院',
  mentor_title: '副教授',
  mentor_sub_group: '',
  mentor_email: 'guhuaiche@hhu.edu.cn; ghc.lab@hhu.edu.cn',
  mentor_phone: '',
  mentor_office: '严恺馆 308（建议先发邮件预约）',
  source: 'STUDENT_ONLINE',
  remark: '',
  drawn_at: '2026-12-24T03:32:45Z',
}

const recGh = {
  record_id: 1003,
  request_id: 'REQ-DEMO-GH-01',
  ticket_code: 'DY-2026-GH-019',
  draw_seq: 1,
  direction_id: 3,
  direction_name: '港航',
  mentor_code: 'GH-DEMO-01',
  mentor_name: '周泽珩',
  mentor_college: '港航院',
  mentor_title: '教授',
  mentor_sub_group: '',
  mentor_email: 'zhouzeheng@hhu.edu.cn',
  mentor_phone: '',
  mentor_office: '',
  source: 'STUDENT_ONLINE',
  remark: '',
  drawn_at: '2026-12-24T03:34:18Z',
}

const demoDirections = [
  {
    direction_id: 1,
    direction_code: 'SW',
    direction_name: '水文',
    enforce_group_mutex: false,
    required_count: 1,
    completed_count: 1,
    remaining_count: 0,
    is_completed: true,
    records: [recSw],
  },
  {
    direction_id: 2,
    direction_code: 'SD',
    direction_name: '水电',
    enforce_group_mutex: false,
    required_count: 1,
    completed_count: 1,
    remaining_count: 0,
    is_completed: true,
    records: [recSd],
  },
  {
    direction_id: 3,
    direction_code: 'GH',
    direction_name: '港航',
    enforce_group_mutex: false,
    required_count: 1,
    completed_count: 1,
    remaining_count: 0,
    is_completed: true,
    records: [recGh],
  },
]

const demoOverview = {
  activity: demoActivity,
  student: demoStudent,
  summary: {
    total_required: 3,
    total_completed: 3,
    total_remaining: 0,
    all_completed: true,
  },
  directions: demoDirections,
  fairness: null,
}

const demoResult = {
  ...demoOverview,
  records: [recSw, recSd, recGh],
  verify_code: 'DY26DEMO9A3C',
}
</script>

<style scoped>
.demo-toolbar {
  position: relative;
  z-index: 40;
  padding: 8px 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px 14px;
  flex-wrap: wrap;
  background: rgba(11, 46, 89, 0.94);
  border-bottom: 1px solid rgba(245, 223, 158, 0.35);
  color: #f5df9e;
  font-size: 12px;
}

.dt-btns {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 6px;
}

.dt-btns button {
  padding: 4px 11px;
  border-radius: 999px;
  border: 1px solid rgba(245, 223, 158, 0.42);
  background: transparent;
  color: #e2e8f0;
  font-size: 11.5px;
  cursor: pointer;
}

.dt-btns button.active {
  background: #f5df9e;
  color: #061529;
  font-weight: 700;
}

.dt-btns .dt-login-btn {
  border-color: rgba(56, 189, 248, 0.52);
  color: #bae6fd;
}
</style>
