<script setup>
import { ref, onMounted } from 'vue'
import api from '../api/client'
import { useToasts } from '../stores/toasts'
import ModalDialog from '../components/ModalDialog.vue'

const toasts = useToasts()
const hotels = ref([])
const loading = ref(true)
const showModal = ref(false)
const editing = ref(null)
const form = ref({ name: '', address: '' })

async function load() {
  loading.value = true
  try {
    hotels.value = (await api.get('/api/hotels')).data
  } catch (e) {
    toasts.error(e.message)
  } finally {
    loading.value = false
  }
}

function openCreate() {
  editing.value = null
  form.value = { name: '', address: '' }
  showModal.value = true
}
function openEdit(h) {
  editing.value = h
  form.value = { name: h.name, address: h.address }
  showModal.value = true
}

async function save() {
  try {
    if (editing.value) {
      await api.put(`/api/hotels/${editing.value.id}`, form.value)
      toasts.success('Отель обновлён')
    } else {
      await api.post('/api/hotels', form.value)
      toasts.success('Отель добавлен')
    }
    showModal.value = false
    load()
  } catch (e) {
    toasts.error(e.message)
  }
}

async function remove(h) {
  if (!confirm(`Удалить отель «${h.name}» со всеми номерами и бронями?`)) return
  try {
    await api.delete(`/api/hotels/${h.id}`)
    toasts.success('Отель удалён')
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
      <h1>Отели</h1>
      <p class="muted">Управление гостиницами</p>
    </div>
    <button class="btn btn-primary" @click="openCreate">+ Добавить отель</button>
  </div>

  <p v-if="loading" class="muted">Загрузка…</p>
  <div v-else-if="hotels.length === 0" class="card empty">Пока нет отелей. Добавьте первый.</div>
  <div v-else class="grid grid-2">
    <div v-for="h in hotels" :key="h.id" class="card">
      <h3>{{ h.name }}</h3>
      <p class="muted" style="margin: 0.3rem 0 1rem">{{ h.address }}</p>
      <div class="row">
        <button class="btn btn-ghost btn-sm" @click="openEdit(h)">Изменить</button>
        <button class="btn btn-danger btn-sm" @click="remove(h)">Удалить</button>
      </div>
    </div>
  </div>

  <ModalDialog v-if="showModal" :title="editing ? 'Изменить отель' : 'Новый отель'" @close="showModal = false">
    <form @submit.prevent="save">
      <div class="field">
        <label>Название</label>
        <input v-model="form.name" placeholder="Гранд Отель" />
      </div>
      <div class="field">
        <label>Адрес</label>
        <input v-model="form.address" placeholder="г. Москва, ул. Тверская, 1" />
      </div>
      <button class="btn btn-primary" style="width: 100%">Сохранить</button>
    </form>
  </ModalDialog>
</template>
