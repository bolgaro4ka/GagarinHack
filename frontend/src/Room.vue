<script setup lang="ts">
import { ref, watch, computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import {
  CalendarDays,
  ChevronLeft,
  ChevronRight,
  Clock3,
  Users,
} from "lucide-vue-next";
import {
  api,
  message,
  short,
  minutes,
  shift,
  dateLabel,
  useAuth,
  type Room,
  type Booking,
} from "../../shared/core";
import { useFilters } from "./store";
const route = useRoute(),
  router = useRouter(),
  auth = useAuth(),
  f = useFilters().fields;
const room = ref<Room>(),
  schedule = ref<Pick<Booking, "date" | "start_time" | "end_time">[]>([]),
  week = ref(false),
  error = ref(""),
  busy = ref(false),
  event = ref(""),
  description = ref(""),
  alternatives = ref<Room[]>([]),
  done = ref<Booking>();
const days = computed(() =>
  Array.from({ length: week.value ? 7 : 1 }, (_, i) => shift(f.date, i)),
);
function fmt(m: number) {
  return (
    String(Math.floor(m / 60)).padStart(2, "0") +
    ":" +
    String(m % 60).padStart(2, "0")
  );
}
function blocks(day: string) {
  if (!room.value) return [];
  const [start, end] = room.value.hours.map(minutes),
    result: { start: number; end: number; free: boolean }[] = [];
  let pos = start;
  for (const b of schedule.value.filter((b) => b.date === day)) {
    const s = minutes(b.start_time),
      e = minutes(b.end_time);
    if (s > pos) result.push({ start: pos, end: s, free: true });
    result.push({ start: s, end: e, free: false });
    pos = e;
  }
  if (pos < end) result.push({ start: pos, end, free: true });
  return result;
}
let seq = 0;
watch(
  () => [route.params.id, f.date, week.value, route.name],
  async () => {
    const n = ++seq;
    error.value = "";
    done.value = undefined;
    if (!f.date) return;
    try {
      const [r, s] = await Promise.all([
        api.get<Room>("rooms/" + route.params.id + "/"),
        api.get("rooms/" + route.params.id + "/schedule/", {
          params: { date: f.date, week: week.value ? "1" : "0" },
        }),
      ]);
      if (n === seq) {
        room.value = r.data;
        schedule.value = s.data;
        if (route.name === "success") {
          const result = (
            await api.get<Booking>("bookings/" + route.params.booking + "/")
          ).data;
          if (result.room !== r.data.id || result.status !== "active")
            throw new Error("Это бронирование недоступно.");
          if (n === seq) done.value = result;
        }
      }
    } catch (e) {
      if (n === seq) error.value = message(e);
    }
  },
  { immediate: true },
);
function choose(day: string, start: number, end: number) {
  f.date = day;
  f.start_time = fmt(start);
  f.end_time = fmt(Math.min(start + 60, end));
}
async function submit() {
  busy.value = true;
  error.value = "";
  alternatives.value = [];
  try {
    const { data } = await api.post<Booking>("bookings/", {
      room: room.value!.id,
      date: f.date,
      start_time: f.start_time,
      end_time: f.end_time,
      event_name: event.value,
      description: description.value,
    });
    await router.push("/rooms/" + data.room + "/success/" + data.id);
  } catch (e) {
    error.value = message(e);
    try {
      const { data } = await api.get<Room[]>("rooms/", {
        params: {
          date: f.date,
          start_time: f.start_time,
          end_time: f.end_time,
          free: "1",
          capacity__gte: room.value?.capacity,
        },
      });
      alternatives.value = data
        .filter((r) => r.id !== room.value?.id)
        .slice(0, 3);
    } catch {
      /* The booking error stays visible. */
    }
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <main class="wrap">
    <div class="crumb">
      <RouterLink to="/">Каталог</RouterLink><ChevronRight /><RouterLink
        v-if="room"
        :to="'/floors/' + room.floor"
        >{{ room.building_name }} · Этаж {{ room.floor_number }}</RouterLink
      >
    </div>
    <p role="alert" v-if="error">{{ error }}</p>
    <template v-if="room"
      ><span class="eyebrow">Аудитория № {{ room.number }}</span>
      <h1>
        {{
          route.name === "success"
            ? done
              ? "Бронирование подтверждено"
              : "Проверка бронирования"
            : route.name === "checkout"
              ? "Оформление бронирования"
              : room.name
        }}
      </h1>
      <section v-if="route.name === 'success' && done" class="panel stack">
        <h2>{{ done.room_name }}</h2>
        <p>
          Бронирование № {{ done.id }} · {{ dateLabel(done.date) }} ·
          {{ short(done.start_time) }}–{{ short(done.end_time) }}
        </p>
        <p v-if="done.event_name">{{ done.event_name }}</p>
        <RouterLink to="/account">Мои бронирования →</RouterLink
        ><RouterLink to="/">Вернуться в каталог</RouterLink>
      </section>
      <form
        v-else-if="route.name === 'checkout'"
        class="panel stack"
        @submit.prevent="submit"
      >
        <h2>{{ room.name }}</h2>
        <p>
          {{ room.building_name }} · Этаж {{ room.floor_number }} ·
          {{ auth.user?.username }}
        </p>
        <strong
          >{{ dateLabel(f.date) }} · {{ f.start_time }}–{{ f.end_time }} ·
          {{ minutes(f.end_time) - minutes(f.start_time) }} мин</strong
        >
        <label
          >Мероприятие<input
            maxlength="160"
            v-model="event"
            placeholder="Название (необязательно)" /></label
        ><label>Описание<textarea v-model="description" /></label
        ><button class="primary" :disabled="busy">
          Подтвердить бронирование</button
        ><RouterLink :to="'/rooms/' + room.id">Изменить интервал</RouterLink>
        <RouterLink v-for="r in alternatives" :to="'/rooms/' + r.id"
          >Свободная альтернатива · {{ r.name }}</RouterLink
        >
      </form>
      <template v-else-if="route.name === 'room'"
        ><div class="chips">
          <span><Users />{{ room.capacity }} мест</span
          ><span v-for="v in room.equipment_names">{{ v }}</span
          ><span>{{
            room.has_air_conditioning ? "Есть кондиционер" : "Без кондиционера"
          }}</span
          ><span>{{
            room.is_accessible
              ? "Безбарьерный доступ"
              : "Безбарьерный доступ не указан"
          }}</span>
        </div>
        <p>{{ room.description }}</p>
        <div class="twocol">
          <section class="panel">
            <div class="section-title">
              <h2>Расписание</h2>
              <button @click="week = !week">
                <CalendarDays />{{ week ? "На день" : "На неделю" }}
              </button>
            </div>
            <div class="actions">
              <button
                aria-label="Назад"
                @click="f.date = shift(f.date, week ? -7 : -1)"
              >
                <ChevronLeft /></button
              ><input type="date" v-model="f.date" aria-label="Дата" /><button
                aria-label="Вперёд"
                @click="f.date = shift(f.date, week ? 7 : 1)"
              >
                <ChevronRight />
              </button>
            </div>
            <div v-for="day in days" class="day">
              <strong>{{ dateLabel(day) }}</strong>
              <div class="timeline">
                <button
                  v-for="b in blocks(day)"
                  :disabled="!b.free"
                  :title="fmt(b.start) + '–' + fmt(b.end)"
                  :style="{ flex: b.end - b.start + ' 1 0%' }"
                  @click="choose(day, b.start, b.end)"
                >
                  {{ fmt(b.start) }}
                </button>
              </div>
              <div class="slots">
                <button
                  v-for="b in blocks(day)"
                  :disabled="!b.free"
                  @click="choose(day, b.start, b.end)"
                >
                  {{ fmt(b.start) }}–{{ fmt(b.end) }} ·
                  {{ b.free ? "свободно" : "занято" }}
                </button>
              </div>
            </div>
          </section>
          <form
            class="panel stack"
            @submit.prevent="
              router.push(
                auth.user
                  ? '/rooms/' + room.id + '/checkout'
                  : { path: '/login', query: { next: '/rooms/' + room.id } },
              )
            "
          >
            <h2>Ваш интервал</h2>
            <p><Clock3 /> {{ dateLabel(f.date) }} · МСК</p>
            <label
              >Начало<input
                required
                type="time"
                v-model="f.start_time" /></label
            ><label
              >Окончание<input required type="time" v-model="f.end_time"
            /></label>
            <p v-if="auth.user && auth.user.approval_status !== 'approved'">
              Ожидается подтверждение аккаунта.
            </p>
            <button
              class="primary"
              :disabled="
                Boolean(auth.user && auth.user.approval_status !== 'approved')
              "
            >
              {{
                auth.user ? "Оформить бронирование" : "Войти и забронировать"
              }}
            </button>
          </form>
        </div></template
      ></template
    >
  </main>
</template>
