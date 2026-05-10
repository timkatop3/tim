<script setup>
import { ref, computed, onMounted } from 'vue'

// Реактивные данные
const stats = ref(null) // null = загружается, показываем fallback
const popularTests = ref([])
const loading = ref(true)
const error = ref(null)

// Проверка авторизации — реактивный computed
const isAuthenticated = computed(() => document.cookie.includes('sessionid='))

// Загрузка данных
onMounted(async () => {
  try {
    const [statsRes, testsRes] = await Promise.all([
      fetch('/api/stats/', { credentials: 'include' }),
      fetch('/api/popular/?limit=5', { credentials: 'include' })
    ])

    if (statsRes.ok) stats.value = await statsRes.json()
    if (testsRes.ok) popularTests.value = await testsRes.json()
  } catch (e) {
    console.error('Failed to load home data:', e)
    error.value = 'Не удалось загрузить данные'
  } finally {
    loading.value = false
    initAnimations()
  }
})

// Форматирование числа — с fallback
const formatStat = (val, fallback) => {
  if (val == null) return fallback
  return val.toLocaleString('ru-RU') + '+'
}

// Анимация появления при скролле
const initAnimations = () => {
  if (!('IntersectionObserver' in window)) return

  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('animate-fade-in-up')
        observer.unobserve(entry.target)
      }
    })
  }, { threshold: 0.1 })

  // Как в Django: вешаем на .card и .animate-on-scroll
  document.querySelectorAll('.card, .animate-on-scroll').forEach(el => {
    el.style.opacity = '0'
    el.style.transform = 'translateY(20px)'
    el.style.transition = 'opacity 0.6s ease, transform 0.6s ease'
    observer.observe(el)
  })
}

// Плавный скролл
const handleAnchorClick = (e, targetId) => {
  e.preventDefault()
  document.getElementById(targetId)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}
</script>

