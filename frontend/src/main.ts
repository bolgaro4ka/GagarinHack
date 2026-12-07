import { createApp, defineComponent, h } from "vue";
import { createPinia } from "pinia";
import { createRouter, createWebHistory, RouterView } from "vue-router";
import Header from "../../shared/Header.vue";
import Auth from "../../shared/Auth.vue";
import Catalog from "./Catalog.vue";
import Room from "./Room.vue";
import Account from "./Account.vue";
import { useAuth } from "../../shared/core";
import "../../shared/style.css";
const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", name: "catalog", component: Catalog },
    { path: "/buildings/:building", name: "building", component: Catalog },
    { path: "/floors/:floor", name: "floor", component: Catalog },
    { path: "/rooms/:id", name: "room", component: Room },
    { path: "/rooms/:id/checkout", name: "checkout", component: Room },
    { path: "/rooms/:id/success/:booking", name: "success", component: Room },
    { path: "/account", name: "account", component: Account },
    { path: "/login", component: Auth },
    { path: "/register", component: Auth, props: { register: true } },
    { path: "/:pathMatch(.*)*", redirect: "/" },
  ],
});
const app = createApp(
  defineComponent({
    setup: () => () => [
      h(Header),
      h(RouterView),
      h(
        "footer",
        { class: "wrap" },
        "Campus Space · Университетские пространства",
      ),
    ],
  }),
);
app.use(createPinia());
const auth = useAuth();
auth.init().finally(() => {
  router.beforeEach((to) =>
    ["checkout", "account", "success"].includes(String(to.name)) && !auth.user
      ? { path: "/login", query: { next: to.fullPath } }
      : true,
  );
  app.use(router).mount("#app");
});
