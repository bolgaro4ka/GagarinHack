<script setup lang="ts">
import { ref, watch, onMounted, computed } from "vue";
import {
  api,
  message,
  type Floor,
  type Room,
  type Part,
  type Building,
} from "../../shared/core";
const floors = ref<Floor[]>([]),
  rooms = ref<Room[]>([]),
  buildings = ref<Building[]>([]),
  id = ref(0),
  parts = ref<Part[]>([]),
  index = ref(-1),
  zoom = ref(1),
  preview = ref(false),
  grid = ref(true),
  svg = ref<SVGSVGElement>(),
  error = ref(""),
  notice = ref(""),
  dirty = ref(false);
const item = computed(() => parts.value[index.value]),
  floor = computed(() => floors.value.find((f) => f.id === id.value));
const confirmLeave = () => window.confirm("Оставить несохранённый план?");
const types: Record<string, string> = {
  room: "Аудитория",
  corridor: "Коридор",
  stairs: "Лестница",
  elevator: "Лифт",
  entrance: "Вход",
  wall: "Стена",
  decorative: "Декор",
};
const dimensions = {
  x: "X",
  y: "Y",
  width: "Ширина",
  height: "Высота",
  rotation: "Поворот",
  z_index: "Слой",
};
let drag: { x: number; y: number; px: number; py: number } | null = null;
onMounted(async () => {
  try {
    [floors.value, rooms.value, buildings.value] = await Promise.all(
      ["floors/", "rooms/", "buildings/"].map(
        async (u) => (await api.get(u)).data,
      ),
    );
    id.value = floors.value[0]?.id || 0;
  } catch (e) {
    error.value = message(e);
  }
});
async function load() {
  const target = id.value;
  try {
    const result = (await api.get("floors/" + target + "/map/")).data;
    if (target === id.value) {
      parts.value = result;
      index.value = -1;
      dirty.value = false;
      notice.value = "";
    }
  } catch (e) {
    error.value = message(e);
  }
}
watch(id, load);
function add(type: string) {
  parts.value.push({
    type,
    room: null,
    label: types[type],
    x: 20,
    y: 20,
    width: 140,
    height: 70,
    color: "#d4e4cc",
    rotation: 0,
    z_index: 0,
  });
  index.value = parts.value.length - 1;
  dirty.value = true;
}
function pos(e: PointerEvent) {
  return new DOMPoint(e.clientX, e.clientY).matrixTransform(
    svg.value!.getScreenCTM()!.inverse(),
  );
}
function start(e: PointerEvent, i: number) {
  if (preview.value) return;
  index.value = i;
  const p = pos(e);
  drag = { x: p.x, y: p.y, px: item.value.x, py: item.value.y };
  svg.value!.setPointerCapture(e.pointerId);
}
function move(e: PointerEvent) {
  if (!drag) return;
  const p = pos(e),
    step = grid.value ? 10 : 1;
  item.value.x = Math.round((drag.px + p.x - drag.x) / step) * step;
  item.value.y = Math.round((drag.py + p.y - drag.y) / step) * step;
  dirty.value = true;
}
async function save() {
  if (!confirm("Сохранить план этажа?")) return;
  try {
    await api.put("floors/" + id.value + "/map/", parts.value);
    await load();
    notice.value = "Карта сохранена";
  } catch (e) {
    error.value = message(e);
  }
}
</script>
<template>
  <h1>Конструктор этажей</h1>
  <p role="alert" v-if="error">{{ error }}</p>
  <p role="status">{{ notice }}</p>
  <div class="actions">
    <label
      >Этаж<select
        :value="id"
        @change="
          (e) => {
            const el = e.target as HTMLSelectElement;
            if (!dirty || confirmLeave()) id = Number(el.value);
            else el.value = String(id);
          }
        "
      >
        <option v-for="f in floors" :value="f.id">
          {{ buildings.find((b) => b.id === f.building)?.name }} · {{ f.name }}
        </option>
      </select></label
    ><label
      >Масштаб<input
        type="range"
        min=".5"
        max="2.5"
        step=".1"
        v-model.number="zoom" /></label
    ><button @click="preview = !preview">
      {{ preview ? "Редактировать" : "Предпросмотр" }}</button
    ><button v-if="floor" class="primary" @click="save">Сохранить карту</button>
  </div>
  <template v-if="floor"
    ><div v-if="!preview" class="tabs">
      <button v-for="(label, key) in types" @click="add(key)">
        + {{ label }}
      </button>
    </div>
    <div class="mapscroll">
      <svg
        ref="svg"
        class="editor"
        :viewBox="'0 0 ' + floor.map_width + ' ' + floor.map_height"
        :style="{ width: zoom * 100 + '%' }"
        @pointermove="move"
        @pointerup="drag = null"
        @pointercancel="drag = null"
      >
        <defs>
          <pattern
            id="grid"
            width="10"
            height="10"
            patternUnits="userSpaceOnUse"
          >
            <circle cx="1" cy="1" r="1" fill="#9ead9f" />
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#grid)" />
        <g
          v-for="p in [...parts].sort((a, b) => a.z_index - b.z_index)"
          :transform="'rotate(' + p.rotation + ' ' + p.x + ' ' + p.y + ')'"
          @pointerdown="start($event, parts.indexOf(p))"
        >
          <rect
            :x="p.x"
            :y="p.y"
            :width="p.width"
            :height="p.height"
            :fill="p.color"
            :stroke="item === p && !preview ? '#1a6636' : '#809286'"
            :stroke-width="item === p && !preview ? 4 : 1"
          />
          <text
            :x="p.x + p.width / 2"
            :y="p.y + p.height / 2"
            text-anchor="middle"
            fill="#172d25"
          >
            {{ p.label }}
          </text>
        </g>
      </svg>
    </div>
    <form
      v-if="item && !preview"
      class="panel editform"
      @input="dirty = true"
      @submit.prevent
    >
      <h2>Свойства элемента</h2>
      <label>Название<input v-model="item.label" /></label
      ><label>Цвет<input type="color" v-model="item.color" /></label
      ><label v-for="(l, k) in dimensions"
        >{{ l }}<input type="number" v-model.number="item[k]" /></label
      ><label v-if="item.type === 'room'"
        >Аудитория<select v-model="item.room">
          <option :value="null">Без привязки</option>
          <option
            v-for="r in rooms.filter((r) => r.floor === id)"
            :value="r.id"
          >
            {{ r.name }}
          </option>
        </select></label
      ><label>Привязка к сетке<input type="checkbox" v-model="grid" /></label
      ><button
        @click="
          parts.splice(index, 1);
          index = -1;
          dirty = true;
        "
      >
        Удалить элемент</button
      ><RouterLink to="/directory/rooms">Характеристики аудиторий →</RouterLink>
    </form></template
  >
  <p v-else>Добавьте этаж в справочник.</p>
</template>
