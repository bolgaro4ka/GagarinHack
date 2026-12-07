<script setup lang="ts">
import { ref, onMounted } from "vue";
import { useRouter, useRoute } from "vue-router";
import { api, useAuth, message } from "./core";
const props = defineProps<{ register?: boolean; admin?: boolean }>();
const login = ref(""),
  password = ref(""),
  email = ref(""),
  error = ref(""),
  busy = ref(false);
const auth = useAuth(),
  router = useRouter(),
  route = useRoute();
const providers = ref<string[]>([]);
onMounted(async () => {
  if (route.query.oauth === "failed")
    error.value = "Провайдер не подтвердил вход. Попробуйте ещё раз.";
  if (!props.admin)
    try {
      providers.value = (await api.get("auth/providers/")).data;
    } catch (e) {
      error.value = message(e);
    }
});
async function submit() {
  busy.value = true;
  error.value = "";
  try {
    if (props.register)
      await api.post("auth/register/", {
        username: login.value,
        password: password.value,
        email: email.value,
      });
    await auth.login(login.value, password.value);
    if (
      props.admin &&
      (auth.user?.role === "user" || auth.user?.approval_status !== "approved")
    ) {
      await auth.logout();
      throw "Требуется подтверждённая учётная запись сотрудника.";
    }
    const next = String(route.query.next || "");
    await router.push(
      next.startsWith("/") && !next.startsWith("//")
        ? next
        : props.admin
          ? "/"
          : "/account",
    );
  } catch (e) {
    error.value = message(e);
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <main class="wrap narrow">
    <span class="eyebrow">Campus Space</span>
    <h1>
      {{
        register
          ? "Регистрация"
          : admin
            ? "Вход для сотрудников"
            : "Вход в кабинет"
      }}
    </h1>
    <form class="panel stack" @submit.prevent="submit">
      <label
        >Логин<input v-model="login" required autocomplete="username"
      /></label>
      <label v-if="register"
        >Электронная почта<input type="email" v-model="email" required
      /></label>
      <label
        >Пароль<input
          v-model="password"
          type="password"
          required
          :minlength="register ? 8 : 1"
          :autocomplete="register ? 'new-password' : 'current-password'"
      /></label>
      <p v-if="register">
        После регистрации администратор проверит заявку. Статус появится в
        кабинете.
      </p>
      <p v-if="error" role="alert">{{ error }}</p>
      <button class="primary" :disabled="busy">
        {{ register ? "Создать аккаунт" : "Войти" }}
      </button>
      <a
        v-for="p in providers"
        class="button"
        :href="'/api/v1/auth/oauth/' + p + '/start/'"
        >Войти через {{ p === "google" ? "Google" : "Яндекс" }}</a
      ><RouterLink v-if="!admin" :to="register ? '/login' : '/register'">{{
        register ? "Уже есть аккаунт? Войти" : "Создать аккаунт"
      }}</RouterLink>
    </form>
  </main>
</template>
