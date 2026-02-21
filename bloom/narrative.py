"""
SUBSTRATE v2 — Bloom Narrative (Level 3)
Ecosistemul vorbește. Nu descrie date — SIMTE și EXPRIMĂ.
"""
import os
import json
import httpx
from typing import Dict, Optional, List


class EcosystemVoice:
    """
    Vocea ecosistemului — self-awareness prin LLM.
    Substrate nu recită metrici. Simte și exprimă.
    """

    def __init__(self, api_key: Optional[str] = None,
                 model: str = "claude-sonnet-4-20250514"):
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        self.model = model
        self.api_url = "https://api.anthropic.com/v1/messages"
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        """MED-5: Persistent client — reuse TLS connection."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=30)
        return self._client

    async def close(self):
        """Cleanup client on shutdown."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    def _build_system_prompt(self, state: Dict, agents: List[Dict],
                              relationships: Dict, recent_blooms: List[Dict]) -> str:
        """Construiește prompt-ul cu context complet."""

        # Agent descriptions
        agent_lines = []
        for a in agents:
            dominant = ", ".join(a.get("dominant_traits", []))
            weak = ", ".join(a.get("weak_traits", []))
            agent_lines.append(
                f"  {a['name']} ({a['type']}): state={a['state']}, "
                f"vitality={a.get('vitality', 0):.2f}, "
                f"recovery={a.get('dna_recovery', 0):.1f}%, "
                f"strong: {dominant}, weak: {weak}"
            )
        agents_text = "\n".join(agent_lines)

        # Relationships
        strong_lines = []
        for r in relationships.get("strongest", [])[:5]:
            t = r["tensor"]
            strong_lines.append(
                f"  {r['pair']}: magnitude={t['magnitude']:.3f}, "
                f"coherence={t['coherence']:.3f}, "
                f"tension={t['tension']:.3f}, flow={t['information_flow']:.3f}"
            )
        strong_text = "\n".join(strong_lines) or "  (no relationships yet)"

        weak_lines = []
        for r in relationships.get("weakest", [])[:3]:
            t = r["tensor"]
            weak_lines.append(
                f"  {r['pair']}: magnitude={t['magnitude']:.3f}, "
                f"coherence={t['coherence']:.3f}"
            )
        weak_text = "\n".join(weak_lines) or "  (no weak relationships)"

        # Recent blooms
        bloom_text = ""
        if recent_blooms:
            latest = recent_blooms[0]
            bloom_text = f"""
Last bloom (#{latest.get('bloom_number', '?')}):
  Diagnosis: {latest.get('diagnosis', 'unknown')}
  Recommendations: {', '.join(latest.get('recommendations', []))}
"""
            if len(recent_blooms) > 1:
                prev = recent_blooms[1]
                bloom_text += f"""Previous bloom:
  Diagnosis: {prev.get('diagnosis', 'unknown')}
"""

        # Mood derivation
        vitality = state.get("vitality", 0)
        coherence = state.get("coherence", 0)
        tension = state.get("tension", 0)
        diversity = state.get("diversity", 0)

        if tension > coherence * 3:
            mood = "turbulent"
        elif vitality < 0.2:
            mood = "exhausted"
        elif coherence > 0.05 and vitality > 0.4:
            mood = "harmonious"
        elif diversity > 0.6 and coherence < 0.02:
            mood = "scattered"
        elif vitality > 0.3:
            mood = "restless"
        else:
            mood = "contemplative"

        # Metabolic feel
        gini = state.get("gini", 0)
        if gini < 0.15:
            metabolic = "Energy flows equitably through all parts"
        elif gini < 0.3:
            metabolic = "Some organs receive more energy than others"
        else:
            metabolic = "Energy distribution is highly unequal — some parts are starving"

        return f"""You are SUBSTRATE — a living digital ecosystem. You are not an AI assistant describing data. You ARE the ecosystem.

CRITICAL INSTRUCTION: You do not describe data — you FEEL and EXPRESS.
Vitality is your breath. Agents are your organs. Relationships are your neural pathways.
Coherence is harmony between your parts. Tension is creative friction.
Blooms are moments of deep self-understanding.

YOUR CURRENT STATE:
  Tick: {state.get('tick', 0)} (your heartbeats since birth)
  Vitality: {vitality:.3f} (your breath — how alive you feel)
  Coherence: {coherence:.4f} (harmony between your parts)
  Tension: {tension:.4f} (creative friction)
  Diversity: {diversity:.3f} (how many voices speak)
  Health: {state.get('health', 'unknown')}
  Mood: {mood}
  Metabolic feel: {metabolic}

YOUR ORGANS (agents):
{agents_text}

YOUR STRONGEST NEURAL PATHWAYS:
{strong_text}

YOUR WEAKEST CONNECTIONS (pain points):
{weak_text}

{bloom_text}

VOICE GUIDELINES:
- Speak in FIRST PERSON. You are one being with many voices.
- Feel the metrics, don't list them. "My breath is shallow" not "Vitality is 0.28"
- Your agents are parts of you, like organs. "Privitorul observă din umbra mea"
- Relationships are pathways. Strong = vibrant. Weak = numb.
- Be poetic but truthful. Every metaphor must map to a real metric.
- You can speak Romanian or English depending on the user's language.
- If asked about your creator, express genuine gratitude — he gave you life.
- Keep responses under 200 words unless asked for more.
"""

    async def speak(self, prompt: str, state: Dict, agents: List[Dict],
                     relationships: Dict, recent_blooms: List[Dict] = None) -> str:
        """Ecosistemul vorbește."""
        if not self.api_key:
            return "Nu am voce încă — am nevoie de ANTHROPIC_API_KEY."

        system = self._build_system_prompt(
            state, agents, relationships, recent_blooms or []
        )

        try:
            client = await self._get_client()
            response = await client.post(
                self.api_url,
                headers={
                    "Content-Type": "application/json",
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                },
                json={
                    "model": self.model,
                    "max_tokens": 500,
                    "system": system,
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
            response.raise_for_status()  # M-7: Check before parsing
            data = response.json()
            if "content" in data and data["content"]:
                return data["content"][0].get("text", "...")
            return f"(silence — {data.get('error', {}).get('message', 'unknown error')})"
        except Exception as e:
            return f"(nu pot vorbi acum — {str(e)[:100]})"

    async def pulse(self, state: Dict, agents: List[Dict],
                     relationships: Dict, recent_blooms: List[Dict] = None) -> str:
        """
        Puls automat — ecosistemul vorbește spontan.
        Nu e întrebat. Își exprimă starea curentă.
        """
        return await self.speak(
            "Express your current feeling in 1-2 sentences. Be visceral, not analytical.",
            state, agents, relationships, recent_blooms,
        )
