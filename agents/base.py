"""
SUBSTRATE v2 — Base Agent
Lecția 2: Rata de mutație constantă.
Lecția 5: Presiune universală de tranziție.
Lecția 8: Serializare unificată — un singur sistem.
"""
import uuid
import math
import numpy as np
from typing import Dict, List, Optional, Any
from core.dna import AgentDNA, TRAIT_NAMES
from core.states import ExistentialState, compute_state_pressure
from core.physics import SubstratePhysics, PHYSICS


class Agent:
    """
    Baza tuturor entităților din Substrate.
    
    Fiecare agent are:
    - Nucleu inviolabil: _design_dna (cine e)
    - Periferie liberă: dna (cum se manifestă acum)
    - Stare existențială cu presiune naturală de ieșire
    - Memorie
    - Semnal emis în câmp
    """

    def __init__(self, name: str, dna: AgentDNA,
                 initial_state: ExistentialState = ExistentialState.LATENT,
                 agent_type: str = "generic",
                 generation: int = 0,
                 parents: Optional[tuple] = None,
                 physics: SubstratePhysics = PHYSICS):

        self.id = str(uuid.uuid4())
        self.name = name
        self.agent_type = agent_type
        self.generation = generation
        self.parents = parents
        self.physics = physics

        # ── ADN ──
        self.dna = dna.copy()
        self._design_dna = dna.copy()  # IMMUTABLE — identitatea

        # ── STARE ──
        self.state = initial_state
        self._ticks_in_state = 0
        self._state_history: List[Dict] = []

        # ── VIAȚĂ ──
        self.age = 0
        self.vitality = 1.0
        self.keystone_score = 0.0

        # ── SEMNAL ──
        self._signal_dim = 16
        self.signal = np.random.randn(self._signal_dim) * 0.1

        # ── MEMORIE ──
        self.memories: List[Dict] = []
        self.experience_count = 0

        # ── BLOOM (relevant for Seed) ──
        self.bloom_count = 0
        self.bloom_insights: List[Dict] = []

    # ══════════════════════════════════════════════════════
    # TICK — Un singur ciclu de viață
    # ══════════════════════════════════════════════════════

    def tick(self, field_state: Dict, neighbors: list, tick: int) -> Dict:
        """
        Un tick — ordine clară, nimic ascuns.
        
        1. Percepe
        2. Consideră tranziție de stare
        3. Acționează
        4. Mutează
        5. Actualizează semnal
        6. Consumă vitality
        """
        self.age += 1
        self._ticks_in_state += 1

        # 1. Percepe
        perception = self._perceive(field_state, neighbors)

        # 2. Tranziție de stare (cu presiune universală)
        transition_pressure = compute_state_pressure(
            self.state, self._ticks_in_state,
            self.physics.state_pressure_base,
            self.physics.state_pressure_k,
            self.physics.state_pressure_cap,
        )
        # Fatigue pressure — ACTIVE agents with low vitality feel tired
        if self.state == ExistentialState.ACTIVE and self.vitality < 0.4:
            fatigue = (0.4 - self.vitality) * 0.15  # Max +0.06 at vitality=0.01
            transition_pressure = min(transition_pressure + fatigue,
                                       self.physics.state_pressure_cap * 2)
        new_state = self._consider_state_transition(perception, transition_pressure)
        state_changed = False
        if new_state != self.state:
            self._transition_to(new_state, tick)
            state_changed = True

        # 3. Acționează
        action = self._act(perception, neighbors)
        action["state_changed"] = state_changed

        # 4. Mutează (rată CONSTANTĂ — Lecția 2)
        self._maybe_mutate()

        # 5. Actualizează semnal
        self._update_signal(perception)

        # 6. Consumă vitality — BUG-5 fix, rebalanced
        energy_cost = self.state.energy_cost * self.physics.base_energy_per_tick
        self.vitality -= energy_cost * self.physics.energy_decay
        # Vitality se regenerează din coerența câmpului
        coherence_regen = field_state.get("coherence", 0) * self.physics.energy_regen_from_coherence
        self.vitality = max(0.01, min(1.0, self.vitality + coherence_regen))

        # 7. Experiență
        self.experience_count += 1

        return action

    # ══════════════════════════════════════════════════════
    # PERCEPȚIE
    # ══════════════════════════════════════════════════════

    def _perceive(self, field_state: Dict, neighbors: list) -> Dict:
        """Percepe câmpul și vecinii."""
        perception = {
            "coherence": field_state.get("coherence", 0),
            "tension": field_state.get("tension", 0),
            "flow": field_state.get("flow", 0),
            "diversity": field_state.get("diversity", 0),
            "neighbor_count": len(neighbors),
            "neighbor_states": [n.state.value for n in neighbors],
            "my_state": self.state.value,
            "my_age": self.age,
            "ticks_in_state": self._ticks_in_state,
            "vitality": self.vitality,
            "ecosystem_vitality": field_state.get("vitality", 0),  # M-2: ecosystem avg, not self
        }

        # Stagnation risk
        active_neighbors = sum(1 for n in neighbors if n.state == ExistentialState.ACTIVE)
        perception["stagnation_risk"] = 1.0 - (active_neighbors / max(len(neighbors), 1))

        # Urgency
        perception["urgency"] = max(
            perception["tension"] * 2,
            (1.0 - perception["coherence"]) * 0.5,
            perception["stagnation_risk"] * 0.3,
        )

        return perception

    # ══════════════════════════════════════════════════════
    # TRANZIȚIE DE STARE
    # ══════════════════════════════════════════════════════

    def _consider_state_transition(self, perception: Dict,
                                    transition_pressure: float) -> ExistentialState:
        """
        Decide dacă schimbă starea. Override în subclase.
        Presiunea universală se aplică MEREU.
        """
        # Presiunea universală — poate declanșa tranziție
        if np.random.random() < transition_pressure:
            return self._default_transition()

        return self.state

    def _default_transition(self) -> ExistentialState:
        """Tranziția default când presiunea acționează."""
        transitions = {
            ExistentialState.LATENT: ExistentialState.REFLEXIVE,
            ExistentialState.ACTIVE: ExistentialState.REFLEXIVE,
            ExistentialState.GERMINATIVE: ExistentialState.ACTIVE,
            ExistentialState.REFLEXIVE: ExistentialState.ACTIVE,
            ExistentialState.CATALYTIC: ExistentialState.ACTIVE,
            ExistentialState.SYMBIOTIC: ExistentialState.GERMINATIVE,
            ExistentialState.HIBERNATING: ExistentialState.LATENT,
        }
        return transitions.get(self.state, ExistentialState.ACTIVE)

    def _transition_to(self, new_state: ExistentialState, tick: int):
        """Execută tranziția de stare."""
        old_state = self.state
        self._state_history.append({
            "from": old_state.value,
            "to": new_state.value,
            "tick": tick,
            "age": self.age,
            "ticks_in_previous": self._ticks_in_state,
        })
        # Păstrează ultimele 50 de tranziții
        self._state_history = self._state_history[-50:]

        self.state = new_state
        self._ticks_in_state = 0

    # ══════════════════════════════════════════════════════
    # ACȚIUNE
    # ══════════════════════════════════════════════════════

    def _act(self, perception: Dict, neighbors: list) -> Dict:
        """Acționează pe baza percepției. Override în subclase."""
        return {
            "agent_id": self.id,
            "agent_name": self.name,
            "action": f"{self.agent_type}_default",
            "state": self.state.value,
        }

    # ══════════════════════════════════════════════════════
    # MUTAȚIE — Lecția 2: CONSTANTĂ
    # ══════════════════════════════════════════════════════

    def _maybe_mutate(self):
        """
        Mutația NU depinde de adaptability.
        Rată constantă. Homeostază built-in.
        """
        if np.random.random() < self.physics.mutation_rate:
            self.dna = self.dna.mutate(
                design=self._design_dna,
                magnitude=self._get_mutation_magnitude(),
                homeostasis_k=self.physics.homeostasis_strength,
                min_viable=self.physics.min_gene_viability,
            )

    def _get_mutation_magnitude(self) -> float:
        """Magnitudinea mutației. Override pentru Provocateur (1.15x fix)."""
        return self.physics.mutation_magnitude

    # ══════════════════════════════════════════════════════
    # SEMNAL
    # ══════════════════════════════════════════════════════

    def _update_signal(self, perception: Dict):
        """Actualizează semnalul emis pe baza ADN și percepției."""
        # Semnalul e o funcție a ADN-ului curent
        dna_vector = self.dna.as_vector()
        # Extend to signal dimension
        signal_base = np.zeros(self._signal_dim)
        signal_base[:len(dna_vector)] = dna_vector

        # Modulat de starea curentă
        state_modulator = {
            ExistentialState.ACTIVE: 1.2,
            ExistentialState.LATENT: 0.3,
            ExistentialState.GERMINATIVE: 0.8,
            ExistentialState.REFLEXIVE: 0.5,
            ExistentialState.CATALYTIC: 0.6,
            ExistentialState.SYMBIOTIC: 0.9,
            ExistentialState.HIBERNATING: 0.0,
        }
        mod = state_modulator.get(self.state, 0.5)

        # Noise
        noise = np.random.randn(self._signal_dim) * 0.05

        # Blend cu semnalul anterior (continuitate)
        self.signal = self.signal * 0.7 + (signal_base * mod + noise) * 0.3

        # Normalizare — CORR-1/2/3 fix: semnalul nu crește niciodată la infinit
        self._normalize_signal()

    def _normalize_signal(self):
        """Normalizează semnalul la magnitudine unitară. Previne explozia."""
        norm = np.linalg.norm(self.signal)
        if norm > 1.0:
            self.signal = self.signal / norm
        # NaN guard — RES-3 fix
        if np.any(np.isnan(self.signal)) or np.any(np.isinf(self.signal)):
            self.signal = np.random.randn(self._signal_dim) * 0.1

    # ══════════════════════════════════════════════════════
    # SERIALIZARE — Lecția 8: UN SINGUR SISTEM
    # ══════════════════════════════════════════════════════

    def serialize(self) -> Dict:
        """Serializare completă — TOTUL într-un singur dict."""
        return {
            "id": self.id,
            "name": self.name,
            "agent_type": self.agent_type,
            "generation": self.generation,
            "parents": self.parents,
            "dna": self.dna.to_dict(),
            "design_dna": self._design_dna.to_dict(),
            "state": self.state.value,
            "ticks_in_state": self._ticks_in_state,
            "state_history": self._state_history[-20:],
            "age": self.age,
            "vitality": self.vitality,
            "keystone_score": self.keystone_score,
            "signal": self.signal.tolist(),
            "memories": self.memories[-50:],
            "experience_count": self.experience_count,
            "bloom_count": self.bloom_count,
            "bloom_insights": self.bloom_insights[-10:],
        }

    @classmethod
    def deserialize(cls, data: Dict, physics: SubstratePhysics = PHYSICS) -> 'Agent':
        """Restaurare completă din dict."""
        # HIGH-3: Ensure registry is populated
        if not AGENT_REGISTRY:
            import agents.primordials  # noqa: F401

        # Determine correct subclass
        agent_type = data.get("agent_type", "generic")
        agent_class = AGENT_REGISTRY.get(agent_type, cls)

        dna = AgentDNA.from_dict(data["dna"])
        design_dna = AgentDNA.from_dict(data.get("design_dna", data["dna"]))

        agent = agent_class.__new__(agent_class)
        agent.id = data["id"]
        agent.name = data["name"]
        agent.agent_type = agent_type
        agent.generation = data.get("generation", 0)
        agent.parents = data.get("parents")
        agent.physics = physics
        agent.dna = dna
        agent._design_dna = design_dna
        agent.state = ExistentialState(data["state"])
        agent._ticks_in_state = data.get("ticks_in_state", 0)
        agent._state_history = data.get("state_history", [])
        agent.age = data.get("age", 0)
        agent.vitality = data.get("vitality", 1.0)
        agent.keystone_score = data.get("keystone_score", 0)
        agent._signal_dim = 16
        agent.signal = np.array(data.get("signal", np.random.randn(16) * 0.1))
        agent.memories = data.get("memories", [])
        agent.experience_count = data.get("experience_count", 0)
        agent.bloom_count = data.get("bloom_count", 0)
        agent.bloom_insights = data.get("bloom_insights", [])

        # Call type-specific restore
        if hasattr(agent, '_restore_type_state'):
            agent._restore_type_state(data)

        return agent

    def to_api_dict(self) -> Dict:
        """Dict simplificat pentru API response."""
        return {
            "id": self.id,
            "name": self.name,
            "type": self.agent_type,
            "generation": self.generation,
            "parents": self.parents,
            "state": self.state.value,
            "state_color": self.state.color,
            "age": self.age,
            "vitality": round(self.vitality, 3),
            "keystone_score": round(self.keystone_score, 3),
            "experience_count": self.experience_count,
            "ticks_in_state": self._ticks_in_state,
            "dna": self.dna.to_dict(),
            "design_dna": self._design_dna.to_dict(),
            "dna_recovery": round(self.dna.recovery_percent(self._design_dna), 1),
            "dominant_traits": self.dna.dominant_traits(3),
            "weak_traits": self.dna.weak_traits(3),
            "drift": round(self.dna.distance_from(self._design_dna), 3),
            "recent_transitions": self._state_history[-5:],
            "bloom_count": self.bloom_count,
        }


# Registry pentru deserializare
AGENT_REGISTRY: Dict[str, type] = {}


def register_agent_type(agent_type: str):
    """Decorator pentru înregistrarea tipurilor de agenți."""
    def decorator(cls):
        AGENT_REGISTRY[agent_type] = cls
        cls.agent_type_name = agent_type
        return cls
    return decorator
