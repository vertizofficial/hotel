import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// Фронтенд (Vite dev-сервер, порт 5173) и бэкенд (REST API, порт 8000)
// запускаются как отдельные процессы — «распределённый монолит».
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
  },
})
