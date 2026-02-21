"""
SUBSTRATE v2 — Relational Field
Spațiul în care relațiile există.
Lecția 7: Coerența se propagă REAL prin intermediari.
"""
import numpy as np
import math
from typing import Dict, List, Tuple, Optional
from field.tensor import InteractionTensor
from core.physics import SubstratePhysics, PHYSICS


class RelationalField:
    """
    Câmpul relațional — spațiul dintre agenți.
    
    Nu aparține nimănui. E contextul în care relațiile se nasc,
    cresc, se adâncesc sau se dizolvă.
    """

    def __init__(self, physics: SubstratePhysics = PHYSICS):
        self.physics = physics
        self._tensors: Dict[str, InteractionTensor] = {}
        self._external_signals: List[Dict] = []
        self._field_metrics_cache: Optional[Dict] = None
        self._cache_tick: int = -1

    def _key(self, id_a: str, id_b: str) -> str:
        """Cheia canonică pentru o pereche — ordinea nu contează."""
        return ":".join(sorted([id_a, id_b]))

    def get_tensor(self, id_a: str, id_b: str) -> InteractionTensor:
        """Obține tensorul dintre doi agenți. Creează dacă nu există."""
        key = self._key(id_a, id_b)
        if key not in self._tensors:
            self._tensors[key] = InteractionTensor()
        return self._tensors[key]

    def update(self, agents: list, tick: int):
        """
        Actualizează întregul câmp la un tick.
        
        Ordinea contează:
        1. Prune stale tensors (HIGH-1: tensori orfani)
        2. Interacțiuni directe (agenții se "văd")
        3. Propagare indirectă (coerența călătorește prin intermediari)
        4. Consume external signals (CRIT-1 fix: bridges no longer a black hole)
        5. Decay natural
        6. Recalculare metrici
        """
        active_agents = [a for a in agents if a.state.is_conscious]
        active_ids = {a.id for a in active_agents}

        # 1. Prune tensors for non-active agents (HIGH-1 fix)
        self._prune_stale_tensors(active_ids)

        # 2. Interacțiuni directe
        for i, a in enumerate(active_agents):
            for b in active_agents[i + 1:]:
                self._update_pair(a, b, tick)

        # 3. Propagare indirectă — CU COERENȚĂ REALĂ
        self._propagate_indirect(active_agents)

        # 4. Consume external signals — CRIT-1 fix
        self._consume_external_signals(tick)

        # 5. Decay
        for tensor in self._tensors.values():
            tensor.decay(
                coherence_rate=self.physics.coherence_decay,
                tension_rate=self.physics.tension_decay,
            )

        # 6. Invalidate cache
        self._cache_tick = -1

    def _consume_external_signals(self, tick: int):
        """CRIT-1 fix: Apply pending external signals to the field.
        
        External signals from bridges modulate existing tensors:
        - Coherent signals (from healthy source) boost field coherence
        - Tense signals boost creative tension
        - Intensity controls magnitude of effect
        
        Effect is distributed across ALL active tensors — external signals
        are ecosystem-level, not pair-specific.
        """
        if not self._external_signals or not self._tensors:
            return

        # Process all pending signals
        for signal in self._external_signals:
            intensity = signal.get("intensity", 0.1)
            sig_type = signal.get("type", "")
            meta = signal.get("metadata", {})
            source_coherence = meta.get("source_coherence", 0)
            source_vitality = meta.get("source_vitality", 0)

            # Scale effect: external influence is gentle (max ~0.002 per signal)
            base_effect = intensity * 0.005

            # Determine what kind of modulation this signal produces
            coherence_mod = 0
            tension_mod = 0

            if sig_type in ("wisdom", "resonance", "stability"):
                # Healthy source → boost coherence, reduce tension
                coherence_mod = base_effect * source_coherence
                tension_mod = -base_effect * 0.3
            elif sig_type in ("creative_tension", "disruption", "exploration"):
                # Energetic source → boost creative tension
                tension_mod = base_effect * 0.5
                coherence_mod = base_effect * 0.1
            elif sig_type in ("pipeline_complete", "discovery", "scan_result"):
                # Platform signal → slight coherence + creative tension
                coherence_mod = base_effect * 0.3
                tension_mod = base_effect * 0.2
            else:
                # Generic signal — mild coherence boost
                coherence_mod = base_effect * 0.2

            # Apply to all active tensors
            for tensor in self._tensors.values():
                if coherence_mod != 0:
                    tensor.coherence = max(0.0, min(1.0, 
                        tensor.coherence + coherence_mod))
                if tension_mod != 0:
                    tensor.tension = max(0.0, min(1.0,
                        tensor.tension + tension_mod))
                if tension_mod > 0:
                    tensor.creative_tension = max(0.0, min(1.0,
                        tensor.creative_tension + tension_mod * 0.5))

        # Clear consumed signals
        self._external_signals.clear()

    def _prune_stale_tensors(self, active_ids: set):
        """HIGH-1: Remove tensors involving non-active agents from metrics.
        Don't delete (preserve history) — exclude from calculations."""
        stale_keys = []
        for key in self._tensors:
            parts = key.split(":")
            if len(parts) == 2 and (parts[0] not in active_ids or parts[1] not in active_ids):
                stale_keys.append(key)
        for key in stale_keys:
            del self._tensors[key]

    def _update_pair(self, agent_a, agent_b, tick: int):
        """Actualizează relația directă dintre doi agenți."""
        key = self._key(agent_a.id, agent_b.id)
        if key not in self._tensors:
            self._tensors[key] = InteractionTensor()

        tensor = self._tensors[key]
        tensor.update_from_signals(
            signal_a=agent_a.signal,
            signal_b=agent_b.signal,
            tick=tick,
            blend_weight=self.physics.blend_weight_direct,
        )

    def _propagate_indirect(self, agents: list):
        """
        Propagare indirectă: A↔B + B↔C → influență pe A↔C.
        
        HIGH-2 fix: Snapshot tensors before propagation so level 2
        reads pre-level-1 values, preventing coherence inflation.
        """
        agent_ids = [a.id for a in agents]
        depth = self.physics.perception_depth

        for level in range(1, depth + 1):
            weight = self.physics.blend_weight_indirect / (level + 1)

            # HIGH-2: Snapshot for this level — read from snapshot, write to live
            tensor_snapshot = {k: InteractionTensor(
                coherence=v.coherence,
                tension=v.tension,
                information_flow=v.information_flow,
                complementarity=v.complementarity,
                creative_tension=v.creative_tension,
                resilience=v.resilience,
            ) for k, v in self._tensors.items()}

            for i, id_a in enumerate(agent_ids):
                for id_c in agent_ids[i + 1:]:
                    key_ac = self._key(id_a, id_c)

                    indirect_sum = None

                    for id_b in agent_ids:
                        if id_b == id_a or id_b == id_c:
                            continue

                        key_ab = self._key(id_a, id_b)
                        key_bc = self._key(id_b, id_c)

                        # Read from SNAPSHOT, not live tensors
                        tensor_ab = tensor_snapshot.get(key_ab)
                        tensor_bc = tensor_snapshot.get(key_bc)

                        if tensor_ab is None or tensor_bc is None:
                            continue

                        indirect = InteractionTensor.propagate_indirect(
                            tensor_ab, tensor_bc,
                            decay=self.physics.indirect_propagation_decay,
                        )

                        if indirect_sum is None:
                            indirect_sum = indirect
                        else:
                            indirect_sum = indirect_sum.blend(indirect, weight=0.5)

                    if indirect_sum is not None:
                        if key_ac in self._tensors:
                            self._tensors[key_ac] = self._tensors[key_ac].blend(
                                indirect_sum, weight=weight
                            )
                        elif indirect_sum.magnitude > 0.01:
                            # H-7: Create new tensor from indirect discovery
                            self._tensors[key_ac] = indirect_sum

    def inject_external_signal(self, signal: Dict, tick: int):
        """Primește un semnal din exterior — platformă, webhook, etc."""
        signal = {**signal, "tick": tick, "type": signal.get("type", "external")}
        self._external_signals.append(signal)
        # Păstrează ultimele 100
        self._external_signals = self._external_signals[-100:]

    def check_symbiogenesis(self, agents: list, tick: int) -> Optional[Tuple]:
        """
        Verifică dacă doi agenți au acumulat suficientă rezonanță
        pentru simbiogeneză (naștere de agent nou).
        
        Nu e prag fix — e acumulare de rezonanță.
        """
        active_agents = [a for a in agents if a.state.is_conscious]
        avg_coherence = self.average_coherence()

        for i, a in enumerate(active_agents):
            for b in active_agents[i + 1:]:
                key = self._key(a.id, b.id)
                tensor = self._tensors.get(key)
                if tensor is None:
                    continue

                # Rezonanță crește dacă coerența e peste 2x media
                if tensor.effective_coherence > avg_coherence * self.physics.symbiogenesis_coherence_multiplier:
                    tensor.resonance_accumulator += self.physics.symbiogenesis_resonance_rate
                else:
                    tensor.resonance_accumulator *= self.physics.symbiogenesis_resonance_decay

                # Naștere!
                if tensor.resonance_accumulator >= self.physics.symbiogenesis_resonance_threshold:
                    tensor.resonance_accumulator = 0
                    return (a, b, tensor)

        return None

    # ── METRICI ──

    def average_coherence(self) -> float:
        if not self._tensors:
            return 0
        vals = [t.coherence for t in self._tensors.values()]
        return sum(vals) / len(vals) if vals else 0

    def average_tension(self) -> float:
        if not self._tensors:
            return 0
        vals = [t.tension for t in self._tensors.values()]
        return sum(vals) / len(vals) if vals else 0

    def total_flow(self) -> float:
        return sum(t.information_flow for t in self._tensors.values())

    def get_metrics(self, tick: int) -> Dict:
        """Metrici agregate ale câmpului."""
        if self._cache_tick == tick:
            return self._field_metrics_cache

        tensors = list(self._tensors.values())
        n = len(tensors)
        if n == 0:
            return {"coherence": 0, "tension": 0, "flow": 0,
                    "diversity": 0, "homeostasis": 0}

        coherences = [t.coherence for t in tensors]
        tensions = [t.tension for t in tensors]
        flows = [t.information_flow for t in tensors]

        avg_coh = sum(coherences) / n
        avg_ten = sum(tensions) / n
        avg_flow = sum(flows) / n

        # Diversitate — std deviation a coerențelor
        if n > 1:
            coh_std = float(np.std(coherences))
        else:
            coh_std = 0

        # Homeostasis deviation — cât de departe de echilibru
        homeostasis = abs(avg_coh - avg_ten)

        metrics = {
            "coherence": round(avg_coh, 4),
            "tension": round(avg_ten, 4),
            "flow": round(avg_flow, 4),
            "diversity": round(coh_std, 4),
            "homeostasis": round(homeostasis, 4),
            "total_relationships": n,
            "external_signals_count": len(self._external_signals),
        }

        self._field_metrics_cache = metrics
        self._cache_tick = tick
        return metrics

    def strongest_relationships(self, top_n: int = 5) -> List[Tuple[str, InteractionTensor]]:
        """Top N relații după magnitudine."""
        sorted_pairs = sorted(
            self._tensors.items(),
            key=lambda x: x[1].magnitude,
            reverse=True
        )
        return sorted_pairs[:top_n]

    def weakest_relationships(self, top_n: int = 3) -> List[Tuple[str, InteractionTensor]]:
        """Bottom N relații."""
        sorted_pairs = sorted(
            self._tensors.items(),
            key=lambda x: x[1].magnitude,
        )
        return sorted_pairs[:top_n]

    def to_dict(self) -> dict:
        return {
            "tensors": {k: v.to_dict() for k, v in self._tensors.items()},
            "external_signals": self._external_signals[-10:],
        }

    @classmethod
    def from_dict(cls, data: dict, physics: SubstratePhysics = PHYSICS) -> 'RelationalField':
        field = cls(physics=physics)
        for k, v in data.get("tensors", {}).items():
            field._tensors[k] = InteractionTensor.from_dict(v)
        field._external_signals = data.get("external_signals", [])
        return field
