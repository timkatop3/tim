<script setup>
import { ref, onMounted } from 'vue'
import { useRouter, RouterLink } from 'vue-router'
import { useAuth } from '../composables/useAuth'

const { user, loading, logout } = useAuth()

</script>

<template>
  <header class="mx-auto rounded-full px-10 shadow-sm container navbar bg-secondary text-secondary-content z-20">
    
    <!-- Логотип -->
    <div class="navbar-start">
      <RouterLink to="/" class="text-2xl font-bold select-none hover:opacity-80 transition-opacity">
        Pollio
      </RouterLink>
    </div>
    
    <!-- Центральное меню -->
    <div class="navbar-center">
      <ul class="menu menu-horizontal px-1 text-base-100 gap-4">
        <li>
          <RouterLink to="/" class="btn btn-ghost" active-class="btn-active">Главная</RouterLink>
        </li>
        <li>
          <RouterLink to="/tests" class="btn btn-ghost" active-class="btn-active">Тесты</RouterLink>
        </li>
        <li>
          <RouterLink to="/polls" class="btn btn-ghost" active-class="btn-active">Опросы</RouterLink>
        </li>
      </ul>
    </div>
    
    <!-- Правая часть: авторизация -->
    <div class="navbar-end">
      <template v-if="loading">
        <span class="loading loading-spinner loading-sm"></span>
      </template>
      <template v-else-if="user">
        <RouterLink to="/profile" class="btn btn-ghost">
          <i class="fa-regular fa-user mr-1"></i>Профиль
        </RouterLink>
        <button @click="logout" class="btn btn-ghost btn-sm ml-2" title="Выйти">
          <i class="fa-solid fa-right-from-bracket"></i>
        </button>
      </template>
      <template v-else>
        <RouterLink to="/login" class="btn btn-ghost">Войти</RouterLink>
      </template>
    </div>
    
  </header>
</template>
