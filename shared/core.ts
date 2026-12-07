import axios from "axios";
import { defineStore } from "pinia";
import { ref } from "vue";

export interface User {
  id: number;
  username: string;
  first_name: string;
  last_name: string;
  middle_name: string;
  phone: string;
  organization: string;
  email: string;
  role: string;
  approval_status: string;
  is_active: boolean;
  date_joined: string;
}
export interface Building {
  id: number;
  name: string;
  address: string;
  description: string;
  opening_time: string;
  closing_time: string;
  is_active: boolean;
}
export interface Floor {
  id: number;
  building: number;
  name: string;
  number: number;
  description: string;
  has_map: boolean;
  map_width: number;
  map_height: number;
  is_active: boolean;
}
export interface Room {
  id: number;
  name: string;
  number: string;
  floor: number;
  floor_number: number;
  building: number;
  building_name: string;
  capacity: number;
  description: string;
  equipment: number[];
  equipment_names: string[];
  available: boolean | null;
  hours: string[];
  has_air_conditioning: boolean;
  is_accessible: boolean;
  is_active: boolean;
}
export interface Part {
  id?: number;
  type: string;
  room: number | null;
  label: string;
  x: number;
  y: number;
  width: number;
  height: number;
  color: string;
  rotation: number;
  z_index: number;
}
export interface Booking {
  id: number;
  room: number;
  user: number;
  room_name: string;
  username: string;
  date: string;
  start_time: string;
  end_time: string;
  status: string;
  event_name: string;
  description: string;
}
export const api = axios.create({ baseURL: "/api/v1/", timeout: 15000 });
let access = "";
let refreshing: Promise<boolean> | undefined;
export async function csrf() {
  const { data } = await api.get("auth/csrf/");
  return { "X-CSRFToken": data.csrf };
}
async function refresh() {
  try {
    const state = (await api.get("auth/csrf/")).data;
    if (!state.has_session) {
      access = "";
      return false;
    }
    const { data } = await api.post(
      "auth/refresh/",
      {},
      { headers: { "X-CSRFToken": state.csrf } },
    );
    access = data.access;
    return true;
  } catch {
    access = "";
    return false;
  }
}
function renew() {
  return (refreshing ??= refresh().finally(() => {
    refreshing = undefined;
  }));
}
api.interceptors.request.use((c) => {
  if (access) c.headers.Authorization = "Bearer " + access;
  return c;
});
api.interceptors.response.use(
  (r) => r,
  async (e) => {
    const c = e.config;
    if (
      e.response?.status === 401 &&
      access &&
      !c._retry &&
      !["auth/login/", "auth/refresh/", "auth/csrf/", "auth/logout/"].includes(
        c.url,
      )
    ) {
      c._retry = true;
      if (await renew()) return api(c);
    }
    throw e;
  },
);
export function message(e: unknown): string {
  if (axios.isAxiosError(e)) {
    const d = e.response?.data;
    if (d && typeof d === "object")
      return Object.entries(d)
        .map(([k, v]) =>
          ["detail", "non_field_errors"].includes(k)
            ? String(v)
            : k + " — " + String(v),
        )
        .join(" · ");
    return "Сервис недоступен. Проверьте соединение и повторите попытку.";
  }
  return String(e);
}
export const useAuth = defineStore("auth", () => {
  const user = ref<User | null>(null);
  async function load() {
    user.value = (await api.get<User>("auth/me/")).data;
  }
  async function init() {
    if (await renew()) await load();
  }
  async function login(username: string, password: string) {
    access = (
      await api.post(
        "auth/login/",
        { username, password },
        { headers: await csrf() },
      )
    ).data.access;
    await load();
  }
  async function logout() {
    await api.post("auth/logout/", {}, { headers: await csrf() });
    access = "";
    user.value = null;
  }
  return { user, init, load, login, logout };
});
export const labels: Record<string, string> = {
  pending: "На проверке",
  approved: "Подтверждён",
  rejected: "Отклонён",
  admin: "Администратор",
  manager: "Менеджер",
  user: "Пользователь",
  active: "Активно",
  cancelled: "Отменено",
};
export function today() {
  return new Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Moscow" }).format(
    new Date(),
  );
}
export function shift(day: string, n: number) {
  const d = new Date(day + "T12:00:00Z");
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}
export const short = (s: string) => s.slice(0, 5);
export function minutes(s: string) {
  return Number(s.slice(0, 2)) * 60 + Number(s.slice(3, 5));
}
export function dateLabel(s: string) {
  return new Date(s + "T12:00:00").toLocaleDateString("ru-RU", {
    day: "numeric",
    month: "long",
  });
}
