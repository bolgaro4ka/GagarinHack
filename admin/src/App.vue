<script setup lang="ts">
import Header from "../../shared/Header.vue";
import { useAuth } from "../../shared/core";
import { ref } from "vue";
const auth = useAuth(),
  open = ref(false);
const menu = [
  ["/", "Обзор"],
  ["/bookings", "Бронирования"],
  ["/calendar", "Календарь"],
  ["/directory/users", "Пользователи"],
  ["/directory/buildings", "Здания"],
  ["/directory/floors", "Этажи"],
  ["/directory/rooms", "Аудитории"],
  ["/directory/equipment", "Оборудование"],
  ["/maps", "Конструктор этажей"],
];
</script>
<template>
  <Header admin /><RouterView v-if="$route.path === '/login'" />
  <main v-else class="wrap console">
    <button class="navtoggle" @click="open = !open">Разделы панели</button>
    <aside :class="{ shown: open }">
      <h3>Управление</h3>
      <RouterLink
        v-for="[url, label] in menu.slice(
          0,
          auth.user?.role === 'admin' ? menu.length : 3,
        )"
        :to="url"
        @click="open = false"
        >{{ label }}</RouterLink
      >
    </aside>
    <section class="workspace"><RouterView :key="$route.path" /></section>
  </main>
</template>
<style>
.console {
  display: grid;
  grid-template-columns: 190px minmax(0, 1fr);
  gap: 30px;
  margin-top: 30px;
}
.workspace {
  min-width: 0;
}
.workspace h1 {
  font-size: clamp(28px, 4vw, 44px);
  margin-bottom: 18px;
}
.console aside {
  display: flex;
  flex-direction: column;
  align-self: start;
  gap: 4px;
}
.console aside h3 {
  margin: 0 10px 12px;
}
.console aside a {
  padding: 9px 10px;
  border-radius: 6px;
  text-decoration: none;
}
.console aside a.router-link-exact-active {
  background: var(--wash);
  font-weight: 750;
}
.tablewrap,
.mapscroll {
  overflow: auto;
  max-width: 100%;
  margin: 16px 0;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 8px;
}
.tablewrap table {
  width: 100%;
  border-collapse: collapse;
  white-space: nowrap;
  font-size: 13px;
}
.tablewrap th,
.tablewrap td {
  text-align: left;
  padding: 9px;
  border-bottom: 1px solid var(--line);
}
.editform,
.cards {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}
.editform h2,
.editform .actions {
  grid-column: 1/-1;
}
.editor {
  min-width: 260px;
  height: auto;
  touch-action: pan-x pan-y;
}
.editor g {
  cursor: grab;
  touch-action: none;
}
.cards strong {
  font-size: 40px;
}
.navtoggle {
  display: none;
}
.workspace .actions {
  margin: 10px 0;
}
@media (max-width: 750px) {
  .console {
    display: block;
  }
  .console aside {
    display: none;
  }
  .console aside.shown {
    display: flex;
  }
  .navtoggle {
    display: flex;
    margin-bottom: 16px;
  }
  .editform {
    grid-template-columns: 1fr;
  }
}
</style>
