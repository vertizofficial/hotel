<script setup>
import { ref, onMounted } from 'vue'
import api from '../api/client'
import { useAuthStore } from '../stores/auth'
import { useToasts } from '../stores/toasts'

const auth = useAuthStore()
const toasts = useToasts()

const TYPE_LABELS = { single: 'Одноместный', double: 'Двухместный', triple: 'Трёхместный' }
const bookings = ref([])
const loading = ref(true)
const isGuest = auth.role === 'user'

async function load() {
  loading.value = true
  try {
    bookings.value = (await api.get('/api/bookings')).data
  } catch (e) {
    toasts.error(e.message)
  } finally {
    loading.value = false
  }
}

async function cancel(b) {
  if (!confirm('Отменить эту бронь?')) return
  try {
    await api.delete(`/api/bookings/${b.id}`)
    toasts.success('Бронь отменена')
    load()
  } catch (e) {
    toasts.error(e.message)
  }
}

onMounted(load)
</script>

<template>
  <div style="margin-bottom: 1.6rem">
    <h1>Брони</h1>
    <p class="muted">{{ isGuest ? 'Ваши бронирования' : 'Бронирования по вашим отелям' }}</p>
  </div>

  <p v-if="loading" class="muted">Загрузка…</p>
  <div v-else-if="bookings.length === 0" class="card empty">
    {{ isGuest ? 'У вас пока нет броней. Перейдите в раздел «Номера».' : 'Броней пока нет.' }}
  </div>

  <!-- Гость: карточки -->
  <div v-else-if="isGuest" class="grid grid-2">
    <div v-for="b in bookings" :key="b.id" class="card">
      <div class="row between" style="align-items: flex-start">
        <div>
          <h3>{{ b.hotel_name }}</h3>
          <p class="muted" style="margin: 0.2rem 0">Номер {{ b.room_number }} · этаж {{ b.floor }} · место {{ b.place_index }}</p>
        </div>
        <span class="badge">{{ TYPE_LABELS[b.type] }}</span>
      </div>
      <p style="margin: 0.6rem 0 0.2rem">Прибытие: {{ b.arrival_date }} · {{ b.days }} сут.</p>
      <p style="margin: 0 0 1rem"><strong>Оплачено: {{ b.payment }} ₽</strong></p>
      <button class="btn btn-danger btn-sm" @click="cancel(b)">Отменить бронь</button>
    </div>
  </div>

  <!-- Селлер/админ: таблица -->
  <div v-else class="card" style="padding: 0.4rem 0.6rem">
    <table>
      <thead>
        <tr>
          <th v-if="auth.role === 'admin'">Отель</th>
          <th>Клиент</th>
          <th>Номер</th>
          <th>Место</th>
          <th>Город</th>
          <th>Прибытие</th>
          <th>Суток</th>
          <th>Оплата</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="b in bookings" :key="b.id">
          <td v-if="auth.role === 'admin'">{{ b.hotel_name }}</td>
          <td>{{ b.client_name }}</td>
          <td>{{ b.room_number }} <span class="muted">эт. {{ b.floor }}</span></td>
          <td>{{ b.place_index }}</td>
          <td>{{ b.city }}</td>
          <td>{{ b.arrival_date }}</td>
          <td>{{ b.days }}</td>
          <td>{{ b.payment }} ₽</td>
          <td><button class="btn btn-danger btn-sm" @click="cancel(b)">Отменить</button></td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
