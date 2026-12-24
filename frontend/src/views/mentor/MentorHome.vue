<template>
  <MentorPortalStage
    v-if="overview"
    :overview="overview"
    :saving="saving"
    @save-contact="onSaveContact"
    @logout="onLogout"
  />
  <div v-else class="mentor-loading-screen">
    <StarlightWaterBg />
    <div class="ml-box">{{ errorMsg || '正在启封您的专属导师礼聘厅...' }}</div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import StarlightWaterBg from '@/components/StarlightWaterBg.vue'
import MentorPortalStage from '@/components/MentorPortalStage.vue'
import { extractErrorMessage, mentorApi } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const auth = useAuthStore()

const overview = ref<any>(null)
const errorMsg = ref('')
const saving = ref(false)

async function loadData() {
  try {
    const { data } = await mentorApi.get('/mentor/me/overview')
    overview.value = data
  } catch (err) {
    errorMsg.value = extractErrorMessage(err, '加载失败，请重新登录')
  }
}

async function onSaveContact(
  payload: { email: string; phone: string; office: string; new_access_code?: string },
  done: (ok: boolean, msg?: string) => void
) {
  saving.value = true
  try {
    const { data } = await mentorApi.put('/mentor/me/contact', payload)
    if (overview.value?.mentor) {
      overview.value.mentor.email = data.email
      overview.value.mentor.phone = data.phone
      overview.value.mentor.office = data.office
    }
    done(true, data.code_updated ? '导师名片与新查询码已保存' : '导师名片已保存，学生端实时可见')
  } catch (err) {
    done(false, extractErrorMessage(err, '保存失败，请稍后重试'))
  } finally {
    saving.value = false
  }
}

function onLogout() {
  auth.setMentorToken('')
  router.replace('/mentor/login')
}

onMounted(loadData)
</script>

<style scoped>
.mentor-loading-screen {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  color: #f5df9e;
}

.ml-box {
  position: relative;
  z-index: 2;
  padding: 16px 26px;
  border-radius: 999px;
  background: rgba(7, 24, 48, 0.85);
  border: 1px solid rgba(245, 223, 158, 0.36);
  font-size: 14px;
}
</style>
