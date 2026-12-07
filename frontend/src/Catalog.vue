<script setup lang="ts">
import { ref, computed, watch, onMounted } from "vue";
import { useRoute } from "vue-router";
import {
  ArrowUpRight,
  ArrowRight,
  MapPin,
  Users,
  Search,
  SlidersHorizontal,
  Building2,
  DoorOpen,
  Layers3,
  Clock3,
  ChevronRight,
} from "lucide-vue-next";
import {
  api,
  message,
  short,
  type Building,
  type Floor,
  type Room,
  type Part,
} from "../../shared/core";
import { useFilters } from "./store";
import Architecture from "./Architecture.vue";
const route = useRoute(),
  filters = useFilters(),
  f = filters.fields;
const buildings = ref<Building[]>([]),
  floors = ref<Floor[]>([]),
  rooms = ref<Room[]>([]),
  all = ref<Room[]>([]),
  parts = ref<Part[]>([]),
  equipment = ref<{ id: number; name: string }[]>([]);
const selected = ref<Room>(),
  extra = ref(false),
  error = ref(""),
  busy = ref(false);
const floor = computed(() =>
  floors.value.find((v) => v.id === Number(route.params.floor)),
);
const building = computed(() =>
  buildings.value.find(
    (v) => v.id === (floor.value?.building || Number(route.params.building)),
  ),
);
const visible = computed(() =>
  rooms.value.filter(
    (r) =>
      (!building.value || building.value.id === r.building) &&
      (!floor.value || floor.value.id === r.floor),
  ),
);
const stage = computed(() =>
  route.name === "catalog"
    ? "catalog"
    : route.name === "building"
      ? "building"
      : "floor",
);
let seq = 0;
async function load() {
  const n = ++seq;
  busy.value = true;
  error.value = "";
  try {
    const result = (
      await api.get<Room[]>("rooms/", { params: filters.params() })
    ).data;
    if (n === seq) {
      rooms.value = result;
      selected.value = result.find((r) => r.id === selected.value?.id);
    }
  } catch (e) {
    if (n === seq) {
      error.value = message(e);
      rooms.value = [];
    }
  } finally {
    if (n === seq) busy.value = false;
  }
}
onMounted(async () => {
  try {
    [buildings.value, floors.value, equipment.value, all.value] =
      await Promise.all(
        ["buildings/", "floors/", "equipment/", "rooms/"].map(
          async (url) => (await api.get(url)).data,
        ),
      );
  } catch (e) {
    error.value = message(e);
  }
});
watch(() => filters.params().toString(), load, { immediate: true });
watch(floor, async (v) => {
  parts.value = [];
  selected.value = undefined;
  if (v?.has_map)
    try {
      const result = (await api.get("floors/" + v.id + "/map/")).data;
      if (floor.value?.id === v.id) parts.value = result;
    } catch (e) {
      error.value = message(e);
    }
});
function matches(id: number | null) {
  return rooms.value.find((r) => r.id === id);
}
</script>
<template>
  <main class="wrap">
    <div class="crumb">
      <Building2 :size="15" /> Кампус <ChevronRight /><RouterLink to="/"
        >Каталог</RouterLink
      ><template v-if="building"
        ><ChevronRight /><RouterLink :to="'/buildings/' + building.id">{{
          building.name
        }}</RouterLink></template
      ><template v-if="floor"><ChevronRight />{{ floor.name }}</template>
    </div>
    <div class="title-row">
      <div>
        <h1>
          {{
            stage === "catalog"
              ? "Каталог пространств"
              : floor?.name || building?.name || "Пространство"
          }}
        </h1>
        <p>
          {{
            stage === "catalog"
              ? "Найдите аудиторию для учёбы, встреч и совместной работы."
              : building?.description
          }}
        </p>
      </div>
      <span class="timezone"><Clock3 /> Москва · МСК</span>
    </div>
    <template v-if="stage === 'catalog'"
      ><section class="campus-card" v-for="b in buildings" :key="b.id">
        <div class="hero-copy">
          <span class="hero-label"
            ><span class="dot" />Университетский кампус</span
          >
          <h2>{{ b.name }}</h2>
          <p><MapPin />{{ b.address }}</p>
          <div class="hero-meta">
            <span
              ><Layers3 />{{
                floors.filter((i) => i.building === b.id).length
              }}
              эт.</span
            ><span
              ><DoorOpen />{{
                all.filter((r) => r.building === b.id).length
              }}
              ауд.</span
            ><span
              >{{
                rooms.filter((r) => r.building === b.id && r.available).length
              }}
              доступно</span
            >
          </div>
          <RouterLink class="light-btn" :to="'/buildings/' + b.id"
            >Открыть здание <ArrowUpRight
          /></RouterLink>
        </div>
        <Architecture /></section
    ></template>
    <div v-if="building" class="tabs">
      <RouterLink
        v-for="v in floors.filter((v) => v.building === building?.id)"
        :to="'/floors/' + v.id"
        :key="v.id"
        >{{ v.name }} ·
        {{ all.filter((r) => r.floor === v.id).length }} ауд.</RouterLink
      >
    </div>
    <section class="catalog">
      <div class="section-title">
        <h2>
          {{ stage === "catalog" ? "Все аудитории" : "Аудитории" }}
          <small>{{ visible.length }}</small>
        </h2>
        <button @click="extra = !extra" :aria-expanded="extra">
          <SlidersHorizontal />Фильтры
        </button>
      </div>
      <div class="filterbar">
        <label class="search"
          ><span>Поиск</span>
          <div>
            <Search /><input
              placeholder="Название или номер"
              v-model="f.q"
            /></div></label
        ><label>Дата<input type="date" v-model="f.date" /></label
        ><label>С<input type="time" v-model="f.start_time" /></label
        ><label>До<input type="time" v-model="f.end_time" /></label>
      </div>
      <div v-if="extra" class="panel filter-more">
        <label
          >Здание<select v-model="f.floor__building" @change="f.floor = ''">
            <option value="">Все здания</option>
            <option v-for="b in buildings" :value="String(b.id)">
              {{ b.name }}
            </option>
          </select></label
        ><label
          >Этаж<select v-model="f.floor">
            <option value="">Все этажи</option>
            <option
              v-for="v in floors.filter(
                (v) =>
                  !f.floor__building ||
                  String(v.building) === f.floor__building,
              )"
              :value="String(v.id)"
            >
              {{ v.name }}
            </option>
          </select></label
        ><label
          >Минимум мест<input type="number" min="1" v-model="f.capacity__gte"
        /></label>
        <div class="checks">
          <label v-for="e in equipment"
            ><input type="checkbox" v-model="f.equipment" :value="e.id" />{{
              e.name
            }}</label
          ><label
            ><input type="checkbox" v-model="f.free" />Только свободные</label
          ><label
            ><input type="checkbox" v-model="f.is_accessible" />Безбарьерный
            доступ</label
          ><label
            ><input
              type="checkbox"
              v-model="f.has_air_conditioning"
            />Кондиционер</label
          >
        </div>
        <button @click="filters.reset">Сбросить фильтры</button>
      </div>
      <div v-if="floor?.has_map && parts.length" class="panel">
        <div class="section-title">
          <h3>Схема этажа</h3>
          <span class="muted">Условный план</span>
        </div>
        <svg
          class="floorplan"
          :viewBox="'0 0 ' + floor.map_width + ' ' + floor.map_height"
        >
          <g
            v-for="p in parts"
            :transform="'rotate(' + p.rotation + ' ' + p.x + ' ' + p.y + ')'"
            @click="selected = matches(p.room)"
            @keydown.enter="selected = matches(p.room)"
            :tabindex="p.room ? 0 : undefined"
          >
            <rect
              :x="p.x"
              :y="p.y"
              :width="p.width"
              :height="p.height"
              :fill="
                p.room
                  ? matches(p.room)?.available
                    ? '#c5dfbf'
                    : matches(p.room)
                      ? '#e5bcb1'
                      : '#c6c9c8'
                  : p.color
              "
              :stroke="selected?.id === p.room ? '#153d35' : '#87988e'"
              rx="4"
            />
            <text
              :x="p.x + p.width / 2"
              :y="p.y + p.height / 2"
              text-anchor="middle"
              fill="#263e36"
            >
              {{ p.label }}
            </text>
          </g>
        </svg>
        <p v-if="selected">
          {{ selected.name }} · {{ selected.capacity }} мест ·
          {{ selected.available ? "Доступна" : "Занята" }}
          <RouterLink :to="'/rooms/' + selected.id">Расписание →</RouterLink>
        </p>
      </div>
      <p role="alert" v-if="error">{{ error }}</p>
      <p v-else-if="busy">Проверяем доступность…</p>
      <p v-else-if="!visible.length" class="panel">
        По выбранным параметрам аудиторий нет.
        <button @click="filters.reset">Сбросить фильтры</button>
      </p>
      <div class="roomgrid">
        <RouterLink
          class="room-card"
          v-for="r in visible"
          :key="r.id"
          :to="'/rooms/' + r.id"
          ><div class="room-meta">
            <span class="room-icon"><DoorOpen /></span
            ><span class="badge" :class="{ occupied: !r.available }"
              ><i />{{ r.available ? "Свободна" : "Недоступна" }}</span
            >
          </div>
          <h3>{{ r.name }}</h3>
          <p>
            {{ r.building_name }} · Этаж {{ r.floor_number }} · № {{ r.number }}
          </p>
          <div class="equipment">
            <span><Users />{{ r.capacity }} мест</span
            ><span v-for="e in r.equipment_names">{{ e }}</span>
          </div>
          <div class="card-foot">
            <span
              ><Clock3 />{{ short(r.hours[0]) }} – {{ short(r.hours[1]) }}</span
            ><ArrowRight /></div
        ></RouterLink>
      </div>
    </section>
  </main>
</template>
