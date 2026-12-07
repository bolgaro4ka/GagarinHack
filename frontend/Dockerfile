FROM docker.io/library/node:22-alpine AS build
WORKDIR /app
COPY package*.json ./
COPY admin/package.json admin/
COPY frontend/package.json frontend/
RUN npm ci
COPY shared shared
COPY frontend frontend
RUN npm run build -w campus-frontend
FROM docker.io/library/nginx:1.28-alpine
COPY nginx/default.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/frontend/dist /usr/share/nginx/html
COPY nginx/nginx.conf /etc/nginx/nginx.conf
CMD ["nginx","-e","stderr","-g","daemon off;"]
