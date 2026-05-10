<script setup>
import { watch } from 'vue'
import { useRoute, RouterView } from 'vue-router'
import AppHeader from './components/AppHeader.vue'
import AppFooter from './components/AppFooter.vue'

const route = useRoute()

// Динамический заголовок страницы
watch(
  () => route.meta,
  (meta) => {
    if (meta.title) {
      document.title = `${meta.title} | Pollio.ru`
    }
  },
  { immediate: true }
)
</script>

<template>
  <div class="min-h-screen flex flex-col">
    
    <AppHeader />
    
    <main class="mt-8 flex-grow z-10">
      <RouterView v-slot="{ Component, route: currentRoute }">
        <transition name="page" mode="out-in">
          <component :is="Component" :key="currentRoute.name" />
        </transition>
      </RouterView>
    </main>
    
    <AppFooter />
    
  </div>
</template>