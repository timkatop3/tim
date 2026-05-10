<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuth } from '../composables/useAuth'

const route  = useRoute()
const router = useRouter()
const { authFetch } = useAuth()

const pollId  = route.params.id
const data    = ref(null)
const loading = ref(true)
const errorMsg = ref('')
const ddopen = ref(false)

onMounted(async () => {
  try {
    const res = await authFetch(`/api/polls/${pollId}/results/`)
    const json = await res.json()
    if (!res.ok) { errorMsg.value = json.error || 'Ошибка загрузки'; return }
    data.value = json
  } catch {
    errorMsg.value = 'Ошибка сети. Перезагрузите страницу.'
  } finally {
    loading.value = false
  }
})

// Toggle active
const toggleActive = async () => {
  try {
    const res  = await authFetch(`/api/polls/${pollId}/toggle/`, { method: 'POST' })
    const json = await res.json()
    if (res.ok) data.value.poll.is_active = json.is_active
  } catch { alert('Ошибка сети') }
}

// Delete
const deletePoll = async () => {
  if (!confirm('Удалить опрос?')) return
  try {
    const res = await authFetch(`/api/polls/${pollId}/delete/`, { method: 'DELETE' })
    if (res.ok) router.push('/polls')
  } catch { alert('Ошибка сети') }
}

// {% widthratio avg max 100 %} → Vue
const scalePercent = (avg, max) => max ? Math.round((avg / max) * 100) : 0

// Иконка типа вопроса
const typeIcon = {
  single:   'fa-circle-dot',
  multiple: 'fa-check-square',
  text:     'fa-align-left',
  rating:   'fa-star',
  scale:    'fa-sliders',
}
const typeLabel = {
  single:   'Один вариант',
  multiple: 'Несколько',
  text:     'Текст',
  rating:   'Рейтинг',
  scale:    'Шкала',
}
</script>

