<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuth } from '../composables/useAuth'

const router = useRouter()
const { authFetch } = useAuth()

const title       = ref('')
const description = ref('')
const testType    = ref('quiz')
const isOneTime   = ref(false)
const results     = ref([])
const questions   = ref([])
const submitting  = ref(false)
const errorMsg    = ref('')

// ─── Результаты (только для personality) ─────────────────────

const addResult    = ()  => results.value.push({ title: '', description: '' })
const removeResult = (i) => {
  results.value.splice(i, 1)
  // Сбрасываем result_index у вариантов которые ссылались на удалённый или сдвигаем индекс
  questions.value.forEach(q => q.options.forEach(opt => {
    if (opt.result_index === i)      opt.result_index = null
    else if (opt.result_index > i)   opt.result_index--
  }))
}

// ─── Вопросы ─────────────────────────────────────────────────

const addQuestion    = ()  => questions.value.push({ text: '', options: [] })
const removeQuestion = (i) => questions.value.splice(i, 1)
const addOption      = (qi) => questions.value[qi].options.push({ text: '', is_correct: false, result_index: null })
const removeOption   = (qi, oi) => questions.value[qi].options.splice(oi, 1)

// ─── Валидация ────────────────────────────────────────────────

const validate = () => {
  if (!title.value.trim())      return 'Укажите название теста.'
  if (!questions.value.length)  return 'Добавьте хотя бы один вопрос.'

  for (let qi = 0; qi < questions.value.length; qi++) {
    const q = questions.value[qi]
    if (!q.text.trim())        return `Введите текст вопроса ${qi + 1}.`
    if (q.options.length < 2)  return `Вопрос ${qi + 1} должен иметь хотя бы 2 варианта.`

    for (let oi = 0; oi < q.options.length; oi++) {
      if (!q.options[oi].text.trim())
        return `Вопрос ${qi + 1}: введите текст варианта ${oi + 1}.`
    }

    if (testType.value === 'quiz') {
      if (!q.options.some(o => o.is_correct))
        return `Вопрос ${qi + 1}: отметьте хотя бы один правильный ответ.`
    }
  }

  if (testType.value === 'personality' && results.value.length < 2)
    return 'Для теста на тип личности нужно минимум 2 варианта результата.'

  return null
}

// ─── Отправка ─────────────────────────────────────────────────

