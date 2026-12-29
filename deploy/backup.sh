#!/bin/sh
# Раз в сутки: копия базы и загруженных материалов. Хранится 14 дней.
set -eu

KEEP_DAYS="${BACKUP_KEEP_DAYS:-14}"
mkdir -p /backups

while true; do
  STAMP="$(date +%Y-%m-%d_%H-%M)"

  if PGPASSWORD="$DB_PASSWORD" pg_dump -h "$DB_HOST" -U "$DB_USER" -d "$DB_NAME" -Fc -f "/backups/db_$STAMP.dump.tmp"; then
    mv "/backups/db_$STAMP.dump.tmp" "/backups/db_$STAMP.dump"
    echo "$(date) база сохранена: db_$STAMP.dump"
  else
    rm -f "/backups/db_$STAMP.dump.tmp"
    echo "$(date) ОШИБКА: не удалось сохранить базу"
  fi

  if tar -czf "/backups/materials_$STAMP.tar.gz" -C /data/materials . 2>/dev/null; then
    echo "$(date) материалы сохранены: materials_$STAMP.tar.gz"
  else
    rm -f "/backups/materials_$STAMP.tar.gz"
    echo "$(date) ОШИБКА: не удалось сохранить материалы"
  fi

  find /backups -type f \( -name 'db_*' -o -name 'materials_*' \) -mtime +"$KEEP_DAYS" -delete

  sleep 86400
done
