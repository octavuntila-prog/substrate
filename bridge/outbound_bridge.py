"""
SUBSTRATE — Outbound Bridge
Bloom-urile ies din ecosistem. Ecosistemul vorbește lumii.

Channels:
  Discord webhook  → Real-time bloom notifications
  Sentinel push    → aisophical.com/api/insights.json
  Markdown file    → Substack/blog-ready content
  Internal buffer  → /api/insights endpoint
"""
import asyncio
import json
import os
import time
from datetime import datetime, timezone
from typing import Dict, List, Optional

import httpx


class OutboundBridge:
    """
    Bridge-ul de ieșire. Observă bloom-uri noi, le îmbogățește
    cu context, și le publică pe multiple canale.
    """

    def __init__(
        self,
        v2_url: str = "http://localhost:8000",
        v2_api_key: str = "",
        sentinel_url: str = "",
        discord_webhook: str = "",
        output_dir: str = "/opt/substrate-v2/output",
        poll_interval: int = 30,
    ):
        self.v2_url = v2_url.rstrip("/")
        self.v2_api_key = v2_api_key
        self.sentinel_url = sentinel_url.rstrip("/") if sentinel_url else ""
        self.discord_webhook = discord_webhook
        self.output_dir = output_dir
        self.poll_interval = poll_interval
        self._running = False

        # State tracking
        self._last_bloom_count = 0
        self._last_tick = 0
        self._cycle_count = 0
        self._client: Optional[httpx.AsyncClient] = None

        # Insight buffer — served by /api/insights
        self.insights: List[Dict] = []
        self.MAX_INSIGHTS = 100

        # Ensure output directory
        os.makedirs(output_dir, exist_ok=True)
        os.makedirs(os.path.join(output_dir, "blooms"), exist_ok=True)
        os.makedirs(os.path.join(output_dir, "dispatches"), exist_ok=True)

    # ══════════════════════════════════════════════════════
    # LIFECYCLE
    # ══════════════════════════════════════════════════════

    async def start(self):
        """Pornește bridge-ul de ieșire."""
        self._running = True
        self._print_banner()

        while self._running:
            try:
                await self._observe()
            except Exception as e:
                print(f"  [outbound] error: {e}")
            await asyncio.sleep(self.poll_interval)

    def stop(self):
        self._running = False
        if self._client and not self._client.is_closed:
            asyncio.create_task(self._client.aclose())

    def _print_banner(self):
        channels = []
        if self.discord_webhook:
            channels.append("Discord")
        if self.sentinel_url:
            channels.append("Sentinel")
        channels.append("Markdown")
        channels.append("API buffer")
        print(f"""
╔═══════════════════════════════════════════════════╗
║  OUTBOUND BRIDGE — Ecosistemul vorbește lumii     ║
║  Channels: {', '.join(channels):<39}║
║  Poll: every {self.poll_interval}s{' ' * 36}║
╚═══════════════════════════════════════════════════╝""")

    # ══════════════════════════════════════════════════════
    # OBSERVE — Detectează bloom-uri noi
    # ══════════════════════════════════════════════════════

    async def _observe(self):
        """Un ciclu de observare."""
        self._cycle_count += 1

        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=15)

        try:
            headers = {"X-API-Key": self.v2_api_key} if self.v2_api_key else {}
            r = await self._client.get(f"{self.v2_url}/api/state", headers=headers)
            r.raise_for_status()
            state = r.json()
        except Exception as e:
            if self._cycle_count % 10 == 1:
                print(f"  [outbound] v2 unreachable: {e}")
            return

        eco = state.get("ecosystem", {})
        agents = state.get("agents", [])
        bloom_count = eco.get("bloom_count", 0)
        tick = eco.get("tick", 0)

        # First observation — just record baseline
        if self._last_bloom_count == 0 and bloom_count > 0:
            self._last_bloom_count = bloom_count
            self._last_tick = tick
            print(f"  [outbound] baseline: {bloom_count} blooms at tick {tick}")
            return

        # New bloom detected!
        if bloom_count > self._last_bloom_count:
            new_blooms = bloom_count - self._last_bloom_count
            print(f"  [outbound] 🌸 {new_blooms} new bloom(s) detected! (total: {bloom_count})")

            # Fetch events to get bloom details
            bloom_events = await self._fetch_bloom_events(headers)

            for bloom_event in bloom_events[-new_blooms:]:
                insight = self._enrich_bloom(bloom_event, eco, agents)
                await self._publish(insight)

            self._last_bloom_count = bloom_count

        self._last_tick = tick

    async def _fetch_bloom_events(self, headers: Dict) -> List[Dict]:
        """Fetch recent bloom events from v2."""
        try:
            r = await self._client.get(
                f"{self.v2_url}/api/events?event_type=bloom&limit=10",
                headers=headers,
            )
            if r.status_code == 200:
                data = r.json()
                # API returns list directly
                return data if isinstance(data, list) else data.get("events", [])
        except Exception:
            pass
        return []

    # ══════════════════════════════════════════════════════
    # ENRICH — Adaugă context la bloom
    # ══════════════════════════════════════════════════════

    def _enrich_bloom(self, bloom_event: Dict, eco: Dict, agents: List[Dict]) -> Dict:
        """Transformă un bloom event în insight publicabil."""
        raw_insight = bloom_event.get("insight", {})
        now = datetime.now(timezone.utc)

        # Agent snapshot
        agent_summary = []
        for a in agents:
            agent_summary.append({
                "name": a.get("name", "?"),
                "state": a.get("state", "?"),
                "vitality": round(a.get("vitality", 0), 3),
            })

        # Most/least vital
        sorted_agents = sorted(agent_summary, key=lambda x: x["vitality"], reverse=True)
        strongest = sorted_agents[0] if sorted_agents else {}
        weakest = sorted_agents[-1] if sorted_agents else {}

        # State distribution
        states = {}
        for a in agent_summary:
            s = a["state"]
            states[s] = states.get(s, 0) + 1

        diagnosis = raw_insight.get("diagnosis", "unknown")
        bloom_num = raw_insight.get("bloom_number", bloom_event.get("bloom_number", "?"))

        insight = {
            "id": f"bloom-{bloom_num}-{int(now.timestamp())}",
            "type": "bloom",
            "timestamp": now.isoformat(),
            "tick": eco.get("tick", 0),
            "bloom_number": bloom_num,
            "diagnosis": diagnosis,
            "ecosystem": {
                "vitality": eco.get("vitality", 0),
                "coherence": eco.get("coherence", 0),
                "tension": eco.get("tension", 0),
                "diversity": eco.get("diversity", 0),
                "health": eco.get("health", "unknown"),
                "agent_count": len(agents),
            },
            "agents": agent_summary,
            "state_distribution": states,
            "strongest": strongest,
            "weakest": weakest,
            "recommendations": raw_insight.get("recommendations", []),
            "narrative": self._generate_narrative(
                diagnosis, bloom_num, eco, strongest, weakest, states,
                raw_insight.get("recommendations", [])
            ),
        }

        return insight

    def _generate_narrative(
        self, diagnosis: str, bloom_num, eco: Dict,
        strongest: Dict, weakest: Dict, states: Dict,
        recommendations: List[str],
    ) -> Dict:
        """Generează narativ uman din date."""
        tick = eco.get("tick", 0)
        vitality = eco.get("vitality", 0)
        coherence = eco.get("coherence", 0)
        tension = eco.get("tension", 0)
        diversity = eco.get("diversity", 0)

        # Title
        titles = {
            "thriving": "The ecosystem is alive and flourishing",
            "cohesive": "The agents hold together, quietly",
            "dormant": "The ecosystem sleeps — but it's not gone",
            "rigid": "Too much sameness — the ecosystem needs disruption",
            "turbulent": "Tension outpaces coherence — something is breaking",
            "developing": "Still growing, still finding its rhythm",
        }
        title = titles.get(diagnosis, f"Bloom #{bloom_num} — {diagnosis}")

        # Body — human-readable paragraph
        strongest_name = strongest.get("name", "unknown")
        weakest_name = weakest.get("name", "unknown")
        weakest_vit = weakest.get("vitality", 0)

        state_desc = ", ".join(f"{count} {state}" for state, count in states.items())

        body = f"At tick {tick:,}, bloom #{bloom_num} emerged. "
        body += f"The ecosystem is {diagnosis} — "
        body += f"vitality at {vitality:.1%}, coherence {coherence:.3f}, tension {tension:.3f}. "
        body += f"{strongest_name} leads with full strength. "

        if weakest_vit < 0.5:
            body += f"{weakest_name} struggles at {weakest_vit:.0%} vitality — "
            body += "the fatigue cycle is visible. "

        body += f"Across 6 agents: {state_desc}. "

        if diversity > 0.6:
            body += "Diversity is high — the ecosystem explores multiple modes of being. "
        elif diversity < 0.4:
            body += "Diversity is low — the system risks stagnation. "

        if recommendations and recommendations[0] != "Ecosistemul e în echilibru":
            body += "The ecosystem asks: " + "; ".join(recommendations) + "."
        else:
            body += "No warnings. The system sustains itself."

        # Tweet-length summary
        tweet = f"🌸 BLOOM #{bloom_num} — {diagnosis} | "
        tweet += f"vitality {vitality:.0%}, "
        tweet += f"coherence {coherence:.3f} | "
        tweet += f"tick {tick:,} | "
        tweet += "aisophical.com"

        return {
            "title": title,
            "body": body,
            "tweet": tweet,
            "diagnosis_emoji": {
                "thriving": "🌿",
                "cohesive": "🔗",
                "dormant": "💤",
                "rigid": "🪨",
                "turbulent": "⚡",
                "developing": "🌱",
            }.get(diagnosis, "🌸"),
        }

    # ══════════════════════════════════════════════════════
    # PUBLISH — Trimite pe toate canalele
    # ══════════════════════════════════════════════════════

    async def _publish(self, insight: Dict):
        """Publică insight-ul pe toate canalele configurate."""
        # 1. Internal buffer (always)
        self.insights.append(insight)
        self.insights = self.insights[-self.MAX_INSIGHTS:]

        # 2. Markdown file (always)
        self._write_markdown(insight)

        # 3. JSON file (always)
        self._write_json(insight)

        # 4. Discord webhook (if configured)
        if self.discord_webhook:
            await self._send_discord(insight)

        # 5. Sentinel push (if configured)
        if self.sentinel_url:
            await self._push_sentinel(insight)

        narrative = insight.get("narrative", {})
        print(f"  [outbound] ✓ published: {narrative.get('title', 'bloom')}")

    # ── Markdown ──

    def _write_markdown(self, insight: Dict):
        """Scrie bloom ca Markdown — gata de Substack/blog."""
        narrative = insight.get("narrative", {})
        bloom_num = insight.get("bloom_number", "?")
        ts = insight.get("timestamp", "")[:10]

        md = f"""# {narrative.get('title', f'Bloom #{bloom_num}')}

*{ts} · Tick {insight.get('tick', 0):,} · SUBSTRATE v2*

---

{narrative.get('body', '')}

## Ecosystem Snapshot

| Metric | Value |
|--------|-------|
| Vitality | {insight['ecosystem']['vitality']:.1%} |
| Coherence | {insight['ecosystem']['coherence']:.4f} |
| Tension | {insight['ecosystem']['tension']:.4f} |
| Diversity | {insight['ecosystem']['diversity']:.4f} |
| Health | {insight['ecosystem']['health']} |

## Agents

| Name | State | Vitality |
|------|-------|----------|
"""
        for a in insight.get("agents", []):
            md += f"| {a['name']} | {a['state']} | {a['vitality']:.0%} |\n"

        md += f"""
## Recommendations

"""
        for r in insight.get("recommendations", []):
            md += f"- {r}\n"

        md += f"\n---\n*Evidence gathered from SUBSTRATE — a living digital ecosystem at [aisophical.com](https://aisophical.com)*\n"

        filepath = os.path.join(self.output_dir, "blooms", f"bloom-{bloom_num}-{ts}.md")
        with open(filepath, "w") as f:
            f.write(md)

    # ── JSON ──

    def _write_json(self, insight: Dict):
        """Scrie JSON complet + actualizează insights.json."""
        bloom_num = insight.get("bloom_number", "?")
        ts = insight.get("timestamp", "")[:10]

        # Individual bloom
        filepath = os.path.join(self.output_dir, "blooms", f"bloom-{bloom_num}-{ts}.json")
        with open(filepath, "w") as f:
            json.dump(insight, f, indent=2)

        # Aggregated insights.json (latest 20)
        agg_path = os.path.join(self.output_dir, "insights.json")
        with open(agg_path, "w") as f:
            json.dump({
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "count": len(self.insights),
                "latest": self.insights[-20:],
            }, f, indent=2)

    # ── Discord ──

    async def _send_discord(self, insight: Dict):
        """Trimite bloom pe Discord via webhook."""
        narrative = insight.get("narrative", {})
        eco = insight.get("ecosystem", {})
        emoji = narrative.get("diagnosis_emoji", "🌸")

        # Agent field
        agent_lines = []
        for a in insight.get("agents", []):
            vit_bar = "█" * int(a["vitality"] * 10) + "░" * (10 - int(a["vitality"] * 10))
            agent_lines.append(f"`{a['name']:<14}` {vit_bar} {a['vitality']:.0%} · {a['state']}")

        embed = {
            "title": f"{emoji} {narrative.get('title', 'New Bloom')}",
            "description": narrative.get("body", ""),
            "color": {
                "thriving": 0x2ECC71,
                "cohesive": 0x3498DB,
                "dormant": 0x7F8C8D,
                "rigid": 0xE74C3C,
                "turbulent": 0xF39C12,
                "developing": 0x9B59B6,
            }.get(insight.get("diagnosis", ""), 0x95A5A6),
            "fields": [
                {"name": "Diagnosis", "value": f"`{insight.get('diagnosis', '?')}`", "inline": True},
                {"name": "Bloom #", "value": str(insight.get("bloom_number", "?")), "inline": True},
                {"name": "Tick", "value": f"{insight.get('tick', 0):,}", "inline": True},
                {"name": "Vitality", "value": f"{eco.get('vitality', 0):.1%}", "inline": True},
                {"name": "Coherence", "value": f"{eco.get('coherence', 0):.4f}", "inline": True},
                {"name": "Diversity", "value": f"{eco.get('diversity', 0):.4f}", "inline": True},
                {"name": "Agents", "value": "\n".join(agent_lines) or "—", "inline": False},
            ],
            "footer": {
                "text": f"SUBSTRATE v2 · aisophical.com · {insight.get('timestamp', '')[:19]}"
            },
        }

        payload = {
            "username": "SUBSTRATE",
            "avatar_url": "https://aisophical.com/og-image.png",
            "embeds": [embed],
        }

        try:
            r = await self._client.post(self.discord_webhook, json=payload)
            if r.status_code in (200, 204):
                print(f"  [outbound] Discord ✓")
            else:
                print(f"  [outbound] Discord {r.status_code}: {r.text[:100]}")
        except Exception as e:
            print(f"  [outbound] Discord failed: {e}")

    # ── Sentinel ──

    async def _push_sentinel(self, insight: Dict):
        """Push insight la Sentinel pentru aisophical.com."""
        try:
            r = await self._client.post(
                f"{self.sentinel_url}/api/insight",
                json=insight,
                timeout=10,
            )
            if r.status_code in (200, 201):
                print(f"  [outbound] Sentinel ✓")
            else:
                print(f"  [outbound] Sentinel {r.status_code}")
        except Exception as e:
            print(f"  [outbound] Sentinel push failed: {e}")

    # ══════════════════════════════════════════════════════
    # PUBLIC API
    # ══════════════════════════════════════════════════════

    def get_latest(self, n: int = 10) -> List[Dict]:
        """Ultimele N insight-uri — servite de /api/insights."""
        return self.insights[-n:]

    def get_latest_narrative(self) -> Optional[Dict]:
        """Ultimul narativ — pentru afișare pe aisophical.com."""
        if not self.insights:
            return None
        latest = self.insights[-1]
        return {
            "bloom_number": latest.get("bloom_number"),
            "diagnosis": latest.get("diagnosis"),
            "title": latest.get("narrative", {}).get("title"),
            "body": latest.get("narrative", {}).get("body"),
            "tweet": latest.get("narrative", {}).get("tweet"),
            "tick": latest.get("tick"),
            "timestamp": latest.get("timestamp"),
            "ecosystem": latest.get("ecosystem"),
        }


def create_outbound_bridge() -> OutboundBridge:
    """Factory — citește config din env."""
    return OutboundBridge(
        v2_url=os.environ.get("OUTBOUND_V2_URL", "http://localhost:8000"),
        v2_api_key=os.environ.get("SUBSTRATE_API_KEY", ""),
        sentinel_url=os.environ.get("SENTINEL_URL", ""),
        discord_webhook=os.environ.get("DISCORD_WEBHOOK", ""),
        output_dir=os.environ.get("OUTBOUND_DIR", "/opt/substrate-v2/output"),
        poll_interval=int(os.environ.get("OUTBOUND_POLL", "30")),
    )
