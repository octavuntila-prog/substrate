"""
SUBSTRATE v2 — Existential States
Lecția 5: Fiecare stare are presiune naturală de ieșire.
Nimeni nu rămâne blocat pentru totdeauna.
"""
import math
from enum import Enum
from typing import Dict


class ExistentialState(Enum):
    LATENT = "latent"               # Observă, absoarbe, nu acționează
    ACTIVE = "active"               # Acționează, emite semnale, interacționează
    GERMINATIVE = "germinative"     # Dezvoltă ceva intern, acumulează
    REFLEXIVE = "reflexive"         # Sintetizează experiențele, gândește
    CATALYTIC = "catalytic"         # Influență subtilă, nu directă
    SYMBIOTIC = "symbiotic"         # Conectat profund, schimb continuu
    HIBERNATING = "hibernating"     # Doarme — zero compute, existență minimală

    @property
    def color(self) -> str:
        colors = {
            "latent": "#4A90D9",       # Albastru calm
            "active": "#2ECC71",       # Verde viu
            "germinative": "#F39C12",  # Auriu
            "reflexive": "#E8D44D",    # Galben gânditor
            "catalytic": "#1ABC9C",    # Cyan subtil
            "symbiotic": "#E74C3C",    # Roșu cald
            "hibernating": "#7F8C8D",  # Gri
        }
        return colors.get(self.value, "#FFFFFF")

    @property
    def energy_cost(self) -> float:
        """Cât consumă fiecare stare."""
        costs = {
            "latent": 0.1,
            "active": 1.0,
            "germinative": 0.6,
            "reflexive": 0.4,
            "catalytic": 0.3,
            "symbiotic": 0.5,
            "hibernating": 0.0,
        }
        return costs.get(self.value, 0.5)

    @property
    def is_conscious(self) -> bool:
        """Stări care participă activ la ecosistem."""
        return self not in (ExistentialState.HIBERNATING,)


def compute_state_pressure(state: ExistentialState, ticks_in_state: int,
                           base_periods: Dict[str, int],
                           k: float = 0.01, cap: float = 0.15) -> float:
    """
    Presiunea universală de a ieși din starea curentă.
    Crește logaritmic cu timpul petrecut.
    
    Nu e o limită dură — e un impuls crescător.
    Un scriitor care citește ani de zile și în cele din urmă TREBUIE să scrie.
    """
    base = base_periods.get(state.value, 300)
    pressure = k * math.log(1 + ticks_in_state / base)
    return min(pressure, cap)
