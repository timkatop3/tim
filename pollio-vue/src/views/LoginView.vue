<script setup>
import { ref, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuth } from '../composables/useAuth'

const { fetchUser } = useAuth()

const router = useRouter()
const route  = useRoute()

// Куда редиректить после входа
const nextUrl = computed(() => route.query.next || '/')

const email    = ref('')
const password = ref('')
const error    = ref(null)
const loading  = ref(false)

// Читаем CSRF-токен из куки (Django ставит его автоматически)
const getCsrfToken = () => {
  const match = document.cookie.match(/csrftoken=([^;]+)/)
  return match ? match[1] : ''
}

const { login } = useAuth()

const handleLogin = async () => {
  error.value = null
  loading.value = true
  try {
    await login(email.value, password.value)
    router.push(nextUrl.value)
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

// Ссылка на Google OAuth — Django сам обрабатывает, просто редиректим
const googleLoginUrl = computed(() => {
  const base = '/oauth/login/google-oauth2/'
  return nextUrl.value !== '/'
    ? `${base}?next=${encodeURIComponent(nextUrl.value)}`
    : base
})
</script>

<template>
  <div
    class="hero min-h-screen -mt-29"
    style="background-image: url('/static/img/auth_bg.png'); background-size: cover; background-position: center;"
  >
    <div class="hero-overlay bg-opacity-60"></div>

    <div class="hero-content flex-col text-center text-neutral-content">

      <!-- Заголовок -->
      <div class="max-w-md">
        <h1 class="mb-5 text-5xl font-bold">Вход в Pollio</h1>
        <p class="mb-5 text-lg">Пожалуйста, войдите, чтобы продолжить</p>
      </div>

      <!-- Ошибка (аналог form.non_field_errors) -->
      <div v-if="error" class="alert alert-error w-96 text-error-content shadow-xl mb-2">
        <i class="fa-solid fa-face-sad-tear"></i>
        <span>{{ error }}</span>
      </div>

      <!-- Карточка формы -->
      <div class="card w-96 bg-base-100 text-base-content shadow-xl">
        <div class="card-body">

          <!-- Email -->
          <fieldset class="fieldset">
            <legend class="fieldset-legend opacity-70 font-bold">Электронная почта</legend>
            <label class="input validator input-bordered w-full">
              <i class="fa-solid fa-at opacity-50"></i>
              <input
                v-model="email"
                type="email"
                name="email"
                placeholder="you@example.com"
                autocomplete="email"
                required
                @keyup.enter="handleLogin"
              />
            </label>
          </fieldset>

          <!-- Пароль -->
          <fieldset class="fieldset">
            <legend class="fieldset-legend opacity-70 font-bold">Пароль</legend>
            <label class="input validator input-bordered w-full">
              <i class="fa-solid fa-lock opacity-50"></i>
              <input
                v-model="password"
                type="password"
                name="password"
                placeholder="••••••••"
                autocomplete="current-password"
                required
                @keyup.enter="handleLogin"
              />
            </label>
          </fieldset>

          <!-- Кнопка входа -->
          <button
            class="btn btn-accent font-bold mt-2"
            :class="{ loading: loading }"
            :disabled="loading"
            @click="handleLogin"
          >
            <span v-if="!loading">Войти</span>
            <span v-else>Входим...</span>
          </button>

          <div class="divider opacity-70">или</div>

          <!-- Google OAuth — обычная ссылка, Vue не участвует в OAuth flow -->
          <a :href="googleLoginUrl" class="btn">
            <i class="fa-brands fa-google text-2xl"></i>
            <span>Войти с помощью Google</span>
          </a>

          <!-- Ссылка на регистрацию -->
          <p class="text-sm text-start text-base-content opacity-70 mt-4">
            Нет аккаунта?
            <router-link
              :to="{ name: 'register', query: nextUrl !== '/' ? { next: nextUrl } : {} }"
              class="link link-hover text-primary"
            >
              Зарегистрироваться
            </router-link>
          </p>

        </div>
      </div>

    </div>
  </div>
</template>