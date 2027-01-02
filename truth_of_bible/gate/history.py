"""What the report Gate XP History shows. No site or database needed."""

#: source of a shop row in TOB Game XP Ledger -> what the admin reads
KINDS = {
	"gate_ride": "Ride or gift",
	"gate_buy": "Bought",
	"gate_back": "Given back",
	"gate_rent": "From properties",
}


def sources(kind: str | None) -> list[str]:
	"""The sources of a kind; every source when none (or an unknown one) is chosen."""
	return [s for s, name in KINDS.items() if name == kind] or list(KINDS)


def left_after(moves, now: dict) -> dict:
	"""{row name: XP left right after it}. `moves` = every ledger row (earned and spent) of these users up to this moment,
	newest first; `now` = {user: total XP - spent XP}. It goes backwards from today, so it ends at the real balance."""
	left, out = dict(now), {}
	for m in moves:
		have = left.get(m["user"], 0)
		out[m["name"]] = max(0, have)
		left[m["user"]] = have - int(m["xp"] or 0) + int(m["spent"] or 0)
	return out


def line(row: dict, left: int | None) -> dict:
	"""One line of the report: `spent` above zero went out, below zero came back."""
	spent = int(row["spent"] or 0)
	return {
		"creation": row["creation"], "user": row["user"], "full_name": row.get("full_name") or "",
		"title": row["title"] or "", "kind": KINDS.get(row["source"], row["source"]),
		"xp_spent": max(0, spent), "xp_back": max(0, -spent), "xp_left": left, "entry": row["name"],
	}
