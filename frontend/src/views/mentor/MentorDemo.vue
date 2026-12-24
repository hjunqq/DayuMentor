<template>
  <div>
    <!-- 免登录预览控制条（仅在 /demo/mentor 显示，正式导师登录后无此栏） -->
    <div class="demo-toolbar">
      <span class="dt-label">导师礼聘厅 · 视觉效果预览（脱敏示例数据，与正式页面复用同一组件）</span>
      <div class="dt-btns">
        <button :class="{ active: studentCount === 3 }" @click="studentCount = 3">指导 3 人示例</button>
        <button :class="{ active: studentCount === 1 }" @click="studentCount = 1">指导 1 人示例</button>
      </div>
    </div>

    <MentorPortalStage
      :overview="demoOverview"
      :is-demo="true"
      @save-contact="onDemoSave"
      @logout="router.push('/mentor/login')"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import MentorPortalStage from '@/components/MentorPortalStage.vue'

const router = useRouter()
const studentCount = ref<1 | 3>(3)

const contactState = reactive({
  email: 'linyuanshan@hhu.edu.cn',
  phone: '025-8378-6601',
  office: '闻天馆 408 · 建议先发邮件附简要自我介绍并预约见面时间',
})

const allDemoStudents = [
  {
    record_id: 101,
    draw_seq: 1,
    ticket_code: 'DY-2026-SW-018',
    source: 'STUDENT_ONLINE',
    drawn_at: '2026-12-24T03:31:12Z',
    student_no: '2026001001',
    name: '苏明远',
    major_name: '水利类',
    class_name: '大禹（水利）26_1',
    phone: '138-0000-1001',
    email: 'sumingyuan@hhu.edu.cn',
  },
  {
    record_id: 102,
    draw_seq: 2,
    ticket_code: 'DY-2026-SW-042',
    source: 'STUDENT_ONLINE',
    drawn_at: '2026-12-24T03:34:05Z',
    student_no: '2026001028',
    name: '顾清禾',
    major_name: '水利类',
    class_name: '大禹（水利）26_2',
    phone: '138-0000-1028',
    email: 'guqinghe@hhu.edu.cn',
  },
  {
    record_id: 103,
    draw_seq: 3,
    ticket_code: 'DY-2026-SW-089',
    source: 'STUDENT_ONLINE',
    drawn_at: '2026-12-24T03:38:44Z',
    student_no: '2026001066',
    name: '沈知行',
    major_name: '水利类',
    class_name: '大禹（水利）26_3',
    phone: '138-0000-1066',
    email: '',
  },
]

const demoOverview = computed(() => ({
  activity: {
    id: 0,
    name: '2026年河海大学大禹学院本科生导师抽签',
    public_slug: 'dayu-2026-formal',
    academic_year: '2026-2027',
    status: 'ENDED',
    is_demo: false,
    pool_commitment_hash: 'D64197084F4CD7E35449C441773FFAB553DB26E6D570EBCB1187677464C60DD1',
  },
  mentor: {
    id: 0,
    mentor_code: 'SW-DEMO-01',
    name: '林远山',
    college: '水文水资源学院',
    title: '教授 · 博士生导师',
    direction_name: '水文',
    sub_group: '1',
    email: contactState.email,
    phone: contactState.phone,
    office: contactState.office,
    drawn_count: studentCount.value,
  },
  students: allDemoStudents.slice(0, studentCount.value),
}))

function onDemoSave(
  payload: { email: string; phone: string; office: string },
  done: (ok: boolean, msg?: string) => void
) {
  contactState.email = payload.email
  contactState.phone = payload.phone
  contactState.office = payload.office
  done(true, '（预览模式）导师名片已实时更新')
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
  gap: 12px;
  flex-wrap: wrap;
  background: rgba(11, 46, 89, 0.94);
  border-bottom: 1px solid rgba(245, 223, 158, 0.35);
  color: #f5df9e;
  font-size: 12px;
}

.dt-btns {
  display: flex;
  gap: 6px;
}

.dt-btns button {
  padding: 3px 10px;
  border-radius: 999px;
  border: 1px solid rgba(245, 223, 158, 0.4);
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
</style>
