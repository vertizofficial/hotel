<script setup>
import { computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from './stores/auth'
import ToastHost from './components/ToastHost.vue'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const roleLabel = { user: 'Гость', seller: 'Селлер', admin: 'Администратор' }

const nav = computed(() => {
  const items = [
    { to: '/rooms', label: 'Номера', roles: ['user', 'seller', 'admin'] },
    { to: '/bookings', label: 'Брони', roles: ['user', 'seller', 'admin'] },
    { to: '/hotels', label: 'Отели', roles: ['seller', 'admin'] },
    { to: '/employees', label: 'Служащие', roles: ['seller', 'admin'] },
    { to: '/reports', label: 'Отчёты', roles: ['user', 'seller', 'admin'] },
  ]
  return items.filter((i) => i.roles.includes(auth.role))
})

function logout() {
  auth.logout()
  router.push('/login')
}
</script>

<template>
  <ToastHost />

  <!-- Публичные страницы (вход/регистрация) без оболочки -->
  <div v-if="!auth.isAuthenticated" class="auth-wrap">
    <RouterView />
  </div>

  <!-- Авторизованная оболочка с боковой навигацией -->
  <div v-else class="shell">
    <aside class="sidebar">
      <div class="brand">
        <span class="brand-mark">✦</span>
        <span>Гостиница</span>
      </div>
      <nav>
        <RouterLink
          v-for="item in nav"
          :key="item.to"
          :to="item.to"
          class="nav-link"
          :class="{ active: route.path === item.to }"
        >
          {{ item.label }}
        </RouterLink>
      </nav>
      <div class="user-box">
        <div class="user-name">{{ auth.user.full_name }}</div>
        <span class="badge" :class="auth.isAdmin ? 'badge-red' : auth.isSeller ? '' : 'badge-ink'">
          {{ roleLabel[auth.role] }}
        </span>
        <button class="btn btn-ghost btn-sm" style="margin-top: 0.8rem; width: 100%" @click="logout">
          Выйти
        </button>
      </div>
    </aside>
    <main class="content">
      <RouterView />
    </main>
  </div>
</template>

<style scoped>
.auth-wrap { min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 1rem; }

.shell { display: grid; grid-template-columns: 248px 1fr; min-height: 100vh; }

.sidebar {
  background: var(--ink);
  color: #ece8df;
  padding: 1.6rem 1.2rem;
  display: flex; flex-direction: column; gap: 1.4rem;
  position: sticky; top: 0; height: 100vh;
}
.brand { display: flex; align-items: center; gap: 0.6rem; font-family: var(--font-display); font-size: 1.4rem; font-weight: 600; }
.brand-mark { color: var(--brass); font-size: 1.5rem; }

nav { display: flex; flex-direction: column; gap: 0.2rem; flex: 1; }
.nav-link {
  color: #c9c4b6; padding: 0.65rem 0.85rem; border-radius: 9px; font-weight: 500;
  font-size: 0.95rem; transition: background 0.15s ease, color 0.15s ease;
}
.nav-link:hover { background: rgba(255, 255, 255, 0.06); color: #fff; }
.nav-link.active { background: var(--brass); color: #fff; }

.user-box { border-top: 1px solid rgba(255, 255, 255, 0.12); padding-top: 1.1rem; }
.user-name { font-weight: 600; margin-bottom: 0.4rem; font-size: 0.92rem; }

.content { padding: 2.2rem 2.6rem; max-width: 1200px; }

@media (max-width: 720px) {
  .shell { grid-template-columns: 1fr; }
  .sidebar { position: static; height: auto; flex-direction: row; flex-wrap: wrap; align-items: center; }
  nav { flex-direction: row; flex-wrap: wrap; }
  .content { padding: 1.4rem; }
}
</style>
