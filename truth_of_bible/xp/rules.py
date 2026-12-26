"""The parts of XP and Faith Points that need no site or database, so they can be tested on their own."""

import random


def pick_missions(enabled: list, seed: str, per_day: int, can_do) -> list:
	"""The day's missions for one person: the same all day, only ones they can do, never two counting the same thing."""
	order = list(enabled)
	random.Random(seed).shuffle(order)
	seen, out = set(), []
	for m in order:
		if len(out) >= per_day:
			break
		if m["activity"] in seen or not can_do(m["activity"]):
			continue
		seen.add(m["activity"])
		out.append(m)
	return out


def streak_bonuses(current: int, bonuses: list) -> list:
	"""(days, points) of every streak bonus this streak has reached. One missed on its own day is still given later."""
	return [(days, points) for days, points in bonuses if points > 0 and 0 < days <= current]
