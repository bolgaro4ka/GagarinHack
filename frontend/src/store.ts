import { defineStore } from "pinia";
import { reactive, watch } from "vue";
import { today, shift } from "../../shared/core";
export const useFilters = defineStore("filters", () => {
  const initial = () => ({
    q: "",
    date: shift(today(), 1),
    start_time: "12:00",
    end_time: "13:00",
    capacity__gte: "",
    floor: "",
    floor__building: "",
    free: false,
    is_accessible: false,
    has_air_conditioning: false,
    equipment: [] as number[],
  });
  const fields = reactive(initial());
  // Keep the selected interval if the user reloads the checkout in this tab.
  const key = "campus-filters-v1";
  try {
    const saved = JSON.parse(sessionStorage.getItem(key) || "null");
    if (
      saved &&
      typeof saved.date === "string" &&
      Array.isArray(saved.equipment)
    ) {
      for (const k of Object.keys(fields) as (keyof typeof fields)[]) {
        if (typeof saved[k] === typeof fields[k])
          Object.assign(fields, { [k]: saved[k] });
      }
    }
  } catch {
    sessionStorage.removeItem(key);
  }
  watch(fields, () => sessionStorage.setItem(key, JSON.stringify(fields)), {
    deep: true,
  });
  function params() {
    const result = new URLSearchParams();
    for (const [k, v] of Object.entries(fields)) {
      if (Array.isArray(v)) {
        v.forEach((x) => result.append(k, String(x)));
      } else if (v) result.set(k, v === true ? "1" : String(v));
    }
    return result;
  }
  function reset() {
    Object.assign(fields, initial());
  }
  return { fields, params, reset };
});
