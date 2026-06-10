<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { useToasts } from '../stores/toasts'

const auth = useAuthStore()
const router = useRouter()
const toasts = useToasts()

const login = ref('')
const password = ref('')
const loading = ref(false)

async function submit() {
  loading.value = true
  try {
    await auth.login(login.value, password.value)
    toasts.success('Вход выполнен')
    router.push('/rooms')
  } catch (e) {
    toasts.error(e.message)
  } finally {
    loading.value = false
  }
}

function fill(l, p) {
  login.value = l
  password.value = p
}
</script>

<template>
  <div class="auth-card card">
    <div class="auth-head">
      <span class="brand-mark">✦</span>
      <h1>Система управления гостиницей</h1>
      <p class="muted">Войдите, чтобы продолжить</p>
    </div>

    <form @submit.prevent="submit">
      <div class="field">
        <label>Логин</label>
        <input v-model="login" autocomplete="username" placeholder="admin" />
      </div>
      <div class="field">
        <label>Пароль</label>
        <input v-model="password" type="password" autocomplete="current-password" placeholder="••••••" />
      </div>
      <button class="btn btn-primary" style="width: 100%" :disabled="loading">
        {{ loading ? 'Вход…' : 'Войти' }}
      </button>
    </form>

    <p class="muted switch">
      Нет аккаунта? <RouterLink to="/register">Зарегистрироваться</RouterLink>
    </p>

    <div class="demo">
      <p class="muted" style="margin: 0 0 0.5rem">Демо-аккаунты:</p>
      <div class="row">
        <button class="btn btn-ghost btn-sm" @click="fill('admin', 'admin123')">Админ</button>
        <button class="btn btn-ghost btn-sm" @click="fill('seller', 'seller123')">Селлер</button>
        <button class="btn btn-ghost btn-sm" @click="fill('user', 'user123')">Гость</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.auth-card { width: 100%; max-width: 420px; }
.auth-head { text-align: center; margin-bottom: 1.6rem; }
.auth-head h1 { font-size: 1.5rem; margin: 0.6rem 0 0.3rem; }
.brand-mark { color: var(--brass); font-size: 2rem; }
.switch { text-align: center; margin-top: 1.2rem; }
.demo { margin-top: 1.4rem; padding-top: 1.2rem; border-top: 1px solid var(--line); }
</style>
