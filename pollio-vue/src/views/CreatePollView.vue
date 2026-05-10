<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuth } from '../composables/useAuth'

const router = useRouter()
const { authFetch } = useAuth()

const title         = ref('')
const description   = ref('')
const isOneTime     = ref(false)
const resultsPublic = ref(true)
const questions     = ref([])
const submitting    = ref(false)
const errorMsg      = ref('')

// ─── Вопросы ────────────────────────────────────────────────

const newQuestion = () => ({
  text: '', type: 'single', required: true,
  options: [{ text: '' }, { text: '' }],
  max_selections: null,
  scale_min: 1, scale_max: 10,
  scale_min_label: '', scale_max_label: '',
})

const addQuestion  = ()       => questions.value.push(newQuestion())
const removeQuestion = (i)    => questions.value.splice(i, 1)
const addOption    = (qi)     => questions.value[qi].options.push({ text: '' })
const removeOption = (qi, oi) => questions.value[qi].options.splice(oi, 1)

const onTypeChange = (q) => {
  if ((q.type === 'single' || q.type === 'multiple') && q.options.length < 2) {
    while (q.options.length < 2) q.options.push({ text: '' })
  }
}

const scalePreview = (q) => {
  const min = q.scale_min || 1
  const max = Math.min(q.scale_max || 10, min + 9)
  const r = []
  for (let i = min; i <= max; i++) r.push(i)
  if ((q.scale_max || 10) > max) r.push('…')
  return r
}

// ─── Валидация ───────────────────────────────────────────────

const validate = () => {
  if (!title.value.trim())        return 'Укажите название опроса.'
  if (!questions.value.length)    return 'Добавьте хотя бы один вопрос.'

  for (let qi = 0; qi < questions.value.length; qi++) {
    const q = questions.value[qi]
    if (!q.text.trim()) return `Вопрос ${qi + 1}: введите текст.`

    if (q.type === 'single' || q.type === 'multiple') {
      const valid = q.options.filter(o => o.text.trim())
      if (valid.length < 2) return `Вопрос ${qi + 1}: нужно минимум 2 варианта ответа.`
    }

    if (q.type === 'scale') {
      if (!Number.isInteger(q.scale_min) || !Number.isInteger(q.scale_max))
        return `Вопрос ${qi + 1}: задайте числовые значения шкалы.`
      if (q.scale_min >= q.scale_max)
        return `Вопрос ${qi + 1}: минимум должен быть меньше максимума.`
      if (q.scale_max - q.scale_min > 99)
        return `Вопрос ${qi + 1}: диапазон шкалы не более 100 значений.`
    }
  }
  return null
}

// ─── Отправка ────────────────────────────────────────────────

