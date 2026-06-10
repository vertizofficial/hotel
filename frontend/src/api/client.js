import axios from 'axios'

// Базовый URL REST API (бэкенд — отдельный сервис).
const baseURL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

const api = axios.create({ baseURL })

// Подставляем токен авторизации в каждый запрос.
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Унифицируем сообщение об ошибке от сервера.
api.interceptors.response.use(
  (resp) => resp,
  (error) => {
    const message = error.response?.data?.error || 'Ошибка сети или сервера'
    return Promise.reject(new Error(message))
  }
)

export default api
