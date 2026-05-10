import { ref } from 'vue'

const user        = ref(null)
const accessToken = ref(null)  // живёт только в памяти
const loading     = ref(true)

export const useAuth = () => {

// Безопасный парсинг — не падает на пустом теле
const safeJson = async (res) => {
  const text = await res.text()
  if (!text) return {}
  try {
    return JSON.parse(text)
  } catch {
    console.error('Невалидный JSON:', text)
    return {}
  }
}

const getCsrf = () => document.cookie.match(/csrftoken=([^;]+)/)?.[1] || ''

  // Все API-запросы через эту функцию — она сама обновляет токен при 401
  const authFetch = async (url, options = {}) => {
    const go = (token) => fetch(url, {
      ...options,
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCsrf(),   
        ...(options.headers || {}),
        ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
      },
    })

    let res = await go(accessToken.value)

    // Токен истёк — пробуем обновить через refresh куку
    if (res.status === 401) {
      const refreshed = await tryRefresh()
      if (refreshed) {
        res = await go(accessToken.value)  // повторяем запрос
      }
    }

    return res
  }

const tryRefresh = async () => {
  try {
    const res = await fetch('/api/auth/refresh/', {
      method: 'POST',
      credentials: 'include',
    })
    if (!res.ok) {
      user.value = null
      accessToken.value = null
      return false
    }
    const data = await safeJson(res)  // ←
    accessToken.value = data.access
    return true
  } catch {
    return false
  }
}

const fetchUser = async () => {
  loading.value = true
  try {
    if (!accessToken.value) {
      const ok = await tryRefresh()
      if (!ok) { user.value = null; return }
    }
    const res = await authFetch('/api/profile/')
    user.value = res.ok ? await safeJson(res) : null  // ←
  } catch {
    user.value = null
  } finally {
    loading.value = false
  }
}

const login = async (email, password) => {
  const res = await fetch('/api/auth/login/', {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })
  const data = await safeJson(res)  // ←
  if (!res.ok) throw new Error(data.error || 'Ошибка входа')
  accessToken.value = data.access
  user.value = data.user
}

  const logout = async () => {
    await fetch('/api/auth/logout/', {
      method: 'POST',
      credentials: 'include',
    })
    user.value = null
    accessToken.value = null
  }

  const register = async (email, password1, password2) => {
  const res = await fetch('/api/auth/register/', {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password1, password2 }),
  })

  const data = await safeJson(res)

  if (!res.ok) {
    // Пробрасываем структурированные ошибки наверх
    const err = new Error('Ошибка регистрации')
    err.fields = data.errors || {}
    throw err
  }

  accessToken.value = data.access
  user.value = data.user
}

return { user, loading, accessToken, fetchUser, login, logout, authFetch, register }
}