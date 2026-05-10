<script setup>
import { ref, onMounted } from 'vue'
import api from '../api'
import { useAuth } from '../composables/useAuth'

const { authFetch, user: authUser } = useAuth()

const tests = ref([])
const loading = ref(true)

onMounted(async () => {
  try {
    const res = await api.get('/tests/')
    tests.value = res.data
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
})
</script>

<template>
<div class="min-h-screen bg-base-100 py-10">
  <div class="container mx-auto">

    <div class="flex items-center justify-between mb-8">
      <div>
        <h1 class="text-2xl font-bold text-neutral">Тесты</h1>
        <p class="text-sm text-secondary mt-0.5">
          тестов: {{ tests.length }}
        </p>
      </div>
        <router-link v-if="authUser?.user.is_staff" to="/test/create" 
           class="btn btn-secondary">
          <i class="fas fa-plus"></i>
          Создать тест
        </router-link>
      
    </div>

      <ul v-if="tests" class="list">
          <a v-for="test in tests" :key="test.id" :href="`/test/${test.id}`"
             class="list-row hover:bg-base-200 group">
            <div class="flex items-start justify-between gap-4">
              <div class="flex-1 min-w-0">
                <div class="flex items-center gap-2 flex-wrap mb-1.5">
                  <h2 class="font-semibold group-hover:text-secondary transition truncate">
                    {{ test.title }}
                  </h2>
                    <span v-if="test.test_type == 'quiz'" class="text-xs font-medium bg-blue-100 text-blue-700 px-2 py-0.5 rounded-full">Тест</span>
                    <span v-else class="text-xs font-medium bg-violet-100 text-violet-700 px-2 py-0.5 rounded-full">Выбор результата</span>
                    <span v-if="test.is_one_time" class="text-xs font-medium bg-amber-100 text-amber-700 px-2 py-0.5 rounded-full">1 попытка</span>
                </div>
                  <p v-if="test.description" class="text-sm text-slate-500 line-clamp-2 leading-relaxed">{{ test.description }}</p>
                <div class="flex items-center gap-3 mt-3 text-xs text-slate-400">
                    <span v-if="test.owner && test.owner.username" class="flex items-center gap-1">
                      <i class="fas fa-user"></i>
                      {{ test.owner.username }}
                    </span>
                  <span class="flex items-center gap-1">
                    <i class="fas fa-list"></i>
                    вопросов: {{ test.questions.length }}
                  </span>
                </div>
              </div>
            </div>
            <div>
              <i class="fas fa-chevron-right group-hover:text-secondary transition"></i>
            </div>
          </a>
      </ul>
      <div v-else class="text-center py-20 text-slate-400">
        <svg class="w-12 h-12 mx-auto mb-4 opacity-30" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
        <p class="font-medium">Тестов пока нет</p>
          <a v-if="authUser?.user && authUser?.user.is_stuff" href="{% url 'create_test' %}" class="mt-3 inline-block text-sm text-indigo-600 hover:underline">Создать первый тест</a>
      </div>
  </div>
</div>

</template>