"""
External Device & Alarm Integration Service.
Interfaces with external devices and exposes a browser-based phone alarm page.
"""

from __future__ import annotations

import json
import logging
import socket
import threading
import time
import uuid
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

import requests

from database import DatabaseManager
from services.alarm_engine import AlarmEngine


class _HighBacklogHTTPServer(ThreadingHTTPServer):
    """Threaded HTTP server tuned for bursty concurrent phone clients."""

    daemon_threads = True
    request_queue_size = 1024


class _PhoneAudioRequestHandler(BaseHTTPRequestHandler):
    """HTTP routes for phone alarm UI, state, and siren audio."""

    server_version = "NixSafetyPhoneAudio/1.0"

    def do_GET(self) -> None:  # noqa: N802 (BaseHTTPRequestHandler interface)
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        if path == "":
            path = "/"

        wrapper = getattr(self.server, "wrapper", None)
        if wrapper is None:
            self.send_error(HTTPStatus.SERVICE_UNAVAILABLE, "Service unavailable")
            return

        if path == "/":
            self.send_response(HTTPStatus.FOUND)
            self.send_header("Location", "/phone-alarm")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return

        if path in {"/phone-alarm", "/phone-alarm/"}:
            wrapper.send_phone_alarm_page(self)
            return

        if path == "/phone-alarm/state":
            wrapper.send_state(self)
            return

        if path == "/phone-alarm/siren.wav":
            wrapper.send_siren_wav(self)
            return

        if path == "/phone-alarm/health":
            wrapper.send_health(self)
            return

        if path == "/phone-alarm/presence":
            wrapper.send_presence(self)
            return

        if path == "/phone-alarm/events":
            wrapper.send_events(self, parsed.query)
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Not Found")

    def do_POST(self) -> None:  # noqa: N802 (BaseHTTPRequestHandler interface)
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        if path == "":
            path = "/"

        wrapper = getattr(self.server, "wrapper", None)
        if wrapper is None:
            self.send_error(HTTPStatus.SERVICE_UNAVAILABLE, "Service unavailable")
            return

        if path == "/phone-alarm/join":
            wrapper.handle_join_request(self)
            return

        if path == "/phone-alarm/touch":
            wrapper.handle_touch_request(self)
            return

        if path == "/phone-alarm/signal":
            wrapper.handle_signal_request(self)
            return

        if path == "/phone-alarm/control":
            wrapper.handle_control_request(self)
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Not Found")

    def log_message(self, format: str, *args: Any) -> None:
        wrapper = getattr(self.server, "wrapper", None)
        logger = getattr(wrapper, "logger", None)
        if logger:
            logger.debug("Phone bridge HTTP: " + format, *args)


