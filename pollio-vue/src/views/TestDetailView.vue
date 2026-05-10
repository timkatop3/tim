<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useAuth } from '../composables/useAuth'
import { generateDeviceFingerprint } from '../utils/fingerprint'

const route = useRoute()
const { authFetch } = useAuth()

// Данные теста
const test        = ref(null)
// Состояние раннера
const attemptId   = ref(null)
const question    = ref(null)
const finished    = ref(false)
const result      = ref(null)
const loading     = ref(true)
const answering   = ref(false)
const errorMsg    = ref('')
const progress    = ref(0)
const current     = ref(0)
const total       = ref(0)
const fingerprint = ref('')

const showProgress = computed(() => loading.value || current.value > 0)

// Загружаем тест по slug, потом стартуем
onMounted(async () => {
  try {
    // 1. Получаем данные теста (нужен id для start/answer)
    const testRes = await authFetch(`/api/tests/${route.params.id}/`)
    if (!testRes.ok) {
      errorMsg.value = 'Тест не найден'
      return
    }
    test.value = await testRes.json()

    // 2. Генерируем fingerprint
    fingerprint.value = await generateDeviceFingerprint()

    // 3. Стартуем тест
    await startTest()
  } catch (e) {
    errorMsg.value = 'Ошибка сети. Проверьте соединение.'
  } finally {
    loading.value = false
  }
})

const startTest = async () => {
  const res = await authFetch(`/api/tests/${test.value.id}/start/`, {
    method: 'POST',
    body: JSON.stringify({ fingerprint: fingerprint.value }),
  })

  const data = await res.json()
  if (!res.ok) { errorMsg.value = data.error || 'Ошибка загрузки теста.'; return }

  attemptId.value = data.attempt_id
  question.value  = data.question
  progress.value  = data.progress
  current.value   = data.current
  total.value     = data.total
}

const submitAnswer = async (optionId) => {
  if (answering.value) return
  answering.value = true
  loading.value   = true

  try {
    const res = await authFetch(`/api/tests/${test.value.id}/answer/`, {
      method: 'POST',
      body: JSON.stringify({
        option_id:   optionId,
        attempt_id:  attemptId.value,
        fingerprint: fingerprint.value,
      }),
    })

    const data = await res.json()
    if (!res.ok) { errorMsg.value = data.error || 'Произошла ошибка.'; return }

    progress.value = data.progress
    finished.value = data.finished

    if (data.finished) {
      result.value   = data.result
      question.value = null
    } else {
      question.value = data.question
      current.value  = data.current
      total.value    = data.total
    }
  } catch {
    errorMsg.value = 'Ошибка сети. Попробуйте ещё раз.'
  } finally {
    loading.value   = false
    answering.value = false
  }
}

// Иконки для экрана результата (аналог {% random_animated_icon %})
const resultIcons = ['🎉', '🏆', '⭐', '🎯', '🔥', '💡', '🦄', '🎊']
const resultIcon  = computed(() =>
  resultIcons[Math.floor(Math.random() * resultIcons.length)]
)
</script>

