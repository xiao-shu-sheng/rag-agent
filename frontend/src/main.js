import { createApp } from "vue";
import ElementPlus from "element-plus";
import "element-plus/dist/index.css";

import App from "./App.vue";
import router from "./router";
import { pinia } from "./stores";
import { useAuthStore } from "./stores/auth";
import "./styles.css";
import "./design.css";

const app = createApp(App);
app.use(pinia);
app.use(router);
app.use(ElementPlus);

window.addEventListener("auth:unauthorized", () => {
  const auth = useAuthStore(pinia);
  auth.clearSession();
  if (router.currentRoute.value.meta.requiresAuth) {
    router.push({
      name: "login",
      query: { redirect: router.currentRoute.value.fullPath },
    });
  }
});

app.mount("#app");
