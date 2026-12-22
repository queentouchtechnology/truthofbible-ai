"""Picks the For you slide in Explore → Bible tools. Pure: no database, so it is tested on its own."""

TABS = ("Daily", "Study", "Discover")


def split(text) -> list[str]:
	return [p.strip() for p in (text or "").split(",") if p.strip()]


def pick_for_you(tools: list[dict], taps: dict, kinds: dict, cats: dict, cfg: dict) -> list[dict]:
	"""tools: [{key, tab, order, starter, kinds:[..], cats:[..]}] (enabled only);
	taps: {tool key: days tapped}; kinds: {activity kind: count}; cats: {XP category: count};
	cfg: count, try_count, min_uses, weight_taps, weight_activity, weight_xp.
	Returns [{key, try}] most used first, then tools never used (the first try_count marked try)."""
	count = max(0, int(cfg.get("count") or 0))
	if not count or not tools:
		return []
	place = {t["key"]: (TABS.index(t["tab"]) if t["tab"] in TABS else 9, int(t.get("order") or 0)) for t in tools}
	uses = sum(int(v or 0) for v in taps.values()) + sum(int(v or 0) for v in kinds.values())
	if uses < int(cfg.get("min_uses") or 0):
		starters = sorted((t for t in tools if t.get("starter")), key=lambda t: place[t["key"]])
		return [{"key": t["key"], "try": False} for t in starters[:count]]

	wt, wa, wx = (int(cfg.get(k) or 0) for k in ("weight_taps", "weight_activity", "weight_xp"))

	def score(t):
		return (wt * int(taps.get(t["key"]) or 0)
				+ wa * sum(int(kinds.get(k) or 0) for k in t.get("kinds") or ())
				+ wx * sum(int(cats.get(c) or 0) for c in t.get("cats") or ()))

	scored = [(score(t), t) for t in tools]
	used = [t for s, t in sorted(scored, key=lambda st: (-st[0], place[st[1]["key"]])) if s > 0]
	fresh = sorted((t for s, t in scored if s <= 0), key=lambda t: (not t.get("starter"), place[t["key"]]))
	try_count = max(0, min(int(cfg.get("try_count") or 0), count))
	keep = used[: max(count - min(try_count, len(fresh)), 0)]
	out = [{"key": t["key"], "try": False} for t in keep]
	for i, t in enumerate(fresh[: count - len(out)]):
		out.append({"key": t["key"], "try": i < try_count})
	return out
