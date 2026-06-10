import { defineStore } from 'pinia'
import api from '../api/client'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('token') || null,
    user: JSON.parse(localStorage.getItem('user') || 'null'),
  }),
  getters: {
    isAuthenticated: (s) => !!s.token,
    role: (s) => s.user?.role || null,
    isAdmin: (s) => s.user?.role === 'admin',
    isSeller: (s) => s.user?.role === 'seller',
    isUser: (s) => s.user?.role === 'user',
  },
  actions: {
    _persist() {
      if (this.token) localStorage.setItem('token', this.token)
      else localStorage.removeItem('token')
      if (this.user) localStorage.setItem('user', JSON.stringify(this.user))
      else localStorage.removeItem('user')
    },
    async login(login, password) {
      const { data } = await api.post('/api/auth/login', { login, password })
      this.token = data.token
      this.user = data.user
      this._persist()
    },
    async register(payload) {
      const { data } = await api.post('/api/auth/register', payload)
      this.token = data.token
      this.user = data.user
      this._persist()
    },
    logout() {
      this.token = null
      this.user = null
      this._persist()
    },
  },
})