const submit = async () => {
  errorMsg.value = validate() || ''
  if (errorMsg.value) return

  submitting.value = true
  try {
    const res = await authFetch('/api/polls/create/', {
      method: 'POST',
      body: JSON.stringify({
        title:          title.value.trim(),
        description:    description.value.trim(),
        is_one_time:    isOneTime.value,
        private:        false,
        results_public: resultsPublic.value,
        questions:      questions.value.map(q => ({
          ...q,
          options:        q.options.filter(o => o.text.trim()),
          max_selections: q.max_selections || null,
        })),
      }),
    })

    const data = await res.json()
    if (res.ok && data.success) {
      router.push(`/poll/${data.poll_id}/results`)
    } else {
      errorMsg.value = data.error || 'Не удалось сохранить.'
    }
  } catch {
    errorMsg.value = 'Ошибка сети. Попробуйте ещё раз.'
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="min-h-screen bg-base-100 py-10 px-4">
    <div class="max-w-2xl mx-auto">

      <!-- Шапка -->
      <div class="mb-7">
        <router-link
          to="/polls"
          class="inline-flex items-center gap-1.5 text-sm text-base-content/40 hover:text-secondary transition mb-3"
        >
          <i class="fas fa-chevron-left text-xs"></i> Назад
        </router-link>
        <h1 class="text-2xl font-bold">Создать опрос</h1>
      </div>

      <!-- Ошибка -->
      <div v-if="errorMsg" class="alert alert-error mb-5 text-sm">
        <i class="fas fa-circle-exclamation"></i>
        <span>{{ errorMsg }}</span>
      </div>

      <!-- Основное -->
      <div class="card bg-base-200 mb-4">
        <div class="card-body gap-4">
          <h2 class="card-title text-sm font-semibold text-base-content/50 uppercase tracking-wide">Основное</h2>

          <label class="form-control">
            <div class="label pt-0"><span class="label-text">Название <span class="text-error">*</span></span></div>
            <input
              v-model="title"
              type="text" maxlength="255"
              placeholder="Например: Опрос об удовлетворённости"
              class="input input-bordered input-sm w-full focus:input-secondary"
            />
          </label>

          <label class="form-control">
            <div class="label pt-0"><span class="label-text">Описание</span></div>
            <textarea
              v-model="description"
              rows="2"
              placeholder="Краткое описание (необязательно)"
              class="textarea textarea-bordered textarea-sm resize-none focus:textarea-secondary"
            ></textarea>
          </label>

          <div class="flex flex-wrap gap-x-6 gap-y-3">
            <label class="label cursor-pointer gap-2 p-0">
              <input v-model="isOneTime" type="checkbox" class="checkbox checkbox-secondary checkbox-sm" />
              <span class="label-text">Одноразовый</span>
            </label>
            <label class="label cursor-pointer gap-2 p-0">
              <input v-model="resultsPublic" type="checkbox" class="checkbox checkbox-secondary checkbox-sm" />
              <span class="label-text">Результаты публичны</span>
            </label>
          </div>
        </div>
      </div>

      <!-- Вопросы -->
      <div class="card bg-base-200 mb-5">
        <div class="card-body gap-5">
          <div class="flex items-center justify-between">
            <h2 class="card-title text-sm font-semibold text-base-content/50 uppercase tracking-wide">Вопросы</h2>
            <button type="button" class="btn btn-secondary btn-xs gap-1" @click="addQuestion">
              <i class="fas fa-plus text-xs"></i> Добавить
            </button>
          </div>

          <!-- Пусто -->
          <div v-if="!questions.length" class="text-center py-8 text-base-content/30">
            <i class="fas fa-question-circle text-3xl opacity-40 block mb-2"></i>
            <p class="text-sm">Нет вопросов. Нажмите «Добавить».</p>
          </div>

          <!-- Список вопросов -->
          <div class="space-y-4">
            <div
              v-for="(q, qi) in questions" :key="qi"
              class="card bg-base-100 border border-base-300 shadow-none"
            >
              <div class="card-body p-4 gap-4">

                <!-- Заголовок вопроса -->
                <div class="flex items-center gap-2">
                  <span class="badge badge-secondary badge-sm shrink-0">{{ qi + 1 }}</span>
                  <input
                    v-model="q.text"
                    type="text" placeholder="Текст вопроса"
                    class="input input-bordered input-xs flex-1 focus:input-secondary"
                  />
                  <button type="button" class="btn btn-ghost btn-xs text-error" @click="removeQuestion(qi)">
                    <i class="fas fa-trash text-xs"></i>
                  </button>
                </div>

                <!-- Тип + обязательный -->
                <div class="flex flex-wrap items-center gap-3">
                  <select
                    v-model="q.type"
                    class="select select-bordered select-xs flex-1 min-w-40 focus:select-secondary"
                    @change="onTypeChange(q)"
                  >
                    <option value="single">Один вариант</option>
                    <option value="multiple">Несколько вариантов</option>
                    <option value="text">Свободный текст</option>
                    <option value="rating">Рейтинг (★ 1–5)</option>
                    <option value="scale">Числовая шкала</option>
                  </select>
                  <label class="label cursor-pointer gap-2 p-0">
                    <input v-model="q.required" type="checkbox" class="checkbox checkbox-xs checkbox-secondary" />
                    <span class="label-text text-xs">Обязательный</span>
                  </label>
                </div>

                <!-- Single / Multiple: варианты -->
                <template v-if="q.type === 'single' || q.type === 'multiple'">
                  <div class="space-y-2">
                    <label v-if="q.type === 'multiple'" class="flex items-center gap-2 text-xs text-base-content/50">
                      <span class="shrink-0">Макс. выборов:</span>
                      <input
                        v-model.number="q.max_selections"
                        type="number" min="1" max="20" placeholder="∞"
                        class="input input-bordered input-xs w-16 focus:input-secondary"
                      />
                      <span class="text-base-content/30">(пусто = без ограничений)</span>
                    </label>

                    <div v-for="(opt, oi) in q.options" :key="oi" class="flex items-center gap-2">
                      <span class="text-xs text-base-content/30 w-4 text-right shrink-0">{{ oi + 1 }}.</span>
                      <input
                        v-model="opt.text"
                        type="text" :placeholder="`Вариант ${oi + 1}`"
                        class="input input-bordered input-xs flex-1 focus:input-secondary"
                      />
                      <button type="button" class="btn btn-ghost btn-xs text-error px-1" @click="removeOption(qi, oi)">
                        <i class="fas fa-times text-xs"></i>
                      </button>
                    </div>

                    <button
                      type="button"
                      class="btn btn-ghost btn-xs w-full border border-dashed border-base-300 hover:border-secondary text-base-content/40 hover:text-secondary"
                      @click="addOption(qi)"
                    >
                      <i class="fas fa-plus text-xs"></i> Добавить вариант
                    </button>
                  </div>
                </template>

                <!-- Scale -->
                <template v-else-if="q.type === 'scale'">
                  <div class="grid grid-cols-2 gap-3">
                    <label class="form-control">
                      <div class="label py-0.5"><span class="label-text text-xs">Минимум</span></div>
                      <input v-model.number="q.scale_min" type="number" class="input input-bordered input-xs focus:input-secondary" />
                    </label>
                    <label class="form-control">
                      <div class="label py-0.5"><span class="label-text text-xs">Максимум</span></div>
                      <input v-model.number="q.scale_max" type="number" class="input input-bordered input-xs focus:input-secondary" />
                    </label>
                    <label class="form-control">
                      <div class="label py-0.5"><span class="label-text text-xs">Подпись мин.</span></div>
                      <input v-model="q.scale_min_label" type="text" placeholder="Совсем нет" class="input input-bordered input-xs focus:input-secondary" />
                    </label>
                    <label class="form-control">
                      <div class="label py-0.5"><span class="label-text text-xs">Подпись макс.</span></div>
                      <input v-model="q.scale_max_label" type="text" placeholder="Полностью согласен" class="input input-bordered input-xs focus:input-secondary" />
                    </label>
                    <div class="col-span-2">
                      <div class="flex flex-wrap gap-1.5 mt-1">
                        <div
                          v-for="n in scalePreview(q)" :key="n"
                          class="w-8 h-8 rounded-full border border-base-300 flex items-center justify-center text-xs text-base-content/50"
                        >{{ n }}</div>
                      </div>
                    </div>
                  </div>
                </template>

                <!-- Rating preview -->
                <template v-else-if="q.type === 'rating'">
                  <div class="flex items-center gap-1 text-base-content/30">
                    <span class="text-xs mr-1">Превью:</span>
                    <span class="text-lg">☆☆☆☆☆</span>
                  </div>
                </template>

                <!-- Text preview -->
                <template v-else-if="q.type === 'text'">
                  <div class="textarea textarea-bordered textarea-xs text-base-content/30 text-xs py-2 pointer-events-none">
                    Свободный ответ…
                  </div>
                </template>

              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Кнопка создать -->
      <button
        type="button"
        :disabled="submitting"
        class="btn btn-secondary w-full gap-2"
        @click="submit"
      >
        <span v-if="submitting" class="loading loading-spinner loading-sm"></span>
        <span>{{ submitting ? 'Сохранение…' : 'Создать опрос' }}</span>
      </button>

    </div>
  </div>
</template>