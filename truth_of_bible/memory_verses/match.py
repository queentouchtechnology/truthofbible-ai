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
  still counts as said;
- one long word written as two or three, or two or three words run together by
  someone speaking fast, are the same words.

The app shows words as they are heard with the same rules
(lib/src/users/bible/memory_verses/verse_match.dart): change both together.
"""

import re
import unicodedata
from difflib import SequenceMatcher

#: Two words of 4+ letters count as the same when this similar.
SIMILAR = 0.75
#: Words split or joined by the phone must agree more closely than that, and
#: each word in a joined one must really be there (this share of its letters).
SIMILAR_JOINED = 0.85
COVERED = 0.6
#: At most this many words are split or joined.
MAX_JOINED = 3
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


#: Letters a phone writes one way and a printed Bible another, though they sound alike.
_TAMIL = str.maketrans("ஜஸஷனணறளழ", "சசசநநரலல")
_DEVANAGARI = str.maketrans({"ँ": "ं", "़": None})
_ARABIC = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ـ": None})
#: Run together, a Tamil word's last consonant takes the next word's first vowel: அவள் ஒரு, அவளொரு.
_TAMIL_JOIN = str.maketrans({"்": None, "ஆ": "ா", "இ": "ி", "ஈ": "ீ", "உ": "ு", "ஊ": "ூ", "எ": "ெ", "ஏ": "ே", "ஐ": "ை",
							"ஒ": "ொ", "ஓ": "ோ"})
_VOWEL_SIGNS = re.compile("[\u064b-\u065f\u0670\u0591-\u05c7]")  # Arabic and Hebrew points


def sounds(word: str) -> str:
	"""A normalised word as it sounds, for spellings that differ only on paper."""
	first = next((ch for ch in word if ch > "\u02ff"), "")
	if "\u0b80" <= first <= "\u0bff":
		word = word.translate(_TAMIL)
		word = re.sub("^இ(?=[ரல])", "", word)  # இரட்சிப்பார், ரட்சிப்பார்
		return re.sub("[கசதப]்$", "", word)  # குமாரனைப், குமாரனை
	if "\u0900" <= first <= "\u097f":
		return word.translate(_DEVANAGARI)
	if "\u0590" <= first <= "\u06ff":
		return _VOWEL_SIGNS.sub("", word).translate(_ARABIC)
	return word


def _likeness(targets: tuple, heard: tuple) -> float:
	"""How alike these neighbouring words are (0-1); 0 when they don't count as the same."""
	if len(targets) == 1 and len(heard) == 1:
		a, b = targets[0], heard[0]
		if a == b:
			return 1.0
		sa, sb = sounds(a), sounds(b)
		if sa and sa == sb:
			return 0.99
		if same_word(a, b) or same_word(sa, sb):
			return min(0.98, SequenceMatcher(None, sa, sb, autojunk=False).ratio())
		return 0.0
	parts = [sounds(t).translate(_TAMIL_JOIN) for t in targets]
	a, b = "".join(parts), "".join(sounds(h).translate(_TAMIL_JOIN) for h in heard)
	if min(len(a), len(b)) < 4 or 2 * min(len(a), len(b)) / (len(a) + len(b)) < SIMILAR_JOINED:
		return 0.0
	m = SequenceMatcher(None, a, b, autojunk=False)
	ratio = m.ratio()
	if ratio < SIMILAR_JOINED:
		return 0.0
	if len(parts) > 1:  # a small word that was left out must not ride along on a long one
		there = [False] * len(a)
		for block in m.get_matching_blocks():
			there[block.a:block.a + block.size] = [True] * block.size
		at = 0
		for part in parts:
			if sum(there[at:at + len(part)]) < COVERED * len(part):
				return 0.0
			at += len(part)
	return min(0.97, ratio)


_SHAPES = [(1, 1)] + [(1, k) for k in range(2, MAX_JOINED + 1)] + [(k, 1) for k in range(2, MAX_JOINED + 1)]


def compare(target_text: str, heard_text: str) -> dict:
	"""Scores `heard_text` against `target_text`.

	Returns {"score": 0-100, "said": [bool per target word], "words": [the
	target's words as written], "total": n, "matched": k}. The match is the
	most words of the verse found in the heard words in the same order, where
	neighbouring words may be split or joined.
	"""
	target = words(target_text)
	shown = display_words(target_text)
	heard = words(heard_text)
	n, m = len(target), len(heard)
	if n == 0:
		return {"score": 0, "said": [], "words": [], "total": 0, "matched": 0}

	known = {}

	def like(i, a, j, b):
		key = (tuple(target[i:i + a]), tuple(heard[j:j + b]))
		if key not in known:
			known[key] = _likeness(*key)
		return known[key]

	# best[i][j] = (verse words matched, likeness, step) of target[i:] against heard[j:]
	nothing = (0, 0.0, None)
	best = [[nothing] * (m + 1) for _ in range(n + 1)]
	for i in range(n - 1, -1, -1):
		for j in range(m - 1, -1, -1):
			down, right = best[i + 1][j], best[i][j + 1]
			top = (down[0], down[1], (1, 0)) if down[:2] >= right[:2] else (right[0], right[1], (0, 1))
			for a, b in _SHAPES:
				if i + a > n or j + b > m:
					continue
				after = best[i + a][j + b]
				if after[0] + a < top[0]:
					continue
				k = like(i, a, j, b)
				if k and (after[0] + a, after[1] + k) > top[:2]:
					top = (after[0] + a, after[1] + k, (a, b))
			best[i][j] = top

	said = [False] * n
	i = j = 0
	while i < n and j < m and best[i][j][2]:
		a, b = best[i][j][2]
		if a and b:
			said[i:i + a] = [True] * a
		i, j = i + a, j + b

	matched = sum(said)
	return {
		"score": round(100 * matched / n),
		"said": said,
		"words": shown if len(shown) == n else target,
		"total": n,
		"matched": matched,
	}


def with_again(result: dict, again: dict) -> dict:
	"""`result` with the missed words that were said one by one afterwards: {place: what was heard}."""
	said = list(result["said"])
	for place, heard in again.items():
		if 0 <= place < len(said) and not said[place] and compare(result["words"][place], heard)["matched"]:
			said[place] = True
	matched = sum(said)
	total = result["total"]
	return {**result, "said": said, "matched": matched, "score": round(100 * matched / total) if total else 0}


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
