<script setup lang="ts">
import { ref, onMounted, computed } from "vue";
import { useRouter } from "vue-router";
import {
  api,
  useAuth,
  message,
  labels,
  short,
  dateLabel,
  type Booking,
  type User,
} from "../../shared/core";
const auth = useAuth(),
  router = useRouter(),
  rows = ref<Booking[]>([]),
  tab = ref("upcoming"),
  notice = ref(""),
  error = ref(""),
  form = ref<Partial<User>>({});
const fields = {
  first_name: "Имя",
  last_name: "Фамилия",
  middle_name: "Отчество",
  email: "Email",
  phone: "Телефон",
  organization: "Организация",
};
const tabs = {
  upcoming: "Предстоящие",
  current: "Текущие",
  past: "Завершённые",
  cancelled: "Отменённые",
  profile: "Профиль",
};
function group(b: Booking) {
  if (b.status === "cancelled") return "cancelled";
  const now = Date.now();
  if (Date.parse(b.date + "T" + b.end_time + "+03:00") <= now) return "past";
  return Date.parse(b.date + "T" + b.start_time + "+03:00") > now
    ? "upcoming"
    : "current";
}
const used = computed(
  () =>
    rows.value.filter((b) => ["current", "upcoming"].includes(group(b))).length,
);
async function load() {
  rows.value = (await api.get("bookings/")).data;
}
onMounted(async () => {
  try {
    await auth.load();
    form.value = { ...auth.user };
    await load();
  } catch (e) {
    error.value = message(e);
  }
});
async function save() {
  try {
    await api.patch(
      "auth/me/",
      Object.fromEntries(
        Object.keys(fields).map((k) => [k, form.value[k as keyof User]]),
      ),
    );
    await auth.load();
    notice.value = "Профиль сохранён";
  } catch (e) {
    error.value = message(e);
  }
}
async function cancel(id: number) {
  if (!confirm("Отменить бронирование № " + id + "?")) return;
  try {
    await api.post("bookings/" + id + "/cancel/");
    await load();
    notice.value = "Бронирование отменено";
  } catch (e) {
    error.value = message(e);
  }
}
</script>
<template>
  <main class="wrap">
    <div class="crumb"><RouterLink to="/">Каталог</RouterLink> / Кабинет</div>
    <div class="title-row">
      <div>
        <h1>Личный кабинет</h1>
        <p>
          {{ auth.user?.username }} ·
          {{ labels[auth.user?.approval_status || ""] }} · Использовано
          {{ used }} из 3 бронирований
        </p>
      </div>
      <button @click="auth.logout().then(() => router.push('/'))">Выйти</button>
    </div>
    <div class="tabs">
      <button
        v-for="(label, key) in tabs"
        @click="tab = key"
        :class="{ active: tab === key }"
      >
        {{ label }}
      </button>
    </div>
    <p role="alert" v-if="error">{{ error }}</p>
    <p v-if="notice" role="status">{{ notice }}</p>
    <form v-if="tab === 'profile'" class="panel stack" @submit.prevent="save">
      <label v-for="(label, key) in fields"
        >{{ label
        }}<input
          v-model="form[key]"
          :type="key === 'email' ? 'email' : 'text'" /></label
      ><button class="primary">Сохранить</button>
    </form>
    <template v-else
      ><div class="panel" v-for="b in rows.filter((b) => group(b) === tab)">
        <h3>{{ b.room_name }}</h3>
        <p>
          {{ dateLabel(b.date) }} · {{ short(b.start_time) }}–{{
            short(b.end_time)
          }}
          · № {{ b.id }}
        </p>
        <p>{{ b.event_name }}</p>
        <button
          v-if="['current', 'upcoming'].includes(tab)"
          @click="cancel(b.id)"
        >
          Отменить
        </button>
      </div>
      <div class="panel" v-if="!rows.some((b) => group(b) === tab)">
        Здесь пока нет бронирований.
        <RouterLink to="/">Найти аудиторию →</RouterLink>
      </div></template
    >
  </main>
</template>
