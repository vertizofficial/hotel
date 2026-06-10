<script setup>
import { ref, onMounted } from 'vue'
import api from '../api/client'
import { useAuthStore } from '../stores/auth'
import { useToasts } from '../stores/toasts'

const auth = useAuthStore()
const toasts = useToasts()

const TYPE_LABELS = { single: 'Одноместный', double: 'Двухместный', triple: 'Трёхместный' }
const WEEKDAYS = [
  { v: 1, label: 'Понедельник' },
  { v: 2, label: 'Вторник' },
  { v: 3, label: 'Среда' },
  { v: 4, label: 'Четверг' },
  { v: 5, label: 'Пятница' },
  { v: 6, label: 'Суббота' },
  { v: 7, label: 'Воскресенье' },
]

const canAll = auth.role === 'seller' || auth.role === 'admin'
const hotels = ref([])

// 1. Стоимость места
const r1 = ref({ hotel_id: '', floor: 1, number: '', result: null })
// 2. Клиенты из города
const r2 = ref({ city: '', result: null })
// 3. Кто убирал номер
const r3 = ref({ booking_id: '', weekday: 1, result: null })
// 4. Свободные места и номера
const r4 = ref({ hotel_id: '', result: null })
// 5. Клиенты в одноместных
const r5 = ref({ result: null })
// 6. Общая выручка
const r6 = ref({ hotel_id: '', result: null })

async function loadHotels() {
  try {
    hotels.value = (await api.get('/api/hotels')).data
    if (hotels.value.length) {
      r1.value.hotel_id = hotels.value[0].id
    }
  } catch (e) {
    toasts.error(e.message)
  }
}

async function run(fn) {
  try {
    await fn()
  } catch (e) {
    toasts.error(e.message)
  }
}

const runPlaceCost = () =>
  run(async () => {
    const { hotel_id, floor, number } = r1.value
    r1.value.result = (
      await api.get('/api/reports/place-cost', { params: { hotel_id, floor, number } })
    ).data
  })

const runByCity = () =>
  run(async () => {
    r2.value.result = (
      await api.get('/api/reports/clients-by-city', { params: { city: r2.value.city } })
    ).data
  })

const runWhoCleaned = () =>
  run(async () => {
    r3.value.result = (
      await api.get('/api/reports/who-cleaned', {
        params: { booking_id: r3.value.booking_id, weekday: r3.value.weekday },
      })
    ).data
  })

const runAvailability = () =>
  run(async () => {
    const params = r4.value.hotel_id ? { hotel_id: r4.value.hotel_id } : {}
    r4.value.result = (await api.get('/api/reports/availability', { params })).data
  })

const runSingle = () =>
  run(async () => {
    r5.value.result = (await api.get('/api/reports/single-room-clients')).data
  })

const runRevenue = () =>
  run(async () => {
    const params = r6.value.hotel_id ? { hotel_id: r6.value.hotel_id } : {}
    r6.value.result = (await api.get('/api/reports/total-revenue', { params })).data
  })

const weekdayName = (v) => WEEKDAYS.find((d) => d.v === Number(v))?.label || v

onMounted(loadHotels)
</script>