const submit = async () => {
  errorMsg.value = validate() || ''
  if (errorMsg.value) return

  submitting.value = true
  try {
    const res = await authFetch('/api/test/create/', {
      method: 'POST',
      body: JSON.stringify({
        title:       title.value.trim(),
        description: description.value.trim(),
        test_type:   testType.value,
        is_one_time: isOneTime.value,
        private:     false,
        results:     results.value,
        questions:   questions.value,
      }),
    })

    const data = await res.json()
    if (res.ok && data.success) {
      router.push(`/test/${data.id}`)
    } else {
      errorMsg.value = data.error || 'Не удалось сохранить тест.'
    }
  } catch {
    errorMsg.value = 'Ошибка сети. Попробуйте ещё раз.'
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="min-h-screen py-10">
    <div class="container mx-auto">

      <!-- Шапка -->
      <div class="mb-7">
        <router-link
          to="/tests"
          class="inline-flex items-center gap-1.5 text-sm text-slate-400 hover:text-indigo-600 transition mb-3"
        >
          <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7"/>
          </svg>
          Назад
        </router-link>
        <h1 class="text-2xl font-bold text-slate-800">Создать тест</h1>
      </div>

      <!-- Ошибка -->
      <div
        v-if="errorMsg"
        class="mb-5 bg-red-50 border border-red-200 text-red-700 text-sm rounded-xl px-4 py-3 flex items-start gap-2.5"
      >
        <svg class="w-4 h-4 shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
        </svg>
        <span>{{ errorMsg }}</span>
      </div>

      <!-- Основное -->
      <div class="card bg-white rounded-2xl border border-slate-100 p-6 mb-4 gap-4 flex flex-col">
        <h2 class="text-sm font-semibold text-slate-500 uppercase tracking-wide">Основное</h2>

        <div>
          <label class="block text-sm font-medium text-slate-700 mb-1">
            Название <span class="text-red-400">*</span>
          </label>
          <input
            v-model="title"
            type="text" maxlength="255"
            placeholder="Например: Тест по Python"
            class="w-full input input-bordered text-sm focus:ring-2 focus:ring-secondary focus:border-transparent transition"
          />
        </div>

        <div>
          <label class="block text-sm font-medium text-slate-700 mb-1">Описание</label>
          <textarea
            v-model="description"
            rows="2"
            placeholder="Краткое описание теста (необязательно)"
            class="w-full textarea textarea-bordered resize-none text-sm focus:ring-2 focus:ring-secondary focus:border-transparent transition"
          ></textarea>
        </div>

        <div class="grid grid-cols-2 gap-4">
          <div>
            <label class="block text-sm font-medium text-slate-700 mb-1">Тип теста</label>
            <select
              v-model="testType"
              class="w-full select select-bordered text-sm focus:ring-2 focus:ring-secondary transition bg-white"
            >
              <option value="quiz">Тест с правильными ответами</option>
              <option value="personality">Тест на конкретный результат</option>
            </select>
          </div>
          <div class="flex items-center pt-6">
            <label class="flex items-center gap-2.5 cursor-pointer">
              <input v-model="isOneTime" type="checkbox" class="checkbox checkbox-sm" />
              <span class="text-sm text-slate-700">Одноразовый</span>
            </label>
          </div>
        </div>
      </div>

      <!-- Варианты результата (только personality) -->
      <Transition
        enter-active-class="transition ease-out duration-200"
        enter-from-class="opacity-0 -translate-y-2"
        enter-to-class="opacity-100 translate-y-0"
      >
        <div
          v-if="testType === 'personality'"
          class="bg-white rounded-2xl border border-slate-100 p-6 mb-4"
        >
          <div class="flex items-center justify-between mb-4">
            <h2 class="text-sm font-semibold text-slate-500 uppercase tracking-wide">
              Варианты результата
            </h2>
            <button type="button" class="btn btn-secondary btn-xs btn-ghost gap-1" @click="addResult">
              <i class="fas fa-plus"></i> Добавить результат
            </button>
          </div>

          <p v-if="!results.length" class="text-sm text-slate-400 py-3 text-center">
            Добавьте хотя бы два варианта результата
          </p>

          <div class="space-y-3">
            <div
              v-for="(r, ri) in results" :key="ri"
              class="border border-slate-200 rounded-xl p-4 flex items-start gap-3"
            >
              <span class="text-xs font-bold text-secondary w-5 shrink-0 pt-2">{{ ri + 1 }}.</span>
              <div class="flex-1 flex flex-col gap-2">
                <input
                  v-model="r.title"
                  type="text" placeholder="Название результата"
                  class="input input-bordered w-full text-sm focus:ring-2 focus:ring-secondary transition"
                />
                <textarea
                  v-model="r.description"
                  rows="1" placeholder="Описание (необязательно)"
                  class="textarea textarea-bordered w-full text-sm resize-none focus:ring-2 focus:ring-secondary transition"
                ></textarea>
              </div>
              <button type="button" class="btn btn-ghost btn-xs btn-error mt-1" @click="removeResult(ri)">
                <i class="fa fa-xmark"></i>
              </button>
            </div>
          </div>
        </div>
      </Transition>

      <!-- Вопросы -->
      <div class="bg-white rounded-2xl border border-slate-100 p-6 mb-5">
        <div class="flex items-center justify-between mb-4">
          <h2 class="text-sm font-semibold text-slate-500 uppercase tracking-wide">Вопросы</h2>
          <button type="button" class="btn btn-secondary btn-xs btn-ghost gap-1" @click="addQuestion">
            <i class="fas fa-plus"></i> Добавить вопрос
          </button>
        </div>

        <div v-if="!questions.length" class="text-center py-8 text-slate-400">
          <i class="fas fa-question-circle text-2xl mb-2 block"></i>
          <p class="text-sm">Вопросов пока нет.</p>
        </div>

        <div class="space-y-5">
          <div
            v-for="(q, qi) in questions" :key="qi"
            class="border border-slate-200 rounded-xl overflow-hidden"
          >
            <!-- Заголовок вопроса -->
            <div class="bg-slate-50 px-4 py-3 flex items-center gap-3 border-b border-slate-200">
              <span class="text-xs font-bold text-slate-400 shrink-0">Вопрос {{ qi + 1 }}</span>
              <input
                v-model="q.text"
                type="text" placeholder="Текст вопроса"
                class="input input-bordered w-full text-sm focus:ring-2 focus:ring-secondary transition"
              />
              <button type="button" class="btn btn-ghost btn-xs btn-error shrink-0" @click="removeQuestion(qi)">
                <i class="fas fa-trash"></i>
              </button>
            </div>

            <!-- Варианты ответа -->
            <div class="p-3 space-y-2">
              <div
                v-for="(opt, oi) in q.options" :key="oi"
                class="flex items-center gap-2.5"
              >
                <!-- Quiz: чекбокс правильного ответа -->
                <template v-if="testType === 'quiz'">
                  <label class="shrink-0 cursor-pointer" :title="opt.is_correct ? 'Правильный' : 'Отметить как правильный'">
                    <input v-model="opt.is_correct" type="checkbox" class="sr-only peer" />
                    <div class="w-5 h-5 rounded-full border-2 border-slate-300 peer-checked:border-emerald-500 peer-checked:bg-emerald-500 flex items-center justify-center transition">
                      <i class="fas fa-check text-white text-xs"></i>
                    </div>
                  </label>
                </template>

                <!-- Personality: выбор результата -->
                <template v-else>
                  <select
                    v-model="opt.result_index"
                    class="input input-bordered text-sm focus:ring-2 focus:ring-secondary transition bg-white shrink-0 max-w-[130px]"
                    :class="{ 'border-red-400': opt.result_index === null, 'opacity-50 cursor-not-allowed': !results.length }"
                    :disabled="!results.length"
                  >
                    <option :value="null">Результат не выбран</option>
                    <option
                      v-for="(r, ri) in results"
                      :key="ri"
                      :value="ri"
                    >{{ r.title || `Результат ${ri + 1}` }}</option>
                  </select>
                </template>

                <input
                  v-model="opt.text"
                  type="text" :placeholder="`Вариант ${oi + 1}`"
                  class="input input-bordered w-full text-sm focus:ring-2 focus:ring-secondary transition"
                />
                <button type="button" class="btn btn-ghost btn-xs btn-error shrink-0" @click="removeOption(qi, oi)">
                  <i class="fa fa-xmark"></i>
                </button>
              </div>

              <button
                type="button"
                class="w-full btn btn-outline btn-secondary btn-xs"
                @click="addOption(qi)"
              >
                <i class="fas fa-plus"></i> Добавить вариант
              </button>
            </div>

          </div>
        </div>
      </div>

      <!-- Создать -->
      <button
        type="button"
        :disabled="submitting"
        class="btn btn-secondary w-full"
        @click="submit"
      >
        <i v-if="submitting" class="fa-solid fa-spinner animate-spin"></i>
        <span>{{ submitting ? 'Сохранение…' : 'Создать тест' }}</span>
      </button>

    </div>
  </div>
</template>