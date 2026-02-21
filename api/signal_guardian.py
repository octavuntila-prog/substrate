"""
SUBSTRATE v2 — Signal Guardian
Protejează ecosistemul de semnale malițioase.

Verificări:
- Intensity cap (max 0.8 from external sources)
- Frequency cap (max 5 signals per source per minute)
- Pattern detection (repeated identical signals = spam)
- Type whitelist (reject unknown signal types)
"""
import time
from collections import defaultdict
from typing import Dict, Optional, Tuple


class SignalGuardian:
    """Gardianul semnalelor externe. Protejează câmpul relațional."""

    # Tipuri de semnale permise
    ALLOWED_TYPES = {
        # From ecosystem bridge
        "wisdom", "resonance", "stability", "creative_tension",
        "disruption", "exploration", "bloom_echo",
        # From platform bridge
        "pipeline_complete", "discovery", "scan_result",
        "platform_heartbeat",
        # From human intervention
        "idea_injection", "calm", "provoke", "boost",
        # Generic
        "heartbeat", "external", "signal",
    }

    # Intensity limits per source type
    MAX_INTENSITY = {
        "human": 1.0,       # Human interventions: full range
        "ecosystem": 0.8,   # Bridge signals: capped
        "platform": 0.8,    # Platform signals: capped
        "external": 0.5,    # Unknown external: strict
        "default": 0.5,
    }

    def __init__(
        self,
        max_per_source_per_minute: int = 5,
        max_total_per_minute: int = 30,
        spam_threshold: int = 3,  # Same signal 3x = spam
    ):
        self.max_per_source = max_per_source_per_minute
        self.max_total = max_total_per_minute
        self.spam_threshold = spam_threshold

        # Tracking
        self._source_history: Dict[str, list] = defaultdict(list)  # source -> [timestamps]
        self._total_history: list = []
        self._content_history: Dict[str, list] = defaultdict(list)  # content_hash -> [timestamps]
        self._rejected_count: int = 0
        self._accepted_count: int = 0

    def validate(self, signal: Dict) -> Tuple[bool, Optional[str]]:
        """
        Validează un semnal extern.
        Returns: (allowed: bool, reason: Optional[str])
        """
        now = time.time()
        signal_type = signal.get("type", "")
        source = signal.get("source", "external")
        intensity = signal.get("intensity", 0.5)

        # 1. Type whitelist
        if signal_type and signal_type not in self.ALLOWED_TYPES:
            self._rejected_count += 1
            return False, f"Unknown signal type: {signal_type}"

        # 2. Intensity cap
        max_intensity = self.MAX_INTENSITY.get(source, self.MAX_INTENSITY["default"])
        if intensity > max_intensity:
            signal["intensity"] = max_intensity  # Clamp, don't reject
            signal["_clamped"] = True

        # 3. Source frequency
        self._cleanup(self._source_history[source], now)
        if len(self._source_history[source]) >= self.max_per_source:
            self._rejected_count += 1
            return False, f"Source '{source}' rate limit exceeded ({self.max_per_source}/min)"

        # 4. Total frequency
        self._cleanup(self._total_history, now)
        if len(self._total_history) >= self.max_total:
            self._rejected_count += 1
            return False, "Total signal rate limit exceeded"

        # 5. Spam detection (repeated content)
        content_key = f"{signal_type}:{source}:{signal.get('content', '')[:50]}"
        self._cleanup(self._content_history[content_key], now)
        if len(self._content_history[content_key]) >= self.spam_threshold:
            self._rejected_count += 1
            return False, "Duplicate signal detected (spam)"

        # Record
        self._source_history[source].append(now)
        self._total_history.append(now)
        self._content_history[content_key].append(now)
        self._accepted_count += 1

        return True, None

    def _cleanup(self, timestamps: list, now: float):
        """Remove entries older than 60 seconds."""
        cutoff = now - 60
        timestamps[:] = [t for t in timestamps if t > cutoff]

    def get_stats(self) -> Dict:
        """Statistici pentru monitoring."""
        return {
            "accepted": self._accepted_count,
            "rejected": self._rejected_count,
            "rejection_rate": (
                self._rejected_count / max(1, self._accepted_count + self._rejected_count)
            ),
        }
