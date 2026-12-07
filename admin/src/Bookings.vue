<script setup lang="ts">
import { computed, ref, onMounted } from "vue";
import { useRoute } from "vue-router";
import {
  api,
  message,
  short,
  labels,
  today,
  type Booking,
  type Room,
  type Building,
  type Floor,
} from "../../shared/core";
const route = useRoute(),
  rows = ref<Booking[]>([]),
  rooms = ref<Room[]>([]),
  users = ref<{ id: number; username: string }[]>([]),
  buildings = ref<Building[]>([]),
  floors = ref<Floor[]>([]);
const date = ref(route.name === "calendar" ? today() : ""),
  room = ref(0),
  floor = ref(0),
  building = ref(0),
  error = ref(""),
  notice = ref(""),
  form = ref<Partial<Booking> | null>(null);
const options = computed(() =>
  rooms.value.filter(
    (r) =>
      (!building.value || r.building === building.value) &&
      (!floor.value || r.floor === floor.value),
  ),
);
const visible = computed(() =>
  rows.value.filter(
    (b) =>
      (!date.value || b.date === date.value) &&
      (!room.value || b.room === room.value) &&
      ((!floor.value && !building.value) ||
        options.value.some((r) => r.id === b.room)),
  ),
);
async function load() {
  rows.value = (await api.get("bookings/?all=1")).data;
}
onMounted(async () => {
  try {
    await load();
    [rooms.value, users.value, buildings.value, floors.value] =
      await Promise.all(
        ["rooms/", "admin/organizers/", "buildings/", "floors/"].map(
          async (u) => (await api.get(u)).data,
        ),
      );
  } catch (e) {
    error.value = message(e);
  }
});
async function save() {
  const b = form.value!;
  try {
    const body = {
      date: b.date,
      start_time: b.start_time,
      end_time: b.end_time,
      event_name: b.event_name,
      description: b.description,
    };
    if (b.id) await api.patch("bookings/" + b.id + "/?all=1", body);
    else await api.post("bookings/", { ...body, user: b.user, room: b.room });
    form.value = null;
    await load();
    notice.value = "Бронирование сохранено";
    error.value = "";
  } catch (e) {
    error.value = message(e);
  }
}
async function cancel(id: number) {
  if (confirm("Отменить бронирование № " + id + "?"))
    try {
      await api.post("bookings/" + id + "/cancel/?all=1");
      await load();
    } catch (e) {
      error.value = message(e);
    }
}
</script>
<template>
  <div class="section-title">
    <h1>
      {{ route.name === "calendar" ? "Календарь занятости" : "Бронирования" }}
    </h1>
    <button
      @click="
        form = { date: date || today(), start_time: '09:00', end_time: '10:00' }
      "
    >
      Создать
    </button>
  </div>
  <p role="alert" v-if="error">{{ error }}</p>
  <p role="status">{{ notice }}</p>
  <div class="actions">
    <label>Дата<input type="date" v-model="date" /></label
    ><label
      >Здание<select
        v-model="building"
        @change="
          room = 0;
          floor = 0;
        "
      >
        <option :value="0">Все</option>
        <option v-for="b in buildings" :value="b.id">{{ b.name }}</option>
      </select></label
    ><label
      >Этаж<select v-model="floor" @change="room = 0">
        <option :value="0">Все</option>
        <option
          v-for="f in floors.filter(
            (f) => !building || f.building === building,
          )"
          :value="f.id"
        >
          {{ f.name }}
        </option>
      </select></label
    ><label
      >Аудитория<select v-model="room">
        <option :value="0">Все</option>
        <option v-for="r in options" :value="r.id">{{ r.name }}</option>
      </select></label
    >
  </div>
  <form v-if="form" class="panel editform" @submit.prevent="save">
    <label
      >Аудитория<select v-model="form.room" required :disabled="!!form.id">
        <option v-for="r in rooms" :value="r.id">{{ r.name }}</option>
      </select></label
    ><label
      >Организатор<select v-model="form.user" required :disabled="!!form.id">
        <option v-for="u in users" :value="u.id">{{ u.username }}</option>
      </select></label
    ><label>Дата<input type="date" required v-model="form.date" /></label
    ><label
      >Начало<input type="time" required v-model="form.start_time" /></label
    ><label
      >Окончание<input type="time" required v-model="form.end_time" /></label
    ><label>Мероприятие<input v-model="form.event_name" /></label
    ><label>Описание<textarea v-model="form.description" /></label>
    <div class="actions">
      <button class="primary">Сохранить</button
      ><button type="button" @click="form = null">Закрыть</button>
    </div>
  </form>
  <div v-for="b in visible" class="panel">
    <div class="section-title">
      <h3>
        {{ short(b.start_time) }}–{{ short(b.end_time) }} · {{ b.room_name }}
      </h3>
      <span>{{ labels[b.status] }}</span>
    </div>
    <p>{{ b.date }} · {{ b.username }} · № {{ b.id }} {{ b.event_name }}</p>
    <div class="actions" v-if="b.status === 'active'">
      <button @click="form = { ...b }">Перенести</button
      ><button @click="cancel(b.id)">Отменить</button>
    </div>
  </div>
  <p v-if="!visible.length" class="panel">Для выбранных условий записей нет.</p>
</template>
