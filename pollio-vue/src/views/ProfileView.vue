<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuth } from '../composables/useAuth'

const router = useRouter()
const { authFetch, logout, user: authUser } = useAuth()

const profile        = ref(null)
const stats          = ref(null)
const createdTests   = ref([])
const createdPolls   = ref([])
const completedTests = ref([])
const completedPolls = ref([])
const loading        = ref(true)
const error          = ref(null)
const activeTab = ref('tests') // 'tests' | 'polls' | 'completed' | 'settings'

onMounted(async () => {
  try {
    const res  = await authFetch('/api/profile/')
    const data = await res.json()
    if (!res.ok) throw new Error(data.error || 'Ошибка загрузки')

    profile.value        = data.profile
    stats.value          = data.stats
    createdTests.value   = data.created_tests
    createdPolls.value   = data.created_polls
    completedTests.value = data.completed_tests
    completedPolls.value = data.completed_polls
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
})

// Первая буква email для аватара
const avatarLetter = computed(() =>
  authUser.value?.user?.email?.[0]?.toUpperCase() || '?'
)

const handleLogout = async () => {
  await logout()
  router.push('/login')
}
</script>

<template>
  <div class="max-w-6xl mx-auto px-4 py-8 space-y-8">

    <!-- Загрузка -->
    <div v-if="loading" class="flex justify-center py-20">
      <span class="loading loading-spinner loading-lg text-primary"></span>
    </div>

    <!-- Ошибка -->
    <div v-else-if="error" class="alert alert-error">
      <i class="fa-solid fa-triangle-exclamation"></i>
      <span>{{ error }}</span>
    </div>

    <template v-else>

      <!-- ========== ШАПКА ПРОФИЛЯ ========== -->
      <div class="card bg-base-100 shadow-sm">
        <div class="card-body md:flex-row items-center gap-6">

          <!-- Аватар -->
          <div class="avatar placeholder shrink-0">
            <div class="bg-primary text-primary-content rounded-full w-20 h-20 ring flex items-center justify-center ring-primary/20">
              <span class="text-4xl font-bold">{{ avatarLetter }}</span>
            </div>
          </div>

          <!-- Имя и бейджи -->
          <div class="flex-1 text-center md:text-left">
            <h1 class="text-2xl font-bold text-base-content">{{ authUser?.user.email }}</h1>
            <p class="text-sm text-base-content/60 mt-1">
              {{ profile?.aboutMe || 'Участник платформы Pollio' }}
            </p>
            <div class="flex flex-wrap gap-2 justify-center md:justify-start mt-2">
              <span v-if="profile?.age" class="badge badge-ghost gap-1">
                <i class="fa-solid fa-cake-candles"></i> {{ profile.age }}
              </span>
              <span v-if="profile?.gender" class="badge badge-ghost gap-1">
                <i class="fa-solid fa-venus-mars"></i> {{ profile.gender }}
              </span>
              <span v-if="authUser?.user.is_staff" class="badge badge-warning gap-1">
                <i class="fa-solid fa-shield-halved"></i> Админ
              </span>
            </div>
          </div>

          <!-- Статистика -->
          <div class="stats stats-vertical sm:stats-horizontal shadow bg-base-200 w-full sm:w-auto">
            <div class="stat px-3">
              <div class="stat-title text-xs">Тестов создано</div>
              <div class="stat-value text-primary text-xl">{{ stats?.created_tests ?? 0 }}</div>
            </div>
            <div class="stat px-3">
              <div class="stat-title text-xs">Тестов пройдено</div>
              <div class="stat-value text-secondary text-xl">{{ stats?.completed_tests ?? 0 }}</div>
            </div>
            <div class="stat px-3">
              <div class="stat-title text-xs">Опросов создано</div>
              <div class="stat-value text-accent text-xl">{{ stats?.created_polls ?? 0 }}</div>
            </div>
            <div class="stat px-3">
              <div class="stat-title text-xs">Опросов пройдено</div>
              <div class="stat-value text-info text-xl">{{ stats?.completed_polls ?? 0 }}</div>
            </div>
          </div>

        </div>
      </div>

      <!-- ========== ТАБЫ ========== -->
    <div class="tabs tabs-lift">
        <!-- Таб 1: Мои тесты -->
         <div class="menu menu-horizontal px-1 border-b border-base-300 gap-2">
        <a
        class="btn btn-ghost tab"
        :class="{ 'btn-active': activeTab === 'tests' }"
        @click="activeTab = 'tests'"
        >Мои тесты</a>
        <a
        class="btn btn-ghost tab"
        :class="{ 'btn-active': activeTab === 'polls' }"
        @click="activeTab = 'polls'"
        >Мои опросы</a>
        <a
        class="btn btn-ghost tab"
        :class="{ 'btn-active': activeTab === 'completed' }"
        @click="activeTab = 'completed'"
        >Пройденные тесты и опросы</a>
        <a
        class="btn btn-ghost tab"
        :class="{ 'btn-active': activeTab === 'settings' }"
        @click="activeTab = 'settings'"
        >Настройки аккаунта</a>
        </div>

        <div class="tab-content bg-base-100 border-base-300 p-6">
            <template v-if="activeTab === 'tests'">
          <div v-if="createdTests.length" class="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div
              v-for="test in createdTests" :key="test.id"
              class="card bg-base-100 shadow-sm hover:shadow-md transition-shadow border border-base-200"
            >
              <div class="card-body p-4">
                <div class="flex items-start justify-between gap-2">
                  <h3 class="font-semibold text-base-content line-clamp-2">{{ test.title }}</h3>
                  <span class="badge badge-xs badge-primary">
                    {{ test.test_type.slice(0, 6) }}
                  </span>
                </div>
                <p class="text-xs text-base-content/50 mt-1">
                  <i class="fa-regular fa-clock"></i> {{ test.created_at }}
                </p>
                <div class="card-actions justify-end mt-3 pt-3 border-t border-base-200">
                  <router-link :to="`/test/${test.slug}`" class="btn btn-ghost btn-xs">
                    Открыть
                  </router-link>
                </div>
              </div>
            </div>
          </div>

          <div v-if="stats?.created_tests > 9" class="text-center mt-4">
            <router-link to="/tests" class="btn btn-ghost btn-sm">Показать все тесты →</router-link>
          </div>

          <!-- Пусто -->
          <div v-if="!createdTests.length" class="text-center py-12 bg-base-200/50 rounded-box border border-dashed border-base-300">
            <i class="fa-solid fa-pen-to-square text-3xl text-base-content/30 mb-3"></i>
            <p class="text-base-content/60">Вы ещё не создали тестов</p>
            <router-link to="/create-test" class="btn btn-primary btn-sm mt-4">
              Создать первый тест
            </router-link>
          </div>
          </template>
          <template v-else-if="activeTab === 'polls'">
            <div class="tab-content bg-base-100 border-base-300 p-6">
          <div v-if="createdPolls.length" class="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div
              v-for="poll in createdPolls" :key="poll.id"
              class="card bg-base-100 shadow-sm hover:shadow-md transition-shadow border border-base-200"
            >
              <div class="card-body p-4">
                <div class="flex items-start justify-between gap-2">
                  <h3 class="font-semibold text-base-content line-clamp-2">{{ poll.title }}</h3>
                  <span class="badge badge-xs" :class="poll.is_active ? 'badge-success' : 'badge-ghost'">
                    {{ poll.is_active ? 'Активен' : 'Закрыт' }}
                  </span>
                </div>
                <p class="text-xs text-base-content/50 mt-1">
                  <i class="fa-regular fa-comment-dots"></i> {{ poll.total_responses }} ответов
                </p>
                <div class="card-actions justify-end mt-3 pt-3 border-t border-base-200">
                  <router-link :to="`/poll/${poll.id}/results`" class="btn btn-ghost btn-xs">
                    Статистика
                  </router-link>
                </div>
              </div>
            </div>
          </div>

          <div v-if="stats?.created_polls > 9" class="text-center mt-4">
            <router-link to="/polls" class="btn btn-ghost btn-sm">Показать все опросы →</router-link>
          </div>

          <div v-if="!createdPolls.length" class="text-center py-12 bg-base-200/50 rounded-box border border-dashed border-base-300">
            <i class="fa-solid fa-chart-pie text-3xl text-base-content/30 mb-3"></i>
            <p class="text-base-content/60">Вы ещё не создали опросов</p>
            <router-link to="/create-poll" class="btn btn-accent btn-sm mt-4">
              Создать первый опрос
            </router-link>
          </div>
        </div>
        </template>
        <template v-else-if="activeTab === 'completed'">
            <div class="tab-content bg-base-100 border-base-300 p-6 space-y-6">

          <h3 class="text-lg font-semibold text-base-content/80 border-l-4 border-secondary pl-3">
            Пройденные тесты
          </h3>
          <div v-if="completedTests.length" class="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div
              v-for="attempt in completedTests" :key="attempt.id"
              class="card bg-base-100 shadow-sm border border-base-200"
            >
              <div class="card-body p-4">
                <h4 class="font-semibold text-sm line-clamp-2">{{ attempt.test.title }}</h4>
                <div class="mt-3">
                  <div class="flex justify-between text-xs mb-1">
                    <span class="text-base-content/50">Результат</span>
                    <span class="font-bold" :class="attempt.score ? 'text-secondary' : 'text-base-content/60'">
                      {{ attempt.score ?? '—' }} баллов
                      <template v-if="attempt.final_result"> → {{ attempt.final_result }}</template>
                    </span>
                  </div>
                  <progress
                    class="progress progress-secondary w-full h-1.5"
                    :value="attempt.score ?? 0"
                    max="10"
                  ></progress>
                </div>
                <p class="text-xs text-base-content/40 mt-2">
                  <i class="fa-regular fa-calendar-check"></i> {{ attempt.completed_at }}
                </p>
              </div>
            </div>
          </div>
          <p v-else class="text-sm text-base-content/50 italic">Пока нет пройденных тестов</p>

          <h3 class="text-lg font-semibold text-base-content/80 border-l-4 border-info pl-3 mt-6">
            Пройденные опросы
          </h3>
          <div v-if="completedPolls.length" class="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div
              v-for="response in completedPolls" :key="response.id"
              class="card bg-base-100 shadow-sm border border-base-200"
            >
              <div class="card-body p-4">
                <h4 class="font-semibold text-sm line-clamp-2">{{ response.poll.title }}</h4>
                <p class="text-xs text-base-content/40 mt-2">
                  <i class="fa-regular fa-calendar-check"></i> {{ response.completed_at }}
                </p>
                <div class="card-actions justify-end mt-2">
                  <span v-if="!response.poll.results_public" class="text-xs text-base-content/40 italic">
                    Результаты скрыты автором
                  </span>
                </div>
              </div>
            </div>
          </div>
          <p v-else class="text-sm text-base-content/50 italic">Пока нет пройденных опросов</p>

        </div>
        </template>
        <template v-else-if="activeTab == 'settings'">
            <div class="tab-content bg-base-100 border-base-300 p-6">
          <div class="card bg-base-100 shadow-sm max-w-2xl">
            <div class="card-body">
              <h3 class="font-semibold text-lg mb-2">Управление аккаунтом</h3>
              <div class="flex flex-wrap gap-3">
                <a
                  v-if="authUser?.is_staff"
                  href="/admin/"
                  rel="external"
                  class="btn btn-warning btn-sm"
                >
                  <i class="fa-solid fa-gear"></i> Админ-панель
                </a>
                <button class="btn btn-error btn-sm ml-auto" @click="handleLogout">
                  <i class="fa-solid fa-right-from-bracket"></i> Выйти
                </button>
              </div>
            </div>
          </div>
        </div>
        </template>
        </div>

        <!-- Таб 2: Мои опросы -->
        
        <!-- Таб 3: Пройденные -->
        
        

        <!-- Таб 4: Настройки -->
        
        

    </div>
      <!-- /tabs -->

    </template>
  </div>
</template>