<template>
  <!-- Загрузка -->
  <div v-if="loading" class="w-screen h-screen flex items-center justify-center bg-base-100">
    <span class="loading loading-spinner loading-lg text-secondary"></span>
  </div>

  <!-- Ошибка -->
  <div v-else-if="errorMsg" class="w-screen h-screen flex items-center justify-center bg-base-100">
    <div class="card shadow-sm text-center p-8">
      <span class="text-8xl text-red-500 mb-4"><i class="fa-solid fa-triangle-exclamation"></i></span>
      <span class="text-2xl font-bold">{{ errorMsg }}</span>
      <router-link to="/polls" class="btn btn-secondary btn-sm mt-5 mx-auto w-fit">Все опросы</router-link>
    </div>
  </div>

  <!-- Контент -->
  <div v-else-if="data" class="min-h-screen bg-base-100 py-10 px-4">
    <div class="max-w-2xl mx-auto">

      <router-link
        to="/polls"
        class="inline-flex items-center gap-1.5 text-sm text-base-content/40 hover:text-secondary transition mb-6"
      >
        <i class="fas fa-chevron-left text-xs"></i> Все опросы
      </router-link>

      <!-- Шапка опроса -->
      <div class="card bg-gradient-to-br from-primary to-secondary text-primary-content shadow-lg mb-6">
        <div class="card-body">
          <div class="flex items-start justify-between gap-4">
            <div>
              <h1 class="card-title text-xl font-bold">{{ data.poll.title }}</h1>
              <p v-if="data.poll.description" class="opacity-80 text-sm mt-1">
                {{ data.poll.description }}
              </p>
            </div>

            <!-- Меню владельца -->
            <div v-if="data.is_owner" class="dropdown flex flex-col items-end"  >
              <div @click="ddopen = !ddopen" role="button" class="btn btn-ghost btn-sm btn-circle text-primary-content/70">
                <i class="fas fa-ellipsis-v"></i>
              </div>
              <ul v-if="ddopen" class="dropdown-content menu bg-base-100 text-base-content rounded-box z-10 w-48 p-2 shadow">
                <li>
                  <button class="text-sm" @click="toggleActive">
                    <i class="fas w-4" :class="data.poll.is_active ? 'fa-lock' : 'fa-lock-open'"></i>
                    {{ data.poll.is_active ? 'Закрыть приём' : 'Открыть приём' }}
                  </button>
                </li>
                <li>
                  <button class="text-error text-sm" @click="deletePoll">
                    <i class="fas fa-trash w-4"></i> Удалить
                  </button>
                </li>
              </ul>
            </div>
          </div>

          <!-- Статистика -->
          <div class="stats stats-horizontal bg-primary-content/10 rounded-xl mt-3 shadow-none text-primary-content">
            <div class="stat py-3 px-5">
              <div class="stat-title text-primary-content/60 text-xs">Завершили</div>
              <div class="stat-value text-2xl">{{ data.total_complete }}</div>
            </div>
            <div class="stat py-3 px-5">
              <div class="stat-title text-primary-content/60 text-xs">Начали</div>
              <div class="stat-value text-2xl">{{ data.total_started }}</div>
            </div>
            <div class="stat py-3 px-5">
              <div class="stat-title text-primary-content/60 text-xs">Завершений</div>
              <div class="stat-value text-2xl">{{ data.completion_rate }}%</div>
            </div>
            <div class="stat py-3 px-5">
              <div class="stat-title text-primary-content/60 text-xs">Вопросов</div>
              <div class="stat-value text-2xl">{{ data.poll.questions_count }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- Пройти / Закрыт -->
      <div class="mb-6">
        <router-link
          v-if="data.poll.is_active"
          :to="`/poll/${pollId}`"
          class="btn btn-secondary w-full gap-2"
        >
          <i class="fas fa-play"></i> Пройти опрос
        </router-link>
        <div v-else class="alert alert-warning">
          <i class="fas fa-lock"></i>
          <span>Опрос закрыт и не принимает новые ответы.</span>
        </div>
      </div>

      <!-- Вопросы -->
      <div v-if="data.questions.length" class="space-y-4">
        <div
          v-for="(stat, index) in data.questions"
          :key="stat.id"
          class="card bg-base-200 shadow-sm"
        >
          <div class="card-body gap-4">

            <!-- Заголовок вопроса -->
            <div class="flex items-start justify-between gap-3">
              <div class="flex items-start gap-3">
                <div class="badge badge-primary badge-sm mt-0.5 shrink-0">{{ index + 1 }}</div>
                <div>
                  <p class="font-semibold leading-snug">{{ stat.text }}</p>
                  <div class="flex items-center gap-2 mt-1">
                    <span class="badge badge-ghost badge-xs">
                      <i class="fas mr-1" :class="typeIcon[stat.type]"></i>
                      {{ typeLabel[stat.type] }}
                    </span>
                    <span v-if="!stat.required" class="badge badge-ghost badge-xs opacity-50">
                      необязательный
                    </span>
                  </div>
                </div>
              </div>
              <div class="shrink-0 text-right">
                <div class="text-lg font-bold">{{ stat.total_answers }}</div>
                <div class="text-xs text-base-content/40">
                  {{ stat.type === 'text' ? 'ответов' : 'ответили' }}
                </div>
              </div>
            </div>

            <div class="divider my-0"></div>

            <!-- Single / Multiple -->
            <template v-if="stat.type === 'single' || stat.type === 'multiple'">
              <div v-if="stat.total_answers > 0" class="space-y-3">
                <div v-for="opt in stat.options" :key="opt.id" class="space-y-1">
                  <div class="flex items-center justify-between text-sm gap-2">
                    <span class="truncate" :title="opt.text">{{ opt.text }}</span>
                    <span class="shrink-0 font-semibold tabular-nums text-base-content/70">
                      {{ opt.count }}
                      <span class="text-xs font-normal text-base-content/40">({{ opt.pct }}%)</span>
                    </span>
                  </div>
                  <progress
                    class="progress progress-secondary h-2 w-full"
                    :value="opt.count"
                    :max="stat.max_count"
                  ></progress>
                </div>
              </div>
              <p v-else class="text-sm text-base-content/40 text-center py-4">Ответов пока нет</p>
            </template>

            <!-- Text -->
            <template v-else-if="stat.type === 'text'">
              <div v-if="stat.text_answers?.length" class="space-y-2 max-h-64 overflow-y-auto pr-1">
                <div
                  v-for="(answer, i) in stat.text_answers" :key="i"
                  class="bg-base-100 rounded-xl px-4 py-2.5 text-sm leading-relaxed border border-base-300"
                >
                  {{ answer }}
                </div>
                <p v-if="stat.total_answers > 100" class="text-xs text-base-content/40 text-center">
                  Показаны последние 100 ответов из {{ stat.total_answers }}
                </p>
              </div>
              <p v-else class="text-sm text-base-content/40 text-center py-4">Ответов пока нет</p>
            </template>

            <!-- Rating -->
            <template v-else-if="stat.type === 'rating'">
              <div v-if="stat.total_answers > 0" class="flex flex-col items-center gap-4">
                <div class="text-center">
                  <div class="text-4xl font-bold text-warning">{{ stat.avg }}</div>
                  <div class="flex justify-center gap-0.5 mt-1">
                    <span
                      v-for="i in 5" :key="i"
                      class="text-xl"
                      :class="i <= Math.round(stat.avg) ? 'text-warning' : 'text-base-300'"
                    >★</span>
                  </div>
                  <div class="text-xs text-base-content/40 mt-1">
                    средняя оценка из {{ stat.total_answers }} ответов
                  </div>
                </div>
                <div class="w-full space-y-2">
                  <div
                    v-for="[star, count] in Object.entries(stat.distribution)"
                    :key="star"
                    class="flex items-center gap-3"
                  >
                    <span class="text-sm font-medium w-3 text-warning text-right">{{ star }}</span>
                    <span class="text-warning text-sm">★</span>
                    <div class="flex-1">
                      <progress
                        class="progress progress-warning h-2 w-full"
                        :value="count"
                        :max="stat.total_answers"
                      ></progress>
                    </div>
                    <span class="text-xs text-base-content/50 w-6 text-right tabular-nums">{{ count }}</span>
                  </div>
                </div>
              </div>
              <p v-else class="text-sm text-base-content/40 text-center py-4">Ответов пока нет</p>
            </template>

            <!-- Scale -->
            <template v-else-if="stat.type === 'scale'">
              <div v-if="stat.total_answers > 0" class="space-y-4">
                <div class="flex items-center justify-between">
                  <div>
                    <span class="text-xs text-base-content/40 block">Среднее значение</span>
                    <span class="text-2xl font-bold text-secondary">{{ stat.avg }}</span>
                    <span class="text-sm text-base-content/50"> / {{ stat.scale_max }}</span>
                  </div>
                  <!-- radial-progress через inline style -->
                  <div
                    class="radial-progress text-secondary text-sm font-bold"
                    :style="`--value:${scalePercent(stat.avg, stat.scale_max)};--size:3.5rem;`"
                    role="progressbar"
                  >
                    {{ stat.avg }}
                  </div>
                </div>
                <div
                  v-if="stat.scale_min_label || stat.scale_max_label"
                  class="flex justify-between text-xs text-base-content/40 px-1"
                >
                  <span>{{ stat.scale_min }}{{ stat.scale_min_label ? ` — ${stat.scale_min_label}` : '' }}</span>
                  <span>{{ stat.scale_max }}{{ stat.scale_max_label ? ` — ${stat.scale_max_label}` : '' }}</span>
                </div>
                <div class="space-y-1.5">
                  <template
                    v-for="[val, count] in Object.entries(stat.distribution)"
                    :key="val"
                  >
                    <div v-if="count > 0" class="flex items-center gap-2">
                      <span class="text-xs font-medium text-base-content/60 w-5 text-right shrink-0">{{ val }}</span>
                      <div class="flex-1">
                        <progress
                          class="progress progress-secondary h-1.5 w-full"
                          :value="count"
                          :max="stat.total_answers"
                        ></progress>
                      </div>
                      <span class="text-xs text-base-content/40 w-5 text-right tabular-nums shrink-0">{{ count }}</span>
                    </div>
                  </template>
                </div>
              </div>
              <p v-else class="text-sm text-base-content/40 text-center py-4">Ответов пока нет</p>
            </template>

          </div>
        </div>
      </div>

      <!-- Нет вопросов -->
      <div v-else class="text-center py-16 text-base-content/40">
        <i class="fas fa-list-ul text-4xl opacity-20 mb-4 block"></i>
        <p>Вопросов в опросе нет</p>
      </div>

    </div>
  </div>
</template>