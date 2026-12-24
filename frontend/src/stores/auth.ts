import { defineStore } from 'pinia'
import { ref } from 'vue'
import { ADMIN_TOKEN_KEY, MENTOR_TOKEN_KEY, STUDENT_TOKEN_KEY, adminApi, bindCurrentStudentToken } from '@/api/http'

export const useAuthStore = defineStore('auth', () => {
  const studentToken = ref<string>(localStorage.getItem(STUDENT_TOKEN_KEY) || '')
  const mentorToken = ref<string>(localStorage.getItem(MENTOR_TOKEN_KEY) || '')
  const adminToken = ref<string>(localStorage.getItem(ADMIN_TOKEN_KEY) || '')
  const adminUser = ref<any>(JSON.parse(localStorage.getItem('dayumentor_admin_user') || 'null'))
  const currentActivityId = ref<number | null>(
    Number(localStorage.getItem('dayumentor_admin_activity_id')) || null
  )
  const activities = ref<any[]>([])

  function setStudentToken(token: string) {
    studentToken.value = token
    if (token) {
      localStorage.setItem(STUDENT_TOKEN_KEY, token)
    } else {
      localStorage.removeItem(STUDENT_TOKEN_KEY)
    }
    bindCurrentStudentToken(token || null)
  }

  function setMentorToken(token: string) {
    mentorToken.value = token
    if (token) {
      localStorage.setItem(MENTOR_TOKEN_KEY, token)
    } else {
      localStorage.removeItem(MENTOR_TOKEN_KEY)
    }
  }

  function setAdminSession(token: string, user: any) {
    adminToken.value = token
    adminUser.value = user
    if (token) {
      localStorage.setItem(ADMIN_TOKEN_KEY, token)
      localStorage.setItem('dayumentor_admin_user', JSON.stringify(user || null))
    } else {
      localStorage.removeItem(ADMIN_TOKEN_KEY)
      localStorage.removeItem('dayumentor_admin_user')
    }
  }

  function setCurrentActivityId(id: number | null) {
    currentActivityId.value = id
    if (id) {
      localStorage.setItem('dayumentor_admin_activity_id', String(id))
    } else {
      localStorage.removeItem('dayumentor_admin_activity_id')
    }
  }

  async function fetchActivities() {
    const { data } = await adminApi.get('/admin/activities')
    activities.value = data
    if (data.length > 0 && (!currentActivityId.value || !data.some((a: any) => a.id === currentActivityId.value))) {
      const preferred = data.find((a: any) => a.status === 'ACTIVE') || data[0]
      setCurrentActivityId(preferred.id)
    }
    return data
  }

  return {
    studentToken,
    mentorToken,
    adminToken,
    adminUser,
    currentActivityId,
    activities,
    setStudentToken,
    setMentorToken,
    setAdminSession,
    setCurrentActivityId,
    fetchActivities,
  }
})
