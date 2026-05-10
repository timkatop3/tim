<script setup>
import { ref, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuth } from '../composables/useAuth'

const router = useRouter()
const route  = useRoute()
const { register } = useAuth()

const nextUrl = computed(() => route.query.next || '/')

const email     = ref('')
const password1 = ref('')
const password2 = ref('')
const loading   = ref(false)

// Общая ошибка + ошибки по полям (как form.field.errors в Django)
const error       = ref(null)
const fieldErrors = ref({})

const handleRegister = async () => {
  error.value       = null
  fieldErrors.value = {}
  loading.value     = true

  try {
    await register(email.value, password1.value, password2.value)
    router.push(nextUrl.value)
  } catch (e) {
    if (e.fields && Object.keys(e.fields).length) {
      fieldErrors.value = e.fields   // ошибки по полям
    } else {
      error.value = e.message        // общая ошибка
    }
  } finally {
    loading.value = false
  }
}

const googleUrl = computed(() => {
  const base = '/oauth/login/google-oauth2/'
  return nextUrl.value !== '/' ? `${base}?next=${encodeURIComponent(nextUrl.value)}` : base
})
</script>

<template>
  <div
    class="hero min-h-screen -mt-29"
    style="background-image: url('/static/img/auth_bg.png'); background-size: cover; background-position: center;"
  >
    <div class="hero-overlay bg-opacity-60"></div>

    <div class="hero-content flex-col text-center text-neutral-content">

      <div class="max-w-md">
        <h1 class="mb-5 text-5xl font-bold">Регистрация<br>в Pollio</h1>
        <p class="mb-5 text-lg">Пожалуйста, зарегистрируйтесь, чтобы продолжить</p>
      </div>

      <!-- Общая ошибка -->
      <div v-if="error" class="alert alert-error w-96 text-error-content shadow-xl mb-2">
        <i class="fa-solid fa-face-sad-tear"></i>
        <span>{{ error }}</span>
      </div>

      <div class="card w-96 bg-base-100 text-base-content shadow-xl">
        <div class="card-body">

          <!-- Email -->
          <fieldset class="fieldset">
            <legend class="fieldset-legend opacity-70 font-bold">Электронная почта</legend>
            <label class="input input-bordered w-full" :class="{ 'input-error': fieldErrors.email }">
              <i class="fa-solid fa-at opacity-50"></i>
              <input
                v-model="email"
                type="email"
                placeholder="you@example.com"
                autocomplete="email"
                @keyup.enter="handleRegister"
              />
            </label>
            <!-- Ошибка поля — как form.email.errors в Django -->
            <div v-if="fieldErrors.email" class="validator-hint border-2 border-error rounded-lg text-sm text-error text-start px-2 mt-1">
              {{ fieldErrors.email }}
            </div>
          </fieldset>

          <!-- Пароль -->
          <fieldset class="fieldset">
            <legend class="fieldset-legend opacity-70 font-bold">Пароль</legend>
            <label class="input input-bordered w-full" :class="{ 'input-error': fieldErrors.password1 }">
              <i class="fa-solid fa-lock opacity-50"></i>
              <input
                v-model="password1"
                type="password"
                placeholder="Введите пароль"
                autocomplete="new-password"
                @keyup.enter="handleRegister"
              />
            </label>
            <div v-if="fieldErrors.password1" class="validator-hint border-2 border-error rounded-lg text-sm text-error text-start px-2 mt-1">
              {{ fieldErrors.password1 }}
            </div>
          </fieldset>

          <!-- Подтверждение пароля -->
          <fieldset class="fieldset">
            <legend class="fieldset-legend opacity-70 font-bold">Подтверждение пароля</legend>
            <label class="input input-bordered w-full" :class="{ 'input-error': fieldErrors.password2 }">
              <i class="fa-solid fa-lock opacity-50"></i>
              <input
                v-model="password2"
                type="password"
                placeholder="Подтвердите пароль"
                autocomplete="new-password"
                @keyup.enter="handleRegister"
              />
            </label>
            <div v-if="fieldErrors.password2" class="validator-hint border-2 border-error rounded-lg text-sm text-error text-start px-2 mt-1">
              {{ fieldErrors.password2 }}
            </div>
          </fieldset>

          <button
            class="btn btn-accent font-bold mt-2"
            :class="{ loading: loading }"
            :disabled="loading"
            @click="handleRegister"
          >
            <span v-if="!loading">Зарегистрироваться</span>
            <span v-else>Регистрация...</span>
          </button>

          <div class="divider opacity-70">или</div>

          <a :href="googleUrl" rel="external" class="btn">
            <i class="fa-brands fa-google text-2xl"></i>
            <span>Войти с помощью Google</span>
          </a>

          <p class="text-sm text-start text-base-content opacity-70 mt-4">
            Уже есть аккаунт?
            <router-link
              :to="{ name: 'login', query: nextUrl !== '/' ? { next: nextUrl } : {} }"
              class="link link-hover text-primary"
            >
              Войти
            </router-link>
          </p>

        </div>
      </div>

    </div>
  </div>
</template>