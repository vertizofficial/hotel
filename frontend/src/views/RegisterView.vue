<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { useToasts } from '../stores/toasts'

const auth = useAuthStore()
const router = useRouter()
const toasts = useToasts()

const form = ref({ full_name: '', login: '', password: '', role: 'user' })
const loading = ref(false)

async function submit() {
  loading.value = true
  try {
    await auth.register({ ...form.value })
    toasts.success('Регистрация прошла успешно')
    router.push('/rooms')
  } catch (e) {
    toasts.error(e.message)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-card card">
    <div class="auth-head">
      <span class="brand-mark">✦</span>
      <h1>Регистрация</h1>
      <p class="muted">Создайте аккаунт гостя или селлера</p>
    </div>

    <form @submit.prevent="submit">
      <div class="field">
        <label>ФИО</label>
        <input v-model="form.full_name" placeholder="Иван Иванов" />
      </div>
      <div class="field">
        <label>Логин</label>
        <input v-model="form.login" placeholder="ivan" />
      </div>
      <div class="field">
        <label>Пароль</label>
        <input v-model="form.password" type="password" placeholder="минимум 6 символов" />
      </div>
      <div class="field">
        <label>Роль</label>
        <select v-model="form.role">
          <option value="user">Гость — бронирование номеров</option>
          <option value="seller">Селлер — управление своим отелем</option>
        </select>
      </div>
      <button class="btn btn-primary" style="width: 100%" :disabled="loading">
        {{ loading ? 'Создание…' : 'Зарегистрироваться' }}
      </button>
    </form>

    <p class="muted switch">
      Уже есть аккаунт? <RouterLink to="/login">Войти</RouterLink>
    </p>
  </div>
</template>

<style scoped>
.auth-card { width: 100%; max-width: 420px; }
.auth-head { text-align: center; margin-bottom: 1.6rem; }
.auth-head h1 { font-size: 1.5rem; margin: 0.6rem 0 0.3rem; }
.brand-mark { color: var(--brass); font-size: 2rem; }
.switch { text-align: center; margin-top: 1.2rem; }
</style>
