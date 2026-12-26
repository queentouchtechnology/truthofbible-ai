#!/usr/bin/env python3
"""Tells the owner on Telegram when Truth Of Bible can't be reached, and when it is back.

Runs once a minute on another machine than the app's server (see README.md): a server that is down can't tell
anyone itself. Python only, nothing to install. The Telegram bot and chat come from the environment, never from here."""

import json
import os
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

SITES = {
	"The app server": "https://learn.truthofbible.org/api/method/ping",
	"The website": "https://truthofbible.org/",
	"The community": "https://community.truthofbible.org/srv/status",
}
OUR_OWN_LINE = "https://www.google.com/generate_204"  # when this fails too, the fault is on this machine
TIMEOUT, FAILS_BEFORE_ALERT, AGAIN, CERT_DAYS = 15, 3, 6 * 3600, 10


def ask(url: str) -> str:
	"""Empty when it answers, else what went wrong."""
	try:
		with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "outside-check"}), timeout=TIMEOUT) as r:
			r.read(2048)
			return ""
	except urllib.error.HTTPError as e:
		return f"it answers with error {e.code}"
	except Exception as e:
		reason = getattr(e, "reason", e)
		if isinstance(reason, ssl.SSLCertVerificationError):
			return "its security certificate is not accepted"
		return f"no answer in {TIMEOUT} seconds" if isinstance(reason, TimeoutError) else "it can't be reached"


def cert_days(url: str):
	"""Days until the certificate ends; None when it can't be read."""
	host = urllib.parse.urlsplit(url).hostname
	try:
		with socket.create_connection((host, 443), timeout=TIMEOUT) as s, ssl.create_default_context().wrap_socket(s, server_hostname=host) as t:
			return int((ssl.cert_time_to_seconds(t.getpeercert()["notAfter"]) - time.time()) / 86400)
	except Exception:
		return None


def words(seconds: float) -> str:
	m = max(1, round(seconds / 60))
	return f"{m} minute{'' if m == 1 else 's'}" if m < 90 else f"{round(m / 60)} hours"


def step(state: dict, answers: dict, now: float) -> list:
	"""Changes `state` by one round of answers and returns the messages to send."""
	out = []
	for name, why in answers.items():
		s = state.setdefault(name, {"fails": 0, "since": None, "told": None})
		if why:
			s["fails"] += 1
			s["since"] = s["since"] or now
			if s["fails"] >= FAILS_BEFORE_ALERT and (not s["told"] or now - s["told"] >= AGAIN):
				out.append(f"🔴 {name} of Truth Of Bible is down: {why}. " + (f"Down for {words(now - s['since'])}." if s["told"] else f"{s['fails']} checks in a row failed."))
				s["told"] = now
		else:
			if s["told"]:
				out.append(f"🟢 {name} of Truth Of Bible works again. It was down for {words(now - s['since'])}.")
				state["outages"] = state.get("outages", 0) + 1
			s.update(fails=0, since=None, told=None)
	return out


def once_a_day(state: dict, days: dict, now: float) -> list:
	"""Certificates that end soon, and once a week a sign of life."""
	out = [f"🟠 The security certificate of {n.lower()} ends in {d} days. After that nobody can open it." for n, d in days.items() if d is not None and d <= CERT_DAYS]
	if now - state.get("alive_at", 0) >= 7 * 86400 - 3600:
		n = state.get("outages", 0)
		out.append("✅ The outside check of Truth Of Bible is running. " + ("Nothing went down since the last message." if not n else f"It found {n} outage{'' if n == 1 else 's'} since the last message."))
		state.update(alive_at=now, outages=0)
	return out


def send(text: str) -> bool:
	data = urllib.parse.urlencode({"chat_id": os.environ["TELEGRAM_CHAT"], "text": text}).encode()
	try:
		with urllib.request.urlopen(f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT']}/sendMessage", data=data, timeout=TIMEOUT) as r:
			return r.status == 200
	except Exception as e:
		print("Telegram didn't take the message:", type(e).__name__, file=sys.stderr)  # never the address: it holds the key
		return False


def main() -> None:
	path = os.path.join(os.environ.get("STATE_DIRECTORY", "."), "state.json")
	try:
		with open(path, encoding="utf8") as f:
			state = json.load(f)
	except (OSError, ValueError):
		state = {}
	now = time.time()
	with ThreadPoolExecutor(len(SITES)) as pool:
		answers = dict(zip(SITES, pool.map(ask, SITES.values())))
	if all(answers.values()) and ask(OUR_OWN_LINE):
		print("This machine has no internet; nothing counted.")
		return
	messages = [m for m in state.pop("unsent", [])] + step(state, answers, now)
	if now - state.get("daily_at", 0) >= 86400:
		state["daily_at"] = now
		messages += once_a_day(state, {n: cert_days(u) for n, u in SITES.items()}, now)
	state["unsent"] = [m for m in messages if not send(m)][-10:]  # tried again next minute
	with open(path + ".new", "w", encoding="utf8") as f:
		json.dump(state, f)
	os.replace(path + ".new", path)
	print("; ".join(f"{n}: {w or 'ok'}" for n, w in answers.items()))


if __name__ == "__main__":
	main()
