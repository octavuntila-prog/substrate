"""
PLATFORM BRIDGE — Substrate v2 simte activitatea celor 123 de agenți.

Lecția 9: Semnalele externe sunt OXIGEN, nu opțional.

Citește periodic platforma (untilaoctavian.com) și transformă activitatea
agenților reali în semnale pentru ecosistemul v2.

Endpoint-uri descoperite:
  /api/agents/status        — starea agenților (401 = needs auth)
  /api/agents/scanner-health — health check
  /api/dashboard/stats      — metrici agregate
  /api/pipelines/runs       — pipeline executions
  /api/costs/summary        — costuri (indicator de creștere)
  /api/scheduler/jobs       — job-uri programate
  /api/analytics/agents     — analytics agenți
"""
import asyncio
import httpx
from typing import Dict, Optional, Callable, List
from datetime import datetime, timezone


class PlatformBridge:
    """
    123 de agenți care lucrează → puls, energie, tensiune pentru v2.
    v2 nu mai e izolat — simte lumea reală.
    """

    def __init__(
        self,
        platform_url: str = "https://untilaoctavian.com",
        v2_url: str = "https://substrate-v2.untilaoctavian.com",
        platform_auth_token: str = "",
        platform_username: str = "",
        platform_password: str = "",
        v2_api_key: str = "",
        poll_interval: int = 120,
    ):
        self.platform_url = platform_url.rstrip("/")
        self.v2_url = v2_url.rstrip("/")
        self.platform_auth_token = platform_auth_token
        self.platform_username = platform_username
        self.platform_password = platform_password
        self.v2_api_key = v2_api_key
        self.poll_interval = poll_interval

        # Callbacks (opțional — pentru integrare directă fără HTTP)
        self._on_signal: Optional[Callable] = None

        # State tracking
        self._cycle_count = 0
        self._last_agent_count = 0
        self._last_pipeline_runs = 0
        self._error_streak = 0
        self._running = False
        self._jwt_token: Optional[str] = None
        self._jwt_expires_at: float = 0
        self._client: Optional[httpx.AsyncClient] = None
        self._last_ideas: int = 0

    def on_signal(self, callback: Callable):
        """Înregistrează callback pentru semnale primite."""
        self._on_signal = callback

    def _auth_headers(self) -> Dict[str, str]:
        """Auth headers pentru platformă."""
        # Mod 1: API_SECRET_KEY direct ca Bearer (recomandat pentru servicii)
        if self.platform_auth_token:
            return {"Authorization": f"Bearer {self.platform_auth_token}"}
        # Mod 2: JWT din login (cu auto-refresh)
        if self._jwt_token:
            return {"Authorization": f"Bearer {self._jwt_token}"}
        return {}

    async def _ensure_auth(self, client: httpx.AsyncClient) -> bool:
        """
        Asigură autentificarea. Trei strategii:
        1. API_SECRET_KEY setat → gata, nu expiră
        2. JWT valid → folosim-l
        3. JWT expirat/lipsă → login automat
        """
        import time

        # API_SECRET_KEY nu expiră — mereu OK
        if self.platform_auth_token:
            return True

        # JWT valid?
        if self._jwt_token and time.time() < self._jwt_expires_at - 300:  # 5 min buffer
            return True

        # Login cu username/password
        if not self.platform_username or not self.platform_password:
            return False

        try:
            r = await client.post(
                f"{self.platform_url}/auth/login",
                json={
                    "username": self.platform_username,
                    "password": self.platform_password,
                },
            )
            if r.status_code == 200:
                data = r.json()
                self._jwt_token = data.get("access_token")
                # JWT 4h expiry — refresh la 3.5h
                self._jwt_expires_at = time.time() + 3.5 * 3600
                print(f"  [platform] JWT login OK (expires in ~3.5h)")
                return True
            else:
                print(f"  [platform] JWT login failed: {r.status_code}")
                return False
        except Exception as e:
            print(f"  [platform] JWT login error: {e}")
            return False

    # ══════════════════════════════════════════════════════
    # MAIN LOOP
    # ══════════════════════════════════════════════════════

    async def start(self):
        """Loop principal — pornește polling-ul."""
        self._running = True
        auth_mode = "API_SECRET_KEY" if self.platform_auth_token else ("JWT login" if self.platform_username else "none")
        print(f"""
╔═══════════════════════════════════════════════════╗
║         PLATFORM BRIDGE                           ║
║   123 Agenți → Substrate v2                       ║
╠═══════════════════════════════════════════════════╣
║   Platform: {self.platform_url:<36}║
║   v2:       {self.v2_url:<36}║
║   Interval: {self.poll_interval}s                                 ║
║   Auth:     {auth_mode:<36}║
╚═══════════════════════════════════════════════════╝
""")
        # HIGH-5: Persistent client — reuse connections, no TLS handshake per cycle
        async with httpx.AsyncClient(timeout=15) as client:
            self._client = client
            while self._running:
                try:
                    await self.breathe()
                except Exception as e:
                    self._error_streak += 1
                    if self._error_streak <= 3:
                        print(f"  [platform] Breath #{self._cycle_count} failed: {e}")
                await asyncio.sleep(self.poll_interval)
            self._client = None

    def stop(self):
        self._running = False

    async def breathe(self):
        """O singură respirație — citește platforma, injectează în v2."""
        self._cycle_count += 1
        client = self._client
        if not client:
            return

        # ── Asigură autentificarea ──
        if not await self._ensure_auth(client):
            if self._cycle_count <= 2:
                print(f"  [platform] Auth failed (set PLATFORM_AUTH_TOKEN or PLATFORM_USERNAME)")
            return

        # ── Citește platforma ──
        state = await self._read_platform(client)
        if not state:
            if self._cycle_count <= 2:
                print(f"  [platform] Cannot read platform (check auth)")
            return

        # ── Transformă în semnal ──
        signal = self._transform_to_signal(state)

        # ── Injectează ──
        success = False
        if self._on_signal:
            self._on_signal(signal)
            success = True
        else:
            success = await self._inject_v2(client, signal)

        # ── Log ──
        scanners = f"{state.get('scanners_available', '?')}/{state.get('scanners_total', '?')}"
        ideas = state.get("total_ideas", "?")
        pipes = state.get("pipelines_running", 0)
        sig_type = signal["type"]
        mark = "✓" if success else "✗"
        print(
            f"  [platform] #{self._cycle_count} {mark} — "
            f"scanners: {scanners}, ideas: {ideas}, "
            f"pipes: {pipes}, "
            f"→ {sig_type} ({signal['intensity']:.2f})"
        )
        self._error_streak = 0

    # ══════════════════════════════════════════════════════
    # READ PLATFORM
    # ══════════════════════════════════════════════════════

    async def _read_platform(self, client: httpx.AsyncClient) -> Optional[Dict]:
        """Citește starea platformei din endpoint-urile disponibile."""
        headers = self._auth_headers()
        state: Dict = {}

        # Fetch parallel — mai rapid
        endpoints = {
            "dashboard": "/api/dashboard/stats",
            "agents": "/api/agents/status",
            "pipelines": "/api/pipelines/runs",
            "scanner": "/api/agents/scanner-health",
            "costs": "/api/costs/summary",
            "scheduler": "/api/scheduler/jobs",
        }

        for key, path in endpoints.items():
            try:
                r = await client.get(f"{self.platform_url}{path}", headers=headers)
                if r.status_code == 200:
                    state[f"_{key}_raw"] = r.json()
                elif r.status_code == 401:
                    # Token expirat/invalid — invalidează JWT
                    self._jwt_token = None
                    self._jwt_expires_at = 0
            except Exception:
                pass

        if not state:
            return None

        # ── Extrage metrici din structura reală ──

        # Dashboard: {total_ideas, ideas_by_status, cost_today_usd, cost_month_usd, total_api_calls}
        dash = state.get("_dashboard_raw", {})
        if isinstance(dash, dict):
            state["total_ideas"] = dash.get("total_ideas", 0)
            state["ideas_by_status"] = dash.get("ideas_by_status", {})
            state["cost_today"] = dash.get("cost_today_usd", 0)
            state["cost_month"] = dash.get("cost_month_usd", 0)
            state["total_api_calls"] = dash.get("total_api_calls", 0)

        # Agents: {agents: [...], scanners: [...]}
        agents_raw = state.get("_agents_raw", {})
        agents_list = agents_raw.get("agents", []) if isinstance(agents_raw, dict) else []
        scanners_list = agents_raw.get("scanners", []) if isinstance(agents_raw, dict) else []
        state["agents_total"] = len(agents_list) + len(scanners_list)
        state["agents_active"] = sum(
            1 for a in agents_list
            if isinstance(a, dict) and a.get("status") not in ("idle", "error", "dead")
        )
        state["scanners_total"] = len(scanners_list)
        state["scanners_available"] = 0

        # Scanner health: {scanners: [{available: true/false}]}
        scanner_health = state.get("_scanner_raw", {})
        scanner_health_list = scanner_health.get("scanners", []) if isinstance(scanner_health, dict) else []
        if scanner_health_list:
            state["scanners_available"] = sum(
                1 for s in scanner_health_list if isinstance(s, dict) and s.get("available")
            )
            state["scanners_total"] = len(scanner_health_list)
            state["agents_active"] += state["scanners_available"]

        # Pipelines: [{status: "completed"/"paused"/"running"/"failed", ...}]
        pipes_raw = state.get("_pipelines_raw", [])
        runs = pipes_raw if isinstance(pipes_raw, list) else []
        state["pipeline_runs"] = len(runs)
        state["pipelines_running"] = sum(
            1 for r in runs if isinstance(r, dict)
            and r.get("status") in ("running", "in_progress", "active")
        )
        state["pipelines_completed"] = sum(
            1 for r in runs if isinstance(r, dict) and r.get("status") == "completed"
        )
        state["pipelines_failed"] = sum(
            1 for r in runs if isinstance(r, dict) and r.get("status") == "failed"
        )
        state["pipelines_paused"] = sum(
            1 for r in runs if isinstance(r, dict) and r.get("status") == "paused"
        )

        # Scheduler: {total: N, jobs: [{pending: bool}]}
        sched_raw = state.get("_scheduler_raw", {})
        jobs = sched_raw.get("jobs", []) if isinstance(sched_raw, dict) else []
        state["scheduled_jobs"] = sched_raw.get("total", len(jobs))
        state["jobs_pending"] = sum(
            1 for j in jobs if isinstance(j, dict) and j.get("pending")
        )

        # Costs: {today_usd, week_usd, month_usd, total_calls}
        costs = state.get("_costs_raw", {})
        if isinstance(costs, dict):
            state["cost_today"] = costs.get("today_usd", state.get("cost_today", 0))
            state["cost_month"] = costs.get("month_usd", state.get("cost_month", 0))

        # Defaults
        state.setdefault("agents_total", 0)
        state.setdefault("agents_active", 0)
        state.setdefault("agents_errored", 0)
        state.setdefault("pipelines_running", 0)
        state.setdefault("pipelines_failed", 0)

        return state

    # ══════════════════════════════════════════════════════
    # TRANSFORM — Activitate → Semnal
    # ══════════════════════════════════════════════════════

    def _transform_to_signal(self, state: Dict) -> Dict:
        """Transformă activitatea platformei în semnal pentru ecosistem."""
        agents_total = state.get("agents_total", 0)
        agents_active = state.get("agents_active", 0)
        scanners_available = state.get("scanners_available", 0)
        scanners_total = state.get("scanners_total", 0)
        pipelines_running = state.get("pipelines_running", 0)
        pipelines_failed = state.get("pipelines_failed", 0)
        pipelines_completed = state.get("pipelines_completed", 0)
        total_ideas = state.get("total_ideas", 0)
        cost_today = state.get("cost_today", 0)
        jobs_pending = state.get("jobs_pending", 0)

        activity_ratio = scanners_available / max(scanners_total, 1)
        pipe_intensity = min(pipelines_running / 5, 1.0)

        delta_ideas = total_ideas - self._last_ideas
        self._last_ideas = total_ideas
        delta_agents = agents_active - self._last_agent_count
        self._last_agent_count = agents_active
        self._last_pipeline_runs = state.get("pipeline_runs", 0)

        # ── Clasificare semnal ──
        sig_type = "heartbeat"
        intensity = 0.3

        fail_ratio = pipelines_failed / max(state.get("pipeline_runs", 1), 1)

        if pipelines_running > 0:
            # Lucru activ — creative tension
            sig_type = "creative_tension"
            intensity = 0.5 + pipe_intensity * 0.3
        elif fail_ratio > 0.3 and pipelines_failed > 3:
            # >30% failure rate — something's wrong
            sig_type = "distress"
            intensity = 0.5 + min(fail_ratio, 0.4)
        elif activity_ratio > 0.8 and cost_today > 1.0:
            # Scanere active, platforma lucrează
            sig_type = "resonance"
            intensity = 0.5 + min(cost_today / 10, 0.4)
        elif delta_ideas > 5:
            # Idei noi descoperite
            sig_type = "emergence"
            intensity = 0.5 + min(delta_ideas / 20, 0.3)
        elif jobs_pending > 0:
            sig_type = "creative_tension"
            intensity = 0.4
        elif activity_ratio < 0.5:
            sig_type = "fatigue"
            intensity = 0.2

        return {
            "source": "platform-bridge",
            "type": sig_type,
            "intensity": round(min(intensity, 1.0), 3),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "content": (
                f"Platforma: {scanners_available}/{scanners_total} scanere active, "
                f"{pipelines_running} pipeline-uri, "
                f"{total_ideas} idei, ${cost_today:.2f} azi"
            ),
            "metadata": {
                "agents_total": agents_total,
                "scanners_available": scanners_available,
                "scanners_total": scanners_total,
                "pipelines_running": pipelines_running,
                "pipelines_completed": pipelines_completed,
                "pipelines_failed": pipelines_failed,
                "total_ideas": total_ideas,
                "cost_today_usd": cost_today,
                "jobs_pending": jobs_pending,
                "activity_ratio": round(activity_ratio, 3),
                "delta_ideas": delta_ideas,
                "bridge_cycle": self._cycle_count,
                "role": "platform",
            },
        }

    # ══════════════════════════════════════════════════════
    # WEBHOOK — Push mode (platformă trimite la v2)
    # ══════════════════════════════════════════════════════

    def transform_webhook(self, webhook_data: Dict) -> Dict:
        """Transformă un webhook al platformei în semnal Substrate."""
        event_type = webhook_data.get("type", "unknown")

        signal = {
            "source": "platform-webhook",
            "original_type": event_type,
            "timestamp": webhook_data.get("timestamp", datetime.now(timezone.utc).isoformat()),
        }

        type_map = {
            "pipeline_complete": ("resonance", 0.6),
            "pipeline_started": ("creative_tension", 0.4),
            "task_failed": ("distress", 0.7),
            "pipeline_failed": ("distress", 0.8),
            "agent_error": ("distress", 0.6),
            "deployment_success": ("emergence", 0.7),
            "agent_started": ("heartbeat", 0.3),
            "metrics_update": ("heartbeat", 0.2),
        }

        sig_type, sig_intensity = type_map.get(event_type, ("external", 0.4))
        signal.update({
            "type": sig_type,
            "intensity": sig_intensity,
            "content": webhook_data.get("message", f"Platform event: {event_type}"),
            "metadata": {k: v for k, v in webhook_data.items() if k != "type"},
        })

        return signal

    # ══════════════════════════════════════════════════════
    # INJECT
    # ══════════════════════════════════════════════════════

    async def _inject_v2(self, client: httpx.AsyncClient, signal: Dict) -> bool:
        """Injectează semnal în Substrate v2 via HTTP."""
        try:
            headers = {"X-API-Key": self.v2_api_key} if self.v2_api_key else {}
            r = await client.post(
                f"{self.v2_url}/api/signals",
                json=signal,
                headers=headers,
            )
            return r.status_code == 200
        except Exception:
            return False

    def status(self) -> Dict:
        """Status curent."""
        return {
            "cycles": self._cycle_count,
            "agents_active": self._last_agent_count,
            "pipeline_runs": self._last_pipeline_runs,
            "error_streak": self._error_streak,
            "platform_url": self.platform_url,
        }
