import { createApp } from "vue";
import { createPinia } from "pinia";
import { createRouter, createWebHistory } from "vue-router";
import { useAuth } from "../../shared/core";
import Auth from "../../shared/Auth.vue";
import App from "./App.vue";
import Directory from "./Directory.vue";
import Maps from "./Maps.vue";
import Bookings from "./Bookings.vue";
import Overview from "./Overview.vue";
import "../../shared/style.css";
const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", component: Overview },
    { path: "/login", component: Auth, props: { admin: true } },
    {
      path: "/directory/:kind(users|rooms|buildings|floors|equipment)",
      component: Directory,
    },
    { path: "/maps", component: Maps },
    { path: "/bookings", component: Bookings },
    { path: "/calendar", name: "calendar", component: Bookings },
    { path: "/:pathMatch(.*)*", redirect: "/" },
  ],
});
const app = createApp(App);
app.use(createPinia());
const auth = useAuth();
auth.init().finally(() => {
  router.beforeEach((to) => {
    if (to.path === "/login") return true;
    if (
      !auth.user ||
      auth.user.role === "user" ||
      auth.user.approval_status !== "approved"
    )
      return "/login";
    if (
      (to.path === "/maps" || to.path.startsWith("/directory/")) &&
      auth.user.role !== "admin"
    )
      return "/";
    return true;
  });
  app.use(router).mount("#app");
});
