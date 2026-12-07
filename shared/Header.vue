<script setup lang="ts">
import { ref } from "vue";
import { Layers3, Sun, Moon, LogIn, UserRound, Menu, X } from "lucide-vue-next";
import { useAuth } from "./core";
defineProps<{ admin?: boolean }>();
const auth = useAuth(),
  open = ref(false);
const media = matchMedia("(prefers-color-scheme: dark)");
const dark = ref(
  localStorage.theme ? localStorage.theme === "dark" : media.matches,
);
function apply() {
  document.documentElement.dataset.theme = dark.value ? "dark" : "light";
}
function toggle() {
  dark.value = !dark.value;
  localStorage.theme = dark.value ? "dark" : "light";
  apply();
}
media.addEventListener("change", () => {
  if (!localStorage.theme) {
    dark.value = media.matches;
    apply();
  }
});
apply();
</script>
<template>
  <header>
    <div class="top wrap">
      <RouterLink to="/" class="brand"
        ><i><Layers3 :size="23" /></i>Campus Space</RouterLink
      >
      <nav :class="{ open }" @click="open = false">
        <RouterLink to="/">{{ admin ? "Обзор" : "Каталог" }}</RouterLink
        ><RouterLink v-if="!admin" to="/account">Мои бронирования</RouterLink
        ><RouterLink v-if="admin && auth.user" to="/bookings"
          >Бронирования</RouterLink
        ><RouterLink v-if="!admin && !auth.user" to="/register"
          >Регистрация</RouterLink
        >
      </nav>
      <div class="tools">
        <button class="icon" @click="toggle" aria-label="Переключить тему">
          <Sun v-if="dark" /><Moon v-else />
        </button>
        <RouterLink
          v-if="!admin"
          class="button compact"
          :to="auth.user ? '/account' : '/login'"
          ><UserRound v-if="auth.user" /><LogIn v-else />{{
            auth.user?.username || "Войти"
          }}</RouterLink
        ><button
          v-else-if="auth.user"
          @click="auth.logout().then(() => $router.push('/login'))"
        >
          Выйти
        </button>
        <button class="icon menu" aria-label="Меню" @click="open = !open">
          <X v-if="open" /><Menu v-else />
        </button>
      </div>
    </div>
  </header>
</template>
