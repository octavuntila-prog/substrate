"""
SUBSTRATE v2 — Physics
Toate legile universului. Nu se negociază.
"""
from dataclasses import dataclass, field
from typing import Dict


@dataclass
class SubstratePhysics:
    """
    Constantele fizice ale ecosistemului.
    Fiecare e o lecție din v1 codificată ca lege naturală.
    """

    # ── MUTAȚIE (Lecția 1, 2, 3) ──
    # Rata de mutație e CONSTANTĂ. Nu depinde de adaptability.
    # Adaptability controlează comportament, nu genetică.
    mutation_rate: float = 0.05           # 5% per tick — constant
    mutation_magnitude: float = 0.06      # σ pentru noise
    homeostasis_strength: float = 0.08    # k — Ornstein-Uhlenbeck restoring force
    min_gene_viability: float = 0.02      # Nicio genă nu moare complet

    # ── CÂMP RELAȚIONAL (Lecția 7) ──
    coherence_decay: float = 0.02         # Coerența se dizolvă lent fără interacțiune
    tension_decay: float = 0.03           # Tensiunea se dizolvă puțin mai repede
    history_factor: float = 0.003         # Relațiile vechi câștigă profunzime
    indirect_propagation_decay: float = 0.5  # Coerența pierde 50% per hop indirect
    blend_weight_direct: float = 0.05     # Weight pentru update direct
    blend_weight_indirect: float = 0.1    # Weight bază pentru propagare indirectă
    perception_depth: int = 2             # Câte niveluri de indirecte

    # ── STĂRI EXISTENȚIALE (Lecția 5) ──
    # Fiecare stare are presiune naturală de ieșire
    state_pressure_base: Dict[str, int] = field(default_factory=lambda: {
        "latent": 500,
        "active": 300,
        "germinative": 200,
        "reflexive": 100,
        "catalytic": 150,
        "symbiotic": 800,
        "hibernating": 5000,
    })
    state_pressure_k: float = 0.01
    state_pressure_cap: float = 0.15

    # ── BLOOM (Lecția 4, 6) ──
    initial_bloom_threshold: float = 0.8
    bloom_threshold_increment: float = 0.03
    bloom_max_threshold: float = 0.95

    # ── EXPLORARE ──
    exploration_pressure: float = 0.25
    empathy_coupling: float = 0.6

    # ── PROVOCATEUR (Lecția 3) ──
    provocateur_mutation_multiplier: float = 1.15  # FIX, nu dinamic
    coherence_floor: float = 0.025  # Sub asta, Provocatorul se retrage

    # ── METABOLIC ──
    base_energy_per_tick: float = 1.0
    energy_decay: float = 0.003           # Reduced from 0.01 — less aggressive drain
    energy_regen_from_coherence: float = 0.008  # H-1 rebalanced: ACTIVE drains, REST recovers

    # ── SIMBIOGENEZĂ ──
    symbiogenesis_resonance_threshold: float = 1.0  # Acumulat, nu instant
    symbiogenesis_resonance_rate: float = 0.01
    symbiogenesis_resonance_decay: float = 0.95
    symbiogenesis_coherence_multiplier: float = 2.0  # Trebuie 2x media

    # ── POPULAȚIE ──
    max_active_agents: int = 10
    hibernation_inactivity_threshold: int = 5000  # Ticks fără tranziție → hibernare

    # ── COMUNICARE (Lecția 10) ──
    alert_vitality_threshold: float = 0.20
    alert_drift_threshold: float = 1.0
    alert_coherence_threshold: float = 0.005
    notification_cooldown: int = 300
    pulse_interval: int = 30  # Auto-pulse la fiecare 30 ticks


# Instanță globală
PHYSICS = SubstratePhysics()