<template>
  <div class="min-h-screen">

    <!-- ==================== HERO SECTION ==================== -->
    <!-- -mt-29: уходим под навбар, как в Django-шаблоне -->
    <section
      class="relative min-h-screen -mt-29 flex items-center justify-center overflow-hidden bg-gradient-to-br from-base-100 via-blue-50/30 to-base-100"
      :style="{
        backgroundImage: 'url(/static/img/main_bg.png)',
        backgroundSize: 'cover',
        backgroundPosition: 'center'
      }"
    >

      <!-- Декоративные элементы фона -->
      <div class="absolute inset-0 overflow-hidden pointer-events-none">
        <div class="absolute -top-40 -right-40 w-96 h-96 bg-primary/10 rounded-full blur-3xl"></div>
        <div class="absolute -bottom-40 -left-40 w-96 h-96 bg-secondary/10 rounded-full blur-3xl"></div>
        <div class="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[800px] border border-primary/5 rounded-full animate-pulse-slow"></div>
      </div>

      <div class="relative z-10 container mx-auto px-4 text-center">

        <h1 class="text-4xl md:text-6xl lg:text-7xl font-bold text-base-content mb-6 leading-tight animate-on-scroll">
          Проверяй знания.<br>
          <span class="text-primary">Создавай тесты.</span><br>
          <span class="text-base-content/70">Делись результатами.</span>
        </h1>

        <p class="text-lg md:text-xl text-base-content/70 max-w-2xl mx-auto mb-10 animate-on-scroll">
          Pollio — это платформа для создания интерактивных тестов, опросов и викторин.
          Учись, соревнуйся и открывай новое вместе с сообществом.
        </p>

        <div class="flex flex-col sm:flex-row items-center justify-center gap-4 mb-12 animate-on-scroll">
          <router-link
            to="/test/create"
            class="btn btn-primary btn-lg gap-2 shadow-lg shadow-primary/20 hover:shadow-primary/40 transition-shadow"
          >
            <i class="fa-solid fa-plus"></i>
            Создать тест
          </router-link>
          <router-link to="/tests" class="btn btn-outline btn-primary btn-lg gap-2">
            <i class="fa-solid fa-play"></i>
            Пройти тест
          </router-link>
        </div>

        <!-- Статистика с fallback-значениями как в Django -->
        <div class="flex flex-wrap justify-center gap-8 text-sm animate-on-scroll">
          <div class="flex items-center gap-2">
            <i class="fa-solid fa-users text-primary"></i>
            <span class="font-semibold">{{ formatStat(stats?.users, '10 000+') }}</span>
            <span class="text-base-content/50">пользователей</span>
          </div>
          <div class="flex items-center gap-2">
            <i class="fa-solid fa-clipboard-list text-secondary"></i>
            <span class="font-semibold">{{ formatStat(stats?.tests, '5 000+') }}</span>
            <span class="text-base-content/50">тестов</span>
          </div>
          <div class="flex items-center gap-2">
            <i class="fa-solid fa-check-circle text-accent"></i>
            <span class="font-semibold">{{ formatStat(stats?.completions, '100 000+') }}</span>
            <span class="text-base-content/50">прохождений</span>
          </div>
        </div>

      </div>

      <div class="absolute bottom-8 left-1/2 -translate-x-1/2 animate-bounce">
        <button
          @click="handleAnchorClick($event, 'features')"
          class="btn btn-circle btn-ghost btn-sm"
          aria-label="Прокрутить вниз"
        >
          <i class="fa-solid fa-chevron-down"></i>
        </button>
      </div>
    </section>


    <!-- ==================== FEATURES ==================== -->
    <section id="features" class="py-20 bg-base-100">
      <div class="container mx-auto px-4">

        <div class="text-center mb-16 animate-on-scroll">
          <h2 class="text-3xl md:text-4xl font-bold text-base-content mb-4">Почему выбирают Pollio?</h2>
          <p class="text-base-content/60 max-w-2xl mx-auto">
            Всё, что нужно для создания и прохождения тестов — в одном месте
          </p>
        </div>

        <div class="grid md:grid-cols-3 gap-6">
          <div class="card bg-base-200 hover:bg-base-300 transition-colors shadow-sm hover:shadow-md">
            <div class="card-body items-center text-center p-6">
              <div class="w-14 h-14 rounded-2xl bg-primary/10 flex items-center justify-center mb-4">
                <i class="fa-solid fa-wand-magic-sparkles text-primary text-xl"></i>
              </div>
              <h3 class="card-title text-lg">Конструктор тестов</h3>
              <p class="text-base-content/60 text-sm">
                Создавайте тесты за минуты: множественный выбор, открытые вопросы, таймеры и медиа-контент.
              </p>
            </div>
          </div>

          <div class="card bg-base-200 hover:bg-base-300 transition-colors shadow-sm hover:shadow-md">
            <div class="card-body items-center text-center p-6">
              <div class="w-14 h-14 rounded-2xl bg-secondary/10 flex items-center justify-center mb-4">
                <i class="fa-solid fa-chart-simple text-secondary text-xl"></i>
              </div>
              <h3 class="card-title text-lg">Статистика и аналитика</h3>
              <p class="text-base-content/60 text-sm">
                Отслеживайте прогресс, анализируйте результаты и получайте персональные рекомендации.
              </p>
            </div>
          </div>

          <div class="card bg-base-200 hover:bg-base-300 transition-colors shadow-sm hover:shadow-md">
            <div class="card-body items-center text-center p-6">
              <div class="w-14 h-14 rounded-2xl bg-accent/10 flex items-center justify-center mb-4">
                <i class="fa-solid fa-users-between-lines text-accent text-xl"></i>
              </div>
              <h3 class="card-title text-lg">Сообщество и рейтинги</h3>
              <p class="text-base-content/60 text-sm">
                Делитесь тестами, соревнуйтесь в рейтингах и находите единомышленников.
              </p>
            </div>
          </div>
        </div>

      </div>
    </section>


    <!-- ==================== POPULAR TESTS ==================== -->
    <!-- Секция видна во время загрузки И когда есть данные — как в Django через {% if popular_tests %} -->
    <section v-if="loading || popularTests.length > 0" class="py-20 bg-base-200/50">
      <div class="container mx-auto px-4">

        <div class="flex items-center justify-between mb-10 animate-on-scroll">
          <div>
            <h2 class="text-3xl font-bold text-base-content mb-2">Популярные тесты</h2>
            <p class="text-base-content/60">То, что проходят прямо сейчас</p>
          </div>
          <router-link to="/tests" class="btn btn-ghost btn-sm gap-1">
            Все тесты
            <i class="fa-solid fa-arrow-right text-xs"></i>
          </router-link>
        </div>

        <!-- Скелетон при загрузке -->
        <div v-if="loading" class="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div v-for="i in 4" :key="i" class="card bg-base-100 animate-pulse">
            <figure class="relative h-40 bg-base-200"></figure>
            <div class="card-body p-4">
              <div class="h-4 bg-base-200 rounded w-3/4 mb-2"></div>
              <div class="h-3 bg-base-200 rounded w-full mb-3"></div>
              <div class="flex justify-between">
                <div class="h-3 bg-base-200 rounded w-16"></div>
                <div class="h-3 bg-base-200 rounded w-12"></div>
              </div>
            </div>
          </div>
        </div>

        <!-- Ошибка -->
        <div v-else-if="error" class="text-center py-8 text-error">
          <i class="fa-solid fa-triangle-exclamation text-2xl mb-2"></i>
          <p>{{ error }}</p>
        </div>

        <!-- Список тестов -->
        <div v-else class="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <router-link
            v-for="test in popularTests"
            :key="test.id"
            :to="`/test/${test.id}`"
            class="card bg-base-100 hover:shadow-lg transition-shadow group"
          >
            <figure class="relative h-40 bg-gradient-to-br from-primary/20 to-secondary/20">
              <img
                v-if="test.cover_image"
                :src="test.cover_image"
                :alt="test.title"
                class="w-full h-full object-cover"
                loading="lazy"
              >
              <div v-else class="w-full h-full flex items-center justify-center">
                <i class="fa-solid fa-list-check text-4xl text-primary/40"></i>
              </div>
              <span class="absolute top-3 left-3 badge badge-sm badge-primary">
                {{ test.category?.name || 'Общее' }}
              </span>
            </figure>
            <div class="card-body p-4">
              <h3 class="card-title text-sm font-semibold line-clamp-2 group-hover:text-primary transition-colors">
                {{ test.title }}
              </h3>
              <p class="text-xs text-base-content/50 line-clamp-2 mb-3">
                {{ test.description || 'Без описания' }}
              </p>
              <div class="flex items-center justify-between text-xs text-base-content/50">
                <span><i class="fa-regular fa-clock"></i> {{ test.duration_minutes }} мин</span>
                <span><i class="fa-regular fa-user"></i> {{ test.attempts_count || 0 }}</span>
              </div>
            </div>
          </router-link>
        </div>

      </div>
    </section>


    <!-- ==================== CTA SECTION ==================== -->
    <section class="py-20 bg-gradient-to-r from-primary to-secondary">
      <div class="container mx-auto px-4 text-center text-primary-content">

        <h2 class="text-3xl md:text-4xl font-bold mb-4 animate-on-scroll">Готовы начать?</h2>
        <p class="text-lg opacity-90 max-w-2xl mx-auto mb-8 animate-on-scroll">
          Присоединяйтесь к тысячам пользователей, которые уже учатся и развлекаются с Pollio
        </p>

        <div class="flex flex-col sm:flex-row items-center justify-center gap-4 animate-on-scroll">
          <template v-if="!isAuthenticated">
            <router-link to="/register" class="btn btn-lg btn-white text-primary font-semibold shadow-lg">
              Регистрация — бесплатно
            </router-link>
            <router-link to="/login" class="btn btn-lg btn-ghost btn-white/20">
              Уже есть аккаунт? Войти
            </router-link>
          </template>
          <template v-else>
            <router-link to="/create-test" class="btn btn-lg btn-white text-primary font-semibold shadow-lg">
              Создать свой первый тест
            </router-link>
            <router-link to="/profile" class="btn btn-lg btn-ghost btn-white/20">
              Мой профиль
            </router-link>
          </template>
        </div>

      </div>
    </section>


    <!-- ==================== FOOTER BADGE ==================== -->
    <section class="py-12 bg-base-100 border-t border-base-200">
      <div class="container mx-auto px-4 text-center">
        <p class="text-base-content/50 text-sm">
          <i class="fa-solid fa-shield-heart mr-1"></i>
          Безопасно · Бесплатно · Без рекламы
        </p>
      </div>
    </section>

  </div>
</template>

<style scoped>
@keyframes fadeInUp {
  from { opacity: 0; transform: translateY(20px); }
  to   { opacity: 1; transform: translateY(0); }
}

.animate-fade-in-up {
  animation: fadeInUp 0.6s ease-out forwards;
}

.animate-pulse-slow {
  animation: pulse 8s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50%       { opacity: 0.5; }
}
</style>