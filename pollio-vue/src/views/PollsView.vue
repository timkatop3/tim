<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useAuth } from '../composables/useAuth'

const { authFetch, user: userAuth } = useAuth()

const loading   = ref(true)
const errorMsg  = ref('')
const all       = ref([])

// Фильтры
const search         = ref('')
const statusFilter   = ref('all')
const attemptsFilter = ref('all')
const resultsFilter  = ref('all')
const sortBy         = ref('newest')

onMounted(async () => {
  try {
    const res = await authFetch('/api/polls/')
    if (!res.ok) { errorMsg.value = 'Нет соединения с сервером!'; return }
    all.value = await res.json()
  } catch {
    errorMsg.value = 'Ошибка сети. Перезагрузите страницу'
  } finally {
    loading.value = false
  }
})

// Вычисляемый список — аналог apply() из Alpine
const visible = computed(() => {
  const q = search.value.trim().toLowerCase()

  let result = all.value.filter(p => {
    if (q && !p.title.toLowerCase().includes(q) && !p.description.toLowerCase().includes(q))
      return false
    if (statusFilter.value   === 'active'  && !p.is_active)     return false
    if (statusFilter.value   === 'closed'  &&  p.is_active)     return false
    if (attemptsFilter.value === 'one'     && !p.is_one_time)   return false
    if (attemptsFilter.value === 'multi'   &&  p.is_one_time)   return false
    if (resultsFilter.value  === 'public'  && !p.results_public) return false
    if (resultsFilter.value  === 'private' &&  p.results_public) return false
    return true
  })

  return result.slice().sort((a, b) => {
    switch (sortBy.value) {
      case 'oldest':     return a.id - b.id
      case 'alpha':      return a.title.localeCompare(b.title, 'ru')
      case 'alpha_desc': return b.title.localeCompare(a.title, 'ru')
      case 'questions':  return b.questions_count - a.questions_count
      default:           return b.id - a.id
    }
  })
})

const isFiltered = computed(() =>
  search.value !== '' ||
  statusFilter.value   !== 'all' ||
  attemptsFilter.value !== 'all' ||
  resultsFilter.value  !== 'all'
)

const reset = () => {
  search.value         = ''
  statusFilter.value   = 'all'
  attemptsFilter.value = 'all'
  resultsFilter.value  = 'all'
}

// Склонение числительных
const ru = (n, forms) => {
  const m10 = n % 10, m100 = n % 100
  if (m100 >= 11 && m100 <= 19) return `${n} ${forms[2]}`
  if (m10 === 1)                 return `${n} ${forms[0]}`
  if (m10 >= 2 && m10 <= 4)     return `${n} ${forms[1]}`
  return `${n} ${forms[2]}`
}
</script>

