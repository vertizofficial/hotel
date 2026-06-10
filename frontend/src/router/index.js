import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

import LoginView from '../views/LoginView.vue'
import RegisterView from '../views/RegisterView.vue'
import HotelsView from '../views/HotelsView.vue'
import RoomsView from '../views/RoomsView.vue'
import EmployeesView from '../views/EmployeesView.vue'
import BookingsView from '../views/BookingsView.vue'
import ReportsView from '../views/ReportsView.vue'

const routes = [
  { path: '/login', component: LoginView, meta: { public: true } },
  { path: '/register', component: RegisterView, meta: { public: true } },
  { path: '/rooms', component: RoomsView, meta: { roles: ['user', 'seller', 'admin'] } },
  { path: '/bookings', component: BookingsView, meta: { roles: ['user', 'seller', 'admin'] } },
  { path: '/hotels', component: HotelsView, meta: { roles: ['seller', 'admin'] } },
  { path: '/employees', component: EmployeesView, meta: { roles: ['seller', 'admin'] } },
  { path: '/reports', component: ReportsView, meta: { roles: ['user', 'seller', 'admin'] } },
  { path: '/', redirect: '/rooms' },
  { path: '/:pathMatch(.*)*', redirect: '/rooms' },
]

const router = createRouter({ history: createWebHistory(), routes })

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.meta.public) {
    if (auth.isAuthenticated) return '/rooms'
    return true
  }
  if (!auth.isAuthenticated) return '/login'
  if (to.meta.roles && !to.meta.roles.includes(auth.role)) return '/rooms'
  return true
})

export default router
