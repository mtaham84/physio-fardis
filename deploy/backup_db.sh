#!/usr/bin/env bash
# Nightly DB + media backup. Install: crontab -e as the `clinic` user:
#   0 3 * * * /path/to/clinic_project/deploy/backup_db.sh >> /var/log/clinic-backup.log 2>&1
#
# Backs up the database (pg_dump, custom format so pg_restore can do a
# selective/parallel restore rather than replaying a flat SQL file) and
# media/ (user-uploaded images/video — not in git, and Phase 5's
# MediaAsset.webp derivatives live here too, so losing this directory
# loses real client-uploaded content, not just something regenerable).
# staticfiles/ and the database schema are NOT backed up here — both are
# fully reproducible from git + `collectstatic`/`migrate`, so backing
# them up would just be paying storage cost for zero recovery value.
set -euo pipefail

BACKUP_ROOT="/var/backups/clinic"
DATE="$(date +%Y-%m-%d_%H%M)"
KEEP_DAYS=14

mkdir -p "$BACKUP_ROOT/db" "$BACKUP_ROOT/media"

# Requires DB_NAME/DB_USER/DB_HOST/DB_PORT in the environment — source
# the same .env the app uses so credentials live in exactly one place.
set -a; source /path/to/clinic_project/.env; set +a

pg_dump -Fc \
  -h "${DB_HOST:-localhost}" -p "${DB_PORT:-5432}" -U "$DB_USER" "$DB_NAME" \
  > "$BACKUP_ROOT/db/clinic_${DATE}.dump"

tar -czf "$BACKUP_ROOT/media/media_${DATE}.tar.gz" -C /path/to/clinic_project media/

# Prune anything older than KEEP_DAYS — local retention only. For offsite
# durability, sync $BACKUP_ROOT to object storage (S3/Backblaze/etc.) as a
# separate step; deliberately not baked into this script so a bad rclone
# config can't also break the local backup it's supposed to be copying.
find "$BACKUP_ROOT/db" -name "*.dump" -mtime "+${KEEP_DAYS}" -delete
find "$BACKUP_ROOT/media" -name "*.tar.gz" -mtime "+${KEEP_DAYS}" -delete

echo "[$(date)] Backup complete: clinic_${DATE}.dump + media_${DATE}.tar.gz"
