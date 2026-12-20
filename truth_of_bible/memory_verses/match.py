"""Checks a recitation against the verse — pure Python, no Frappe, so it is
unit-testable directly (tests/test_memory_verse_match.py).

The phone turns the user's voice into words (or the user types it); this
compares those words with the verse, in order, and scores the share of the
verse's words that were said. It works for every script: text is normalised
with Unicode rules (NFKC, case folding, punctuation and symbols removed), so
English, Tamil, Hindi, Chinese spaced text, Arabic and the rest are treated
the same way.

Forgiving on purpose — speech recognition is not perfect:
- punctuation, capitals and extra words (saying the reference first, "um")
  never count against the user;
- a word heard slightly differently (one letter, a name spelled another way)
  still counts as said.
"""

import unicodedata
from difflib import SequenceMatcher

#: Two words of 4+ letters count as the same when this similar.
SIMILAR = 0.75
#: Longest text ever compared (characters) — a verse is far shorter.
MAX_CHARS = 5000


def normalise_word(word: str) -> str:
	"""Lower-case letters, marks and digits only; everything else dropped."""
	word = unicodedata.normalize("NFKC", word or "").casefold()
	return "".join(ch for ch in word if unicodedata.category(ch)[0] in ("L", "M", "N"))


def words(text: str) -> list[str]:
	"""The text's words, normalised; empty ones (pure punctuation) dropped."""
	out = []
	for raw in (text or "")[:MAX_CHARS].split():
		w = normalise_word(raw)
		if w:
			out.append(w)
	return out


def display_words(text: str) -> list[str]:
	"""The text's words as written (for showing which were said), skipping
	tokens that are only punctuation, so it lines up with `words()`."""
	return [raw for raw in (text or "")[:MAX_CHARS].split() if normalise_word(raw)]


def _edit_distance_at_most_one(a: str, b: str) -> bool:
	if abs(len(a) - len(b)) > 1:
		return False
	if len(a) == len(b):
		return sum(x != y for x, y in zip(a, b)) <= 1
	if len(a) > len(b):
		a, b = b, a
	i = 0
	while i < len(a) and a[i] == b[i]:
		i += 1
	return a[i:] == b[i + 1:]


def same_word(target: str, heard: str) -> bool:
	if target == heard:
		return True
	shorter = min(len(target), len(heard))
	if shorter >= 4:
		return SequenceMatcher(None, target, heard).ratio() >= SIMILAR
	if shorter == 3:
		return _edit_distance_at_most_one(target, heard)
	return False


def compare(target_text: str, heard_text: str) -> dict:
	"""Scores `heard_text` against `target_text`.

	Returns {"score": 0-100, "said": [bool per target word], "words": [the
	target's words as written], "total": n, "matched": k}. The match is the
	longest run of the verse's words found in the heard words in the same
	order (a word-level longest common subsequence with forgiving equality).
	"""
	target = words(target_text)
	shown = display_words(target_text)
	heard = words(heard_text)
	n, m = len(target), len(heard)
	if n == 0:
		return {"score": 0, "said": [], "words": [], "total": 0, "matched": 0}

	# dp[i][j] = best match count of target[i:] against heard[j:]
	dp = [[0] * (m + 1) for _ in range(n + 1)]
	eq = [[same_word(target[i], heard[j]) for j in range(m)] for i in range(n)]
	for i in range(n - 1, -1, -1):
		row, below = dp[i], dp[i + 1]
		for j in range(m - 1, -1, -1):
			best = below[j] if below[j] >= row[j + 1] else row[j + 1]
			if eq[i][j] and below[j + 1] + 1 > best:
				best = below[j + 1] + 1
			row[j] = best

	said = [False] * n
	i = j = 0
	while i < n and j < m:
		if eq[i][j] and dp[i][j] == dp[i + 1][j + 1] + 1:
			said[i] = True
			i += 1
			j += 1
		elif dp[i + 1][j] >= dp[i][j + 1]:
			i += 1
		else:
			j += 1

	matched = sum(said)
	return {
		"score": round(100 * matched / n),
		"said": said,
		"words": shown if len(shown) == n else target,
		"total": n,
		"matched": matched,
	}


def review_gap(review_days: str, step: int) -> int:
	"""Days until the next review after `step` reviews (0 = just learned).
	`review_days` is the admin's list, e.g. "2,7,30"; the last gap repeats."""
	gaps = []
	for part in (review_days or "").split(","):
		try:
			value = int(part.strip())
		except ValueError:
			continue
		if value > 0:
			gaps.append(value)
	if not gaps:
		gaps = [2, 7, 30]
	return gaps[min(max(step, 0), len(gaps) - 1)]
