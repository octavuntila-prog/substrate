"""
SUBSTRATE v2 — DNA
Identitate genetică cu homeostază built-in.
Lecția 1: Ornstein-Uhlenbeck din tick 0.
Lecția 2: Min gene viability — nicio genă nu moare.
"""
import numpy as np
from dataclasses import dataclass, asdict
from typing import Optional, List


TRAIT_NAMES = [
    'curiosity', 'sociability', 'patience', 'adaptability',
    'depth', 'sensitivity', 'creativity', 'empathy'
]


@dataclass
class AgentDNA:
    curiosity: float = 0.5
    sociability: float = 0.5
    patience: float = 0.5
    adaptability: float = 0.5
    depth: float = 0.5
    sensitivity: float = 0.5
    creativity: float = 0.5
    empathy: float = 0.5

    def mutate(self, design: 'AgentDNA', magnitude: float = 0.06,
               homeostasis_k: float = 0.08, min_viable: float = 0.02) -> 'AgentDNA':
        """
        Ornstein-Uhlenbeck mutation. SINGURA modalitate de mutație.
        
        trait_new = trait_old + noise(σ) - k * (trait_old - design)
        
        Noise = schimbare aleatorie
        Restoring force = elasticul care trage spre identitate
        
        Rezultat: traits fluctuează ±0.15 în jurul design-ului.
        Agentul poate evolua, dar nu își pierde esența.
        """
        traits = {}
        for trait in TRAIT_NAMES:
            current = getattr(self, trait)
            design_val = getattr(design, trait)

            # Random noise
            noise = np.random.normal(0, magnitude)
            # Restoring force — proportional cu distanța de la design
            restoring = -homeostasis_k * (current - design_val)
            # Combined
            new_val = current + noise + restoring

            # Clamp + minimum viability (nicio genă nu moare)
            new_val = np.clip(new_val, min_viable, 1.0 - min_viable)
            traits[trait] = float(new_val)

        return AgentDNA(**traits)

    def blend(self, other: 'AgentDNA', noise: float = 0.05) -> 'AgentDNA':
        """Creează ADN copil din doi părinți — medie + variație."""
        traits = {}
        for trait in TRAIT_NAMES:
            avg = (getattr(self, trait) + getattr(other, trait)) / 2
            variation = np.random.normal(0, noise)
            traits[trait] = float(np.clip(avg + variation, 0.02, 0.98))
        return AgentDNA(**traits)

    def distance_from(self, other: 'AgentDNA') -> float:
        """Distanța euclidiană de la alt ADN — măsoară drift-ul."""
        return float(np.sqrt(sum(
            (getattr(self, t) - getattr(other, t)) ** 2
            for t in TRAIT_NAMES
        )))

    def recovery_percent(self, design: 'AgentDNA') -> float:
        """Cât de recuperat e ADN-ul față de design (0-100%)."""
        max_possible = np.sqrt(len(TRAIT_NAMES))  # max distance
        drift = self.distance_from(design)
        return float(max(0, (1 - drift / max_possible) * 100))

    def as_vector(self) -> np.ndarray:
        return np.array([getattr(self, t) for t in TRAIT_NAMES])

    def dominant_traits(self, top_n: int = 3) -> List[str]:
        """Trăsăturile dominante ale agentului."""
        sorted_traits = sorted(TRAIT_NAMES, key=lambda t: getattr(self, t), reverse=True)
        return sorted_traits[:top_n]

    def weak_traits(self, top_n: int = 3) -> List[str]:
        """Trăsăturile slabe ale agentului."""
        sorted_traits = sorted(TRAIT_NAMES, key=lambda t: getattr(self, t))
        return sorted_traits[:top_n]

    def copy(self) -> 'AgentDNA':
        return AgentDNA(**{t: getattr(self, t) for t in TRAIT_NAMES})

    def to_dict(self) -> dict:
        return {t: round(getattr(self, t), 4) for t in TRAIT_NAMES}

    @classmethod
    def from_dict(cls, data: dict) -> 'AgentDNA':
        return cls(**{t: data.get(t, 0.5) for t in TRAIT_NAMES})

    @classmethod
    def random(cls) -> 'AgentDNA':
        """ADN complet aleatoriu — pentru agenți emergent."""
        return cls(**{t: float(np.random.uniform(0.1, 0.9)) for t in TRAIT_NAMES})

    def __repr__(self):
        dominant = self.dominant_traits(2)
        return f"DNA({dominant[0]}={getattr(self, dominant[0]):.2f}, {dominant[1]}={getattr(self, dominant[1]):.2f}, ...)"
