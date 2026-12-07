<script setup lang="ts">
import { ref, computed, watch } from "vue";
import { useRoute } from "vue-router";
import { Plus, Pencil } from "lucide-vue-next";
import {
  api,
  message,
  labels,
  type Building,
  type Floor,
} from "../../shared/core";
type Row = Record<string, any>;
type Field = { k: string; l: string; t?: string; items?: string[] };
const route = useRoute(),
  kind = computed(() => String(route.params.kind)),
  rows = ref<Row[]>([]),
  editing = ref<Row | null>(null),
  q = ref(""),
  filter = ref(""),
  sort = ref("id"),
  page = ref(1),
  notice = ref(""),
  error = ref("");
const buildings = ref<Building[]>([]),
  floors = ref<Floor[]>([]),
  equipment = ref<{ id: number; name: string }[]>([]);
const chosenBuilding = ref(0),
  chosenFloor = ref(0);
const titles: Record<string, string> = {
  users: "Пользователи",
  buildings: "Здания",
  floors: "Этажи",
  rooms: "Аудитории",
  equipment: "Оборудование",
};
const active = { k: "is_active", l: "Активно", t: "checkbox" },
  name = { k: "name", l: "Название" },
  description = { k: "description", l: "Описание", t: "textarea" };
const hours = [
  { k: "opening_time", l: "Открытие", t: "time" },
  { k: "closing_time", l: "Закрытие", t: "time" },
];
const fields: Record<string, Field[]> = {
  users: [
    { k: "username", l: "Логин", t: "read" },
    { k: "first_name", l: "Имя" },
    { k: "last_name", l: "Фамилия" },
    { k: "middle_name", l: "Отчество" },
    { k: "email", l: "Email" },
    { k: "organization", l: "Организация" },
    { k: "phone", l: "Телефон" },
    { k: "role", l: "Роль", items: ["user", "manager", "admin"] },
    {
      k: "approval_status",
      l: "Подтверждение",
      items: ["pending", "approved", "rejected"],
    },
    active,
    { k: "date_joined", l: "Дата регистрации", t: "read" },
    { k: "password", l: "Новый пароль", t: "password" },
  ],
  buildings: [
    name,
    { k: "address", l: "Адрес" },
    description,
    ...hours,
    active,
  ],
  floors: [
    { k: "building", l: "Здание", t: "relation" },
    { k: "number", l: "Номер", t: "number" },
    name,
    description,
    active,
  ],
  rooms: [
    { k: "building_name", l: "Здание", t: "read" },
    { k: "available", l: "Доступна сейчас", t: "read" },
    { k: "floor", l: "Этаж", t: "relation" },
    { k: "number", l: "Номер" },
    name,
    { k: "capacity", l: "Вместимость", t: "number" },
    { k: "equipment", l: "Оснащение", t: "equipment" },
    { k: "has_air_conditioning", l: "Кондиционер", t: "checkbox" },
    { k: "is_accessible", l: "Безбарьерный доступ", t: "checkbox" },
    ...hours,
    description,
    active,
  ],
  equipment: [name],
};
const url = computed(() =>
  kind.value === "users" ? "admin/users/" : kind.value + "/",
);
const visible = computed(() =>
  rows.value
    .filter(
      (r) =>
        (!chosenBuilding.value || r.building === chosenBuilding.value) &&
        (!chosenFloor.value || r.floor === chosenFloor.value) &&
        Object.values(r)
          .join(" ")
          .toLowerCase()
          .includes(q.value.toLowerCase()) &&
        (!filter.value ||
          String(kind.value === "users" ? r.approval_status : r.is_active) ===
            filter.value),
    )
    .sort((a, b) =>
      String(a[sort.value]).localeCompare(String(b[sort.value]), "ru", {
        numeric: true,
      }),
    ),
);
function relation(k: string, id: number) {
  if (k === "building") return buildings.value.find((b) => b.id === id)?.name;
  const f = floors.value.find((f) => f.id === id);
  return f
    ? buildings.value.find((b) => b.id === f.building)?.name + " · " + f.name
    : "";
}
function display(r: Row, f: Field) {
  const v = r[f.k];
  if (f.k === "available") return v && r.is_active ? "Да" : "Нет";
  if (f.t === "relation") return relation(f.k, v);
  if (f.t === "equipment") return r.equipment_names?.join(", ");
  if (f.t === "checkbox") return v ? "Да" : "Нет";
  if (f.k === "date_joined") return new Date(v).toLocaleDateString("ru-RU");
  return labels[v] || v || "—";
}
async function load() {
  error.value = "";
  try {
    [rows.value, buildings.value, floors.value, equipment.value] =
      await Promise.all(
        [url.value, "buildings/", "floors/", "equipment/"].map(
          async (url) =>
            (
              await api.get(url, {
                params:
                  url === "rooms/" ? { archived: 1, now: 1 } : { archived: 1 },
              })
            ).data,
        ),
      );
  } catch (e) {
    error.value = message(e);
  }
}
watch(
  kind,
  () => {
    editing.value = null;
    q.value = "";
    filter.value = "";
    chosenBuilding.value = 0;
    chosenFloor.value = 0;
    sort.value = "id";
    notice.value = "";
    load();
  },
  { immediate: true },
);
watch([q, filter, sort], () => {
  page.value = 1;
});
function edit(row?: Row) {
  editing.value = row
    ? structuredClone(JSON.parse(JSON.stringify(row)))
    : {
        is_active: true,
        opening_time: kind.value === "buildings" ? "09:00" : null,
        closing_time: kind.value === "buildings" ? "18:00" : null,
        equipment: [],
      };
  notice.value = "";
}
async function save() {
  const r = editing.value;
  if (!r) return;
  const data: Row = {};
  for (const f of fields[kind.value])
    if (
      f.t !== "read" &&
      r[f.k] !== undefined &&
      !(f.k === "password" && !r.password)
    )
      data[f.k] = f.t === "time" && !r[f.k] ? null : r[f.k];
  if (r.id && !confirm("Сохранить изменения?")) return;
  try {
    if (r.id) await api.patch(url.value + r.id + "/", data);
    else await api.post(url.value, data);
    editing.value = null;
    notice.value = "Изменения сохранены";
    await load();
  } catch (e) {
    error.value = message(e);
  }
}
</script>
<template>
  <div class="section-title">
    <h1>{{ titles[kind] }}</h1>
    <button v-if="kind !== 'users'" @click="edit()"><Plus />Добавить</button>
  </div>
  <p v-if="notice" role="status">{{ notice }}</p>
  <p v-if="error" role="alert">{{ error }}</p>
  <form v-if="editing" class="panel editform" @submit.prevent="save">
    <h2>{{ editing.id ? "Редактирование" : "Новая запись" }}</h2>
    <label v-for="f in fields[kind]"
      >{{ f.l }}
      <span v-if="f.t === 'read'">{{ display(editing, f) }}</span><select
        v-else-if="f.items"
        v-model="editing[f.k]"
      >
        <option v-for="v in f.items" :value="v">{{ labels[v] }}</option>
      </select>
      <select v-else-if="f.t === 'relation'" v-model="editing[f.k]" required>
        <option
          v-for="r in f.k === 'building' ? buildings : floors"
          :value="r.id"
        >
          {{ relation(f.k, r.id) }}
        </option>
      </select>
      <select v-else-if="f.t === 'equipment'" v-model="editing[f.k]" multiple>
        <option v-for="v in equipment" :value="v.id">{{ v.name }}</option>
      </select>
      <textarea v-else-if="f.t === 'textarea'" v-model="editing[f.k]" /><input
        v-else-if="f.t === 'checkbox'"
        type="checkbox"
        v-model="editing[f.k]" /><input
        v-else
        :type="f.t || 'text'"
        v-model="editing[f.k]"
        :autocomplete="f.t === 'password' ? 'new-password' : 'off'"
    /></label>
    <div class="actions">
      <button class="primary">Сохранить</button
      ><button type="button" @click="editing = null">Закрыть</button>
    </div>
  </form>
  <div class="actions">
    <template v-if="kind === 'rooms'"
      ><label
        >Здание<select v-model="chosenBuilding" @change="chosenFloor = 0">
          <option :value="0">Все</option>
          <option v-for="b in buildings" :value="b.id">{{ b.name }}</option>
        </select></label
      ><label
        >Этаж<select v-model="chosenFloor">
          <option :value="0">Все</option>
          <option
            v-for="f in floors.filter(
              (f) => !chosenBuilding || f.building === chosenBuilding,
            )"
            :value="f.id"
          >
            {{ f.name }}
          </option>
        </select></label
      ></template
    ><label>Поиск<input v-model="q" placeholder="По всем полям" /></label
    ><label v-if="kind !== 'equipment'"
      >Статус<select v-model="filter">
        <option value="">Все</option>
        <option
          v-for="v in kind === 'users'
            ? ['approved', 'pending', 'rejected']
            : ['true', 'false']"
          :value="v"
        >
          {{ labels[v] || (v === "true" ? "Активно" : "Архив") }}
        </option>
      </select></label
    ><label
      >Сортировка<select v-model="sort">
        <option value="id">По ID</option>
        <option
          v-for="f in fields[kind].filter(
            (f) => !['password', 'equipment'].includes(f.t || ''),
          )"
          :value="f.k"
        >
          {{ f.l }}
        </option>
      </select></label
    >
  </div>
  <div class="tablewrap">
    <table>
      <thead>
        <tr>
          <th>Правка</th>
          <th v-for="f in fields[kind].filter((f) => f.t !== 'password')">
            {{ f.l }}
          </th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="r in visible.slice((page - 1) * 15, page * 15)">
          <td>
            <button
              @click="edit(r)"
              :aria-label="'Редактировать ' + (r.name || r.username)"
            >
              <Pencil />
            </button>
          </td>
          <td v-for="f in fields[kind].filter((f) => f.t !== 'password')">
            {{ display(r, f) }}
          </td>
        </tr>
      </tbody>
    </table>
  </div>
  <p v-if="!visible.length">Записей нет.</p>
  <div class="actions">
    <button :disabled="page === 1" @click="page--">Назад</button>{{ page }} /
    {{ Math.max(1, Math.ceil(visible.length / 15))
    }}<button :disabled="page * 15 >= visible.length" @click="page++">
      Вперёд
    </button>
  </div>
</template>
