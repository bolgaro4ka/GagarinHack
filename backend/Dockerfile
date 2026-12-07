FROM docker.io/library/python:3.12-slim
WORKDIR /app
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock
COPY . .
RUN DJANGO_SECRET=build-only DB_HOST=x DB_NAME=x DB_USER=x DB_PASSWORD=x DB_PORT=3306 DJANGO_HOSTS=localhost python manage.py collectstatic --noinput && chmod +x entrypoint.sh
USER 65534
ENTRYPOINT ["./entrypoint.sh"]
