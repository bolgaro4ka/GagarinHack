#!/bin/sh
set -eu
# The app user receives rights only on its separate test schema.
docker compose exec -T database sh -eu -c '
case "$MARIADB_DATABASE:$MARIADB_USER" in *[!a-zA-Z0-9_:]*) exit 2;; esac
export MYSQL_PWD="$MARIADB_ROOT_PASSWORD"
mariadb -uroot -e "CREATE DATABASE IF NOT EXISTS \`test_${MARIADB_DATABASE}\`; GRANT ALL ON \`test_${MARIADB_DATABASE}\`.* TO \`${MARIADB_USER}\`@\`%\`;"
'
docker compose exec -T backend python manage.py test "${@:-campus}" --keepdb