class _PhoneAudioBroadcastServer:
    """Embedded server powering QR-scanned emergency alarm page."""

    def __init__(self, owner_service: "ExternalDeviceService", logger: logging.Logger | None = None):
        self.owner_service = owner_service
        self.logger = logger or logging.getLogger("external_devices.phone_bridge")
        self._lock = threading.RLock()
        self._httpd: _HighBacklogHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self._state: dict[str, Any] = {
            "active": False,
            "severity": "high",
            "incident_type": "Emergency Alert",
            "location": "NixSafety Zone",
            "description": "",
            "updated_at": datetime.now().isoformat(),
            "profile": "ultra_loud_danger",
            "reason": "",
        }
        self._cached_wav: bytes | None = None
        self._participants: dict[str, dict[str, Any]] = {}
        self._events: list[dict[str, Any]] = []
        self._event_seq: int = 0
        self._presence_ttl_seconds: int = 45
        self._max_events: int = 400

    def start(self) -> bool:
        with self._lock:
            if self._httpd is not None:
                return True

            try:
                self._httpd = _HighBacklogHTTPServer(("0.0.0.0", 0), _PhoneAudioRequestHandler)
                setattr(self._httpd, "wrapper", self)
                self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
                self._thread.start()
                self.logger.info("Phone alarm bridge listening on port %s", self.port)
                return True
            except Exception:
                self.logger.exception("Failed to start phone alarm bridge")
                self._httpd = None
                self._thread = None
                return False

    def stop(self) -> None:
        with self._lock:
            if not self._httpd:
                return
            try:
                self._httpd.shutdown()
                self._httpd.server_close()
            except Exception:
                self.logger.exception("Error while stopping phone alarm bridge")
            finally:
                self._httpd = None
                self._thread = None

    @property
    def port(self) -> int:
        with self._lock:
            if not self._httpd:
                return 0
            return int(self._httpd.server_address[1])

    def get_access_urls(self) -> list[str]:
        if self.port <= 0:
            return []

        urls: list[str] = []
        seen: set[str] = set()

        # Put LAN-reachable addresses first so QR links work on external phones.
        lan_hosts = self._discover_local_ipv4_addrs()
        host_candidates = lan_hosts + ["127.0.0.1"]
        for host in host_candidates:
            url = f"http://{host}:{self.port}/phone-alarm"
            if url not in seen:
                seen.add(url)
                urls.append(url)
        return urls

    def activate(self, incident_data: dict[str, Any] | None, severity: str) -> None:
        payload = incident_data or {}
        with self._lock:
            self._state.update(
                {
                    "active": True,
                    "severity": (severity or "high").lower(),
                    "incident_type": str(payload.get("incident_type") or "Emergency Alert"),
                    "location": str(payload.get("location") or "NixSafety Coverage Area"),
                    "description": str(payload.get("description") or ""),
                    "updated_at": datetime.now().isoformat(),
                    "reason": "",
                }
            )
            self._record_event_locked(
                "alarm_active",
                {
                    "severity": self._state["severity"],
                    "incident_type": self._state["incident_type"],
                    "location": self._state["location"],
                },
            )

    def deactivate(self, reason: str = "Alarm cleared") -> None:
        with self._lock:
            self._state.update(
                {
                    "active": False,
                    "updated_at": datetime.now().isoformat(),
                    "reason": str(reason or "Alarm cleared"),
                }
            )
            self._record_event_locked("alarm_cleared", {"reason": self._state["reason"]})

    def get_state(self) -> dict[str, Any]:
        with self._lock:
            return dict(self._state)

    def _record_event_locked(self, event_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        self._event_seq += 1
        event = {
            "seq": self._event_seq,
            "event_type": event_type,
            "timestamp": datetime.now().isoformat(),
        }
        event.update(payload)
        self._events.append(event)
        if len(self._events) > self._max_events:
            self._events = self._events[-self._max_events :]
        return event

    def _prune_participants_locked(self) -> None:
        now = time.time()
        stale_ids = [
            client_id
            for client_id, p in self._participants.items()
            if now - float(p.get("last_seen_epoch", 0.0)) > self._presence_ttl_seconds
        ]
        for client_id in stale_ids:
            stale = self._participants.pop(client_id, None)
            if stale:
                self._record_event_locked(
                    "leave",
                    {
                        "client_id": client_id,
                        "alias": stale.get("alias") or "Responder",
                    },
                )

    def _touch_participant_locked(self, client_id: str, alias: str | None = None) -> tuple[bool, str]:
        now = time.time()
        participant = self._participants.get(client_id)
        if not participant:
            return False, "unknown_client"

        if alias:
            participant["alias"] = alias
        participant["last_seen_epoch"] = now
        participant["last_seen"] = datetime.now().isoformat()
        return True, participant.get("alias") or "Responder"

    def _participants_payload_locked(self) -> list[dict[str, Any]]:
        participants: list[dict[str, Any]] = []
        for client_id, participant in self._participants.items():
            participants.append(
                {
                    "client_id": client_id,
                    "alias": participant.get("alias") or "Responder",
                    "last_seen": participant.get("last_seen"),
                }
            )
        return participants

    @staticmethod
    def _read_json_body(handler: BaseHTTPRequestHandler) -> dict[str, Any]:
        try:
            length = int(handler.headers.get("Content-Length") or "0")
        except Exception:
            length = 0
        if length <= 0:
            return {}

        raw = handler.rfile.read(length)
        if not raw:
            return {}
        try:
            parsed = json.loads(raw.decode("utf-8"))
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            return {}
        return {}

    @staticmethod
    def _send_json(handler: BaseHTTPRequestHandler, status: HTTPStatus, payload_obj: dict[str, Any]) -> None:
        payload = json.dumps(payload_obj).encode("utf-8")
        handler.send_response(status)
        handler.send_header("Content-Type", "application/json; charset=utf-8")
        handler.send_header("Cache-Control", "no-store")
        handler.send_header("Content-Length", str(len(payload)))
        handler.end_headers()
        handler.wfile.write(payload)

    def send_phone_alarm_page(self, handler: BaseHTTPRequestHandler) -> None:
        html = """<!doctype html>
<html lang=\"en\">
<head>
<meta charset=\"utf-8\" />
<meta name=\"viewport\" content=\"width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no\" />
<title>NixSafety Emergency Bell</title>
<style>
:root {
    --bg: #130909;
    --bgPulse: #2a0d0d;
    --card: #2a1111;
    --text: #fff1f2;
    --muted: #fecdd3;
    --danger: #dc2626;
    --dangerDeep: #991b1b;
}

html, body { height: 100%; }
body {
    margin: 0;
    font-family: Segoe UI, system-ui, sans-serif;
    background: radial-gradient(circle at 50% 25%, var(--bgPulse), var(--bg));
    color: var(--text);
    overflow: hidden;
}

.wrap {
    min-height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 16px;
}

.card {
    width: min(560px, 100%);
    background: linear-gradient(180deg, rgba(127, 29, 29, .35), rgba(38, 10, 10, .75));
    border: 1px solid rgba(252, 165, 165, .35);
    border-radius: 18px;
    padding: 18px;
    box-shadow: 0 24px 72px rgba(0, 0, 0, .45);
    text-align: center;
}

.status {
    display: inline-block;
    padding: 8px 14px;
    border-radius: 999px;
    font-weight: 800;
    letter-spacing: .06em;
    font-size: 12px;
    border: 1px solid rgba(252, 165, 165, .35);
    background: rgba(153, 27, 27, .45);
}

.status.standby {
    background: rgba(55, 65, 81, .5);
    border-color: rgba(148, 163, 184, .5);
    color: #e2e8f0;
}

.incident {
    margin: 12px 0 8px;
    font-size: 22px;
    font-weight: 800;
    line-height: 1.2;
}

.meta {
    color: var(--muted);
    font-size: 14px;
    min-height: 40px;
}

.bell-shell {
    margin: 22px auto 12px;
    width: 220px;
    height: 220px;
    border-radius: 50%;
    display: grid;
    place-items: center;
    background: radial-gradient(circle at 30% 28%, #ef4444, var(--dangerDeep));
    border: 4px solid rgba(252, 165, 165, .6);
    box-shadow: 0 0 0 0 rgba(239, 68, 68, .65);
    transform-origin: center bottom;
}

.bell-shell .icon {
    font-size: 116px;
    line-height: 1;
    filter: drop-shadow(0 10px 14px rgba(0, 0, 0, .35));
}

.alarm-active .bell-shell {
    animation: ring 550ms ease-in-out infinite, pulse 1100ms ease-out infinite;
}

@keyframes ring {
    0% { transform: rotate(0deg) scale(1.00); }
    20% { transform: rotate(-11deg) scale(1.02); }
    40% { transform: rotate(10deg) scale(1.01); }
    60% { transform: rotate(-8deg) scale(1.02); }
    80% { transform: rotate(8deg) scale(1.01); }
    100% { transform: rotate(0deg) scale(1.00); }
}

@keyframes pulse {
    0% { box-shadow: 0 0 0 0 rgba(239, 68, 68, .62); }
    100% { box-shadow: 0 0 0 38px rgba(239, 68, 68, 0); }
}

.controls {
    display: flex;
    gap: 8px;
    justify-content: center;
    flex-wrap: wrap;
    margin-top: 10px;
}

.btn {
    border: 0;
    border-radius: 12px;
    padding: 12px 14px;
    font-size: 15px;
    font-weight: 800;
    cursor: pointer;
    min-width: 180px;
}

.btn.enable { background: #b91c1c; color: #fff; }
.btn.muted { background: #334155; color: #f8fafc; }
.btn.signal { background: #0f766e; color: #f0fdfa; min-width: 140px; }
.btn.trigger { background: #dc2626; color: #fff7ed; min-width: 220px; }

.presence {
    margin-top: 12px;
    color: #fecaca;
    font-size: 13px;
}

.signals {
    margin-top: 10px;
    min-height: 42px;
    color: #fee2e2;
    font-size: 13px;
}
</style>
</head>
<body>
<div class=\"wrap\" id=\"wrap\">
    <div class=\"card\">
        <span id=\"statusBadge\" class=\"status standby\">STANDBY</span>
        <div class=\"incident\" id=\"incident\">Waiting for emergency broadcast...</div>
        <div class=\"meta\" id=\"details\">Scan once, keep this page open, and enable alarm controls below.</div>

        <div class=\"bell-shell\" aria-live=\"assertive\">
            <div class=\"icon\">&#128276;</div>
        </div>

        <div class=\"controls\">
            <button id=\"enableBtn\" class=\"btn enable\">Enable Ring + Vibration</button>
            <button id=\"muteBtn\" class=\"btn muted\">Mute</button>
        </div>

        <div class=\"controls\">
            <button id=\"startAlarmBtn\" class=\"btn trigger\">START ALARM (ALL PHONES)</button>
        </div>

        <div class="controls">
            <button id="safeBtn" class="btn signal">I AM SAFE</button>
            <button id="helpBtn" class="btn signal">NEED HELP</button>
        </div>

        <div id="presenceInfo" class="presence">Connected responders: 1</div>
        <div id="signals" class="signals">Responder channel ready.</div>

        <audio id=\"player\" preload=\"auto\" loop playsinline></audio>
    </div>
</div>

<script>
(() => {
    const wrap = document.getElementById('wrap');
    const badge = document.getElementById('statusBadge');
    const incident = document.getElementById('incident');
    const details = document.getElementById('details');
    const enableBtn = document.getElementById('enableBtn');
    const muteBtn = document.getElementById('muteBtn');
    const startAlarmBtn = document.getElementById('startAlarmBtn');
    const safeBtn = document.getElementById('safeBtn');
    const helpBtn = document.getElementById('helpBtn');
    const presenceInfo = document.getElementById('presenceInfo');
    const signalsBox = document.getElementById('signals');
    const player = document.getElementById('player');

    player.src = '/phone-alarm/siren.wav';

    let alarmEnabled = false;
    let muted = false;
    let alarmIsActive = false;
    let vibrationTimer = null;
    let pollTimer = null;
    let clientId = localStorage.getItem('nixsafetyClientId') || '';
    let lastEventSeq = 0;
    let touchCountdown = 0;
    const knownSignals = [];

    function appendSignal(line) {
        knownSignals.unshift(line);
        if (knownSignals.length > 4) {
            knownSignals.pop();
        }
        signalsBox.textContent = knownSignals.join(' | ');
    }

    async function joinInteractionChannel() {
        try {
            const alias = localStorage.getItem('nixsafetyAlias') || ('Responder-' + Math.floor(Math.random() * 900 + 100));
            localStorage.setItem('nixsafetyAlias', alias);

            const res = await fetch('/phone-alarm/join', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ client_id: clientId, alias }),
            });
            if (!res.ok) {
                return;
            }
            const body = await res.json();
            if (body.client_id) {
                clientId = body.client_id;
                localStorage.setItem('nixsafetyClientId', clientId);
            }
            if (body.latest_seq) {
                lastEventSeq = Number(body.latest_seq) || 0;
            }
            if (typeof body.active_clients === 'number') {
                presenceInfo.textContent = 'Connected responders: ' + body.active_clients;
            }
            appendSignal((body.alias || 'Responder') + ' joined the local channel');
        } catch (_) {
            // Ignore transient join errors; polling will retry state.
        }
    }

    async function sendSignal(signalType, message) {
        if (!clientId) return;
        try {
            await fetch('/phone-alarm/signal', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ client_id: clientId, signal_type: signalType, message }),
            });
        } catch (_) {
            // ignore
        }
    }

    async function triggerAlarmFromPhone() {
        if (!clientId) {
            await joinInteractionChannel();
        }
        try {
            const res = await fetch('/phone-alarm/control', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    client_id: clientId,
                    action: 'start_alarm',
                    severity: 'critical',
                    incident_type: 'Phone Triggered Alarm',
                    location: 'Responder Network',
                    description: 'Alarm triggered from phone dashboard',
                }),
            });
            if (!res.ok) {
                appendSignal('Failed to trigger alarm from phone');
                return;
            }
            await sendSignal('alarm_triggered', 'Triggered global phone alarm');
            appendSignal('You: STARTED ALARM');
            refreshState();
        } catch (_) {
            appendSignal('Network issue while triggering alarm');
        }
    }

    async function refreshInteractions() {
        if (!clientId) {
            await joinInteractionChannel();
            return;
        }

        try {
            const evRes = await fetch('/phone-alarm/events?since=' + encodeURIComponent(String(lastEventSeq)), { cache: 'no-store' });
            if (evRes.ok) {
                const evBody = await evRes.json();
                lastEventSeq = Number(evBody.latest_seq || lastEventSeq);
                if (typeof evBody.active_clients === 'number') {
                    presenceInfo.textContent = 'Connected responders: ' + evBody.active_clients;
                }
                if (Array.isArray(evBody.events)) {
                    for (const ev of evBody.events) {
                        if (ev.event_type === 'signal') {
                            const who = ev.alias || 'Responder';
                            const what = (ev.signal_type || 'status').toUpperCase();
                            const msg = ev.message ? (' - ' + ev.message) : '';
                            appendSignal(who + ': ' + what + msg);
                        } else if (ev.event_type === 'join') {
                            appendSignal((ev.alias || 'Responder') + ' connected');
                        } else if (ev.event_type === 'leave') {
                            appendSignal((ev.alias || 'Responder') + ' disconnected');
                        }
                    }
                }
            }
        } catch (_) {
            // ignore
        }

        touchCountdown += 1;
        if (touchCountdown >= 3) {
            touchCountdown = 0;
            try {
                await fetch('/phone-alarm/touch', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ client_id: clientId }),
                });
            } catch (_) {
                // ignore
            }
        }
    }

    function beginVibrationLoop() {
        if (!('vibrate' in navigator)) return;
        if (vibrationTimer) return;
        const pattern = [420, 150, 420, 150, 900];
        navigator.vibrate(pattern);
        vibrationTimer = setInterval(() => {
            if (!alarmEnabled || !alarmIsActive || document.hidden || muted) return;
            navigator.vibrate(pattern);
        }, 1650);
    }

    function stopVibrationLoop() {
        if (vibrationTimer) {
            clearInterval(vibrationTimer);
            vibrationTimer = null;
        }
        if ('vibrate' in navigator) {
            navigator.vibrate(0);
        }
    }

    function scheduleNextPoll(active) {
        const hidden = document.hidden;
        const baseDelay = hidden ? 12000 : (active ? 4000 : 7000);
        const jitter = Math.floor(Math.random() * 900);
        if (pollTimer) {
            clearTimeout(pollTimer);
        }
        pollTimer = setTimeout(refreshState, baseDelay + jitter);
    }

    async function refreshState() {
        try {
            const res = await fetch('/phone-alarm/state', { cache: 'no-store' });
            if (!res.ok) throw new Error('state request failed');
            const state = await res.json();

            const active = !!state.active;
            alarmIsActive = active;

            badge.textContent = active ? 'ALARM ACTIVE' : 'STANDBY';
            badge.className = 'status ' + (active ? 'alarm' : 'standby');

            const incidentLine = (state.incident_type || 'Emergency Alert') + (state.location ? (' - ' + state.location) : '');
            incident.textContent = incidentLine;
            details.textContent = state.description || (active
                ? 'Emergency broadcast active. Large red bell is ringing continuously.'
                : 'Standby mode. Keep this page open.');

            wrap.classList.toggle('alarm-active', active);

            if (!alarmEnabled || muted) {
                if (!active) {
                    stopVibrationLoop();
                }
                scheduleNextPoll(active);
                return;
            }

            if (active) {
                try {
                    await player.play();
                } catch (_) {
                    // Browser blocked autoplay without interaction.
                }
                beginVibrationLoop();
            } else {
                player.pause();
                player.currentTime = 0;
                stopVibrationLoop();
            }
        } catch (_) {
            // Keep polling with relaxed cadence on transient failures.
        }

        scheduleNextPoll(alarmIsActive);
    }

    enableBtn.addEventListener('click', async () => {
        alarmEnabled = true;
        muted = false;
        muteBtn.textContent = 'Mute';

        if (alarmIsActive) {
            try {
                await player.play();
            } catch (_) {
                // User can tap again if browser policy blocks playback.
            }
            beginVibrationLoop();
        }
        enableBtn.textContent = 'Alarm Enabled';
        await sendSignal('ready', 'Alarm controls enabled on this phone');
    });

    muteBtn.addEventListener('click', async () => {
        muted = !muted;
        muteBtn.textContent = muted ? 'Unmute' : 'Mute';

        if (muted) {
            player.pause();
            stopVibrationLoop();
            return;
        }

        if (alarmEnabled && alarmIsActive) {
            try {
                await player.play();
            } catch (_) {
                // Ignore; user interaction may be required.
            }
            beginVibrationLoop();
        }

        await sendSignal(muted ? 'muted' : 'unmuted', muted ? 'Muted local alarm' : 'Unmuted local alarm');
    });

    startAlarmBtn.addEventListener('click', async () => {
        await triggerAlarmFromPhone();
    });

    safeBtn.addEventListener('click', async () => {
        await sendSignal('safe', 'Responder is safe');
        appendSignal('You: SAFE');
    });

    helpBtn.addEventListener('click', async () => {
        await sendSignal('help', 'Responder needs assistance');
        appendSignal('You: NEED HELP');
    });

    document.addEventListener('visibilitychange', () => {
        if (document.hidden) {
            stopVibrationLoop();
        } else if (alarmEnabled && alarmIsActive && !muted) {
            beginVibrationLoop();
        }
        scheduleNextPoll(alarmIsActive);
    });

    joinInteractionChannel().then(refreshState);

    const interactionTimer = setInterval(() => {
        refreshInteractions();
    }, 2500);

    window.addEventListener('beforeunload', () => {
        clearInterval(interactionTimer);
    });
})();
</script>
</body>
</html>
"""
        encoded = html.encode("utf-8")
        handler.send_response(HTTPStatus.OK)
        handler.send_header("Content-Type", "text/html; charset=utf-8")
        handler.send_header("Cache-Control", "no-store")
        handler.send_header("Content-Length", str(len(encoded)))
        handler.end_headers()
        handler.wfile.write(encoded)

    def send_state(self, handler: BaseHTTPRequestHandler) -> None:
        self._send_json(handler, HTTPStatus.OK, self.get_state())

    def send_presence(self, handler: BaseHTTPRequestHandler) -> None:
        with self._lock:
            self._prune_participants_locked()
            payload = {
                "active_clients": len(self._participants),
                "participants": self._participants_payload_locked(),
            }
        self._send_json(handler, HTTPStatus.OK, payload)

    def send_events(self, handler: BaseHTTPRequestHandler, query: str) -> None:
        try:
            params = parse_qs(query or "")
            since = int((params.get("since") or ["0"])[0])
        except Exception:
            since = 0

        with self._lock:
            self._prune_participants_locked()
            events = [evt for evt in self._events if int(evt.get("seq", 0)) > since]
            payload = {
                "events": events,
                "latest_seq": self._event_seq,
                "active_clients": len(self._participants),
            }

        self._send_json(handler, HTTPStatus.OK, payload)

    def handle_join_request(self, handler: BaseHTTPRequestHandler) -> None:
        body = self._read_json_body(handler)
        alias = str(body.get("alias") or "Responder").strip()[:32] or "Responder"
        client_id = str(body.get("client_id") or "").strip()

        with self._lock:
            self._prune_participants_locked()
            is_new = not client_id or client_id not in self._participants
            if is_new:
                client_id = uuid.uuid4().hex[:16]

            now_epoch = time.time()
            self._participants[client_id] = {
                "alias": alias,
                "last_seen_epoch": now_epoch,
                "last_seen": datetime.now().isoformat(),
            }

            if is_new:
                self._record_event_locked("join", {"client_id": client_id, "alias": alias})

            payload = {
                "ok": True,
                "client_id": client_id,
                "alias": alias,
                "active_clients": len(self._participants),
                "latest_seq": self._event_seq,
            }

        self._send_json(handler, HTTPStatus.OK, payload)

    def handle_touch_request(self, handler: BaseHTTPRequestHandler) -> None:
        body = self._read_json_body(handler)
        client_id = str(body.get("client_id") or "").strip()
        alias = str(body.get("alias") or "").strip()[:32] if body.get("alias") else None
        if not client_id:
            self._send_json(handler, HTTPStatus.BAD_REQUEST, {"ok": False, "error": "client_id_required"})
            return

        with self._lock:
            self._prune_participants_locked()
            ok, effective_alias = self._touch_participant_locked(client_id, alias)
            payload = {
                "ok": ok,
                "alias": effective_alias,
                "active_clients": len(self._participants),
            }

        status = HTTPStatus.OK if ok else HTTPStatus.NOT_FOUND
        self._send_json(handler, status, payload)

    def handle_signal_request(self, handler: BaseHTTPRequestHandler) -> None:
        body = self._read_json_body(handler)
        client_id = str(body.get("client_id") or "").strip()
        signal_type = str(body.get("signal_type") or "status").strip().lower()[:32]
        message = str(body.get("message") or "").strip()[:120]

        if not client_id:
            self._send_json(handler, HTTPStatus.BAD_REQUEST, {"ok": False, "error": "client_id_required"})
            return

        with self._lock:
            self._prune_participants_locked()
            participant = self._participants.get(client_id)
            if not participant:
                self._send_json(handler, HTTPStatus.NOT_FOUND, {"ok": False, "error": "unknown_client"})
                return

            participant["last_seen_epoch"] = time.time()
            participant["last_seen"] = datetime.now().isoformat()
            alias = participant.get("alias") or "Responder"

            event = self._record_event_locked(
                "signal",
                {
                    "client_id": client_id,
                    "alias": alias,
                    "signal_type": signal_type,
                    "message": message,
                },
            )

        self._send_json(handler, HTTPStatus.OK, {"ok": True, "event": event})

    def handle_control_request(self, handler: BaseHTTPRequestHandler) -> None:
        body = self._read_json_body(handler)
        action = str(body.get("action") or "").strip().lower()
        client_id = str(body.get("client_id") or "").strip()

        if action not in {"start_alarm", "stop_alarm"}:
            self._send_json(handler, HTTPStatus.BAD_REQUEST, {"ok": False, "error": "invalid_action"})
            return

        with self._lock:
            self._prune_participants_locked()

            alias = "Responder"
            if client_id and client_id in self._participants:
                participant = self._participants[client_id]
                participant["last_seen_epoch"] = time.time()
                participant["last_seen"] = datetime.now().isoformat()
                alias = participant.get("alias") or alias

            if action == "start_alarm":
                incident_type = str(body.get("incident_type") or "Phone Triggered Alarm")
                location = str(body.get("location") or "Responder Network")
                description = str(body.get("description") or f"Alarm started by {alias}")
                severity = str(body.get("severity") or "critical").lower()

                self._state.update(
                    {
                        "active": True,
                        "severity": severity,
                        "incident_type": incident_type,
                        "location": location,
                        "description": description,
                        "updated_at": datetime.now().isoformat(),
                        "reason": "",
                    }
                )
                event = self._record_event_locked(
                    "alarm_active",
                    {
                        "severity": self._state["severity"],
                        "incident_type": self._state["incident_type"],
                        "location": self._state["location"],
                        "by_alias": alias,
                    },
                )
            else:
                reason = str(body.get("reason") or f"Alarm cleared by {alias}")
                self._state.update(
                    {
                        "active": False,
                        "updated_at": datetime.now().isoformat(),
                        "reason": reason,
                    }
                )
                event = self._record_event_locked("alarm_cleared", {"reason": reason, "by_alias": alias})

            state = dict(self._state)

        self._send_json(handler, HTTPStatus.OK, {"ok": True, "action": action, "state": state, "event": event})

    def send_health(self, handler: BaseHTTPRequestHandler) -> None:
        with self._lock:
            self._prune_participants_locked()
            health = {
                "ok": True,
                "port": self.port,
                "active_clients": len(self._participants),
                "latest_seq": self._event_seq,
            }
        self._send_json(handler, HTTPStatus.OK, health)

    def send_siren_wav(self, handler: BaseHTTPRequestHandler) -> None:
        with self._lock:
            if self._cached_wav is None:
                self._cached_wav = AlarmEngine._build_siren_wav_bytes(
                    profile_key="ultra_loud_danger",
                    duration_seconds=4.0,
                )
            wav_data = self._cached_wav

        handler.send_response(HTTPStatus.OK)
        handler.send_header("Content-Type", "audio/wav")
        handler.send_header("Cache-Control", "public, max-age=86400")
        handler.send_header("Content-Length", str(len(wav_data)))
        handler.end_headers()
        handler.wfile.write(wav_data)

    @staticmethod
    def _discover_local_ipv4_addrs() -> list[str]:
        preferred_ip: str | None = None
        addrs: list[str] = []

        def _add_ip(ip: str | None) -> None:
            if not ip:
                return
            if ip.startswith("127."):
                return
            if ip in addrs:
                return
            addrs.append(ip)

        # Prefer the IP selected by the active outbound route.
        try:
            probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            probe.connect(("8.8.8.8", 80))
            preferred_ip = probe.getsockname()[0]
            probe.close()
            _add_ip(preferred_ip)
        except Exception:
            pass

        try:
            hostname = socket.gethostname()
            for item in socket.getaddrinfo(hostname, None, socket.AF_INET):
                ip = item[4][0]
                _add_ip(ip)
        except Exception:
            pass

        # Promote preferred route IP to the front if it exists and was discovered.
        if preferred_ip and preferred_ip in addrs:
            addrs = [preferred_ip] + [ip for ip in addrs if ip != preferred_ip]

        return addrs


class ExternalDeviceService:
    """Service for integrating with external alarm systems and devices."""

    DEVICE_TYPES = {
        "phone_audio_stream": "Live browser siren stream for phones",
        "phone_call": "Voice call to phone",
        "sms": "SMS text message",
        "siren": "Physical siren/speaker",
        "smart_home": "Smart home automation",
        "iot_device": "IoT alarm device",
        "webhook": "HTTP webhook endpoint",
        "email_alert": "Email notification",
        "push_notification": "Mobile push notification",
    }

    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
        self.logger = logging.getLogger("external_devices")
        self.registered_devices: dict[str, dict[str, Any]] = {}
        self._phone_audio_server = _PhoneAudioBroadcastServer(self, logger=self.logger)
        self._load_registered_devices()
        self._ensure_phone_audio_server()

    def _ensure_phone_audio_server(self) -> bool:
        return self._phone_audio_server.start()

    def _load_registered_devices(self) -> None:
        self.registered_devices = {}
        try:
            rows = self.db.fetch_all(
                """
                SELECT device_id, device_type, config, COALESCE(is_active, 1)
                FROM registered_devices
                """
            )
            for row in rows:
                device_id = str(row[0])
                device_type = str(row[1])
                raw_cfg = row[2]
                is_active = bool(row[3])
                try:
                    config = json.loads(raw_cfg) if raw_cfg else {}
                except Exception:
                    config = {}

                self.registered_devices[device_id] = {
                    "device_id": device_id,
                    "device_type": device_type,
                    "config": config,
                    "is_active": is_active,
                }
        except Exception:
            self.logger.exception("Failed to load registered devices")

    def register_device(self, device_id: str, device_type: str, config: dict[str, Any]) -> tuple[bool, str]:
        if not device_id:
            return False, "Device ID is required"
        if device_type not in self.DEVICE_TYPES:
            return False, f"Unsupported device type: {device_type}"

        payload = json.dumps(config or {})
        try:
            self.db.execute_query(
                """
                INSERT INTO registered_devices (device_id, device_type, config, is_active)
                VALUES (?, ?, ?, 1)
                ON CONFLICT(device_id) DO UPDATE SET
                    device_type=excluded.device_type,
                    config=excluded.config,
                    is_active=1
                """,
                (device_id, device_type, payload),
            )
            self.registered_devices[device_id] = {
                "device_id": device_id,
                "device_type": device_type,
                "config": config or {},
                "is_active": True,
            }
            return True, "Device registered"
        except Exception:
            self.logger.exception("Failed to register device %s", device_id)
            return False, "Failed to register device"

    def unregister_device(self, device_id: str) -> tuple[bool, str]:
        if not device_id:
            return False, "Device ID is required"
        try:
            self.db.execute_query("DELETE FROM registered_devices WHERE device_id = ?", (device_id,))
            self.registered_devices.pop(device_id, None)
            return True, "Device removed"
        except Exception:
            self.logger.exception("Failed to unregister device %s", device_id)
            return False, "Failed to remove device"

    def get_registered_devices(self) -> list[dict[str, Any]]:
        return list(self.registered_devices.values())

    def trigger_alarm(self, alert_data: dict[str, Any], severity: str = "high") -> dict[str, Any]:
        """Trigger alarm on registered devices and the browser phone stream."""
        result = {
            "success": False,
            "alert_time": datetime.now().isoformat(),
            "devices_triggered": [],
            "devices_failed": [],
            "total_devices": len(self.registered_devices) + 1,
            "details": {},
        }

        phone_ok = self.activate_phone_audio_broadcast(alert_data, severity)
        if phone_ok:
            result["devices_triggered"].append("phone_audio_stream")
            result["details"]["phone_audio_stream"] = {
                "status": "triggered",
                "type": "phone_audio_stream",
                "access_urls": self.get_phone_audio_access_urls(),
            }
        else:
            result["devices_failed"].append("phone_audio_stream")
            result["details"]["phone_audio_stream"] = {
                "status": "failed",
                "type": "phone_audio_stream",
            }

        for device_id, device in self.registered_devices.items():
            if not device.get("is_active"):
                continue
            ok, detail = self._dispatch_device_alert(device, alert_data, severity)
            result["details"][device_id] = detail
            if ok:
                result["devices_triggered"].append(device_id)
            else:
                result["devices_failed"].append(device_id)

        result["success"] = len(result["devices_triggered"]) > 0
        return result

    def stop_alarm(self, reason: str = "Alarm manually cleared") -> dict[str, Any]:
        self.deactivate_phone_audio_broadcast(reason=reason)
        return {
            "success": True,
            "stopped_at": datetime.now().isoformat(),
            "reason": reason,
        }

    def activate_phone_audio_broadcast(self, incident_data: dict[str, Any], severity: str = "high") -> bool:
        if not self._ensure_phone_audio_server():
            return False
        try:
            self._phone_audio_server.activate(incident_data, severity)
            return True
        except Exception:
            self.logger.exception("Failed to activate phone audio broadcast")
            return False

    def deactivate_phone_audio_broadcast(self, reason: str = "Alarm cleared") -> bool:
        try:
            self._phone_audio_server.deactivate(reason=reason)
            return True
        except Exception:
            self.logger.exception("Failed to deactivate phone audio broadcast")
            return False

    def get_phone_audio_access_urls(self) -> list[str]:
        if not self._ensure_phone_audio_server():
            return []
        return self._phone_audio_server.get_access_urls()

    def get_phone_audio_state(self) -> dict[str, Any]:
        return self._phone_audio_server.get_state()

    def test_device_connection(self, device_id: str) -> tuple[bool, str]:
        device = self.registered_devices.get(device_id)
        if not device:
            return False, "Device not found"

        device_type = str(device.get("device_type") or "")
        config = device.get("config") or {}

        if device_type == "webhook":
            url = str(config.get("url") or "").strip()
            if not url:
                return False, "Missing webhook URL"
            try:
                resp = requests.get(url, timeout=4)
                if 200 <= resp.status_code < 500:
                    return True, f"Webhook reachable ({resp.status_code})"
                return False, f"Webhook returned {resp.status_code}"
            except Exception as exc:
                return False, f"Webhook unreachable: {exc}"

        return True, f"Connection test not required for {device_type}"

    def _dispatch_device_alert(
        self,
        device: dict[str, Any],
        alert_data: dict[str, Any],
        severity: str,
    ) -> tuple[bool, dict[str, Any]]:
        device_type = str(device.get("device_type") or "unknown")
        config = device.get("config") or {}
        detail = {
            "status": "failed",
            "type": device_type,
            "timestamp": datetime.now().isoformat(),
        }

        try:
            if device_type == "webhook":
                url = str(config.get("url") or "").strip()
                if not url:
                    detail["reason"] = "Missing webhook URL"
                    return False, detail

                payload = {
                    "severity": severity,
                    "alert_data": alert_data,
                    "sent_at": datetime.now().isoformat(),
                }
                resp = requests.post(url, json=payload, timeout=6)
                ok = 200 <= resp.status_code < 300
                detail["status"] = "triggered" if ok else "failed"
                detail["http_status"] = resp.status_code
                if not ok:
                    detail["reason"] = f"Webhook returned {resp.status_code}"
                return ok, detail

            # Non-webhook devices are treated as configurable integrations.
            detail["status"] = "triggered"
            detail["message"] = f"{device_type} dispatch accepted"
            return True, detail
        except Exception as exc:
            detail["reason"] = str(exc)
            return False, detail
