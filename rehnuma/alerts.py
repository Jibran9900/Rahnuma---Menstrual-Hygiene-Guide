"""Alerts to the team when something goes wrong, without any personal data.

Set REHNUMA_ALERT_URL to a Slack, Teams, Google Chat or Discord incoming webhook. Each kind of alert is sent at
most once every 10 minutes, so a bad hour does not flood the channel."""
from __future__ import annotations

import logging
import threading
import time

import httpx

log = logging.getLogger("rehnuma.alerts")
QUIET_SECONDS = 600


class Alerter:
    def __init__(self, url: str = "", client: httpx.Client | None = None, clock=time.time):
        self.url = url
        self.http = client
        self.clock = clock
        self.last: dict[str, float] = {}
        self.sent: list[str] = []
        self.lock = threading.Lock()

    def alert(self, kind: str, detail: str = "") -> bool:
        """Log it, and post it to the webhook unless the same kind was posted in the last 10 minutes."""
        log.error("ALERT %s %s", kind, detail)
        with self.lock:
            now = self.clock()
            if now - self.last.get(kind, -QUIET_SECONDS - 1) < QUIET_SECONDS:
                return False
            self.last[kind] = now
        text = f"Rehnuma alert: {kind}" + (f" ({detail})" if detail else "")
        self.sent.append(text)
        if not self.url:
            return True
        try:
            client = self.http or httpx.Client(timeout=10)
            client.post(self.url, json={"text": text, "content": text})
        except httpx.HTTPError as e:
            log.error("could not post alert: %s", e)
        return True
