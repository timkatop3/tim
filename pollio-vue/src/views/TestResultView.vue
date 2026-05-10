<script setup>
import {ref, onMounted, computed} from 'vue'
import { useRoute } from 'vue-router';
import { useAuth } from '../composables/useAuth';

const route = useRoute();
const {authFetch} = useAuth();
const attempt = ref(null);
const loading = ref(true);
const errorMsg = ref('');

onMounted(async () => {
    try{
        const testRes = await authFetch(`/api/test/result/${route.params.id}`);
        if (!testRes.ok){
            errorMsg.value = 'Результат не найден';
            return;
        }
        attempt.value = await testRes.json();
    }
    catch (e){
        errorMsg.value = 'Ошибка сети! проверьте соединение.';
    }finally{
        loading.value = false;
    }
})
const resultIcons = ['🎉', '🏆', '⭐', '🎯', '🔥', '💡', '🦄', '🎊']
const resultIcon  = computed(() =>
  resultIcons[Math.floor(Math.random() * resultIcons.length)]
)
</script>

<template>
<div class="min-h-screen py-10 px-4">
  <div class="container mx-auto">
    <div v-if="loading">
        <span class="loading loading-spinner loading-xl"></span>
    </div>
    <div v-else-if="errorMsg">
    {{ errorMsg }}
    </div>
    <div v-else-if="attempt">
        <router-link to="/tests" class="inline-flex items-center gap-1.5 text-sm text-slate-400 hover:text-indigo-600 transition mb-6">
        <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7"/></svg>
        Все тесты
        </router-link>

        <div class="card bg-gradient-to-br from-secondary/80 to-secondary p-7 text-center mb-5 shadow-lg shadow-indigo-200">
        <div class="text-5xl mb-3">
            {{resultIcon}}
        </div>
            <div v-if="attempt.test.test_type == 'quiz'">
                <h1 class="text-2xl font-bold">{{ attempt.attempt.score }} из {{ attempt.test.total }}</h1>
                <p class="text-indigo-200 text-sm mt-1">
                {{ (attempt.attempt.score * 100) / attempt.test.total }}% правильных ответов
                </p>
            </div>
            <div v-else>
                <h1 class="text-2xl font-bold">
                {{ attempt.final_result.title }}
                </h1>
                <p v-if="attempt.final_result.description" class="text-indigo-100 text-sm mt-2 leading-relaxed max-w-xs mx-auto">
                    {{ attempt.final_result.description }}
                </p>
            </div>
        </div>

    <div class="flex items-center justify-between text-xs text-slate-400 mb-5 px-1">
      <span>{{ attempt.test.title }}</span>
      <span>{{ attempt.test.completed_at}}</span>
    </div>

      <div v-if="attempt.answers" class="space-y-3">
        <h2 class="text-sm font-semibold text-slate-500 uppercase tracking-wide px-1">Ваши ответы</h2>

          <div v-for="(answer, index) in attempt.answers" :key="answer.question.id" class="bg-white rounded-xl border overflow-hidden"
           :class="attempt.test.test_type == 'quiz' ? (answer.selected_option.is_correct ? 'border-emerald-200' : 'border-red-200') : 'border-slate-100'">
            <div class="px-4 py-3 border-b"
              :class="attempt.test.test_type == 'quiz' ? (answer.selected_option.is_correct ? 'border-emerald-100 bg-emerald-50/50' : 'border-red-100 bg-red-50/50') : 'border-slate-100'">
              <div class="flex items-start gap-2.5">
                    <template v-if="attempt.test.test_type == 'quiz'">
                        <template v-if="answer.selected_option.is_correct">
                            <span class="shrink-0 w-5 h-5 rounded-full bg-emerald-500 flex items-center justify-center mt-0.5">
                            <svg class="w-3 h-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M5 13l4 4L19 7"/></svg>
                            </span>
                        </template>
                        <template v-else>
                            <span class="shrink-0 w-5 h-5 rounded-full bg-red-400 flex items-center justify-center mt-0.5">
                            <svg class="w-3 h-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M6 18L18 6M6 6l12 12"/></svg>
                            </span>
                        </template>
                    </template>
                    <template v-else>
                  
                  <span class="shrink-0 w-5 h-5 rounded-full bg-secondary/20 flex items-center justify-center mt-0.5 text-xs text-secondary font-bold">{{ index + 1 }}</span>
               
                    </template>
                <p class="text-slate-700 text-sm font-medium leading-snug">{{ answer.question.text }}</p>
              </div>
            </div>
            <div class="px-4 py-3">
              <p class="text-sm text-slate-600">
                <span class="text-slate-400 text-xs">Ваш ответ: </span>
                {{ answer.selected_option.text }}
              </p>
            </div>
          </div>
      </div>

    <div class="mt-6 flex gap-3">
      <a v-if="!attempt.test.is_one_time" :href="`/test/${attempt.test.id}`"
         class="btn btn-secondary flex-1"
         :disabled="attempt.test.is_one_time" :title="attempt.test.is_one_time ? 'Этот тест можно пройти только один раз' : ''">
        Пройти ещё раз
      </a>
      <router-link to="/tests"
         class="btn btn-outline flex-1">
        Все тесты
      </router-link>
    </div>
    </div>
  </div>
</div>
</template>