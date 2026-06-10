<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '../api/client'
import { useAuthStore } from '../stores/auth'
import { useToasts } from '../stores/toasts'
import ModalDialog from '../components/ModalDialog.vue'

const auth = useAuthStore()
const toasts = useToasts()

const TYPE_LABELS = { single: 'Одноместный', double: 'Двухместный', triple: 'Трёхместный' }

const rooms = ref([])
const hotels = ref([])
const loading = ref(true)
const canManage = computed(() => auth.role === 'seller' || auth.role === 'admin')

// --- управление номерами (селлер/админ) ---
const showRoom = ref(false)
const editing = ref(null)
const roomForm = ref({ hotel_id: '', number: '', floor: 1, type: 'single', price_per_day: 3000 })

// --- бронирование (гость) ---
const showBook = ref(false)
const bookRoom = ref(null)
const bookForm = ref({ passport_number: '', city: '', arrival_date: '', days: 1 })

async function load() {
  loading.value = true
  try {
    rooms.value = (await api.get('/api/rooms')).data
    if (canManage.value) {
      hotels.value = (await api.get('/api/hotels')).data
    }
  } catch (e) {
    toasts.error(e.message)
  } finally {
    loading.value = false
  }
}

function hotelName(id) {
  const h = hotels.value.find((x) => x.id === id)
  return h ? h.name : `Отель #${id}`
}

// ---- CRUD номеров ----
function openCreate() {
  editing.value = null
  roomForm.value = {
    hotel_id: hotels.value[0]?.id || '',
    number: '',
    floor: 1,
    type: 'single',
    price_per_day: 3000,
  }
  showRoom.value = true
}
function openEdit(r) {
  editing.value = r
  roomForm.value = {
    hotel_id: r.hotel_id,
    number: r.number,
    floor: r.floor,
    type: r.type,
    price_per_day: r.price_per_day,
  }
  showRoom.value = true
}
async function saveRoom() {
  try {
    const payload = {
      hotel_id: Number(roomForm.value.hotel_id),
      number: roomForm.value.number,
      floor: Number(roomForm.value.floor),
      type: roomForm.value.type,
      price_per_day: Number(roomForm.value.price_per_day),
    }
    if (editing.value) {
      await api.put(`/api/rooms/${editing.value.id}`, payload)
      toasts.success('Номер обновлён')
    } else {
      await api.post('/api/rooms', payload)
      toasts.success('Номер добавлен')
    }
    showRoom.value = false
    load()
  } catch (e) {
    toasts.error(e.message)
  }
}
async function removeRoom(r) {
  if (!confirm(`Удалить номер ${r.number}?`)) return
  try {
    await api.delete(`/api/rooms/${r.id}`)
    toasts.success('Номер удалён')
    load()
  } catch (e) {
    toasts.error(e.message)
  }
}

// ---- Бронирование ----
function openBook(r) {
  bookRoom.value = r
  bookForm.value = { passport_number: '', city: '', arrival_date: '', days: 1 }
  showBook.value = true
}
const placePrice = computed(() => {
  if (!bookRoom.value) return 0
  return Math.round((bookRoom.value.price_per_day / bookRoom.value.capacity) * 100) / 100
})
const bookTotal = computed(() => placePrice.value * (Number(bookForm.value.days) || 0))

async function submitBooking() {
  try {
    await api.post('/api/bookings', {
      room_id: bookRoom.value.id,
      passport_number: bookForm.value.passport_number,
      city: bookForm.value.city,
      arrival_date: bookForm.value.arrival_date,
      days: Number(bookForm.value.days),
    })
    toasts.success('Место забронировано')
    showBook.value = false
    load()
  } catch (e) {
    toasts.error(e.message)
  }
}

onMounted(load)
</script>

