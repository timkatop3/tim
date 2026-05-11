import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import daisyui from 'daisyui'  // ← Плагин Tailwind v4

export default defineConfig({
  plugins: [
    vue(),
    tailwindcss(),  // ← Добавь сюда
  ],
  css: {
    postcss: {
      plugins: [
        daisyui  // ← И сюда
      ],
    },
  },
  server: {
    proxy: {
      '/api': { target: 'http://localhost:8000', changeOrigin: true },
      '/oauth':  { target: 'http://localhost:8000', changeOrigin: true },
      '/static': { target: 'http://localhost:8000', changeOrigin: true },
      '/admin':  { target: 'http://localhost:8000', changeOrigin: true },
      '/media':  { target: 'http://localhost:8000', changeOrigin: true },
    }
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
  }
})