<template>
  <!-- Загрузка -->
  <div v-if="loading" class="w-screen h-screen flex z-99 items-center justify-center top-0 bg-base-100 fixed">
    <span class="text-4xl animate-spin"><i class="fa-solid fa-hourglass"></i></span>
  </div>

  <!-- Ошибка -->
  <div v-else-if="errorMsg" class="w-screen h-screen flex z-99 items-center justify-center top-0 bg-base-100 fixed">
    <div class="container card shadow-sm text-center p-5">
      <span class="text-8xl text-red-500"><i class="fa-solid fa-triangle-exclamation"></i></span>
      <span class="text-2xl font-bold">{{ errorMsg }}</span>
      <router-link to="/" class="btn btn-xs w-fit mx-auto btn-secondary m-5">На главную</router-link>
    </div>
  </div>

  <!-- Контент -->
  <div v-else class="min-h-screen py-10 px-4">
    <div class="container mx-auto">

      <!-- Заголовок -->
       <div class="flex items-center justify-between w-full">
      <div class="mb-8">
        <h1 class="text-3xl font-bold text-base-content">Опросы</h1>
        <p class="text-base-content/60 mt-1">{{ ru(all.length, ['опрос', 'опроса', 'опросов']) }}</p>
      </div>
      <div v-if="userAuth?.user.is_staff">
        <router-link to="/poll/create" class="btn btn-secondary"><i class="fas fa-plus"></i>Создать опрос</router-link>
      </div>
      </div>

      <!-- Фильтры -->
      <div class="card bg-base-100 shadow-sm border border-base-200 p-4 mb-6">
        <div class="flex flex-wrap gap-3">

          <!-- Поиск -->
          <label class="input input-bordered flex items-center gap-2 flex-1 min-w-48">
            <i class="fa-solid fa-magnifying-glass text-base-content/40"></i>
            <input
              v-model="search"
              type="text"
              placeholder="Поиск по названию..."
              class="grow"
            />
          </label>

          <!-- Статус -->
          <select v-model="statusFilter" class="select select-bordered">
            <option value="all">Все статусы</option>
            <option value="active">Активные</option>
            <option value="closed">Закрытые</option>
          </select>

          <!-- Попытки -->
          <select v-model="attemptsFilter" class="select select-bordered">
            <option value="all">Любые попытки</option>
            <option value="one">Одноразовые</option>
            <option value="multi">Многоразовые</option>
          </select>

          <!-- Результаты -->
          <select v-model="resultsFilter" class="select select-bordered">
            <option value="all">Все результаты</option>
            <option value="public">Публичные</option>
            <option value="private">Скрытые</option>
          </select>

          <!-- Сортировка -->
          <select v-model="sortBy" class="select select-bordered">
            <option value="newest">Сначала новые</option>
            <option value="oldest">Сначала старые</option>
            <option value="alpha">А → Я</option>
            <option value="alpha_desc">Я → А</option>
            <option value="questions">По вопросам</option>
          </select>

          <!-- Сбросить -->
          <button
            v-if="isFiltered"
            class="btn btn-ghost btn-square"
            title="Сбросить фильтры"
            @click="reset"
          >
            <i class="fa-solid fa-xmark"></i>
          </button>

        </div>
      </div>

      <!-- Счётчик результатов -->
      <p v-if="isFiltered" class="text-sm text-base-content/50 mb-4">
        Найдено: {{ ru(visible.length, ['опрос', 'опроса', 'опросов']) }}
      </p>

      <!-- Список опросов -->
      <div v-if="visible.length" class="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <router-link
          v-for="poll in visible"
          :key="poll.id"
          :to="`/poll/${poll.id}`"
          class="card bg-base-100 border border-base-200 shadow-sm hover:shadow-md transition-shadow group"
        >
          <div class="card-body p-5">

            <!-- Заголовок + статус -->
            <div class="flex items-start justify-between gap-2">
              <h3 class="card-title text-base font-semibold line-clamp-2 group-hover:text-secondary transition-colors">
                {{ poll.title }}
              </h3>
              <span
                class="badge badge-sm shrink-0"
                :class="poll.is_active ? 'badge-success' : 'badge-ghost'"
              >
                {{ poll.is_active ? 'Активен' : 'Закрыт' }}
              </span>
            </div>

            <!-- Описание -->
            <p v-if="poll.description" class="text-sm text-base-content/60 line-clamp-2 mt-1">
              {{ poll.description }}
            </p>

            <!-- Мета -->
            <div class="flex flex-wrap items-center gap-3 mt-3 text-xs text-base-content/50">
              <span>
                <i class="fa-regular fa-circle-question mr-1"></i>
                {{ ru(poll.questions_count, ['вопрос', 'вопроса', 'вопросов']) }}
              </span>
              <span>
                <i class="fa-regular fa-user mr-1"></i>
                {{ ru(poll.total_responses, ['ответ', 'ответа', 'ответов']) }}
              </span>
              <span v-if="poll.is_one_time" class="badge badge-xs badge-warning">
                Одноразовый
              </span>
              <span v-if="!poll.results_public" class="badge badge-xs badge-ghost">
                <i class="fa-solid fa-lock mr-1"></i>Скрытые итоги
              </span>
            </div>

          </div>
        </router-link>
      </div>

      <!-- Пусто -->
      <div v-else class="text-center py-16 bg-base-200/50 rounded-box border border-dashed border-base-300">
        <i class="fa-solid fa-filter text-3xl text-base-content/30 mb-3"></i>
        <p class="text-base-content/60">Ничего не найдено</p>
        <button v-if="isFiltered" class="btn btn-ghost btn-sm mt-4" @click="reset">
          Сбросить фильтры
        </button>
      </div>

    </div>
  </div>
</template>