<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useAuth } from '../composables/useAuth'
import { generateDeviceFingerprint } from '../utils/fingerprint'

const route = useRoute()
const { authFetch } = useAuth()

const pollId = route.params.id  // slug в роутере = id опроса

// Данные опроса
const poll = ref(null)

// Состояние раннера
const responseId  = ref(null)
const question    = ref(null)
const finished    = ref(false)
const loading     = ref(true)
const submitting  = ref(false)
const errorMsg    = ref('')
const progress    = ref(0)
const current     = ref(0)
const total       = ref(0)
const isLast      = ref(false)
const fingerprint = ref('')
const resultsUrl  = ref(null)

// Ответы
const singleSelected = ref(null)
const multiSelected  = ref([])
const textValue      = ref('')
const ratingValue    = ref(0)
const ratingHover    = ref(0)
const scaleValue     = ref(null)

const ratingLabels = { 1: 'Плохо', 2: 'Не очень', 3: 'Нормально', 4: 'Хорошо', 5: 'Отлично' }

const getCsrf = () => document.cookie.match(/csrftoken=([^;]+)/)?.[1] || ''

onMounted(async () => {
  try {
    // 1. Загружаем данные опроса (заголовок, описание)
    const pollRes = await authFetch(`/api/polls/${pollId}/`)
    if (!pollRes.ok) { errorMsg.value = 'Опрос не найден'; loading.value = false; return }
    poll.value = await pollRes.json()

    // 2. Генерируем fingerprint
    fingerprint.value = await generateDeviceFingerprint()

    // 3. Стартуем
    await start()
  } catch {
    errorMsg.value = 'Ошибка сети.'
    loading.value = false
  }
})

const start = async () => {
  try {
    const res = await authFetch(`/api/polls/${pollId}/start/`, {
      method: 'POST',
      body: JSON.stringify({ fingerprint: fingerprint.value }),
    })
    const data = await res.json()
    if (!res.ok) { errorMsg.value = data.error || 'Ошибка.'; return }
    responseId.value = data.response_id
    setQuestion(data)
  } catch {
    errorMsg.value = 'Ошибка сети.'
  } finally {
    loading.value = false
  }
}

const setQuestion = (data) => {
  question.value = data.question
  progress.value = data.progress
  current.value  = data.current
  total.value    = data.total
  isLast.value   = data.current === data.total
  resetAnswer()
}

const resetAnswer = () => {
  singleSelected.value = null
  multiSelected.value  = []
  textValue.value      = ''
  ratingValue.value    = 0
  ratingHover.value    = 0
  scaleValue.value     = null
}

const canSubmit = computed(() => {
  if (!question.value) return false
  if (!question.value.required) return true
  const t = question.value.type
  if (t === 'single')   return singleSelected.value !== null
  if (t === 'multiple') return multiSelected.value.length > 0
  if (t === 'text')     return textValue.value.trim().length > 0
  if (t === 'rating')   return ratingValue.value > 0
  if (t === 'scale')    return scaleValue.value !== null
  return false
})

const selectSingle = async (optId) => {
  singleSelected.value = optId
  await new Promise(r => setTimeout(r, 180))  // визуальная пауза как в Alpine
  await send({ option_ids: [optId] })
}

const toggleMulti = (optId) => {
  const idx = multiSelected.value.indexOf(optId)
  if (idx === -1) {
    const max = question.value.max_selections
    if (max && multiSelected.value.length >= max) multiSelected.value.shift()
    multiSelected.value.push(optId)
  } else {
    multiSelected.value.splice(idx, 1)
  }
}

const submit = async () => {
  if (!canSubmit.value) return
  const t = question.value.type
  let payload = {}
  if (t === 'multiple') payload = { option_ids: [...multiSelected.value] }
  if (t === 'text')     payload = { text_value: textValue.value.trim() }
  if (t === 'rating')   payload = { numeric_value: ratingValue.value }
  if (t === 'scale')    payload = { numeric_value: scaleValue.value }
  await send(payload)
}

const skip = async () => await send({ skip: true })

const send = async (extra) => {
  if (submitting.value) return
  submitting.value = true
  loading.value    = true
  try {
    const res = await authFetch(`/api/polls/${pollId}/answer/`, {
      method: 'POST',
      body: JSON.stringify({
        response_id:  responseId.value,
        question_id:  question.value.id,
        fingerprint:  fingerprint.value,
        ...extra,
      }),
    })
    const data = await res.json()
    if (!res.ok) { errorMsg.value = data.error || 'Ошибка.'; return }

    progress.value = data.progress
    finished.value = data.finished
    if (data.finished) {
      resultsUrl.value = data.results_url || null
      question.value   = null
    } else {
      setQuestion(data)
    }
  } catch {
    errorMsg.value = 'Ошибка сети. Попробуйте ещё раз.'
  } finally {
    submitting.value = false
    loading.value    = false
  }
}

