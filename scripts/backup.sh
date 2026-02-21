#!/bin/bash
# ══════════════════════════════════════════════════════
# SUBSTRATE — Backup Script
# Protejează istoria ecosistemului. 169,000+ ticks de viață.
#
# What it backs up:
# - PostgreSQL database (all snapshots, bloom history)
# - Latest snapshot files
# - Docker volumes
#
# USAGE:
#   # Manual backup
#   ./backup.sh
#
#   # Automated daily backup (add to crontab):
#   # crontab -e
#   0 4 * * * /opt/substrate-v2/scripts/backup.sh >> /var/log/substrate-backup.log 2>&1
#
# RESTORE:
#   # Restore database from backup
#   gunzip -c backup-v2-YYYY-MM-DD.sql.gz | docker exec -i substrate-v2-postgres psql -U substrate substrate_v2
# ══════════════════════════════════════════════════════

set -e

BACKUP_DIR="/root/backups/substrate"
DATE=$(date +%Y-%m-%d-%H%M)
RETENTION_DAYS=30

mkdir -p "$BACKUP_DIR"

echo "[$(date)] Starting SUBSTRATE backup..."

# ── 1. PostgreSQL dump ──
echo "  Dumping PostgreSQL..."
docker exec substrate-v2-postgres pg_dump -U substrate substrate_v2 | gzip > "$BACKUP_DIR/db-v2-$DATE.sql.gz"
echo "  ✓ Database: $(du -h "$BACKUP_DIR/db-v2-$DATE.sql.gz" | cut -f1)"

# ── 2. Snapshot files ──
echo "  Backing up snapshots..."
docker cp substrate-v2-backend:/app/data/snapshots/ /tmp/substrate-snapshots-$DATE/ 2>/dev/null || true
if [ -d "/tmp/substrate-snapshots-$DATE" ]; then
    tar czf "$BACKUP_DIR/snapshots-v2-$DATE.tar.gz" -C /tmp "substrate-snapshots-$DATE/"
    rm -rf "/tmp/substrate-snapshots-$DATE"
    echo "  ✓ Snapshots: $(du -h "$BACKUP_DIR/snapshots-v2-$DATE.tar.gz" | cut -f1)"
else
    echo "  ⚠ No snapshot files found (data may be in DB only)"
fi

# ── 3. Bloom output ──
echo "  Backing up bloom outputs..."
docker cp substrate-v2-backend:/app/output/ /tmp/substrate-output-$DATE/ 2>/dev/null || true
if [ -d "/tmp/substrate-output-$DATE" ]; then
    tar czf "$BACKUP_DIR/output-v2-$DATE.tar.gz" -C /tmp "substrate-output-$DATE/"
    rm -rf "/tmp/substrate-output-$DATE"
    echo "  ✓ Output: $(du -h "$BACKUP_DIR/output-v2-$DATE.tar.gz" | cut -f1)"
fi

# ── 4. Cleanup old backups ──
echo "  Cleaning backups older than ${RETENTION_DAYS} days..."
find "$BACKUP_DIR" -name "*.gz" -mtime +$RETENTION_DAYS -delete
echo "  ✓ Cleanup done"

# ── 5. Summary ──
TOTAL=$(du -sh "$BACKUP_DIR" | cut -f1)
COUNT=$(ls "$BACKUP_DIR"/*.gz 2>/dev/null | wc -l)
echo ""
echo "[$(date)] Backup complete: $COUNT files, $TOTAL total"
echo "  Location: $BACKUP_DIR"
echo ""
echo "  To copy offsite:"
echo "  scp $BACKUP_DIR/db-v2-$DATE.sql.gz user@offsite-server:/backups/"
