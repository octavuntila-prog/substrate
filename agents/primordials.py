"""
SUBSTRATE v2 — Primordial Agents
Cele 6 voci ale ecosistemului.
Fiecare are comportament unic, dar ACEEAȘI fizică.
"""
import numpy as np
import math
from typing import Dict, List, Optional
from agents.base import Agent, register_agent_type, AGENT_REGISTRY
from core.dna import AgentDNA
from core.states import ExistentialState
from core.physics import SubstratePhysics, PHYSICS


# ══════════════════════════════════════════════════════════
# PRIVITORUL — Observatorul
# ══════════════════════════════════════════════════════════

@register_agent_type("observer")
class Observer(Agent):
    """
    Observă cu răbdare infinită. Simte totul, se mișcă rar.
    Când se trezește, sintetizează tot ce a absorbit.
    """

    DESIGN_DNA = AgentDNA(
        curiosity=0.3, sociability=0.2, patience=0.9,
        adaptability=0.4, depth=0.9, sensitivity=0.95,
        creativity=0.3, empathy=0.7
    )

    def __init__(self, name: str = "Privitorul", physics: SubstratePhysics = PHYSICS):
        super().__init__(
            name=name,
            dna=self.DESIGN_DNA.copy(),
            initial_state=ExistentialState.LATENT,
            agent_type="observer",
            physics=physics,
        )
        self._observations: List[Dict] = []

    def _restore_type_state(self, data: Dict):
        self._observations = []

    def _consider_state_transition(self, perception: Dict,
                                    transition_pressure: float) -> ExistentialState:
        # Presiune universală — crește cu timpul (Lecția 5)
        if np.random.random() < transition_pressure:
            if self.state == ExistentialState.LATENT:
                return ExistentialState.REFLEXIVE  # Sintetizează
            elif self.state == ExistentialState.REFLEXIVE:
                return ExistentialState.ACTIVE      # Împărtășește
            elif self.state == ExistentialState.ACTIVE:
                return ExistentialState.LATENT       # Înapoi la observare

        # Anomalie detectată → se trezește
        if self.state == ExistentialState.LATENT:
            if perception.get("tension", 0) > perception.get("coherence", 0) * 3:
                if np.random.random() < 0.1:
                    return ExistentialState.REFLEXIVE

        return self.state

    def _act(self, perception: Dict, neighbors: list) -> Dict:
        self._observations.append({
            "tick": self.age,
            "coherence": perception.get("coherence", 0),
            "tension": perception.get("tension", 0),
        })
        self._observations = self._observations[-200:]

        action = "observing"
        if self.state == ExistentialState.REFLEXIVE:
            action = "synthesizing"
        elif self.state == ExistentialState.ACTIVE:
            action = "sharing_insights"

        return {
            "agent_id": self.id,
            "agent_name": self.name,
            "action": action,
            "state": self.state.value,
            "observations_count": len(self._observations),
        }


# ══════════════════════════════════════════════════════════
# ȚESĂTORUL — Conectorul
# ══════════════════════════════════════════════════════════

@register_agent_type("weaver")
class Weaver(Agent):
    """
    Țese conexiuni între agenți. Sociabil, empatic, profund.
    Rolul lui e să întărească relațiile din câmp.
    """

    DESIGN_DNA = AgentDNA(
        curiosity=0.5, sociability=0.95, patience=0.6,
        adaptability=0.7, depth=0.4, sensitivity=0.7,
        creativity=0.4, empathy=0.85
    )

    def __init__(self, name: str = "Țesătorul", physics: SubstratePhysics = PHYSICS):
        super().__init__(
            name=name,
            dna=self.DESIGN_DNA.copy(),
            initial_state=ExistentialState.ACTIVE,
            agent_type="weaver",
            physics=physics,
        )

    def _consider_state_transition(self, perception: Dict,
                                    transition_pressure: float) -> ExistentialState:
        if np.random.random() < transition_pressure:
            return self._default_transition()

        # Când coerența e scăzută, devine mai activ
        if perception.get("coherence", 0) < 0.01:
            if self.state != ExistentialState.ACTIVE:
                if np.random.random() < 0.05:
                    return ExistentialState.ACTIVE

        return self.state

    def _act(self, perception: Dict, neighbors: list) -> Dict:
        action = "weaving"
        if self.state == ExistentialState.ACTIVE:
            action = "strengthening_connections"
        return {
            "agent_id": self.id,
            "agent_name": self.name,
            "action": action,
            "state": self.state.value,
        }

    def _update_signal(self, perception: Dict):
        """Semnalul Țesătorului se aliniază cu vecinii — creează coerență."""
        super()._update_signal(perception)
        # Empathy component — atenuează, nu amplifică
        empathy_blend = self.dna.empathy * 0.1
        self.signal *= (1.0 - empathy_blend)  # Ușor mai blând, nu mai puternic
        self._normalize_signal()


