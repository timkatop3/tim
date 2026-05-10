import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'home',
    component: () => import('../views/HomeView.vue'),
    meta: { title: 'Главная' }
  },
  {
    path: '/tests',
    name: 'tests',
    component: () => import('../views/TestsView.vue'),
    meta: { title: 'Тесты' }
  },
  {
    path: '/test/create',
    name: 'test-create',
    component: () => import('../views/CreateTestView.vue'),
    meta: { title: 'Создать тест', requiresAuth: true },
    props: true
  },
  {
    path: '/test/:id',
    name: 'test-detail',
    component: () => import('../views/TestDetailView.vue'),
    meta: { title: 'Тест' },
    props: true
  },
  {
    path: '/test/result/:id',
    name: 'test-result',
    component: () => import('../views/TestResultView.vue'),
    meta: { title: 'Результат теста' },
    props: true
  },
   {
    path: '/polls',
    name: 'polls',
    component: () => import('../views/PollsView.vue'),
    meta: { title: 'Опросы' }
  },
   {
    path: '/poll/create',
    name: 'poll-create',
    component: () => import('../views/CreatePollView.vue'),
    meta: { title: 'Создание опроса', requiresAuth: true }
  },
  {
    path: '/poll/:id',
    name: 'poll-detail',
    component: () => import('../views/PollDetailView.vue'),
    meta: { title: 'Опрос' },
    props: true
  },
  {
    path: '/poll/:id/results/',
    name: 'poll-result',
    component: () => import('../views/PollResultView.vue'),
    meta: { title: 'Результат опроса' },
    props: true
  },
  {
    path: '/login',
    name: 'login',
    component: () => import('../views/LoginView.vue'),
    meta: { title: 'Вход', hideLayout: false }
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('../views/RegisterView.vue'),
    meta: { title: 'Регистрация', hideLayout: false }
  },
  {
    path: '/profile',
    name: 'profile',
    component: () => import('../views/ProfileView.vue'),
    meta: { 
      title: 'Профиль',
      requiresAuth: true  // защита маршрута
    }
  },
  // 404
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('../views/NotFoundView.vue'),
    meta: { title: 'Страница не найдена' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, savedPosition) {
    return savedPosition || { top: 0 }
  }
})

// Глобальная защита маршрутов
import { useAuth } from '../composables/useAuth'

router.beforeEach((to, from, next) => {
  document.title = to.meta.title ? `${to.meta.title} | Pollio.ru` : 'Pollio.ru'

  if (to.meta.requiresAuth) {
    const { user } = useAuth()
    if (!user.value) {
      next({ name: 'login', query: { next: to.fullPath } })
      return
    }
  }

  next()
})

export default router