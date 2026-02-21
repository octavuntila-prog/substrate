"""
SUBSTRATE v2 — Communication
Lecția 10: Comunicarea nu e feature — e supraviețuire.
Ecosistemul vorbește proactiv din prima respirație.
"""
import os
import asyncio
import httpx
from typing import Dict, Optional, List
from datetime import datetime


class AlertManager:
    """
    Trimite alerte când ecosistemul detectează ceva important.
    Nu trimite totul — filtrează ce merită atenția omului.
    """

    def __init__(self,
                 telegram_token: Optional[str] = None,
                 telegram_chat_id: Optional[str] = None,
                 slack_webhook: Optional[str] = None,
                 cooldown_seconds: int = 300):
        self.telegram_token = telegram_token or os.environ.get("TELEGRAM_BOT_TOKEN")
        self.telegram_chat_id = telegram_chat_id or os.environ.get("TELEGRAM_CHAT_ID")
        self.slack_webhook = slack_webhook or os.environ.get("SLACK_WEBHOOK_URL")
        self.cooldown = cooldown_seconds
        self._last_alert: Dict[str, float] = {}

    def _should_send(self, alert_type: str) -> bool:
        """Cooldown — nu spam."""
        import time
        now = time.time()
        last = self._last_alert.get(alert_type, 0)
        if now - last < self.cooldown:
            return False
        self._last_alert[alert_type] = now
        return True

    async def send_alert(self, event: Dict):
        """Trimite alertă dacă e suficient de importantă."""
        event_type = event.get("type", "")
        alert_type = event.get("data", {}).get("type", event_type) if isinstance(event.get("data"), dict) else event_type

        # Filtrare — nu totul merită alertă
        important_types = {
            "vitality_low", "coherence_critical", "agent_drift",
            "symbiogenesis", "hibernation", "awakening",
        }

        # Bloom-urile importante
        if event_type == "bloom":
            # Doar primul bloom și fiecare al 5-lea
            bloom_num = event.get("bloom_number", 0)
            if bloom_num != 1 and bloom_num % 5 != 0:
                return

        elif alert_type not in important_types and event_type not in important_types:
            return

        if not self._should_send(alert_type):
            return

        message = self._format_message(event)

        # Send to all configured channels
        tasks = []
        if self.telegram_token and self.telegram_chat_id:
            tasks.append(self._send_telegram(message))
        if self.slack_webhook:
            tasks.append(self._send_slack(message))

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    def _format_message(self, event: Dict) -> str:
        """Formatează mesajul de alertă."""
        event_type = event.get("type", "unknown")
        tick = event.get("tick", 0)
        message = event.get("message", "")

        emoji_map = {
            "alert": "🚨",
            "bloom": "🌸",
            "symbiogenesis": "🌱",
            "hibernation": "💤",
            "awakening": "☀️",
            "genesis": "✨",
        }
        emoji = emoji_map.get(event_type, "📡")

        text = f"{emoji} *SUBSTRATE v2* — Tick #{tick}\n"
        text += f"{message}\n"

        # Adaugă context
        if event_type == "bloom":
            insight = event.get("insight", {})
            if insight:
                text += f"Diagnosis: {insight.get('diagnosis', 'unknown')}\n"
                recs = insight.get("recommendations", [])
                if recs:
                    text += f"Rec: {recs[0]}\n"

        elif event_type == "symbiogenesis":
            text += f"Parents: {', '.join(event.get('parents', []))}\n"
            text += f"Child: {event.get('child', 'unknown')}\n"

        return text

    async def _send_telegram(self, message: str):
        """Trimite mesaj Telegram."""
        try:
            url = f"https://api.telegram.org/bot{self.telegram_token}/sendMessage"
            async with httpx.AsyncClient(timeout=10) as client:
                await client.post(url, json={
                    "chat_id": self.telegram_chat_id,
                    "text": message,
                    "parse_mode": "Markdown",
                })
        except Exception as e:
            print(f"Telegram alert failed: {e}")

    async def _send_slack(self, message: str):
        """Trimite mesaj Slack."""
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                await client.post(self.slack_webhook, json={
                    "text": message,
                })
        except Exception as e:
            print(f"Slack alert failed: {e}")
