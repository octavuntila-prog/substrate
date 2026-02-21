"""
SUBSTRATE — Ecosystem Bridge
Două ecosisteme care respiră împreună.

v1 (62,000+ ticks, cicatrici, API vechi) ←→ v2 (fresh, API nou)

v1 API (separate endpoints):
  /api/health → {status, tick, agents}
  /api/agents → {count, agents: [{name, state, dna, vitality, keystone}]}
  /api/relationships → {relationships: [{between, coherence, tension, ...}]}
  /api/blooms → {count, blooms: [{tick, diagnosis, recommendations}]}
  /api/signals → 404 (nu poate primi semnale — încă)

v2 API (unified):
  /api/state → combined state
  /api/signals → POST (poate primi semnale)
"""
import asyncio
import os
import httpx
from datetime import datetime, timezone
from typing import Dict, List, Optional


class EcosystemBridge:
    """
    Asimetric din design:
    - v1 → v2: Bridge citește v1 și injectează în v2 (activ)
    - v2 → v1: Bridge încearcă — dacă v1 nu are /api/signals, skip silențios
    """

    def __init__(
        self,
        v1_url: str = "https://substrate.untilaoctavian.com",
        v2_url: str = "https://substrate-v2.untilaoctavian.com",
        v1_api_key: str = "",
        v2_api_key: str = "",
        poll_interval: int = 60,
    ):
        self.v1_url = v1_url.rstrip("/")
        self.v2_url = v2_url.rstrip("/")
        self.v1_api_key = v1_api_key
        self.v2_api_key = v2_api_key
        self.poll_interval = poll_interval
        self._running = False

        # Bridge memory
        self._last_v1_coherence = 0.0
        self._last_v2_coherence = 0.0
        self._last_v1_health = "unknown"
        self._last_v2_health = "unknown"
        self._v1_bloom_count = 0
        self._v2_bloom_count = 0
        self._cycle_count = 0
        self._client: Optional[httpx.AsyncClient] = None

    # ══════════════════════════════════════════════════════
    # CORE — O respirație
    # ══════════════════════════════════════════════════════

    async def breathe(self):
        self._cycle_count += 1

        # M-9: Reuse persistent client
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=15)
        client = self._client

        try:
            v1_state, v2_state = await asyncio.gather(
                self._fetch_v1_state(client),
                self._fetch_v2_state(client),
                return_exceptions=True,
            )

            if isinstance(v1_state, Exception):
                print(f"  [bridge] v1 unreachable: {v1_state}")
                v1_state = None
            if isinstance(v2_state, Exception):
                print(f"  [bridge] v2 unreachable: {v2_state}")
                v2_state = None

            if not v1_state and not v2_state:
                return

            if v1_state and v2_state:
                # v1 → v2: Bătrânul trimite înțelepciune
                v1_signal = self._transform_v1_for_v2(v1_state)
                await self._inject_signal(client, self.v2_url, self.v2_api_key, v1_signal)

                # v2 → v1: Încearcă (silențios fail dacă 404)
                v2_signal = self._transform_v2_for_v1(v2_state)
                await self._try_inject_v1(client, v2_signal)

                # Cross-pollinate blooms
                await self._cross_pollinate_blooms(client, v1_state)

                # Update memory
                self._last_v1_coherence = v1_state.get("coherence", 0)
                self._last_v1_health = v1_state.get("health", "unknown")
                eco2 = v2_state.get("ecosystem", {})
                self._last_v2_coherence = eco2.get("coherence", 0)
                self._last_v2_health = eco2.get("health", "unknown")

                self._log_breath(v1_state, v2_state)

            elif v1_state:
                print(f"  [bridge] v2 down — v1 alone at tick {v1_state.get('tick', '?')}")
            elif v2_state:
                eco = v2_state.get("ecosystem", {})
                print(f"  [bridge] v1 down — v2 alone at tick {eco.get('tick', '?')}")
        except Exception as e:
            print(f"  [bridge] breathe error: {e}")

    # ══════════════════════════════════════════════════════
    # FETCH — Citire (v1 = multiple endpoints, v2 = unified)
    # ══════════════════════════════════════════════════════

    async def _fetch_v1_state(self, client: httpx.AsyncClient) -> Dict:
        """Construiește stare din endpoint-urile separate ale v1."""
        # H-5: Include auth headers if available
        headers = {"X-API-Key": self.v1_api_key} if self.v1_api_key else {}
        health_r, agents_r, rels_r = await asyncio.gather(
            client.get(f"{self.v1_url}/api/health", headers=headers),
            client.get(f"{self.v1_url}/api/agents", headers=headers),
            client.get(f"{self.v1_url}/api/relationships", headers=headers),
        )

        # H-4: Check status codes before parsing
        health_r.raise_for_status()
        agents_r.raise_for_status()
        rels_r.raise_for_status()

        health = health_r.json()
        agents = agents_r.json().get("agents", [])
        relationships = rels_r.json().get("relationships", [])
        tick = health.get("tick", 0)

        # Compute metrics from raw data
        coherences = [r.get("coherence", 0) for r in relationships]
        tensions = [r.get("tension", 0) for r in relationships]
        avg_coh = sum(coherences) / len(coherences) if coherences else 0
        avg_ten = sum(tensions) / len(tensions) if tensions else 0

        vitalities = [a.get("vitality", 0) for a in agents]
        avg_vit = sum(vitalities) / len(vitalities) if vitalities else 0

        states = set(a.get("state", "") for a in agents)
        n = len(agents)
        diversity = len(states) / min(n, 7) if n > 0 else 0

        # Health classification
        if avg_vit > 0.5 and diversity > 0.6:
            eco_health = "thriving"
        elif avg_vit > 0.3:
            eco_health = "healthy"
        elif avg_vit > 0.1:
            eco_health = "developing"
        else:
            eco_health = "critical"

        return {
            "version": "v1",
            "tick": tick,
            "health": eco_health,
            "coherence": round(avg_coh, 4),
            "tension": round(avg_ten, 4),
            "vitality": round(avg_vit, 3),
            "diversity": round(diversity, 3),
            "agents": agents,
            "relationships": relationships,
        }

    async def _fetch_v2_state(self, client: httpx.AsyncClient) -> Dict:
        """v2 are /api/state."""
        r = await client.get(f"{self.v2_url}/api/state")
        r.raise_for_status()
        return r.json()

    # ══════════════════════════════════════════════════════
    # TRANSFORM — Stare → Semnal cu semnificație
    # ══════════════════════════════════════════════════════

    def _transform_v1_for_v2(self, v1: Dict) -> Dict:
        """v1 e Bătrânul — trimite experiență și înțelepciune."""
        coherence = v1.get("coherence", 0)
        health = v1.get("health", "unknown")
        tick = v1.get("tick", 0)
        agents = v1.get("agents", [])

        delta = coherence - self._last_v1_coherence
        intensity = 0.3
        if health != self._last_v1_health:
            intensity = 0.7
        if abs(delta) > 0.01:
            intensity = max(intensity, 0.5)

        # Find keystone
        keystones = sorted(agents, key=lambda a: a.get("keystone", 0), reverse=True)
        top_name = keystones[0].get("name", "?") if keystones else "?"
        states = set(a.get("state", "") for a in agents)

        content = (
            f"Bătrânul la tick {tick} — {len(agents)} voci în {len(states)} stări, "
            f"coh={coherence:.3f}, keystone: {top_name}"
        )

        return {
            "source": "substrate-v1",
            "type": self._signal_type(health, coherence, v1.get("tension", 0), v1.get("vitality", 0)),
            "intensity": round(intensity, 3),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "content": content,
            "metadata": {
                "source_tick": tick,
                "source_health": health,
                "source_coherence": round(coherence, 4),
                "source_vitality": round(v1.get("vitality", 0), 3),
                "bridge_cycle": self._cycle_count,
                "role": "elder",
            },
        }

    def _transform_v2_for_v1(self, v2: Dict) -> Dict:
        """v2 e Tânărul — trimite energie și optimism."""
        eco = v2.get("ecosystem", {})
        coherence = eco.get("coherence", 0)
        health = eco.get("health", "unknown")
        tick = eco.get("tick", 0)
        vitality = eco.get("vitality", 0)

        delta = coherence - self._last_v2_coherence
        intensity = 0.3
        if health != self._last_v2_health:
            intensity = 0.7
        if abs(delta) > 0.01:
            intensity = max(intensity, 0.5)

        return {
            "source": "substrate-v2",
            "type": self._signal_type(health, coherence, eco.get("tension", 0), vitality),
            "intensity": round(intensity, 3),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "content": f"Tânărul la tick {tick} — vitalitate {vitality:.2f}, coh={coherence:.3f}",
            "metadata": {
                "source_tick": tick,
                "source_health": health,
                "source_coherence": round(coherence, 4),
                "source_vitality": round(vitality, 3),
                "bridge_cycle": self._cycle_count,
                "role": "youth",
            },
        }

    def _signal_type(self, health, coherence, tension, vitality):
        if health == "thriving":
            return "resonance"
        elif health == "critical":
            return "distress"
        elif tension > coherence * 2:
            return "creative_tension"
        elif vitality < 0.3:
            return "fatigue"
        return "heartbeat"

    # ══════════════════════════════════════════════════════
    # BLOOM CROSS-POLLINATION
    # ══════════════════════════════════════════════════════

    async def _cross_pollinate_blooms(self, client: httpx.AsyncClient, v1_state: Dict):
        """Bloom-uri din v1 → ecouri în v2."""
        try:
            headers = {"X-API-Key": self.v1_api_key} if self.v1_api_key else {}
            r = await client.get(f"{self.v1_url}/api/blooms", headers=headers)
            if r.status_code != 200:
                return

            data = r.json()
            new_count = data.get("count", 0)
            blooms = data.get("blooms", [])

            if new_count > self._v1_bloom_count and blooms:
                latest = max(blooms, key=lambda b: b.get("tick", 0))
                signal = {
                    "source": "substrate-v1",
                    "type": "bloom_echo",
                    "intensity": 0.6,
                    "content": (
                        f"Ecou din Bătrân: bloom #{latest.get('bloom_number', '?')} "
                        f"— {latest.get('diagnosis', '?')} la tick {latest.get('tick', '?')}"
                    ),
                    "metadata": {
                        "origin_diagnosis": latest.get("diagnosis"),
                        "origin_tick": latest.get("tick"),
                        "bridge_cycle": self._cycle_count,
                    },
                }
                await self._inject_signal(client, self.v2_url, self.v2_api_key, signal)
                print(f"  [bridge] 🌸 v1 bloom echo → v2: {latest.get('diagnosis')}")

            self._v1_bloom_count = new_count
        except Exception:
            pass

    # ══════════════════════════════════════════════════════
    # INJECT
    # ══════════════════════════════════════════════════════

    async def _inject_signal(self, client: httpx.AsyncClient,
                              base_url: str, api_key: str, signal: Dict) -> bool:
        try:
            headers = {"X-API-Key": api_key} if api_key else {}
            r = await client.post(f"{base_url}/api/signals", json=signal, headers=headers)
            return r.status_code == 200
        except Exception as e:
            print(f"  [bridge] Inject failed to {base_url}: {e}")
            return False

    async def _try_inject_v1(self, client: httpx.AsyncClient, signal: Dict) -> bool:
        """Încearcă v1 — /api/signal (singular, nu plural ca v2)."""
        try:
            headers = {"X-API-Key": self.v1_api_key} if self.v1_api_key else {}
            r = await client.post(f"{self.v1_url}/api/signal", json=signal, headers=headers)
            if r.status_code == 200:
                return True
            elif r.status_code == 401:
                # Auth needed but wrong/missing key — log once
                if self._cycle_count <= 2:
                    print(f"  [bridge] v1 needs API key (set BRIDGE_V1_API_KEY)")
            return False
        except Exception:
            return False

    # ══════════════════════════════════════════════════════
    # LOGGING
    # ══════════════════════════════════════════════════════

    def _log_breath(self, v1_state: Dict, v2_state: Dict):
        eco2 = v2_state.get("ecosystem", {})
        print(
            f"  [bridge] #{self._cycle_count} — "
            f"v1(t={v1_state.get('tick', 0)}, {v1_state.get('health', '?')}, coh={v1_state.get('coherence', 0):.3f}) "
            f"↔ "
            f"v2(t={eco2.get('tick', 0)}, {eco2.get('health', '?')}, coh={eco2.get('coherence', 0):.3f})"
        )

    # ══════════════════════════════════════════════════════
    # RUN
    # ══════════════════════════════════════════════════════

    async def run(self):
        self._running = True
        v2_to_v1 = "ACTIVE (auth required)" if self.v1_api_key else "PASSIVE (set BRIDGE_V1_API_KEY)"
        print(f"""
╔═══════════════════════════════════════════════════╗
║           ECOSYSTEM BRIDGE                        ║
║   Bătrânul (v1) ←→ Tânărul (v2)                  ║
╠═══════════════════════════════════════════════════╣
║   v1: {self.v1_url:<42}║
║   v2: {self.v2_url:<42}║
║   Interval: {self.poll_interval}s                                  ║
║   v1 → v2: ACTIVE (read + inject /api/signals)   ║
║   v2 → v1: {v2_to_v1:<37}║
╚═══════════════════════════════════════════════════╝
""")

        await self.breathe()

        while self._running:
            await asyncio.sleep(self.poll_interval)
            try:
                await self.breathe()
            except Exception as e:
                print(f"  [bridge] Error: {e}")

    def stop(self):
        self._running = False


async def main():
    bridge = EcosystemBridge(
        v1_url=os.environ.get("BRIDGE_V1_URL", "https://substrate.untilaoctavian.com"),
        v2_url=os.environ.get("BRIDGE_V2_URL", "https://substrate-v2.untilaoctavian.com"),
        v1_api_key=os.environ.get("BRIDGE_V1_API_KEY", ""),
        v2_api_key=os.environ.get("SUBSTRATE_API_KEY", ""),
        poll_interval=int(os.environ.get("BRIDGE_INTERVAL", "60")),
    )
    await bridge.run()


if __name__ == "__main__":
    asyncio.run(main())