<template>
  <div class="row between" style="margin-bottom: 1.6rem">
    <div>
      <h1>Номера</h1>
      <p class="muted">
        {{ canManage ? 'Управление номерным фондом' : 'Выберите номер и забронируйте место' }}
      </p>
    </div>
    <button v-if="canManage" class="btn btn-primary" @click="openCreate">+ Добавить номер</button>
  </div>

  <p v-if="loading" class="muted">Загрузка…</p>
  <div v-else-if="rooms.length === 0" class="card empty">Номеров пока нет.</div>
  <div v-else class="grid grid-2">
    <div v-for="r in rooms" :key="r.id" class="card">
      <div class="row between" style="align-items: flex-start">
        <div>
          <h3>Номер {{ r.number }}</h3>
          <p class="muted" style="margin: 0.2rem 0">Этаж {{ r.floor }}</p>
        </div>
        <span class="badge">{{ TYPE_LABELS[r.type] }}</span>
      </div>
      <p style="margin: 0.6rem 0 0.2rem"><strong>{{ r.price_per_day }} ₽</strong> / сутки за номер</p>
      <p class="muted" style="margin: 0">{{ Math.round((r.price_per_day / r.capacity) * 100) / 100 }} ₽ за место · мест: {{ r.capacity }}</p>
      <p style="margin: 0.5rem 0 1rem">
        <span :class="['badge', r.free_places > 0 ? 'badge-green' : 'badge-red']">
          Свободно мест: {{ r.free_places }} из {{ r.capacity }}
        </span>
      </p>
      <div class="row">
        <button
          v-if="!canManage"
          class="btn btn-primary btn-sm"
          :disabled="r.free_places <= 0"
          @click="openBook(r)"
        >
          Забронировать
        </button>
        <template v-if="canManage">
          <button class="btn btn-ghost btn-sm" @click="openEdit(r)">Изменить</button>
          <button class="btn btn-danger btn-sm" @click="removeRoom(r)">Удалить</button>
        </template>
      </div>
    </div>
  </div>

  <!-- Модалка номера (селлер/админ) -->
  <ModalDialog v-if="showRoom" :title="editing ? 'Изменить номер' : 'Новый номер'" @close="showRoom = false">
    <form @submit.prevent="saveRoom">
      <div class="field">
        <label>Отель</label>
        <select v-model="roomForm.hotel_id">
          <option v-for="h in hotels" :key="h.id" :value="h.id">{{ h.name }}</option>
        </select>
      </div>
      <div class="row">
        <div class="field" style="flex: 1">
          <label>Номер</label>
          <input v-model="roomForm.number" placeholder="101" />
        </div>
        <div class="field" style="flex: 1">
          <label>Этаж</label>
          <input v-model.number="roomForm.floor" type="number" min="0" />
        </div>
      </div>
      <div class="row">
        <div class="field" style="flex: 1">
          <label>Тип</label>
          <select v-model="roomForm.type">
            <option value="single">Одноместный</option>
            <option value="double">Двухместный</option>
            <option value="triple">Трёхместный</option>
          </select>
        </div>
        <div class="field" style="flex: 1">
          <label>Цена за сутки, ₽</label>
          <input v-model.number="roomForm.price_per_day" type="number" min="0" step="100" />
        </div>
      </div>
      <button class="btn btn-primary" style="width: 100%">Сохранить</button>
    </form>
  </ModalDialog>

  <!-- Модалка бронирования (гость) -->
  <ModalDialog v-if="showBook" :title="`Бронь · номер ${bookRoom.number}`" @close="showBook = false">
    <form @submit.prevent="submitBooking">
      <div class="field">
        <label>Номер паспорта</label>
        <input v-model="bookForm.passport_number" placeholder="4500 123456" />
      </div>
      <div class="field">
        <label>Город прибытия</label>
        <input v-model="bookForm.city" placeholder="Москва" />
      </div>
      <div class="row">
        <div class="field" style="flex: 1">
          <label>Дата прибытия</label>
          <input v-model="bookForm.arrival_date" type="date" />
        </div>
        <div class="field" style="flex: 1">
          <label>Суток</label>
          <input v-model.number="bookForm.days" type="number" min="1" max="365" />
        </div>
      </div>
      <div class="card" style="background: var(--paper); padding: 0.9rem 1.1rem; margin-bottom: 1rem">
        <p class="muted" style="margin: 0 0 0.2rem">Цена за место: {{ placePrice }} ₽ × {{ bookForm.days || 0 }} сут.</p>
        <p style="margin: 0; font-size: 1.1rem"><strong>К оплате: {{ bookTotal }} ₽</strong></p>
      </div>
      <button class="btn btn-primary" style="width: 100%">Подтвердить бронь</button>
    </form>
  </ModalDialog>
</template>
