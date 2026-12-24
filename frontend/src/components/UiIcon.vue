<script setup>
defineProps({ name: { type: String, required: true }, size: { type: Number, default: 20 } });
const paths = {
  grid: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  chat: "M21 11.5a8.5 8.5 0 0 1-8.5 8.5H5l1.7-4A8.5 8.5 0 1 1 21 11.5z",
  file: "M6 3h8l5 5v13H6z M14 3v6h5 M9 13h7 M9 17h5",
  upload: "M12 16V4 M7 9l5-5 5 5 M4 16v4h16v-4",
  book: "M3 5c4-1 7 0 9 2 2-2 5-3 9-2v14c-4-1-7 0-9 2-2-2-5-3-9-2z M12 7v14",
  clock: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z M12 7v5l3 2",
  list: "M9 6h12 M9 12h12 M9 18h12 M3 6h2 M3 12h2 M3 18h2",
  user: "M12 3a4 4 0 1 0 0 8 4 4 0 0 0 0-8z M4 21v-2a8 8 0 0 1 16 0v2",
  chart: "M4 20h17 M7 16v-5 M12 16V5 M17 16V8",
  settings: "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z M12 2l2 3 4-1 1 4 3 2-2 3 1 4-4 1-2 4-3-2-4 1-1-4-3-2 2-3-1-4 4-1z",
  chevron: "M9 18l6-6-6-6",
  spark: "M12 2l2.2 7.8L22 12l-7.8 2.2L12 22l-2.2-7.8L2 12l7.8-2.2z",
};
</script>

<template>
  <svg :width="size" :height="size" viewBox="0 0 24 24" fill="none" stroke="currentColor"
       stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path :d="paths[name] || paths.grid" />
  </svg>
</template>
