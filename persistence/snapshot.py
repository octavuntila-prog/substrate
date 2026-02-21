"""
SUBSTRATE v2 — Persistence
Lecția 8: Serializare unificată — un singur sistem.
Salvează și restaurează ecosistemul complet.
"""
import json
import os
import time
from datetime import datetime
from typing import Optional, Dict
from pathlib import Path


class SnapshotManager:
    """
    Gestionează salvarea/restaurarea ecosistemului.
    Suportă: JSON local + PostgreSQL.
    """

    def __init__(self, storage_dir: str = "./data/snapshots",
                 max_snapshots: int = 50,
                 db_url: Optional[str] = None):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.max_snapshots = max_snapshots
        self.db_url = db_url
        self._db_pool = None

    # ── JSON STORAGE ──

    def save_json(self, data: Dict, tick: int) -> str:
        """Salvează snapshot ca JSON — atomic write (RES-5)."""
        filename = f"snapshot_{tick:08d}.json"
        filepath = self.storage_dir / filename
        tmp_path = self.storage_dir / f".tmp_{filename}"

        try:
            with open(tmp_path, 'w') as f:
                json.dump(data, f, default=str)
            # Atomic rename — replace() is cross-platform atomic (MED-4)
            tmp_path.replace(filepath)
        except Exception:
            # Cleanup temp file on failure
            tmp_path.unlink(missing_ok=True)
            raise

        # Cleanup — păstrează ultimele N
        self._cleanup_old_snapshots()

        return str(filepath)

    def load_latest_json(self) -> Optional[Dict]:
        """Încarcă cel mai recent snapshot."""
        files = sorted(self.storage_dir.glob("snapshot_*.json"))
        if not files:
            return None

        # Try latest first, fall back to previous if corrupt
        for f in reversed(files):
            try:
                with open(f, 'r') as fh:
                    return json.load(fh)
            except (json.JSONDecodeError, ValueError) as e:
                print(f"  [snapshot] Corrupt: {f.name} — {e}")
                continue
        return None

    def load_json(self, tick: int) -> Optional[Dict]:
        """Încarcă un snapshot specific."""
        filename = f"snapshot_{tick:08d}.json"
        filepath = self.storage_dir / filename

        if not filepath.exists():
            return None

        try:
            with open(filepath, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, ValueError):
            return None

    def _cleanup_old_snapshots(self):
        """Păstrează doar ultimele N snapshots."""
        files = sorted(self.storage_dir.glob("snapshot_*.json"))
        while len(files) > self.max_snapshots:
            files[0].unlink()
            files.pop(0)

    # ── POSTGRESQL STORAGE ──

    async def init_db(self):
        """Inițializează conexiunea PostgreSQL."""
        if not self.db_url:
            return

        try:
            import asyncpg
            self._db_pool = await asyncpg.create_pool(self.db_url, min_size=1, max_size=5)
            await self._create_tables()
        except ImportError:
            print("asyncpg not installed — using JSON only")
        except Exception as e:
            print(f"DB connection failed: {e} — using JSON only")

    async def _create_tables(self):
        """Creează tabelele necesare."""
        if not self._db_pool:
            return

        async with self._db_pool.acquire() as conn:
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS snapshots (
                    id SERIAL PRIMARY KEY,
                    tick INTEGER NOT NULL,
                    data JSONB NOT NULL,
                    created_at TIMESTAMP DEFAULT NOW(),
                    UNIQUE(tick)
                );
                CREATE INDEX IF NOT EXISTS idx_snapshots_tick ON snapshots(tick DESC);

                CREATE TABLE IF NOT EXISTS events (
                    id SERIAL PRIMARY KEY,
                    tick INTEGER NOT NULL,
                    event_type VARCHAR(50) NOT NULL,
                    data JSONB NOT NULL,
                    created_at TIMESTAMP DEFAULT NOW()
                );
                CREATE INDEX IF NOT EXISTS idx_events_tick ON events(tick DESC);
                CREATE INDEX IF NOT EXISTS idx_events_type ON events(event_type);

                CREATE TABLE IF NOT EXISTS bloom_insights (
                    id SERIAL PRIMARY KEY,
                    bloom_number INTEGER NOT NULL,
                    tick INTEGER NOT NULL,
                    insight JSONB NOT NULL,
                    field_effect JSONB,
                    created_at TIMESTAMP DEFAULT NOW()
                );
                CREATE INDEX IF NOT EXISTS idx_blooms_number ON bloom_insights(bloom_number DESC);
            """)

    async def save_db(self, data: Dict, tick: int):
        """Salvează snapshot în PostgreSQL."""
        if not self._db_pool:
            return

        async with self._db_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO snapshots (tick, data)
                VALUES ($1, $2::jsonb)
                ON CONFLICT (tick) DO UPDATE SET data = $2::jsonb
            """, tick, json.dumps(data, default=str))

            # Cleanup — păstrează ultimele N
            await conn.execute("""
                DELETE FROM snapshots
                WHERE id NOT IN (
                    SELECT id FROM snapshots ORDER BY tick DESC LIMIT $1
                )
            """, self.max_snapshots)

    async def load_latest_db(self) -> Optional[Dict]:
        """Încarcă cel mai recent snapshot din DB."""
        if not self._db_pool:
            return None

        async with self._db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT data FROM snapshots ORDER BY tick DESC LIMIT 1"
            )
            if row:
                return json.loads(row['data']) if isinstance(row['data'], str) else row['data']
        return None

    async def save_event(self, event: Dict):
        """Salvează un eveniment în DB."""
        if not self._db_pool:
            return

        async with self._db_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO events (tick, event_type, data)
                VALUES ($1, $2, $3::jsonb)
            """, event.get('tick', 0), event.get('type', 'unknown'),
                json.dumps(event, default=str))

            # Cleanup — păstrează ultimele 10000 events (la fiecare 100 inserturi)
            if event.get('tick', 0) % 100 == 0:
                await conn.execute("""
                    DELETE FROM events
                    WHERE id NOT IN (
                        SELECT id FROM events ORDER BY id DESC LIMIT 10000
                    )
                """)

    async def save_bloom_insight(self, bloom_number: int, tick: int,
                                  insight: Dict, field_effect: Optional[Dict] = None):
        """Salvează bloom insight în DB."""
        if not self._db_pool:
            return

        async with self._db_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO bloom_insights (bloom_number, tick, insight, field_effect)
                VALUES ($1, $2, $3::jsonb, $4::jsonb)
            """, bloom_number, tick,
                json.dumps(insight, default=str),
                json.dumps(field_effect, default=str) if field_effect else None)

    async def get_bloom_insights(self, limit: int = 10) -> list:
        """Obține ultimele bloom insights."""
        if not self._db_pool:
            return []

        async with self._db_pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT * FROM bloom_insights ORDER BY bloom_number DESC LIMIT $1",
                limit
            )
            return [dict(r) for r in rows]

    async def close(self):
        """Închide conexiunile."""
        if self._db_pool:
            await self._db_pool.close()

    # ── COMBINED SAVE ──

    async def save(self, data: Dict, tick: int):
        """Salvează în ambele locuri. JSON e primar, DB e secundar."""
        self.save_json(data, tick)
        try:
            await self.save_db(data, tick)
        except Exception as e:
            print(f"DB save failed (JSON OK): {e}")

    async def load_latest(self) -> Optional[Dict]:
        """Încarcă din DB primul, fallback la JSON."""
        data = await self.load_latest_db()
        if data:
            return data
        return self.load_latest_json()
