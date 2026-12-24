import axios from 'axios'

export const STUDENT_TOKEN_KEY = 'dayumentor_student_token'
export const MENTOR_TOKEN_KEY = 'dayumentor_mentor_token'
export const ADMIN_TOKEN_KEY = 'dayumentor_admin_token'

function parseJwtSub(token: string | null): string {
  if (!token) return ''
  try {
    const parts = token.split('.')
    if (parts.length < 2) return ''
    const base64 = parts[1].replace(/-/g, '+').replace(/_/g, '/')
    const json = decodeURIComponent(
      atob(base64)
        .split('')
        .map((c) => '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2))
        .join('')
    )
    const payload = JSON.parse(json)
    return payload?.sub ? String(payload.sub) : ''
  } catch {
    return ''
  }
}

let boundStudentSub = parseJwtSub(localStorage.getItem(STUDENT_TOKEN_KEY))

export function bindCurrentStudentToken(token: string | null) {
  boundStudentSub = parseJwtSub(token)
}

if (typeof window !== 'undefined') {
  window.addEventListener('storage', (e) => {
    if (e.key !== STUDENT_TOKEN_KEY) return
    const nextSub = parseJwtSub(e.newValue)
    if (boundStudentSub && nextSub !== boundStudentSub) {
      if (!window.location.pathname.startsWith('/admin')) {
        window.location.href = nextSub ? '/' : '/login'
      }
    }
  })
}

export const studentApi = axios.create({
  baseURL: '/api/v1',
  timeout: 20000,
})

studentApi.interceptors.request.use((config) => {
  const isLoginReq = config.url?.includes('/auth/student/login')
  const token = localStorage.getItem(STUDENT_TOKEN_KEY)
  if (!isLoginReq) {
    const currentSub = parseJwtSub(token)
    if (boundStudentSub && currentSub && currentSub !== boundStudentSub) {
      window.location.href = '/'
      return Promise.reject(new axios.Cancel('检测到学生账号已切换，正在刷新页面'))
    }
    if (!boundStudentSub && currentSub) {
      boundStudentSub = currentSub
    }
  }
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

studentApi.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err?.response?.status === 401 && !err?.config?.url?.includes('/auth/student/login')) {
      localStorage.removeItem(STUDENT_TOKEN_KEY)
      bindCurrentStudentToken(null)
      if (!window.location.pathname.startsWith('/login')) {
        window.location.href = '/login'
      }
    }
    return Promise.reject(err)
  }
)

export const mentorApi = axios.create({
  baseURL: '/api/v1',
  timeout: 20000,
})

mentorApi.interceptors.request.use((config) => {
  const token = localStorage.getItem(MENTOR_TOKEN_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

mentorApi.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err?.response?.status === 401 && !err?.config?.url?.includes('/auth/mentor/login')) {
      localStorage.removeItem(MENTOR_TOKEN_KEY)
      if (!window.location.pathname.startsWith('/mentor/login')) {
        window.location.href = '/mentor/login'
      }
    }
    return Promise.reject(err)
  }
)

export const adminApi = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
})

adminApi.interceptors.request.use((config) => {
  const token = localStorage.getItem(ADMIN_TOKEN_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

adminApi.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err?.response?.status === 401 && !err?.config?.url?.includes('/auth/admin/login')) {
      localStorage.removeItem(ADMIN_TOKEN_KEY)
      if (!window.location.pathname.startsWith('/admin/login')) {
        window.location.href = '/admin/login'
      }
    }
    return Promise.reject(err)
  }
)

export function extractErrorMessage(err: any, fallback = '请求失败，请稍后重试'): string {
  const detail = err?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (detail && typeof detail === 'object' && typeof detail.message === 'string') return detail.message
  if (err?.code === 'ECONNABORTED') return '网络请求超时，请稍后重试'
  return err?.message || fallback
}

export function triggerBlobDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
