import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  withCredentials: true, // отправляет куки сессии Django
})

// CSRF-токен для POST/PUT/DELETE
api.interceptors.request.use(config => {
  const csrftoken = document.cookie
    .split('; ')
    .find(row => row.startsWith('csrftoken='))
    ?.split('=')[1]
  if (csrftoken && ['post', 'put', 'delete'].includes(config.method?.toLowerCase())) {
    config.headers['X-CSRFToken'] = csrftoken
  }
  return config
})

export default api