<template>
  <div style="margin-bottom: 1.6rem">
    <h1>Отчёты</h1>
    <p class="muted">Аналитические запросы по гостинице</p>
  </div>

  <div class="grid grid-2">
    <!-- 1. Стоимость места -->
    <div class="card">
      <h3>Стоимость места</h3>
      <p class="muted" style="margin: 0.2rem 0 1rem">Цена одного места в номере по этажу и номеру</p>
      <div class="field">
        <label>Отель</label>
        <select v-model.number="r1.hotel_id">
          <option v-for="h in hotels" :key="h.id" :value="h.id">{{ h.name }}</option>
        </select>
      </div>
      <div class="row">
        <div class="field" style="flex: 1">
          <label>Этаж</label>
          <input v-model.number="r1.floor" type="number" min="0" />
        </div>
        <div class="field" style="flex: 1">
          <label>Номер</label>
          <input v-model="r1.number" placeholder="101" />
        </div>
      </div>
      <button class="btn btn-primary btn-sm" @click="runPlaceCost">Рассчитать</button>
      <div v-if="r1.result" class="card" style="background: var(--paper); margin-top: 1rem; padding: 0.9rem 1.1rem">
        <p style="margin: 0">{{ TYPE_LABELS[r1.result.type] }} · {{ r1.result.price_per_day }} ₽/сут за номер</p>
        <p style="margin: 0.3rem 0 0; font-size: 1.15rem"><strong>{{ r1.result.price_per_place }} ₽ за место</strong></p>
      </div>
    </div>

    <!-- 4. Свободные места и номера -->
    <div class="card">
      <h3>Свободные места и номера</h3>
      <p class="muted" style="margin: 0.2rem 0 1rem">Текущая загрузка гостиницы</p>
      <div class="field">
        <label>Отель (необязательно)</label>
        <select v-model.number="r4.hotel_id">
          <option value="">Все доступные</option>
          <option v-for="h in hotels" :key="h.id" :value="h.id">{{ h.name }}</option>
        </select>
      </div>
      <button class="btn btn-primary btn-sm" @click="runAvailability">Показать</button>
      <div v-if="r4.result" class="row" style="margin-top: 1rem">
        <span class="badge badge-green">Свободных мест: {{ r4.result.free_places }}</span>
        <span class="badge">Свободных номеров: {{ r4.result.free_rooms }}</span>
        <span class="badge badge-ink">Всего номеров: {{ r4.result.total_rooms }}</span>
      </div>
    </div>

    <!-- 2. Клиенты из города -->
    <div v-if="canAll" class="card">
      <h3>Клиенты из города</h3>
      <p class="muted" style="margin: 0.2rem 0 1rem">Все гости, прибывшие из указанного города</p>
      <div class="field">
        <label>Город</label>
        <input v-model="r2.city" placeholder="Москва" />
      </div>
      <button class="btn btn-primary btn-sm" @click="runByCity">Найти</button>
      <div v-if="r2.result" style="margin-top: 1rem">
        <p v-if="r2.result.length === 0" class="muted">Никого не найдено.</p>
        <ul v-else style="margin: 0; padding-left: 1.1rem">
          <li v-for="b in r2.result" :key="b.id">{{ b.client_name }} — номер {{ b.room_number }}</li>
        </ul>
      </div>
    </div>

    <!-- 6. Общая выручка -->
    <div v-if="canAll" class="card">
      <h3>Общая сумма оплат</h3>
      <p class="muted" style="margin: 0.2rem 0 1rem">Суммарная выручка по бронированиям</p>
      <div class="field">
        <label>Отель (необязательно)</label>
        <select v-model.number="r6.hotel_id">
          <option value="">Все ваши отели</option>
          <option v-for="h in hotels" :key="h.id" :value="h.id">{{ h.name }}</option>
        </select>
      </div>
      <button class="btn btn-primary btn-sm" @click="runRevenue">Посчитать</button>
      <div v-if="r6.result" class="card" style="background: var(--paper); margin-top: 1rem; padding: 0.9rem 1.1rem">
        <p style="margin: 0; font-size: 1.15rem"><strong>{{ r6.result.total_revenue }} ₽</strong></p>
        <p class="muted" style="margin: 0.2rem 0 0">по {{ r6.result.bookings }} бронированиям</p>
      </div>
    </div>

    <!-- 3. Кто убирал номер -->
    <div v-if="canAll" class="card">
      <h3>Кто убирал номер</h3>
      <p class="muted" style="margin: 0.2rem 0 1rem">Служащие, убиравшие этаж брони в заданный день</p>
      <div class="row">
        <div class="field" style="flex: 1">
          <label>ID брони</label>
          <input v-model.number="r3.booking_id" type="number" placeholder="1" />
        </div>
        <div class="field" style="flex: 1.4">
          <label>День недели</label>
          <select v-model.number="r3.weekday">
            <option v-for="d in WEEKDAYS" :key="d.v" :value="d.v">{{ d.label }}</option>
          </select>
        </div>
      </div>
      <button class="btn btn-primary btn-sm" @click="runWhoCleaned">Узнать</button>
      <div v-if="r3.result" style="margin-top: 1rem">
        <p class="muted" style="margin: 0 0 0.4rem">
          Номер {{ r3.result.room_number }}, этаж {{ r3.result.floor }}, {{ weekdayName(r3.result.weekday) }}:
        </p>
        <p v-if="r3.result.cleaners.length === 0" class="muted">В этот день уборки не было.</p>
        <div v-else class="row">
          <span v-for="c in r3.result.cleaners" :key="c.id" class="badge badge-ink">{{ c.full_name }}</span>
        </div>
      </div>
    </div>

    <!-- 5. Клиенты в одноместных -->
    <div v-if="canAll" class="card">
      <h3>Клиенты в одноместных</h3>
      <p class="muted" style="margin: 0.2rem 0 1rem">Гости, проживающие в одноместных номерах</p>
      <button class="btn btn-primary btn-sm" @click="runSingle">Показать список</button>
      <div v-if="r5.result" style="margin-top: 1rem">
        <p v-if="r5.result.length === 0" class="muted">Никого не найдено.</p>
        <ul v-else style="margin: 0; padding-left: 1.1rem">
          <li v-for="b in r5.result" :key="b.id">{{ b.client_name }} — номер {{ b.room_number }} (этаж {{ b.floor }})</li>
        </ul>
      </div>
    </div>
  </div>
</template>
