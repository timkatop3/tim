import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import { useAuth } from './composables/useAuth'
import './assets/main.css'

const { fetchUser } = useAuth()
await fetchUser()  // пробуем восстановить сессию через refresh куку

createApp(App).use(router).mount('#app')