<script setup lang="ts">
import { onMounted, ref } from "vue";
import { api, message } from "../../shared/core";
const data = ref<{
    rooms: number;
    buildings: number;
    by_room: { room__name: string; total: number }[];
  }>(),
  error = ref("");
onMounted(async () => {
  try {
    data.value = (await api.get("admin/statistics/")).data;
  } catch (e) {
    error.value = message(e);
  }
});
</script>
<template>
  <h1>Обзор кампуса</h1>
  <p role="alert" v-if="error">{{ error }}</p>
  <template v-if="data"
    ><div class="cards">
      <div class="panel">
        <strong>{{ data.buildings }}</strong>
        <p>Действующих зданий</p>
      </div>
      <div class="panel">
        <strong>{{ data.rooms }}</strong>
        <p>Действующих аудиторий</p>
      </div>
    </div>
    <div class="panel">
      <h2>Бронирования по аудиториям</h2>
      <p>Все даты, кроме отменённых заявок</p>
      <p v-for="r in data.by_room">{{ r.room__name }} · {{ r.total }}</p>
      <p v-if="!data.by_room.length">Бронирований пока нет.</p>
    </div></template
  >
</template>
