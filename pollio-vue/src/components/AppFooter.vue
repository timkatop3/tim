<template>
  <footer class="footer sm:footer-horizontal bg-base-300 p-5 text-base-content z-20 mt-auto">
    
    <!-- Копирайт -->
    <nav class="mx-auto">
      <p>&copy; {{ currentYear }} Pollio. Все права защищены.</p>
    </nav>

  </footer>
</template>

<script setup>
const currentYear = new Date().getFullYear()
</script>