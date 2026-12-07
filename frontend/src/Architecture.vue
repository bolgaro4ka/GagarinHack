<script setup lang="ts">
// Isometric vector illustration of a fictional campus, generated from building dimensions.
const project = (x: number, y: number, z: number) =>
  [245 + (x - y) * 0.92, 193 + (x + y) * 0.37 - z].join(",");
function poly(points: number[][]) {
  return points.map((p) => project(p[0], p[1], p[2])).join(" ");
}
const blocks = [
  [-95, -95, 128, 56, 89],
  [34, -95, 62, 151, 62],
  [-95, -38, 55, 92, 42],
];
</script>
<template>
  <svg class="architecture" viewBox="0 0 480 285" aria-hidden="true">
    <defs>
      <pattern id="dots" width="12" height="12" patternUnits="userSpaceOnUse">
        <circle cx="2" cy="2" r=".65" fill="#9db9a7" />
      </pattern>
    </defs>
    <rect width="480" height="285" fill="url(#dots)" opacity=".55" />
    <g fill="none" stroke="#709b85" stroke-width=".7">
      <template v-for="i in 11" :key="i">
        <polyline
          :points="
            poly([
              [-155 + i * 24, -140, 0],
              [-155 + i * 24, 145, 0],
            ])
          "
        />
        <polyline
          :points="
            poly([
              [-148, -155 + i * 24, 0],
              [150, -155 + i * 24, 0],
            ])
          "
        />
      </template>
    </g>
    <g stroke="#c3d6b7" stroke-linejoin="round">
      <g v-for="([x, y, w, d, h], i) in blocks" :key="i">
        <polygon
          :points="
            poly([
              [x, y, h],
              [x + w, y, h],
              [x + w, y + d, h],
              [x, y + d, h],
            ])
          "
          fill="#89ad91"
        />
        <polygon
          :points="
            poly([
              [x, y + d, 0],
              [x + w, y + d, 0],
              [x + w, y + d, h],
              [x, y + d, h],
            ])
          "
          fill="#376957"
        />
        <polygon
          :points="
            poly([
              [x + w, y, 0],
              [x + w, y + d, 0],
              [x + w, y + d, h],
              [x + w, y, h],
            ])
          "
          fill="#244f43"
        />
        <polygon
          :points="
            poly([
              [x + 5, y + 5, h + 1],
              [x + w - 5, y + 5, h + 1],
              [x + w - 5, y + d - 5, h + 1],
              [x + 5, y + d - 5, h + 1],
            ])
          "
          fill="#709a7f"
        />
        <template v-for="j in Math.floor(h / 16)" :key="j">
          <polygon
            v-for="k in Math.floor(w / 11)"
            :key="k"
            :points="
              poly([
                [x + k * 11 - 8, y + d, j * 15 - 9],
                [x + k * 11 - 1, y + d, j * 15 - 9],
                [x + k * 11 - 1, y + d, j * 15 - 2],
                [x + k * 11 - 8, y + d, j * 15 - 2],
              ])
            "
            fill="#a9c5a4"
            stroke="none"
          />
          <polygon
            v-for="k in Math.floor(d / 11)"
            :key="'s' + k"
            :points="
              poly([
                [x + w, y + k * 11 - 8, j * 15 - 9],
                [x + w, y + k * 11 - 1, j * 15 - 9],
                [x + w, y + k * 11 - 1, j * 15 - 2],
                [x + w, y + k * 11 - 8, j * 15 - 2],
              ])
            "
            fill="#719b85"
            stroke="none"
          />
        </template>
      </g>
    </g>
  </svg>
</template>
