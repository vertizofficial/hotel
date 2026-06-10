<script setup>
import { ref, onMounted } from 'vue'
import api from '../api/client'
import { useToasts } from '../stores/toasts'
import ModalDialog from '../components/ModalDialog.vue'

const toasts = useToasts()

const WEEKDAYS = [
  { v: 1, label: 'Пн' },
  { v: 2, label: 'Вт' },
  { v: 3, label: 'Ср' },
  { v: 4, label: 'Чт' },
  { v: 5, label: 'Пт' },
  { v: 6, label: 'Сб' },
  { v: 7, label: 'Вс' },
]
const weekdayLabel = (v) => WEEKDAYS.find((d) => d.v === v)?.label || v

const employees = ref([])
const hotels = ref([])
const loading = ref(true)
const showModal = ref(false)
const editing = ref(null)
const form = ref({ hotel_id: '', full_name: '', schedule: [] })

async function load() {
  loading.value = true
  try {
    employees.value = (await api.get('/api/employees')).data
    hotels.value = (await api.get('/api/hotels')).data
  } catch (e) {
    toasts.error(e.message)
  } finally {
    loading.value = false
  }
}

function hotelName(id) {
  return hotels.value.find((h) => h.id === id)?.name || `Отель #${id}`
}

function openHire() {
  editing.value = null
  form.value = { hotel_id: hotels.value[0]?.id || '', full_name: '', schedule: [{ floor: 1, weekday: 1 }] }
  showModal.value = true
}
function openEdit(emp) {
  editing.value = emp
  form.value = {
    hotel_id: emp.hotel_id,
    full_name: emp.full_name,
    schedule: emp.schedule.map((s) => ({ floor: s.floor, weekday: s.weekday })),
  }
  showModal.value = true
}
function addRow() {
  form.value.schedule.push({ floor: 1, weekday: 1 })
}
function removeRow(i) {
  form.value.schedule.splice(i, 1)
}

async function save() {
  try {
    const payload = {
      hotel_id: Number(form.value.hotel_id),
      full_name: form.value.full_name,
      schedule: form.value.schedule.map((s) => ({ floor: Number(s.floor), weekday: Number(s.weekday) })),
    }
    if (editing.value) {
      await api.put(`/api/employees/${editing.value.id}`, {
        full_name: payload.full_name,
        schedule: payload.schedule,
      })
      toasts.success('Данные служащего обновлены')
    } else {
      await api.post('/api/employees', payload)
      toasts.success('Служащий принят на работу')
    }
    showModal.value = false
    load()
  } catch (e) {
    toasts.error(e.message)
  }
}

async function fire(emp) {
  if (!confirm(`Уволить служащего «${emp.full_name}»?`)) return
  try {
    await api.delete(`/api/employees/${emp.id}`)
    toasts.success('Служащий уволен')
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
      <h1>Служащие</h1>
      <p class="muted">Персонал уборки и график по этажам</p>
    </div>
    <button class="btn btn-primary" @click="openHire">+ Принять служащего</button>
  </div>

  <p v-if="loading" class="muted">Загрузка…</p>
  <div v-else-if="employees.length === 0" class="card empty">Служащих пока нет.</div>
  <div v-else class="grid grid-2">
    <div v-for="emp in employees" :key="emp.id" class="card">
      <h3>{{ emp.full_name }}</h3>
      <p class="muted" style="margin: 0.2rem 0 0.8rem">{{ hotelName(emp.hotel_id) }}</p>
      <p v-if="emp.schedule.length === 0" class="muted">График не задан</p>
      <div v-else class="row" style="margin-bottom: 1rem">
        <span v-for="s in emp.schedule" :key="s.id" class="badge badge-ink">
          {{ weekdayLabel(s.weekday) }} · этаж {{ s.floor }}
        </span>
      </div>
      <div class="row">
        <button class="btn btn-ghost btn-sm" @click="openEdit(emp)">График</button>
        <button class="btn btn-danger btn-sm" @click="fire(emp)">Уволить</button>
      </div>
    </div>
  </div>

  <ModalDialog
    v-if="showModal"
    :title="editing ? `График · ${editing.full_name}` : 'Приём служащего'"
    @close="showModal = false"
  >
    <form @submit.prevent="save">
      <div v-if="!editing" class="field">
        <label>Отель</label>
        <select v-model="form.hotel_id">
          <option v-for="h in hotels" :key="h.id" :value="h.id">{{ h.name }}</option>
        </select>
      </div>
      <div class="field">
        <label>ФИО</label>
        <input v-model="form.full_name" placeholder="Иванова Мария Петровна" />
      </div>

      <label>График уборки</label>
      <div v-for="(row, i) in form.schedule" :key="i" class="row" style="margin-bottom: 0.6rem">
        <select v-model.number="row.weekday" style="flex: 1">
          <option v-for="d in WEEKDAYS" :key="d.v" :value="d.v">{{ d.label }}</option>
        </select>
        <input v-model.number="row.floor" type="number" min="0" placeholder="этаж" style="flex: 1" />
        <button type="button" class="btn btn-danger btn-sm" @click="removeRow(i)">✕</button>
      </div>
      <button type="button" class="btn btn-ghost btn-sm" style="margin-bottom: 1.2rem" @click="addRow">
        + День уборки
      </button>

      <button class="btn btn-primary" style="width: 100%">Сохранить</button>
    </form>
  </ModalDialog>
</template>
