import { reactive } from 'vue'

// Простое хранилище тостов для обратной связи пользователю.
const state = reactive({ items: [] })
let seq = 0

export function useToasts() {
  function push(message, type = 'info') {
    const id = ++seq
    state.items.push({ id, message, type })
    setTimeout(() => remove(id), 3500)
  }
  function remove(id) {
    const i = state.items.findIndex((t) => t.id === id)
    if (i !== -1) state.items.splice(i, 1)
  }
  return {
    items: state.items,
    success: (m) => push(m, 'success'),
    error: (m) => push(m, 'error'),
    info: (m) => push(m, 'info'),
    remove,
  }
}