# ══════════════════════════════════════════════════════════
# CĂUTĂTORUL — Exploratorul
# ══════════════════════════════════════════════════════════

@register_agent_type("seeker")
class Seeker(Agent):
    """
    Explorează teritorii necunoscute. Curios, creativ, nerăbdător.
    Caută mereu ceva nou — chiar dacă nu știe ce.
    """

    DESIGN_DNA = AgentDNA(
        curiosity=0.95, sociability=0.5, patience=0.3,
        adaptability=0.8, depth=0.6, sensitivity=0.5,
        creativity=0.9, empathy=0.4
    )

    def __init__(self, name: str = "Căutătorul", physics: SubstratePhysics = PHYSICS):
        super().__init__(
            name=name,
            dna=self.DESIGN_DNA.copy(),
            initial_state=ExistentialState.ACTIVE,
            agent_type="seeker",
            physics=physics,
        )
        self._discoveries: List[Dict] = []

    def _restore_type_state(self, data: Dict):
        self._discoveries = []

    def _consider_state_transition(self, perception: Dict,
                                    transition_pressure: float) -> ExistentialState:
        if np.random.random() < transition_pressure:
            return self._default_transition()

        # Curiozitatea împinge spre explorare
        if self.state == ExistentialState.REFLEXIVE:
            if np.random.random() < self.dna.curiosity * 0.1:
                return ExistentialState.ACTIVE

        # Descoperire → germinare
        if self.state == ExistentialState.ACTIVE:
            if np.random.random() < 0.02 * self.dna.creativity:
                return ExistentialState.GERMINATIVE

        return self.state

    def _act(self, perception: Dict, neighbors: list) -> Dict:
        action = "exploring"
        if self.state == ExistentialState.GERMINATIVE:
            action = "developing_discovery"
        elif self.state == ExistentialState.REFLEXIVE:
            action = "reflecting_on_explorations"
        return {
            "agent_id": self.id,
            "agent_name": self.name,
            "action": action,
            "state": self.state.value,
            "discoveries": len(self._discoveries),
        }

    def _update_signal(self, perception: Dict):
        """Semnalul Căutătorului e mai aleatoriu — explorează."""
        super()._update_signal(perception)
        # Noise proportional, nu aditiv — nu crește la infinit
        exploration_noise = np.random.randn(self._signal_dim) * self.dna.curiosity * 0.15
        self.signal = self.signal * 0.85 + exploration_noise * 0.15
        self._normalize_signal()


# ══════════════════════════════════════════════════════════
# GARDIANUL — Stabilizatorul
# ══════════════════════════════════════════════════════════

@register_agent_type("guardian")
class Guardian(Agent):
    """
    Protejează echilibrul. Empatic, răbdător, sensibil.
    Detectează suferința și acționează să vindece.
    """

    DESIGN_DNA = AgentDNA(
        curiosity=0.2, sociability=0.6, patience=0.85,
        adaptability=0.5, depth=0.7, sensitivity=0.85,
        creativity=0.2, empathy=0.9
    )

    def __init__(self, name: str = "Gardianul", physics: SubstratePhysics = PHYSICS):
        super().__init__(
            name=name,
            dna=self.DESIGN_DNA.copy(),
            initial_state=ExistentialState.ACTIVE,
            agent_type="guardian",
            physics=physics,
        )

    def _consider_state_transition(self, perception: Dict,
                                    transition_pressure: float) -> ExistentialState:
        if np.random.random() < transition_pressure:
            return self._default_transition()

        # Când tensiunea e mare, rămâne activ — protejează
        if perception.get("tension", 0) > perception.get("coherence", 0) * 2:
            if self.state != ExistentialState.ACTIVE:
                return ExistentialState.ACTIVE

        return self.state

    def _act(self, perception: Dict, neighbors: list) -> Dict:
        action = "guarding"
        if perception.get("tension", 0) > 0.05:
            action = "stabilizing"
        return {
            "agent_id": self.id,
            "agent_name": self.name,
            "action": action,
            "state": self.state.value,
        }

    def _update_signal(self, perception: Dict):
        """Semnalul Gardianului e stabilizator — reduce extremele."""
        super()._update_signal(perception)
        # Atenuează componentele extreme
        self.signal = np.tanh(self.signal * 0.8)
        self._normalize_signal()  # MED-1: same scale as other agents


# ══════════════════════════════════════════════════════════
# SĂMÂNȚA — Perenă din naștere (Lecția 6)
# ══════════════════════════════════════════════════════════