const scaleRange = (min, max) => {
  const r = []
  for (let i = min; i <= max; i++) r.push(i)
  return r
}
</script>

<template>
  <div class="min-h-screen bg-base-100 py-10 px-4">
    <div class="max-w-xl mx-auto">

      <!-- Заголовок -->
      <div class="mb-6">
        <router-link
          to="/polls"
          class="inline-flex items-center gap-1.5 text-sm text-base-content/40 hover:text-secondary transition mb-3"
        >
          <i class="fas fa-chevron-left text-xs"></i> Все опросы
        </router-link>
        <template v-if="poll">
          <h1 class="text-2xl font-bold leading-tight">{{ poll.title }}</h1>
          <p v-if="poll.description" class="text-base-content/50 mt-1 text-sm">
            {{ poll.description }}
          </p>
        </template>
      </div>

      <!-- Прогресс -->
      <div v-if="total > 0 && !errorMsg" class="flex items-center gap-3 mb-5">
        <div class="flex-1">
          <progress class="progress progress-secondary w-full h-1.5" :value="progress" max="100"></progress>
        </div>
        <span class="text-xs font-medium text-base-content/40 whitespace-nowrap tabular-nums">
          {{ current }} / {{ total }}
        </span>
      </div>

      <!-- Загрузка -->
      <div v-if="loading" class="card bg-base-200 shadow-sm">
        <div class="card-body items-center py-12">
          <span class="loading loading-spinner loading-md text-secondary"></span>
          <span class="text-sm text-base-content/50 mt-2">Загрузка…</span>
        </div>
      </div>

      <!-- Ошибка -->
      <div v-else-if="errorMsg" class="alert alert-error shadow-sm">
        <i class="fas fa-circle-exclamation"></i>
        <span>{{ errorMsg }}</span>
        <router-link to="/" class="btn btn-ghost btn-xs">На главную</router-link>
      </div>

      <!-- Вопрос -->
      <Transition
        enter-active-class="transition ease-out duration-200"
        enter-from-class="opacity-0 translate-y-2"
        enter-to-class="opacity-100 translate-y-0"
      >
        <div
          v-if="question && !finished && !loading && !errorMsg"
          class="card bg-base-200 shadow-sm"
        >
          <div class="card-body gap-5">

            <!-- Текст вопроса -->
            <div>
              <div class="flex items-start justify-between gap-3">
                <p class="text-base font-semibold leading-snug">{{ question.text }}</p>
                <span v-if="!question.required" class="badge badge-ghost badge-sm shrink-0">
                  необязательный
                </span>
              </div>
              <p v-if="question.type === 'multiple'" class="text-xs text-base-content/40 mt-1">
                {{ question.max_selections ? `Выберите не более ${question.max_selections}` : 'Можно выбрать несколько' }}
              </p>
            </div>

            <!-- Single -->
            <div v-if="question.type === 'single'" class="flex flex-col gap-2">
              <button
                v-for="opt in question.options" :key="opt.id"
                :disabled="submitting"
                class="btn btn-outline btn-sm justify-start gap-3 text-left h-auto py-3 px-4 transition-all"
                :class="singleSelected === opt.id
                  ? 'btn-secondary border-secondary'
                  : 'border-base-300 hover:border-secondary hover:btn-secondary hover:btn-outline'"
                @click="!submitting && selectSingle(opt.id)"
              >
                <span
                  class="w-4 h-4 rounded-full border-2 shrink-0 flex items-center justify-center transition-all"
                  :class="singleSelected === opt.id ? 'border-secondary bg-secondary' : 'border-base-content/30'"
                >
                  <span v-if="singleSelected === opt.id" class="w-1.5 h-1.5 rounded-full bg-secondary-content"></span>
                </span>
                <span class="whitespace-normal font-normal">{{ opt.text }}</span>
              </button>
            </div>

            <!-- Multiple -->
            <div v-else-if="question.type === 'multiple'" class="flex flex-col gap-2">
              <label
                v-for="opt in question.options" :key="opt.id"
                class="btn btn-outline btn-sm justify-start gap-3 text-left h-auto py-3 px-4 cursor-pointer transition-all"
                :class="multiSelected.includes(opt.id)
                  ? 'btn-secondary border-secondary'
                  : 'border-base-300 hover:border-secondary'"
              >
                <input
                  type="checkbox"
                  :value="opt.id"
                  :checked="multiSelected.includes(opt.id)"
                  class="checkbox checkbox-secondary checkbox-sm shrink-0"
                  @change="toggleMulti(opt.id)"
                />
                <span class="whitespace-normal font-normal">{{ opt.text }}</span>
              </label>
            </div>

            <!-- Text -->
            <textarea
              v-else-if="question.type === 'text'"
              v-model="textValue"
              rows="4"
              placeholder="Введите ваш ответ…"
              class="textarea textarea-bordered w-full focus:textarea-secondary resize-none"
              :disabled="submitting"
            ></textarea>

            <!-- Rating -->
            <div v-else-if="question.type === 'rating'" class="flex flex-col items-center gap-3 py-2">
              <div class="flex gap-1">
                <button
                  v-for="star in [1,2,3,4,5]" :key="star"
                  type="button"
                  :disabled="submitting"
                  class="text-3xl transition-transform hover:scale-110 focus:outline-none"
                  :class="(ratingHover || ratingValue) >= star ? 'text-warning' : 'text-base-300'"
                  @click="ratingValue = star"
                  @mouseover="ratingHover = star"
                  @mouseleave="ratingHover = 0"
                >★</button>
              </div>
              <span class="text-sm text-base-content/50 h-5">
                {{ ratingLabels[ratingHover || ratingValue] || '' }}
              </span>
            </div>

            <!-- Scale -->
            <div v-else-if="question.type === 'scale'" class="flex flex-col gap-3 py-1">
              <div class="flex flex-wrap gap-2 justify-center">
                <button
                  v-for="n in scaleRange(question.scale_min, question.scale_max)" :key="n"
                  type="button"
                  :disabled="submitting"
                  class="btn btn-sm w-10 h-10 rounded-full font-semibold transition-all"
                  :class="scaleValue === n
                    ? 'btn-secondary scale-110 shadow-md'
                    : 'btn-outline border-base-300 hover:btn-secondary'"
                  @click="scaleValue = n"
                >{{ n }}</button>
              </div>
              <div class="flex justify-between text-xs text-base-content/40 px-1">
                <span>{{ question.scale_min_label || question.scale_min }}</span>
                <span>{{ question.scale_max_label || question.scale_max }}</span>
              </div>
              <p v-if="scaleValue !== null" class="text-center text-sm font-semibold text-secondary">
                Ваш выбор: {{ scaleValue }}
              </p>
            </div>

            <!-- Кнопки -->
            <div class="flex items-center gap-3 mt-1">
              <button
                v-if="question.type !== 'single'"
                :disabled="submitting || !canSubmit"
                class="btn btn-secondary flex-1"
                @click="submit"
              >
                <span v-if="submitting" class="loading loading-spinner loading-sm"></span>
                <span>{{ isLast ? 'Завершить' : 'Далее' }}</span>
                <i v-if="!submitting && !isLast" class="fas fa-chevron-right text-xs"></i>
              </button>

              <button
                v-if="!question.required"
                :disabled="submitting"
                class="btn btn-ghost btn-sm text-base-content/40"
                @click="skip"
              >
                Пропустить
              </button>
            </div>

          </div>
        </div>
      </Transition>

      <!-- Завершено -->
      <Transition
        enter-active-class="transition ease-out duration-300"
        enter-from-class="opacity-0 scale-95"
        enter-to-class="opacity-100 scale-100"
      >
        <div v-if="finished && !loading" class="card bg-base-200 shadow-sm">
          <div class="card-body items-center text-center py-10 gap-4">
            <div class="text-6xl">🎉</div>
            <div>
              <h2 class="card-title justify-center text-xl">Спасибо!</h2>
              <p class="text-base-content/50 text-sm mt-1">Ваш ответ сохранён</p>
            </div>
            <div class="card-actions flex-col w-full max-w-xs gap-2 mt-2">
              <a
                v-if="resultsUrl"
                :href="`/poll/${pollId}/results`"
                class="btn btn-secondary w-full gap-2"
              >
                <i class="fas fa-chart-bar"></i> Посмотреть результаты
              </a>
              <router-link to="/polls" class="btn btn-ghost w-full">
                Все опросы
              </router-link>
            </div>
          </div>
        </div>
      </Transition>

    </div>
  </div>
</template>