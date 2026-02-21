"""
SUBSTRATE v2 — API
REST endpoints + WebSocket pentru dashboard live.
"""
import asyncio
import json
import os
import secrets
from datetime import datetime, timezone
from typing import Optional, Dict, List
from contextlib import asynccontextmanager
from pydantic import BaseModel, Field, field_validator

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Body, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from substrate import Substrate
from core.physics import PHYSICS
from persistence.snapshot import SnapshotManager
from bloom.narrative import EcosystemVoice

# ── M-6: Pydantic Input Models ──
class SignalInput(BaseModel):
    type: str = Field(..., max_length=100)
    source: str = Field(default="external", max_length=100)
    intensity: float = Field(default=0.5, ge=0.0, le=1.0)
    content: Optional[str] = Field(default=None, max_length=2000)
    # Allow extra fields for flexibility
    model_config = {"extra": "allow"}

class IdeaInput(BaseModel):
    idea: str = Field(..., min_length=1, max_length=2000)
    intensity: float = Field(default=0.5, ge=0.0, le=1.0)

class VoiceInput(BaseModel):
    prompt: Optional[str] = Field(default=None, max_length=2000)
    voice: Optional[str] = Field(default=None, max_length=50)
from bridge.ecosystem_bridge import EcosystemBridge
from bridge.platform_bridge import PlatformBridge
from bridge.outbound_bridge import OutboundBridge, create_outbound_bridge
from api.rate_limit import RateLimiter, RateLimitMiddleware
from api.signal_guardian import SignalGuardian


# ── GLOBALS ──
substrate: Optional[Substrate] = None
snapshot_mgr: Optional[SnapshotManager] = None
voice: Optional[EcosystemVoice] = None
tick_task: Optional[asyncio.Task] = None
bridge_task: Optional[asyncio.Task] = None
platform_task: Optional[asyncio.Task] = None
outbound_bridge: Optional[OutboundBridge] = None
outbound_task: Optional[asyncio.Task] = None
signal_guardian: SignalGuardian = SignalGuardian()
connected_clients: set = set()  # BUG-3 fix: set, not list

# ── AUTH ──
API_KEY = os.environ.get("SUBSTRATE_API_KEY", "")

# CRIT-4: Warn at import time if no key configured
if not API_KEY:
    import warnings
    warnings.warn("SUBSTRATE_API_KEY not set — all auth endpoints are OPEN", stacklevel=1)