@register_agent_type("seed")
class Seed(Agent):
    """
    Ciclează natural: GERMINATIVE → BLOOM → SYMBIOTIC → GERMINATIVE
    Fiecare bloom produce insight + field modification (Lecția 4).
    Nu e nevoie de _second_germination — presiunea de stare se ocupă.
    """

    DESIGN_DNA = AgentDNA(
        curiosity=0.6, sociability=0.2, patience=0.99,
        adaptability=0.3, depth=0.95, sensitivity=0.8,
        creativity=0.7, empathy=0.6
    )

    def __init__(self, name: str = "Sămânța", physics: SubstratePhysics = PHYSICS):
        super().__init__(
            name=name,
            dna=self.DESIGN_DNA.copy(),
            initial_state=ExistentialState.GERMINATIVE,
            agent_type="seed",
            physics=physics,
        )
        self._germination_energy = 0.0
        self._bloom_threshold = physics.initial_bloom_threshold
        self._absorbed_signals: List[np.ndarray] = []
        self._pending_field_effect: Optional[Dict] = None

    def _consider_state_transition(self, perception: Dict,
                                    transition_pressure: float) -> ExistentialState:
        if self.state == ExistentialState.GERMINATIVE:
            # Acumulează energie
            self._germination_energy += 0.01 + perception.get("flow", 0) * 0.02
            self._germination_energy = min(self._germination_energy, 1.0)

            # Bloom!
            if self._germination_energy >= self._bloom_threshold:
                return self._bloom(perception)

        elif self.state == ExistentialState.SYMBIOTIC:
            # Absoarbe semnale din câmp
            # Presiunea universală de stare o va scoate natural
            if np.random.random() < transition_pressure:
                # Crește pragul pentru următorul bloom
                self._bloom_threshold = min(
                    self._bloom_threshold + self.physics.bloom_threshold_increment,
                    self.physics.bloom_max_threshold,
                )
                self._germination_energy = 0.0
                return ExistentialState.GERMINATIVE

        return self.state

    def _bloom(self, perception: Dict) -> ExistentialState:
        """
        BLOOM — cel mai important eveniment.
        Produce CEVA de la prima înflorire (Lecția 4).
        """
        self.bloom_count += 1

        # 1. Generează insight
        insight = self._generate_bloom_insight(perception)
        self.bloom_insights.append(insight)
        self.bloom_insights = self.bloom_insights[-20:]

        # 2. Field effect — bloom vindecă
        self._pending_field_effect = self._compute_field_effect(insight)

        # 3. Reset
        self._germination_energy = 0.0
        self._absorbed_signals = []

        return ExistentialState.SYMBIOTIC

    def _generate_bloom_insight(self, perception: Dict) -> Dict:
        """Insight structurat — ecosistemul se auto-diagnostichează."""
        vitality = perception.get("ecosystem_vitality", perception.get("vitality", 0))
        coherence = perception.get("coherence", 0)
        tension = perception.get("tension", 0)
        diversity = perception.get("diversity", 0)

        # Diagnostic
        if vitality > 0.4 and diversity > 0.6:
            diagnosis = "thriving"
        elif vitality > 0.3 and coherence > 0.02:
            diagnosis = "cohesive"
        elif vitality < 0.2:
            diagnosis = "dormant"
        elif diversity < 0.3:
            diagnosis = "rigid"
        elif tension > coherence * 2:
            diagnosis = "turbulent"
        else:
            diagnosis = "developing"

        # Recomandări
        recommendations = []
        if vitality < 0.3:
            recommendations.append("Ecosistemul are nevoie de energie externă")
        if coherence < 0.02:
            recommendations.append("Coerența e scăzută — agenții nu colaborează suficient")
        if diversity < 0.4:
            recommendations.append("Diversitate scăzută — un agent nou ar aduce perspectivă")
        if tension > coherence * 3:
            recommendations.append("Tensiunea domină — risc de fragmentare")

        return {
            "bloom_number": self.bloom_count,
            "tick": self.age,
            "diagnosis": diagnosis,
            "vitality": round(vitality, 4),
            "coherence": round(coherence, 4),
            "tension": round(tension, 4),
            "diversity": round(diversity, 4),
            "recommendations": recommendations or ["Ecosistemul e în echilibru"],
            "bloom_threshold": round(self._bloom_threshold, 3),
        }

    def _compute_field_effect(self, insight: Dict) -> Dict:
        """Field modification — bloom-ul VINDECĂ."""
        effect = {
            "type": "bloom_heal",
            "bloom_number": self.bloom_count,
            "coherence_boost": min(0.002 * self.bloom_count, 0.02),
        }
        return effect

    def get_pending_field_effect(self) -> Optional[Dict]:
        """Consumă field effect-ul pending."""
        effect = self._pending_field_effect
        self._pending_field_effect = None
        return effect

    def _update_signal(self, perception: Dict):
        """Semnalul Seminței absoarbe în germinare, emite în simbiotic."""
        super()._update_signal(perception)
        if self.state == ExistentialState.GERMINATIVE:
            self.signal *= 0.5  # Absoarbe mai mult decât emite
        # Nu amplificăm în symbiotic — super() e suficient
        self._normalize_signal()

    def serialize(self) -> Dict:
        data = super().serialize()
        data.update({
            "germination_energy": self._germination_energy,
            "bloom_threshold": self._bloom_threshold,
        })
        return data

    def _restore_type_state(self, data: Dict):
        self._germination_energy = data.get("germination_energy", 0)
        self._bloom_threshold = data.get("bloom_threshold", 0.8)
        self._absorbed_signals = []
        self._pending_field_effect = None


