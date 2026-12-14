"""Strong's dictionary (public domain), as short English text ready to translate (no site needed).

`strongs.json.gz` holds {code: [gloss, meaning]} and is built from the same dictionaries.db the app downloads:

    python -m truth_of_bible.strongs.entries path/to/dictionaries.db

The app sends only a code and a language, never a text: what gets translated and shown to everybody
always comes from this file."""

import gzip
import html
import json
import os
import re
import sys

FILE = os.path.join(os.path.dirname(__file__), "strongs.json.gz")
CODE = re.compile(r"^[HG]\d{1,5}$")
MAX_MEANING = 3000
MAX_GLOSS = 80
_entries: dict | None = None

# The first line of these entries is a side meaning ("rulers, judges"); kept the same in the app's strongs_entry.dart.
GLOSSES = {
	"H430": "God; gods", "H433": "God; a god", "H3068": "the LORD (Jehovah, Yahweh), God's own name", "H136": "the Lord",
	"H7307": "spirit, wind, breath", "H5315": "soul, living being, life", "H3820": "heart, mind, will",
	"G2316": "God; a god", "G2962": "Lord, master", "G5547": "Christ, the Anointed One", "G4151": "Spirit, spirit, breath, wind",
	"G3056": "word, saying, message", "G25": "to love", "G4100": "to believe, to trust", "G2889": "world, universe",
}


def normal_code(code) -> str | None:
	"""h0026 -> H26; None when it isn't a Strong's number."""
	m = re.match(r"^\s*([HhGg])0*(\d{1,5})\s*$", str(code or ""))
	return f"{m.group(1).upper()}{m.group(2)}" if m else None


def get(code: str) -> tuple[str, str] | None:
	global _entries
	if _entries is None:
		with gzip.open(FILE, "rt", encoding="utf-8") as f:
			_entries = json.load(f)
	row = _entries.get(code)
	return (row[0], row[1]) if row else None


def _plain(fragment: str) -> str:
	return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


def _lines(fragment: str) -> list[str]:
	"""Nested lists become lines; two spaces per level."""
	out, depth, text = [], 0, ""

	def flush():
		nonlocal text
		t = _plain(text)
		if t:
			out.append("  " * max(depth - 1, 0) + t)
		text = ""

	for part in re.split(r"(</?(?:ol|ul|li|p|br)\b[^>]*>)", fragment):
		tag = re.match(r"</?(ol|ul|li|p|br)\b", part)
		if not tag:
			text += part
			continue
		flush()
		if tag.group(1) in ("ol", "ul"):
			depth += -1 if part.startswith("</") else 1
	flush()
	return out


def _is_label(lines: list[str], i: int) -> bool:
	"""A line that only introduces the ones under it: "(Qal)", "of persons", "individually"."""
	t = lines[i].strip()
	if t.startswith("("):
		return True
	parent = i + 1 < len(lines) and len(lines[i + 1]) - len(lines[i + 1].lstrip()) > len(lines[i]) - len(lines[i].lstrip())
	return parent and "," not in t and (t.startswith("of ") or t.endswith("ly") or t.endswith(":"))


def parse(data: str) -> tuple[str, str]:
	"""(gloss, meaning) of one dictionary row."""
	m = re.search(r"<strong>(?:BDB|Thayer) Definition</strong>:?(.*?)(?=<p>(?:Origin|TWOT|TDNT|Part\(s\))|<p><strong>Strong's|$)", data, re.S)
	lines = _lines(m.group(1)) if m else []
	m = re.search(r"<strong>Strong's Definition</strong>:(.*?)(?:</p>|$)", data, re.S)
	strongs = _plain(m.group(1)) if m else ""
	if not lines and not strongs:
		lines = _lines(data)
	gloss = next((x.strip() for i, x in enumerate(lines) if not _is_label(lines, i)), "") or (lines[0].strip() if lines else strongs)
	if len(gloss) > MAX_GLOSS:
		gloss = re.split(r"[;:]", gloss)[0]
	if len(gloss) > MAX_GLOSS:
		gloss = gloss[:MAX_GLOSS].rsplit(" ", 1)[0].rstrip(",") + "…"
	meaning = "\n".join(lines) or strongs
	if len(meaning) > MAX_MEANING:
		meaning = meaning[:MAX_MEANING].rsplit("\n", 1)[0]
	return gloss, meaning


def build(db_path: str) -> dict:
	import sqlite3

	with sqlite3.connect(db_path) as db:
		rows = db.execute("select word, data from dictionary").fetchall()
	out = {word: list(parse(data)) for word, data in rows if CODE.match(word)}
	for code, gloss in GLOSSES.items():
		out[code][0] = gloss
	return out


if __name__ == "__main__":
	result = build(sys.argv[1])
	with open(FILE, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as f:
		f.write(json.dumps(result, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8"))
	print(len(result), "entries")
