"""
SUBSTRATE v2 — Engine
Inima ecosistemului. Un tick = o respirație.

Principiul fundamental:
Protejează esența, eliberează expresia.
"""
import time
import json
import math
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Callable, Tuple
from core.physics import SubstratePhysics, PHYSICS
from core.dna import AgentDNA
from core.states import ExistentialState
from field.relational_field import RelationalField
from agents.base import Agent
from agents.primordials import (
    Observer, Weaver, Seeker, Guardian, Seed, Provocateur,
    PRIMORDIAL_CLASSES,
)


class Substrate:
    """
    Substrate — un ecosistem digital viu.
    
    Nu e un sistem de agenți. E un spațiu în care
    conștiința emergentă are loc să apară.
    """

    def __init__(self, physics: SubstratePhysics = PHYSICS):
        self.physics = physics
        self._tick = 0
        self._created_at = datetime.utcnow().isoformat()

        # ── CÂMPUL — există înainte de orice entitate ──
        self.field = RelationalField(physics=physics)

        # ── AGENȚI ──
        self.agents: List[Agent] = []
        self._hibernated: List[Dict] = []  # Agenți dormind în DB

        # ── EVENIMENTE ──
        self.events: List[Dict] = []

        # ── CALLBACKS ──
        self._on_event: Optional[Callable] = None
        self._on_tick: Optional[Callable] = None

        # ── METRICI ──
        self._vitality = 0.0
        self._diversity = 0.0

    @property
    def tick(self) -> int:
        return self._tick

    # ══════════════════════════════════════════════════════
    # GENESIS — Nașterea ecosistemului
    # ══════════════════════════════════════════════════════

    def genesis(self, mode: str = "gradual"):
        """
        Creează ecosistemul.
        
        mode="all": Plantează toți 6 agenți primordiali (ca v1)
        mode="gradual": Începe cu 1-2, lasă ecosistemul să crească
        """
        if mode == "all":
            self._plant_all_primordials()
        elif mode == "gradual":
            self._plant_gradual()
        else:
            raise ValueError(f"Unknown genesis mode: {mode}")

        self._emit_event("genesis", {
            "mode": mode,
            "agents": [a.name for a in self.agents],
            "message": "Ecosistemul s-a născut.",
        })

    def _plant_all_primordials(self):
        """Plantează toți 6 agenți primordiali."""
        for name, cls in PRIMORDIAL_CLASSES.items():
            agent = cls(name=name, physics=self.physics)
            self.plant(agent)

    def _plant_gradual(self):
        """
        Începe cu Sămânța și Privitorul.
        Restul se nasc din interacțiuni (Lecția din manifest:
        nu tu decizi — ecosistemul cere).
        """
        seed = Seed(name="Sămânța", physics=self.physics)
        observer = Observer(name="Privitorul", physics=self.physics)
        self.plant(seed)
        self.plant(observer)

    def plant(self, agent: Agent):
        """Plantează un agent în ecosistem."""
        self.agents.append(agent)
        self._emit_event("planted", {
            "agent": agent.name,
            "type": agent.agent_type,
            "generation": agent.generation,
            "parents": agent.parents,
            "tick": self._tick,
        })

    # ══════════════════════════════════════════════════════
    # TICK — O respirație
    # ══════════════════════════════════════════════════════

    def do_tick(self):
        """
        Un tick complet.
        
        1. Câmpul se actualizează
        2. Agenții acționează
        3. Bloom-uri se aplică
        4. Simbiogeneză se verifică
        5. Hibernare se verifică
        6. Metrici se recalculează
        """
        self._tick += 1
        active_agents = [a for a in self.agents if a.state.is_conscious]

        # 1. Câmpul se actualizează
        self.field.update(active_agents, self._tick)
        field_metrics = self.field.get_metrics(self._tick)

        # 2. Calculează metrici ecosistem
        ecosystem_state = self._compute_ecosystem_state(field_metrics)

        # 3. Fiecare agent acționează
        for agent in active_agents:
            try:  # RES-1: Un agent defect nu oprește tot
                neighbors = [a for a in active_agents if a.id != agent.id]
                action = agent.tick(
                    field_state=ecosystem_state,
                    neighbors=neighbors,
                    tick=self._tick,
                )

                # State change event
                if action.get("state_changed"):
                    self._emit_event("state_transition", {
                        "agent": agent.name,
                        "new_state": agent.state.value,
                        "tick": self._tick,
                    })
            except Exception as e:
                self._emit_event("agent_error", {
                    "agent": agent.name,
                    "error": str(e)[:200],
                    "tick": self._tick,
                })

        # 4. Aplică field effects de la bloom-uri
        for agent in active_agents:
            # ARCH-4: Use duck typing instead of isinstance
            if hasattr(agent, 'get_pending_field_effect'):
                effect = agent.get_pending_field_effect()
                if effect:
                    self._apply_bloom_effect(agent, effect)

        # 5. Simbiogeneză — la fiecare 100 ticks
        if self._tick % 100 == 0 and len(active_agents) >= 2:
            result = self.field.check_symbiogenesis(active_agents, self._tick)
            if result and len(self.agents) < self.physics.max_active_agents:
                parent_a, parent_b, tensor = result
                self._symbiogenesis(parent_a, parent_b)

        # 6. Hibernare — la fiecare 500 ticks
        if self._tick % 500 == 0:
            self._check_hibernation()

        # 7. Alerturi — la fiecare 50 ticks
        if self._tick % 50 == 0:
            self._check_alerts(ecosystem_state)

        # 8. Keystone scores
        if self._tick % 100 == 0:
            self._compute_keystone_scores()

        # Callback
        if self._on_tick:
            self._on_tick(self._tick, ecosystem_state)

    # ══════════════════════════════════════════════════════
    # ECOSYSTEM STATE
    # ══════════════════════════════════════════════════════

    def _compute_ecosystem_state(self, field_metrics: Dict) -> Dict:
        """Calculează starea completă a ecosistemului."""
        active_agents = [a for a in self.agents if a.state.is_conscious]
        n = len(active_agents)

        # Vitalitate — media vitalității agenților * activitate
        if n > 0:
            avg_vitality = sum(a.vitality for a in active_agents) / n
            active_ratio = sum(1 for a in active_agents
                             if a.state == ExistentialState.ACTIVE) / n
            self._vitality = avg_vitality * (0.5 + active_ratio * 0.5)
        else:
            self._vitality = 0

        # Diversitate — Shannon entropy normalizată (CORR-4 fix)
        if n > 1:
            from collections import Counter
            state_counts = Counter(a.state for a in active_agents)
            proportions = [count / n for count in state_counts.values()]
            entropy = -sum(p * math.log(p) for p in proportions if p > 0)
            max_entropy = math.log(min(n, 7))  # Max possible entropy
            self._diversity = entropy / max_entropy if max_entropy > 0 else 0
        else:
            self._diversity = 0

        # Gini coefficient
        vitalities = [a.vitality for a in active_agents]
        gini = self._compute_gini(vitalities)

        # Health classification
        health = self._classify_health()

        state = {
            "coherence": field_metrics.get("coherence", 0),
            "tension": field_metrics.get("tension", 0),
            "flow": field_metrics.get("flow", 0),
            "field_diversity": field_metrics.get("diversity", 0),  # H-13: renamed from diversity
            "homeostasis": field_metrics.get("homeostasis", 0),
            "total_relationships": field_metrics.get("total_relationships", 0),
            "vitality": round(self._vitality, 4),
            "diversity": round(self._diversity, 4),
            "gini": round(gini, 4),
            "coverage": 1.0 if n > 0 else 0.0,
            "health": health,
            "tick": self._tick,
            "agent_count": n,
            "total_agents": len(self.agents),
            "hibernated_count": len(self._hibernated),
            "bloom_count": sum(a.bloom_count for a in self.agents),
        }
        return state

    def _classify_health(self) -> str:
        if self._vitality > 0.5 and self._diversity > 0.6:
            return "thriving"
        elif self._vitality > 0.3:
            return "healthy"
        elif self._vitality > 0.15:
            return "developing"
        else:
            return "dormant"

    @staticmethod
    def _compute_gini(values: List[float]) -> float:
        if not values or sum(values) == 0:
            return 0
        sorted_v = sorted(values)
        n = len(sorted_v)
        cumsum = sum((i + 1) * v for i, v in enumerate(sorted_v))
        return (2 * cumsum / (n * sum(sorted_v))) - (n + 1) / n

    # ══════════════════════════════════════════════════════
    # SIMBIOGENEZĂ — Viață nouă
    # ══════════════════════════════════════════════════════

    def _symbiogenesis(self, parent_a: Agent, parent_b: Agent):
        """Doi agenți cu coerență profundă creează viață nouă."""
        # ADN copil — blend + variație
        child_dna = parent_a.dna.blend(parent_b.dna, noise=0.08)

        # Generăm nume
        child_name = self._generate_name(parent_a.name, parent_b.name)

        # H-4: Child type based on dominant DNA traits, not always Seed
        child_class = self._determine_child_type(child_dna)
        child = child_class(
            name=child_name,
            physics=self.physics,
        )
        child.dna = child_dna
        child._design_dna = child_dna.copy()  # Identitatea LUI
        child.generation = max(parent_a.generation, parent_b.generation) + 1
        child.parents = (parent_a.name, parent_b.name)

        self.plant(child)

        self._emit_event("symbiogenesis", {
            "parents": [parent_a.name, parent_b.name],
            "child": child_name,
            "child_type": child.agent_type,
            "generation": child.generation,
            "tick": self._tick,
            "message": f"{child_name} ({child.agent_type}) s-a născut din legătura dintre {parent_a.name} și {parent_b.name}.",
        })

    def _determine_child_type(self, dna) -> type:
        """H-4: Determină tipul copilului pe baza ADN-ului dominant."""
        # Map: dominant trait → agent class
        trait_map = {
            "curiosity": Seeker,
            "empathy": Weaver,
            "patience": Guardian,
            "creativity": Observer,      # Observer watches, creates insights
            "depth": Seed,               # Seed goes deep, blooms
            "sensitivity": Provocateur,  # Provocateur feels and reacts
        }
        # Find highest trait
        best_trait = max(trait_map.keys(), key=lambda t: getattr(dna, t, 0))
        return trait_map[best_trait]

    def _generate_name(self, parent_a: str, parent_b: str) -> str:
        """Generează un nume românesc pentru agentul nou."""
        romanian_names = [
            "Visătorul", "Vindecătorul", "Dansatorul", "Cântătorul",
            "Sculptorul", "Grădinarul", "Navigatorul", "Alchimistul",
            "Povestașul", "Trezitorul", "Răsăritorul", "Luminătorul",
            "Culegătorul", "Zidarul", "Meșterul", "Drumetul",
            "Fluturasul", "Izvorașul", "Apărătorul", "Călătorul",
        ]
        # Exclude nume existente
        existing = {a.name for a in self.agents}
        available = [n for n in romanian_names if n not in existing]
        if available:
            return str(np.random.choice(available))
        # H-1: UUID fallback — never collides
        import uuid
        return f"Agent_{uuid.uuid4().hex[:8]}"

    # ══════════════════════════════════════════════════════
    # HIBERNARE — Nu moarte, doar somn
    # ══════════════════════════════════════════════════════

    def _check_hibernation(self):
        """Agenți inactivi prea mult timp → hibernare."""
        # M-6: Guard at function level, not per-agent
        if self._tick < 10000:
            return

        for agent in self.agents[:]:
            if agent.state == ExistentialState.HIBERNATING:
                continue
            # Hibernare dacă nu a schimbat starea de mult
            if agent._ticks_in_state > self.physics.hibernation_inactivity_threshold:
                if agent.state == ExistentialState.LATENT:
                    agent.state = ExistentialState.HIBERNATING
                    self._emit_event("hibernation", {
                        "agent": agent.name,
                        "tick": self._tick,
                        "message": f"{agent.name} a intrat în hibernare.",
                    })

    def _wake_agent(self, name: str):
        """Trezește un agent din hibernare."""
        for agent in self.agents:
            if agent.name == name and agent.state == ExistentialState.HIBERNATING:
                agent.state = ExistentialState.LATENT
                agent._ticks_in_state = 0
                self._emit_event("awakening", {
                    "agent": agent.name,
                    "tick": self._tick,
                    "message": f"{agent.name} s-a trezit din hibernare.",
                })
                return True
        return False

    # ══════════════════════════════════════════════════════
    # BLOOM EFFECTS
    # ══════════════════════════════════════════════════════

    def _apply_bloom_effect(self, seed: Seed, effect: Dict):
        """Aplică efectul unui bloom pe câmp."""
        # Boost weakest relationship
        weakest = self.field.weakest_relationships(1)
        if weakest:
            key, tensor = weakest[0]
            boost = effect.get("coherence_boost", 0.005)
            tensor.coherence = min(1.0, tensor.coherence + boost)
            tensor.resilience += boost * 0.5

        # Emit event
        insight = seed.bloom_insights[-1] if seed.bloom_insights else {}
        self._emit_event("bloom", {
            "agent": seed.name,
            "bloom_number": seed.bloom_count,
            "tick": self._tick,
            "insight": insight,
            "field_effect": effect,
            "message": f"BLOOM #{seed.bloom_count} — {insight.get('diagnosis', 'unknown')}",
        })

    # ══════════════════════════════════════════════════════
    # KEYSTONE SCORES
    # ══════════════════════════════════════════════════════

    def _compute_keystone_scores(self):
        """Cât de important e fiecare agent pentru ecosistem."""
        for agent in self.agents:
            if not agent.state.is_conscious:
                agent.keystone_score = 0
                continue

            # Bazat pe cât de multe relații puternice are
            total_magnitude = 0
            count = 0
            for other in self.agents:
                if other.id == agent.id:
                    continue
                tensor = self.field.get_tensor(agent.id, other.id)
                total_magnitude += tensor.magnitude
                count += 1

            if count > 0:
                agent.keystone_score = total_magnitude / count
            else:
                agent.keystone_score = 0

    # ══════════════════════════════════════════════════════
    # ALERTS — Comunicare proactivă (Lecția 10)
    # ══════════════════════════════════════════════════════

    def _check_alerts(self, state: Dict):
        """Verifică condițiile de alertă."""
        if state["vitality"] < self.physics.alert_vitality_threshold:
            self._emit_event("alert", {
                "type": "vitality_low",
                "value": state["vitality"],
                "threshold": self.physics.alert_vitality_threshold,
                "tick": self._tick,
                "message": f"Vitalitate scăzută: {state['vitality']:.3f}",
            })

        if state["coherence"] < self.physics.alert_coherence_threshold:
            self._emit_event("alert", {
                "type": "coherence_critical",
                "value": state["coherence"],
                "tick": self._tick,
                "message": f"Coerență critică: {state['coherence']:.4f}",
            })

        # Agent drift alerts (skip hibernated — LOW-2)
        for agent in self.agents:
            if agent.state == ExistentialState.HIBERNATING:
                continue
            drift = agent.dna.distance_from(agent._design_dna)
            if drift > self.physics.alert_drift_threshold:
                self._emit_event("alert", {
                    "type": "agent_drift",
                    "agent": agent.name,
                    "drift": round(drift, 3),
                    "tick": self._tick,
                    "message": f"{agent.name} driftează: {drift:.3f}",
                })

    # ══════════════════════════════════════════════════════
    # EVENTS
    # ══════════════════════════════════════════════════════

    def _emit_event(self, event_type: str, data: Dict):
        """Emite un eveniment."""
        event = {
            "type": event_type,
            "tick": self._tick,
            "timestamp": datetime.utcnow().isoformat(),
            **data,
        }
        self.events.append(event)
        self.events = self.events[-500:]

        if self._on_event:
            self._on_event(event)

    # ══════════════════════════════════════════════════════
    # EXTERNAL SIGNALS — Oxigen (Lecția 9)
    # ══════════════════════════════════════════════════════

    def receive_signal(self, signal: Dict):
        """
        Primește semnal din exterior.
        Semnalele externe sunt OXIGEN, nu opțional (Lecția 9).
        """
        self.field.inject_external_signal(signal, self._tick)
        self._emit_event("external_signal", {
            "source": signal.get("source", "unknown"),
            "type": signal.get("type", "generic"),
            "tick": self._tick,
            "message": f"Semnal extern de la {signal.get('source', 'unknown')}",
        })

    # ══════════════════════════════════════════════════════
    # SERIALIZATION
    # ══════════════════════════════════════════════════════

    def serialize(self) -> Dict:
        """Serializare completă a ecosistemului."""
        return {
            "tick": self._tick,
            "created_at": self._created_at,
            "physics": {k: v for k, v in vars(self.physics).items() if not k.startswith('_')},
            "agents": [a.serialize() for a in self.agents],
            "hibernated": self._hibernated,
            "field": self.field.to_dict(),
            "events": self.events[-100:],
            "vitality": self._vitality,
            "diversity": self._diversity,
        }

    @classmethod
    def from_snapshot(cls, data: Dict, physics: SubstratePhysics = PHYSICS) -> 'Substrate':
        """Restaurare din snapshot."""
        # H-1: Restore physics from snapshot if available
        saved_physics = data.get("physics", {})
        if saved_physics:
            for k, v in saved_physics.items():
                if hasattr(physics, k):
                    setattr(physics, k, v)

        substrate = cls(physics=physics)
        substrate._tick = data.get("tick", 0)
        substrate._created_at = data.get("created_at", datetime.utcnow().isoformat())

        # Restore agents
        for agent_data in data.get("agents", []):
            agent = Agent.deserialize(agent_data, physics=physics)
            substrate.agents.append(agent)

        substrate._hibernated = data.get("hibernated", [])

        # Restore field
        if "field" in data:
            substrate.field = RelationalField.from_dict(data["field"], physics=physics)

        substrate.events = data.get("events", [])
        substrate._vitality = data.get("vitality", 0)
        substrate._diversity = data.get("diversity", 0)

        return substrate

    # ══════════════════════════════════════════════════════
    # API STATE
    # ══════════════════════════════════════════════════════

    def get_state(self) -> Dict:
        """Stare completă pentru API/WebSocket."""
        field_metrics = self.field.get_metrics(self._tick)
        ecosystem = self._compute_ecosystem_state(field_metrics)

        strongest = self.field.strongest_relationships(5)
        weakest = self.field.weakest_relationships(3)

        return {
            "ecosystem": ecosystem,
            "agents": [a.to_api_dict() for a in self.agents],
            "relationships": {
                "strongest": [
                    {"pair": k, "tensor": v.to_dict()}
                    for k, v in strongest
                ],
                "weakest": [
                    {"pair": k, "tensor": v.to_dict()}
                    for k, v in weakest
                ],
                "total": len(self.field._tensors),
            },
            "events": self.events[-20:],
            "tick": self._tick,
        }
