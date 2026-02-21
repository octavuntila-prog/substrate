"""
SUBSTRATE v2 — Interaction Tensor
Lecția 7: Relațiile se adâncesc cu timpul.
Fix-ul de coerență din v1 e aici LEGE, nu patch.
"""
import numpy as np
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class InteractionTensor:
    """
    Tensorul care descrie relația dintre doi agenți.
    Nu aparține nici unuia — aparține RELAȚIEI.
    """
    coherence: float = 0.0          # Cât de aliniați sunt
    tension: float = 0.0            # Fricțiune creativă
    information_flow: float = 0.0   # Cât de mult schimbă informație
    complementarity: float = 0.0    # Cât de bine se completează
    creative_tension: float = 0.0   # Tensiune productivă (nu destructivă)
    resilience: float = 0.0         # Cât de rezistentă e relația la perturbări

    # ── ISTORIE (Lecția 7 — relațiile se adâncesc) ──
    interaction_count: int = 0
    first_interaction_tick: Optional[int] = None
    resonance_accumulator: float = 0.0  # Pentru simbiogeneză

    @property
    def magnitude(self) -> float:
        """Intensitatea totală a relației."""
        return float(np.sqrt(
            self.coherence ** 2 + self.tension ** 2 +
            self.information_flow ** 2 + self.complementarity ** 2
        ))

    @property
    def effective_coherence(self) -> float:
        """Coerența efectivă — include istoria relației."""
        import math
        history_bonus = 0.003 * math.log(1 + self.interaction_count / 100)
        return self.coherence + history_bonus

    @property
    def health(self) -> str:
        """Sănătatea relației."""
        ratio = self.coherence / max(self.tension, 0.001)
        if ratio > 2.0:
            return "harmonious"
        elif ratio > 1.0:
            return "balanced"
        elif ratio > 0.5:
            return "tense"
        else:
            return "conflictual"

    def blend(self, other: 'InteractionTensor', weight: float = 0.1) -> 'InteractionTensor':
        """Blendează cu alt tensor (pentru propagare indirectă)."""
        w = weight
        return InteractionTensor(
            coherence=max(0.0, self.coherence * (1 - w) + other.coherence * w),
            tension=max(0.0, self.tension * (1 - w) + other.tension * w),
            information_flow=max(0.0, self.information_flow * (1 - w) + other.information_flow * w),
            complementarity=max(0.0, self.complementarity * (1 - w) + other.complementarity * w),
            creative_tension=max(0.0, self.creative_tension * (1 - w) + other.creative_tension * w),
            resilience=max(0.0, self.resilience * (1 - w) + other.resilience * w),
            interaction_count=self.interaction_count,
            first_interaction_tick=self.first_interaction_tick,
            resonance_accumulator=self.resonance_accumulator,
        )

    def update_from_signals(self, signal_a: np.ndarray, signal_b: np.ndarray,
                            tick: int, blend_weight: float = 0.05):
        """
        Actualizează tensorul pe baza semnalelor a doi agenți.
        Aceasta e interacțiunea DIRECTĂ — doi agenți se "văd".
        """
        # RES-3: NaN guard — un NaN corup tot câmpul
        if np.any(np.isnan(signal_a)) or np.any(np.isnan(signal_b)):
            return
        if np.any(np.isinf(signal_a)) or np.any(np.isinf(signal_b)):
            return

        self.interaction_count += 1
        if self.first_interaction_tick is None:
            self.first_interaction_tick = tick

        # Cosine similarity → coerență raw
        norm_a = np.linalg.norm(signal_a)
        norm_b = np.linalg.norm(signal_b)
        if norm_a > 0 and norm_b > 0:
            cosine = float(np.dot(signal_a, signal_b) / (norm_a * norm_b))
        else:
            cosine = 0.0

        # Diferența → tensiune raw
        diff = float(np.linalg.norm(signal_a - signal_b))
        tension_raw = min(diff / 2.0, 1.0)  # Normalizat

        # Complementaritate: cât de diferit dar compatibil
        # (high when signals are orthogonal, not opposed)
        complementarity_raw = float(1.0 - abs(cosine)) * 0.5

        # Information flow: media magnitudinilor
        flow_raw = float((norm_a + norm_b) / 2.0)
        flow_raw = min(flow_raw / 2.0, 1.0)  # Normalizat

        # Creative tension: tensiune + complementaritate
        creative_raw = tension_raw * complementarity_raw

        # Resilience grows with interaction count
        import math
        resilience_raw = 0.1 * math.log(1 + self.interaction_count / 50)
        resilience_raw = min(resilience_raw, 1.0)

        # Blend — nu înlocuiește, ci acumulează gradual
        w = blend_weight
        self.coherence = self.coherence * (1 - w) + max(cosine, 0) * w
        self.tension = self.tension * (1 - w) + tension_raw * w
        self.information_flow = self.information_flow * (1 - w) + flow_raw * w
        self.complementarity = self.complementarity * (1 - w) + complementarity_raw * w
        self.creative_tension = self.creative_tension * (1 - w) + creative_raw * w
        self.resilience = self.resilience * (1 - w) + resilience_raw * w

    def decay(self, coherence_rate: float = 0.02, tension_rate: float = 0.03):
        """Decay natural — relațiile fără interacțiune se dizolvă lent."""
        self.coherence = max(0.0, self.coherence * (1 - coherence_rate))
        self.tension = max(0.0, self.tension * (1 - tension_rate))
        self.information_flow = max(0.0, self.information_flow * (1 - coherence_rate))
        self.creative_tension = max(0.0, self.creative_tension * (1 - tension_rate))  # M-11
        # M-7: Gentle structural decay — prevents permanent accumulation
        self.complementarity = max(0.0, self.complementarity * (1 - coherence_rate * 0.1))
        self.resilience = max(0.0, self.resilience * (1 - coherence_rate * 0.1))

    @staticmethod
    def propagate_indirect(tensor_ab: 'InteractionTensor',
                          tensor_bc: 'InteractionTensor',
                          decay: float = 0.5) -> 'InteractionTensor':
        """
        Calculează tensorul indirect A→B→C.
        
        LECȚIA DIN v1: NU pune coherence=0 aici.
        Coerența SE PROPAGĂ prin intermediari, slăbită cu fiecare hop.
        
        geometric_mean * decay = cât ajunge prin calea indirectă
        """
        return InteractionTensor(
            coherence=float(np.sqrt(
                max(tensor_ab.coherence * tensor_bc.coherence, 0)
            )) * decay,
            tension=float(np.sqrt(
                max(tensor_ab.tension * tensor_bc.tension, 0)
            )) * decay,
            information_flow=float(
                tensor_ab.information_flow * tensor_bc.information_flow
            ) * decay,
            complementarity=float(np.sqrt(
                max(tensor_ab.complementarity * tensor_bc.complementarity, 0)
            )) * decay,
            creative_tension=0,  # Nu se propagă indirect
            resilience=min(tensor_ab.resilience, tensor_bc.resilience) * decay,
        )

    def to_dict(self) -> dict:
        return {
            "coherence": round(self.coherence, 4),
            "tension": round(self.tension, 4),
            "information_flow": round(self.information_flow, 4),
            "complementarity": round(self.complementarity, 4),
            "creative_tension": round(self.creative_tension, 4),
            "resilience": round(self.resilience, 4),
            "magnitude": round(self.magnitude, 4),
            "effective_coherence": round(self.effective_coherence, 4),
            "health": self.health,
            "interaction_count": self.interaction_count,
            "first_interaction_tick": self.first_interaction_tick,
            "resonance_accumulator": round(self.resonance_accumulator, 4),
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'InteractionTensor':
        return cls(
            coherence=data.get("coherence", 0),
            tension=data.get("tension", 0),
            information_flow=data.get("information_flow", 0),
            complementarity=data.get("complementarity", 0),
            creative_tension=data.get("creative_tension", 0),
            resilience=data.get("resilience", 0),
            interaction_count=data.get("interaction_count", 0),
            first_interaction_tick=data.get("first_interaction_tick"),
            resonance_accumulator=data.get("resonance_accumulator", 0),
        )