async def verify_api_key(x_api_key: str = Header(default="", alias="X-API-Key")):
    """SEC-1/2: API key required for mutation endpoints."""
    if not API_KEY:
        return  # No key configured = open (dev mode)
    if not x_api_key:
        raise HTTPException(403, "API key required")
    if not secrets.compare_digest(x_api_key, API_KEY):
        raise HTTPException(403, "Invalid API key")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup și shutdown."""
    global substrate, snapshot_mgr, voice, tick_task, bridge_task, platform_task, outbound_bridge, outbound_task

    # Persistence
    import os
    db_url = os.environ.get("DATABASE_URL")
    snapshot_mgr = SnapshotManager(
        storage_dir="./data/snapshots",
        db_url=db_url,
    )
    if db_url:
        await snapshot_mgr.init_db()

    # Voice
    voice = EcosystemVoice()

    # Restore or create ecosystem
    latest = await snapshot_mgr.load_latest()
    if latest:
        substrate = Substrate.from_snapshot(latest, physics=PHYSICS)
        print(f"Restored ecosystem at tick {substrate.tick}")
    else:
        substrate = Substrate(physics=PHYSICS)
        substrate.genesis(mode="all")
        print("Created new ecosystem with all primordials")

    # Event handler — collect events, process after tick (BUG-2 fix)
    # Thread-safe: list.append is atomic in CPython,
    # and we swap the entire list reference instead of copy+clear
    pending_events: list = []

    def collect_event(event):
        """Collect events synchronously from any thread."""
        pending_events.append(event)

    substrate._on_event = collect_event

    # Start tick loop
    tick_task = asyncio.create_task(tick_loop(pending_events))

    # Start ecosystem bridge (if configured)
    v1_url = os.environ.get("BRIDGE_V1_URL", "")
    if v1_url:
        bridge = EcosystemBridge(
            v1_url=v1_url,
            v2_url=os.environ.get("BRIDGE_V2_URL", "http://localhost:8000"),
            v1_api_key=os.environ.get("BRIDGE_V1_API_KEY", ""),
            v2_api_key=os.environ.get("SUBSTRATE_API_KEY", ""),
            poll_interval=int(os.environ.get("BRIDGE_INTERVAL", "60")),
        )
        bridge_task = asyncio.create_task(bridge.run())
        print(f"Bridge enabled: {v1_url} ↔ v2")
    else:
        print("Bridge disabled (set BRIDGE_V1_URL to enable)")

    # Start platform bridge (if configured)
    platform_url = os.environ.get("PLATFORM_URL", "")
    if platform_url:
        plat_bridge = PlatformBridge(
            platform_url=platform_url,
            v2_url=os.environ.get("BRIDGE_V2_URL", "http://localhost:8000"),
            platform_auth_token=os.environ.get("PLATFORM_AUTH_TOKEN", ""),
            platform_username=os.environ.get("PLATFORM_USERNAME", ""),
            platform_password=os.environ.get("PLATFORM_PASSWORD", ""),
            v2_api_key=os.environ.get("SUBSTRATE_API_KEY", ""),
            poll_interval=int(os.environ.get("PLATFORM_INTERVAL", "120")),
        )
        platform_task = asyncio.create_task(plat_bridge.start())
        print(f"Platform bridge enabled: {platform_url} → v2")
    else:
        print("Platform bridge disabled (set PLATFORM_URL to enable)")

    # Start outbound bridge (always — outputs bloom insights)
    global outbound_bridge, outbound_task
    outbound_bridge = create_outbound_bridge()
    outbound_task = asyncio.create_task(outbound_bridge.start())

    yield

    # Shutdown
    if outbound_task:
        outbound_task.cancel()
        if outbound_bridge:
            outbound_bridge.stop()
    if platform_task:
        platform_task.cancel()
    if bridge_task:
        bridge_task.cancel()
    if tick_task:
        tick_task.cancel()
    if substrate and snapshot_mgr:
        await snapshot_mgr.save(substrate.serialize(), substrate.tick)
    if snapshot_mgr:
        await snapshot_mgr.close()


_is_dev = os.environ.get("SUBSTRATE_ENV", "production") == "development"
app = FastAPI(
    title="SUBSTRATE v2",
    description="A Living Digital Ecosystem",
    lifespan=lifespan,
    docs_url="/docs" if _is_dev else None,
    redoc_url="/redoc" if _is_dev else None,
    openapi_url="/openapi.json" if _is_dev else None,
)

# SEC-1/6: Restrict CORS in production
_default_origins = "https://aisophical.com,https://v2.aisophical.com,https://substrate-v2.untilaoctavian.com,https://substrate.untilaoctavian.com"
ALLOWED_ORIGINS = os.environ.get("CORS_ORIGINS", _default_origins).split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-API-Key"],
)

# L-3: Rate limiting — protejează ecosistemul
app.add_middleware(RateLimitMiddleware, limiter=RateLimiter())


# ══════════════════════════════════════════════════════════
# TICK LOOP
# ══════════════════════════════════════════════════════════

TICK_INTERVAL = float(os.environ.get("TICK_INTERVAL", "2.0"))
SNAPSHOT_EVERY = int(os.environ.get("SNAPSHOT_EVERY", "10"))
PULSE_EVERY = int(os.environ.get("PULSE_EVERY", "30"))


async def tick_loop(pending_events: list):
    """Bucla principală — o respirație la fiecare TICK_INTERVAL secunde."""
    global substrate
    pulse_counter = 0
    consecutive_errors = 0

    while True:
        try:
            if substrate:
                # CRIT-1 fix: Run in event loop — no thread = no race condition
                substrate.do_tick()
                pulse_counter += 1
                consecutive_errors = 0

                # Process collected events
                events_to_process, pending_events[:] = pending_events[:], []
                for event in events_to_process:
                    if snapshot_mgr:
                        try:
                            await snapshot_mgr.save_event(event)
                        except Exception:
                            pass
                    await _broadcast({"type": "event", "data": event})

                # Broadcast state to WebSocket clients
                if substrate.tick % 2 == 0:
                    state = substrate.get_state()
                    await _broadcast({"type": "state", "data": state})

                # Snapshot
                if substrate.tick % SNAPSHOT_EVERY == 0 and snapshot_mgr:
                    try:
                        await snapshot_mgr.save(substrate.serialize(), substrate.tick)
                    except Exception as e:
                        print(f"Snapshot error: {e}")

                # Auto pulse (no duplicate get_state — reuse from broadcast)
                if pulse_counter >= PULSE_EVERY and voice and voice.api_key:
                    pulse_counter = 0
                    try:
                        pulse_state = substrate.get_state()
                        pulse_text = await voice.pulse(
                            pulse_state["ecosystem"],
                            pulse_state["agents"],
                            pulse_state["relationships"],
                        )
                        await _broadcast({
                            "type": "pulse",
                            "tick": substrate.tick,
                            "text": pulse_text,
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                        })
                    except Exception as e:
                        print(f"Pulse error: {e}")

            await asyncio.sleep(TICK_INTERVAL)

        except asyncio.CancelledError:
            break
        except Exception as e:
            consecutive_errors += 1
            # MED-3: Circuit breaker — back off after repeated failures
            if consecutive_errors >= 10:
                print(f"Tick error (#{consecutive_errors}, backing off 60s): {e}")
                await asyncio.sleep(60)
            else:
                print(f"Tick error (#{consecutive_errors}): {e}")
                await asyncio.sleep(TICK_INTERVAL)


async def _broadcast(data: dict):
    """BUG-3 fix: Safe broadcast to all connected clients."""
    dead = set()
    for ws in connected_clients.copy():
        try:
            await ws.send_json(data)
        except Exception:
            dead.add(ws)
    connected_clients.difference_update(dead)


# ══════════════════════════════════════════════════════════
# REST ENDPOINTS
# ══════════════════════════════════════════════════════════

@app.get("/api/state")
async def get_state():
    """Starea completă a ecosistemului."""
    if not substrate:
        raise HTTPException(503, "Ecosystem not initialized")
    return substrate.get_state()


@app.get("/api/ecosystem")
async def get_ecosystem():
    """Metrici ecosistem."""
    if not substrate:
        raise HTTPException(503, "Ecosystem not initialized")
    field_metrics = substrate.field.get_metrics(substrate.tick)
    return substrate._compute_ecosystem_state(field_metrics)


@app.get("/api/agents")
async def get_agents():
    """Lista agenților."""
    if not substrate:
        raise HTTPException(503, "Ecosystem not initialized")
    return [a.to_api_dict() for a in substrate.agents]


@app.get("/api/agents/{name}")
async def get_agent(name: str):
    """Detalii despre un agent."""
    if not substrate:
        raise HTTPException(503, "Ecosystem not initialized")
    for a in substrate.agents:
        if a.name == name:
            return a.to_api_dict()
    raise HTTPException(404, f"Agent '{name}' not found")


@app.get("/api/relationships")
async def get_relationships():
    """Toate relațiile."""
    if not substrate:
        raise HTTPException(503, "Ecosystem not initialized")
    state = substrate.get_state()
    return state["relationships"]


@app.get("/api/events")
async def get_events(limit: int = 50, event_type: Optional[str] = None):
    """Evenimente recente."""
    if not substrate:
        raise HTTPException(503, "Ecosystem not initialized")
    limit = min(limit, 500)  # LOW-1: upper bound
    events = substrate.events[-limit:]
    if event_type:
        events = [e for e in events if e.get("type") == event_type]
    return events


@app.get("/api/blooms")
async def get_blooms(limit: int = 10):
    """Bloom insights."""
    if not substrate:
        raise HTTPException(503, "Ecosystem not initialized")
    all_insights = []
    for a in substrate.agents:
        if hasattr(a, 'bloom_insights'):
            all_insights.extend(a.bloom_insights)
    all_insights.sort(key=lambda x: x.get("bloom_number", 0), reverse=True)
    return all_insights[:limit]


@app.get("/api/blooms/latest")
async def get_latest_bloom():
    """Cel mai recent bloom insight."""
    blooms = await get_blooms(1)
    if blooms:
        return blooms[0]
    return {"message": "No blooms yet"}


# ── INSIGHTS (Outbound Bridge) ──

@app.get("/api/insights")
async def get_insights(n: int = 10):
    """Bloom insights îmbogățite — output-ul ecosistemului spre lume."""
    if not outbound_bridge:
        return {"insights": [], "message": "Outbound bridge not initialized"}
    return {
        "count": len(outbound_bridge.insights),
        "insights": outbound_bridge.get_latest(min(n, 50)),
    }


@app.get("/api/insights/latest")
async def get_latest_insight():
    """Ultimul insight narativ — pentru aisophical.com."""
    if not outbound_bridge:
        return {"message": "Outbound bridge not initialized"}
    latest = outbound_bridge.get_latest_narrative()
    if latest:
        return latest
    return {"message": "No insights yet — waiting for next bloom"}


# ── VOICE ──

@app.post("/api/voice/speak")
async def voice_speak(request: VoiceInput, _=Depends(verify_api_key)):
    """Vorbește cu ecosistemul."""
    if not substrate or not voice:
        raise HTTPException(503, "Voice not available")

    prompt = request.prompt or "How do you feel?"
    state = substrate.get_state()

    # Collect recent bloom insights
    all_insights = []
    for a in substrate.agents:
        if hasattr(a, 'bloom_insights'):
            all_insights.extend(a.bloom_insights)
    all_insights.sort(key=lambda x: x.get("bloom_number", 0), reverse=True)

    response_text = await voice.speak(
        prompt,
        state["ecosystem"],
        state["agents"],
        state["relationships"],
        all_insights[:3],
    )

    return {
        "text": response_text,
        "tick": substrate.tick,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/api/voice/pulse")
async def voice_pulse(_=Depends(verify_api_key)):
    """Puls manual."""
    if not substrate or not voice:
        raise HTTPException(503, "Voice not available")

    state = substrate.get_state()
    pulse_text = await voice.pulse(
        state["ecosystem"],
        state["agents"],
        state["relationships"],
    )

    return {
        "text": pulse_text,
        "tick": substrate.tick,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# ── EXTERNAL SIGNALS ──

@app.post("/api/signals")
async def receive_signal(signal: SignalInput, _=Depends(verify_api_key)):
    """Primește semnal extern — de la platformă sau webhook."""
    if not substrate:
        raise HTTPException(503, "Ecosystem not initialized")

    signal_data = signal.model_dump()

    # Signal Guardian — reject malicious/spam signals
    allowed, reason = signal_guardian.validate(signal_data)
    if not allowed:
        raise HTTPException(429, detail={"error": "Signal rejected", "reason": reason})

    substrate.receive_signal(signal_data)
    return {"status": "received", "tick": substrate.tick}


# ── INTERVENTIONS (all require API key) ──

@app.post("/api/interventions/inject")
async def inject_idea(request: IdeaInput, _=Depends(verify_api_key)):
    """Injectează o idee în ecosistem."""
    if not substrate:
        raise HTTPException(503, "Ecosystem not initialized")

    substrate.receive_signal({
        "type": "idea_injection",
        "source": "human",
        "content": request.idea,
        "intensity": request.intensity,
    })
    return {"status": "injected", "tick": substrate.tick}


@app.post("/api/interventions/calm")
async def calm_field(_=Depends(verify_api_key)):
    """Calmează câmpul — reduce tensiunea."""
    if not substrate:
        raise HTTPException(503, "Ecosystem not initialized")

    for tensor in substrate.field._tensors.values():
        tensor.tension = max(tensor.tension * 0.8, 0.0)
    return {"status": "calmed", "tick": substrate.tick}


@app.post("/api/interventions/provoke")
async def provoke_field(_=Depends(verify_api_key)):
    """Provoacă câmpul — crește tensiunea creativă."""
    if not substrate:
        raise HTTPException(503, "Ecosystem not initialized")

    for tensor in substrate.field._tensors.values():
        tensor.creative_tension = min(tensor.creative_tension + 0.02, 1.0)
        tensor.tension = min(tensor.tension + 0.01, 1.0)
    return {"status": "provoked", "tick": substrate.tick}


@app.post("/api/interventions/boost")
async def boost_ecosystem(_=Depends(verify_api_key)):
    """Boost ecosistemului — crește vitalitatea."""
    if not substrate:
        raise HTTPException(503, "Ecosystem not initialized")

    for agent in substrate.agents:
        agent.vitality = min(agent.vitality + 0.1, 1.0)
    return {"status": "boosted", "tick": substrate.tick}


@app.post("/api/interventions/wake/{agent_name}")
async def wake_agent(agent_name: str, _=Depends(verify_api_key)):
    """Trezește un agent din hibernare."""
    if not substrate:
        raise HTTPException(503, "Ecosystem not initialized")

    success = substrate._wake_agent(agent_name)
    if success:
        return {"status": "awakened", "agent": agent_name}
    raise HTTPException(404, f"Agent '{agent_name}' not hibernating")


# ══════════════════════════════════════════════════════════
# WEBSOCKET — Live streaming
# ══════════════════════════════════════════════════════════

MAX_WS_CLIENTS = int(os.environ.get("MAX_WS_CLIENTS", "20"))  # SEC-3: DoS protection

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    """WebSocket pentru dashboard live."""
    # M-11: Optional auth via query param (if API_KEY is set)
    ws_token = ws.query_params.get("token", "")
    if API_KEY and not secrets.compare_digest(ws_token, API_KEY):
        await ws.close(code=1008, reason="Unauthorized")
        return

    # SEC-3: Limit connections
    if len(connected_clients) >= MAX_WS_CLIENTS:
        await ws.accept()
        await ws.close(code=1013, reason="Too many connections")
        return

    await ws.accept()
    connected_clients.add(ws)  # BUG-3: set.add, not list.append
    print(f"Client connected ({len(connected_clients)} total)")

    try:
        # Send initial state
        if substrate:
            await ws.send_json({"type": "state", "data": substrate.get_state()})

        # Keep alive — primește mesaje de la client
        while True:
            data = await ws.receive_text()
            try:
                msg = json.loads(data)
            except json.JSONDecodeError:
                continue

            if msg.get("type") == "ping":
                await ws.send_json({"type": "pong"})

    except WebSocketDisconnect:
        connected_clients.discard(ws)  # BUG-3: set.discard, never raises
        print(f"Client disconnected ({len(connected_clients)} total)")
    except Exception:
        connected_clients.discard(ws)


# ══════════════════════════════════════════════════════════
# HEALTH
# ══════════════════════════════════════════════════════════

@app.get("/health")
async def health():
    if not substrate:
        return JSONResponse(
            status_code=503,
            content={"status": "starting", "tick": 0, "agents": 0},
        )
    return {
        "status": "alive",
        "tick": substrate.tick,
        "agents": len(substrate.agents),
        "bridge": bridge_task is not None and not bridge_task.done() if bridge_task else False,
        "platform_bridge": platform_task is not None and not platform_task.done() if platform_task else False,
        "uptime": datetime.now(timezone.utc).isoformat(),
    }
