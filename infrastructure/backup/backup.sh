#!/bin/sh
set -eu
: "${POSTGRES_HOST:=db}"
: "${POSTGRES_PORT:=5432}"
: "${POSTGRES_DB:=vulpes_work}"
: "${POSTGRES_USER:=postgres}"
: "${POSTGRES_PASSWORD:?POSTGRES_PASSWORD is required}"
: "${BACKUP_RETENTION_DAYS:=35}"
: "${BACKUP_INTERVAL_SECONDS:=86400}"
export PGPASSWORD="$POSTGRES_PASSWORD"
mkdir -p /backups
chmod 0700 /backups
while true; do
  stamp="$(date -u +%Y%m%dT%H%M%SZ)"
  db_tmp="/backups/.${POSTGRES_DB}-${stamp}.dump.tmp"
  db_final="/backups/${POSTGRES_DB}-${stamp}.dump"
  files_tmp="/backups/.${POSTGRES_DB}-files-${stamp}.tar.gz.tmp"
  files_final="/backups/${POSTGRES_DB}-files-${stamp}.tar.gz"
  if pg_dump --host="$POSTGRES_HOST" --port="$POSTGRES_PORT" --username="$POSTGRES_USER" \
      --dbname="$POSTGRES_DB" --format=custom --no-owner --no-acl --file="$db_tmp" \
      && tar -czf "$files_tmp" -C /uploads .; then
    chmod 0600 "$db_tmp" "$files_tmp"
    mv "$db_tmp" "$db_final"
    mv "$files_tmp" "$files_final"
    find /backups -maxdepth 1 -type f \
      \( -name "${POSTGRES_DB}-*.dump" -o -name "${POSTGRES_DB}-files-*.tar.gz" \) \
      -mtime "+${BACKUP_RETENTION_DAYS}" -delete
    echo "backup_created database=$(basename "$db_final") files=$(basename "$files_final")"
  else
    rm -f "$db_tmp" "$files_tmp"
    echo "backup_failed database_or_uploads=$POSTGRES_DB" >&2
  fi
  sleep "$BACKUP_INTERVAL_SECONDS"
done
