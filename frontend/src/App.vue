<script setup>
import AppLayout from "./components/AppLayout.vue";
</script>

<template>
  <router-view v-slot="{ Component, route }">
    <AppLayout v-if="route.meta.requiresAuth"><component :is="Component" /></AppLayout>
    <component v-else :is="Component" />
  </router-view>
</template>