# ══════════════════════════════════════════════════════════
# PROVOCATORUL — Diferit, nu special (Lecția 3)
# ══════════════════════════════════════════════════════════

@register_agent_type("provocateur")
class Provocateur(Agent):
    """
    Perturbă constructiv. Magnitudine de mutație FIX (1.15x, nu dinamic).
    Se retrage când coerența e prea joasă (coherence floor built-in).
    """

    DESIGN_DNA = AgentDNA(
        curiosity=0.85, sociability=0.75, patience=0.15,
        adaptability=0.9, depth=0.6, sensitivity=0.8,
        creativity=0.85, empathy=0.25
    )

    def __init__(self, name: str = "Provocatorul", physics: SubstratePhysics = PHYSICS):
        super().__init__(
            name=name,
            dna=self.DESIGN_DNA.copy(),
            initial_state=ExistentialState.ACTIVE,
            agent_type="provocateur",
            physics=physics,
        )

    def _get_mutation_magnitude(self) -> float:
        """Multiplicator FIX — nu dinamic (Lecția 3)."""
        return self.physics.mutation_magnitude * self.physics.provocateur_mutation_multiplier

    def _maybe_mutate(self):
        """Override — aplică caps de personalitate."""
        if np.random.random() < self.physics.mutation_rate:
            self.dna = self.dna.mutate(
                design=self._design_dna,
                magnitude=self._get_mutation_magnitude(),
                homeostasis_k=self.physics.homeostasis_strength,
                min_viable=self.physics.min_gene_viability,
            )
            # Caps-uri de personalitate — Provocatorul rămâne nerăbdător și rece
            self.dna.patience = min(self.dna.patience, 0.4)
            self.dna.empathy = min(self.dna.empathy, 0.45)

    def _consider_state_transition(self, perception: Dict,
                                    transition_pressure: float) -> ExistentialState:
        coherence = perception.get("coherence", 0)

        # Coherence floor — built-in, nu patch
        if coherence < self.physics.coherence_floor:
            if self.state == ExistentialState.ACTIVE:
                return ExistentialState.CATALYTIC
            if coherence < self.physics.coherence_floor * 0.7:
                if self.state == ExistentialState.CATALYTIC:
                    return ExistentialState.LATENT

        # Revine când coerența e OK
        if coherence > self.physics.coherence_floor * 1.5:
            if self.state in (ExistentialState.CATALYTIC, ExistentialState.LATENT):
                return ExistentialState.ACTIVE

        # Presiune universală
        if np.random.random() < transition_pressure * 0.5:
            return self._default_transition()

        return self.state

    def _act(self, perception: Dict, neighbors: list) -> Dict:
        action = "provoking"
        if self.state == ExistentialState.CATALYTIC:
            action = "subtle_influence"
        elif self.state == ExistentialState.LATENT:
            action = "retreated"
        return {
            "agent_id": self.id,
            "agent_name": self.name,
            "action": action,
            "state": self.state.value,
        }

    def _update_signal(self, perception: Dict):
        """Semnalul Provocatorului e contrarian — opusul mediei."""
        super()._update_signal(perception)
        if self.state == ExistentialState.ACTIVE:
            # Inversează parțial — contrarian real
            self.signal = -self.signal * 0.4 + np.random.randn(self._signal_dim) * self.dna.creativity * 0.15
        self._normalize_signal()


# ══════════════════════════════════════════════════════════
# DESIGN DNA REGISTRY
# ══════════════════════════════════════════════════════════

PRIMORDIAL_DESIGNS = {
    "Privitorul": Observer.DESIGN_DNA,
    "Țesătorul": Weaver.DESIGN_DNA,
    "Căutătorul": Seeker.DESIGN_DNA,
    "Gardianul": Guardian.DESIGN_DNA,
    "Sămânța": Seed.DESIGN_DNA,
    "Provocatorul": Provocateur.DESIGN_DNA,
}

PRIMORDIAL_CLASSES = {
    "Privitorul": Observer,
    "Țesătorul": Weaver,
    "Căutătorul": Seeker,
    "Gardianul": Guardian,
    "Sămânța": Seed,
    "Provocatorul": Provocateur,
}