<template>
  <div class="min-h-screen bg-slate-50 py-10 px-4">
    <div class="container mx-auto">

      <!-- Заголовок -->
      <div class="mb-6">
        <router-link
          to="/tests"
          class="inline-flex items-center gap-1.5 text-sm text-slate-400 hover:text-secondary transition mb-3"
        >
          <i class="fa fa-arrow-left"></i>
          Все тесты
        </router-link>
        <template v-if="test">
          <h1 class="text-2xl font-bold text-neutral leading-tight">{{ test.title }}</h1>
          <p v-if="test.description" class="text-slate-500 mt-1 text-sm">{{ test.description }}</p>
        </template>
      </div>

      <!-- Прогресс-бар -->
      <div v-if="showProgress" class="flex items-center gap-3 mb-5">
        <div class="flex-1 bg-secondary/30 w-full rounded-full h-2 overflow-hidden">
          <div
            class="bg-secondary h-full rounded-full transition-all duration-500 ease-out"
            :style="`width: ${progress}%`"
          ></div>
        </div>
        <span v-if="total" class="text-xs font-medium text-slate-400 whitespace-nowrap">
          {{ current }} / {{ total }}
        </span>
      </div>

      <!-- Загрузка -->
      <div v-if="loading" class="bg-white rounded-2xl shadow-sm border border-slate-100 p-8 flex justify-center">
        <div class="flex flex-col items-center gap-3 text-slate-400">
          <div class="w-8 h-8 border-[3px] border-secondary/30 border-t-secondary rounded-full animate-spin"></div>
          <span class="text-sm">Загрузка…</span>
        </div>
      </div>

      <!-- Ошибка -->
      <div
        v-else-if="errorMsg"
        class="bg-white rounded-2xl shadow-sm border border-red-100 p-8 text-center"
      >
        <div class="text-3xl mb-3"><i class="fas fa-exclamation-triangle text-red-400"></i></div>
        <p class="text-slate-700 font-medium">{{ errorMsg }}</p>
        <router-link to="/" class="btn btn-secondary btn-xs btn-ghost mt-4">На главную</router-link>
      </div>

      <!-- Вопрос -->
      <Transition
        enter-active-class="transition ease-out duration-250"
        enter-from-class="opacity-0 translate-y-3"
        enter-to-class="opacity-100 translate-y-0"
      >
        <div
          v-if="question && !finished && !loading && !errorMsg"
          class="bg-white rounded-2xl shadow-sm border border-slate-100 overflow-hidden"
        >
          <div class="p-6 border-b border-slate-50">
            <p class="text-lg font-semibold text-slate-800 leading-snug">{{ question.text }}</p>
          </div>
          <div class="p-4 grid gap-2">
            <button
              v-for="opt in question.options"
              :key="opt.id"
              :disabled="answering"
              class="group w-full text-left px-4 py-3.5 rounded-xl border border-slate-200
                     hover:border-secondary hover:bg-secondary/20 hover:text-indigo-800
                     active:scale-[0.99] transition-all duration-150 text-slate-700
                     disabled:opacity-50 disabled:cursor-not-allowed
                     focus:outline-none focus-visible:ring-2 focus-visible:ring-secondary
                     focus-visible:ring-offset-2 cursor-pointer"
              @click="submitAnswer(opt.id)"
            >
              <span class="flex items-center gap-3">
                <span class="shrink-0 w-6 h-6 rounded-full border border-slate-300 group-hover:border-secondary transition-colors flex items-center justify-center">
                  <span class="w-2 h-2 rounded-full bg-secondary opacity-0 group-hover:opacity-100 transition-opacity"></span>
                </span>
                <span>{{ opt.text }}</span>
              </span>
            </button>
          </div>
        </div>
      </Transition>

      <!-- Результат -->
      <Transition
        enter-active-class="transition ease-out duration-300"
        enter-from-class="opacity-0 scale-95"
        enter-to-class="opacity-100 scale-100"
      >
        <div
          v-if="finished && result && !loading"
          class="bg-white rounded-2xl shadow-sm border border-slate-100 overflow-hidden"
        >
          <div class="bg-gradient-to-br from-secondary/80 to-secondary p-8 text-center">
            <div class="text-5xl mb-3">{{ resultIcon }}</div>
            <h2 class="text-xl font-bold text-white">
              {{ result.title || 'Тест завершён!' }}
            </h2>
            <p v-if="result.score != null" class="text-indigo-200 mt-1 text-sm">
              Правильных ответов:
              <span class="font-bold">{{ result.score }}</span>
              из {{ result.total }}
            </p>
          </div>
          <div class="p-6">
            <p v-if="result.description" class="text-slate-600 text-sm mb-5 leading-relaxed">
              {{ result.description }}
            </p>
            <!-- Жёсткая ссылка — результаты на Django-странице -->
            <a
              :href="`/test/result/${result.attempt_id}`"
              class="btn btn-secondary btn-block w-full"
            >
              Подробные результаты
            </a>
          </div>
        </div>
      </Transition>

    </div>
  </div>
</template>