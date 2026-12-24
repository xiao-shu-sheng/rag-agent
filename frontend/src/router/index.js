import { createRouter, createWebHistory } from "vue-router";

import { pinia } from "../stores";
import { useAuthStore } from "../stores/auth";
import LoginView from "../views/LoginView.vue";
import RegisterView from "../views/RegisterView.vue";
import DocumentsView from "../views/DocumentsView.vue";
import ChatView from "../views/ChatView.vue";
import ProfileView from "../views/ProfileView.vue";
import SessionEventsView from "../views/SessionEventsView.vue";
import ActivityView from "../views/ActivityView.vue";
import ModelSettingsView from "../views/ModelSettingsView.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", redirect: "/account" },
    { path: "/documents", redirect: "/documents/uploads" },
    ...["uploads", "defaults", "history"].map(mode => ({
      path: `/documents/${mode}`, component: DocumentsView, props: { mode },
      meta: { requiresAuth: true },
    })),
    { path: "/chat/events", component: SessionEventsView, meta: { requiresAuth: true } },
    { path: "/chat", component: ChatView, meta: { requiresAuth: true } },
    { path: "/settings/profile", component: ProfileView, meta: { requiresAuth: true } },
    { path: "/settings/models", component: ModelSettingsView, meta: { requiresAuth: true } },
    { path: "/activity", component: ActivityView, meta: { requiresAuth: true } },
    {
      path: "/login",
      name: "login",
      component: LoginView,
      meta: { guestOnly: true },
    },
    {
      path: "/register",
      name: "register",
      component: RegisterView,
      meta: { guestOnly: true },
    },
    {
      path: "/account",
      name: "account",
      component: () => import("../views/AccountView.vue"),
      meta: { requiresAuth: true },
    },
    { path: "/:pathMatch(.*)*", redirect: "/" },
  ],
});

router.beforeEach(async (to) => {
  const auth = useAuthStore(pinia);
  await auth.initialize();

  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return { name: "login", query: { redirect: to.fullPath } };
  }
  if (to.meta.guestOnly && auth.isAuthenticated) {
    return { name: "account" };
  }
  return true;
});

export default router;
