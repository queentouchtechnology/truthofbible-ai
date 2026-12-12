"""The app's Bible and module lists, built from data (no Frappe here, so it is testable anywhere).

Two files are served from the Bible folder (https://truthofbible.org/wp-content/uploads/bible/):

* library.json  — every downloadable module (Bibles, study tools, new modules), schema 2, read by app 1.4.1+.
* databases.json — the Bibles only, in the exact shape the older apps read (they cast every field strictly:
  never rename or drop a field here).

This replaces truthofbible-site deploy/library/build_library.py: the same reading of a Bible zip, the same
entries and the same order, so phones see the same list. engine.py feeds it from TOB Library Module rows.
"""

import datetime
import hashlib
import json
import os
import re
import sqlite3
import tempfile
import zipfile

BASE = "https://truthofbible.org/wp-content/uploads/bible/"
SCHEMA = 2
MIN_APP = "1.4.1"
# A Bible id is a table-name prefix in the phone's database (<id>_verses), so it stays simple.
CODE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,39}$")


def sha256(path):
	h = hashlib.sha256()
	with open(path, "rb") as f:
		while chunk := f.read(1 << 20):
			h.update(chunk)
	return h.hexdigest()


def licence_of(text):
	t = (text or "").lower()
	for key, name in (("public domain", "Public Domain"), ("cc by-sa", "CC BY-SA"), ("cc by sa", "CC BY-SA"),
					  ("cc by-nc", "CC BY-NC"), ("cc by-nd", "CC BY-ND"), ("cc by", "CC BY"), ("cc0", "CC0")):
		if key in t:
			return name
	return None


def read_bible(zip_path):
	"""What the Bible file says about itself: format, title, language, licence, size on the phone.

	Raises ValueError when the zip is broken or has no Bible database inside.
	"""
	out = {"format": "unknown", "title": None, "language": None, "licence": None, "attribution": None}
	try:
		z = zipfile.ZipFile(zip_path)
	except zipfile.BadZipFile as e:
		raise ValueError(f"not a zip file ({e})") from e
	with z:
		bad = z.testzip()
		if bad:
			raise ValueError(f"damaged file inside the zip: {bad}")
		members = [i for i in z.infolist() if i.filename.lower().endswith((".db", ".sqlite3", ".sqlite"))]
		if not members:
			raise ValueError("no database inside the zip")
		member = members[0]
		out["db_file"] = os.path.basename(member.filename)
		out["installed_size"] = member.file_size
		with tempfile.TemporaryDirectory() as tmp:
			db = z.extract(member, tmp)
			c = sqlite3.connect(db)
			try:
				tables = {r[0] for r in c.execute("select name from sqlite_master where type='table'")}
			except sqlite3.DatabaseError as e:
				c.close()
				raise ValueError(f"the database inside is not readable ({e})") from e
			if "info" in tables:  # MyBible layout (the Indian Bibles)
				info = dict(c.execute("select name, value from info"))
				out["format"] = "mybible"
				out["title"] = (info.get("description") or "").strip() or None
				out["language"] = (info.get("language") or "").strip().lower() or None
				detail = re.sub(r"<[^>]+>", " ", info.get("detailed_info") or "")
				out["licence"] = licence_of(detail)
				origin = re.search(r"https?://\S+", re.sub(r"<[^>]+>", " ", info.get("origin") or ""))
				out["attribution"] = ("Source: " + origin.group(0).rstrip(".,)")) if origin else None
			elif "Details" in tables:  # MySword-style Details row (the Indian Bibles named after their language)
				cur = c.execute('select * from "Details" limit 1')
				row = cur.fetchone() or ()
				info = {d[0].lower(): v for d, v in zip(cur.description, row)}
				out["format"] = "details"
				out["title"] = (info.get("title") or "").strip() or None
				out["language"] = (info.get("language") or "").strip().lower() or None
				comments = re.sub(r"<[^>]+>", " ", info.get("comments") or "")
				out["licence"] = licence_of(comments) or (
					"Free, non-commercial use" if "non-profit" in comments.lower() or "free of cost" in comments.lower() else None)
				publisher = re.sub(r"<[^>]+>", " ", str(info.get("publisher") or "")).strip()
				out["attribution"] = re.sub(r"\s+", " ", publisher) or None
			elif "translations" in tables:  # one-table-per-translation layout (the world Bibles)
				row = c.execute("select translation, title, license from translations limit 1").fetchone()
				out["format"] = "translations"
				if row:
					title = re.sub(r"^#\s*", "", row[1] or "")
					title = re.sub(r"^" + re.escape(row[0] or "") + r"\s*:\s*", "", title).strip()
					out["title"] = title or None
					out["licence"] = licence_of(row[2]) or ((row[2] or "").strip()[:80] or None)
			if not any(t.lower().endswith("verses") or t.lower() == "bible" for t in tables) and out["format"] == "unknown":
				c.close()
				raise ValueError("no Bible text found in the database")
			c.close()
	return out


# ------------------------------------------------------------------ entries


def bible_entry(b):
	"""library.json entry for a Bible row (a dict with the row's fields)."""
	rel = b["file"]
	return {
		"id": "bible/" + b["code"], "category": "bible", "code": b["code"],
		"title": b.get("title") or b["code"], "title_ta": b.get("title_ta") or None,
		"language": b.get("language") or "und", "format": b.get("format") or "unknown",
		"version": int(b.get("version") or 1), "updated": b.get("updated"),
		"file": rel, "download": BASE + rel, "size": int(b["size"]), "installed_size": int(b.get("installed_size") or 0),
		"db_file": b.get("db_file"), "sha256": b.get("sha256"), "licence": b.get("licence") or None,
		"attribution": b.get("attribution") or None, "recommended": bool(b.get("recommended")),
		"min_app": b.get("min_app") or MIN_APP,
	}


def legacy_entry(b):
	"""databases.json entry: the exact fields and order the older apps read."""
	rel = b["file"]
	return {
		"id": b["code"], "category": b.get("legacy_category") or rel.split("/", 1)[0],
		"filename": rel.rsplit("/", 1)[-1], "size": int(b["size"]),
		# kept as imported (the old list's own rounding); worked out again when the file changes
		"size_mb": float(b["size_mb"]) if b.get("size_mb") not in (None, "", 0) else round(int(b["size"]) / (1024 * 1024), 2),
		"last_modified": b.get("last_modified") or "", "download": BASE + rel,
	}


def study_entries(study, meta_study, state, today):
	"""Entries for the study tools (study/study_tools.json, published by the site deploy)."""
	out = []
	for t in study.get("tools", []):
		m = meta_study.get(t["id"], {})
		rel = "study/" + t["file"]
		key = "study/" + t["id"]
		old = state.get(key)
		if not old or old["sha256"] != t["sha256"]:
			state[key] = {"sha256": t["sha256"], "updated": today}
		out.append({
			"id": key, "category": m.get("category", "references"), "code": t["id"],
			"title": t["title"], "title_ta": m.get("title_ta"), "description": t["description"],
			"language": m.get("language", "any"), "format": "tob-study-1", "version": t["version"],
			"updated": state[key]["updated"], "file": rel, "download": BASE + rel, "size": t["size"],
			"installed_size": t["installed_size"], "db_file": t["db_file"], "tables": t["tables"],
			"sha256": t["sha256"], "licence": m.get("licence"),
			"recommended": bool(m.get("recommended")), "min_app": MIN_APP,
		})
	return out


def module_entries(mods, meta_modules, state, today):
	"""Entries for the new modules (modules/modules.json, published by the site deploy)."""
	out = []
	for t in mods.get("modules", []):
		m = meta_modules.get(t["id"], {})
		rel = "modules/" + t["file"]
		key = "modules/" + t["id"]
		old = state.get(key)
		if not old or old["sha256"] != t["sha256"]:
			state[key] = {"sha256": t["sha256"], "updated": today}
		out.append({
			"id": key, "category": t["category"], "code": t["id"], "title": t["title"],
			"title_ta": m.get("title_ta"), "description": t["description"], "language": t["language"],
			"format": t["format"], "version": t["version"], "updated": state[key]["updated"], "file": rel,
			"download": BASE + rel, "size": t["size"], "installed_size": t["installed_size"],
			"db_file": t["db_file"], "tables": t["tables"], "sha256": t["sha256"], "licence": t["licence"],
			"attribution": t.get("source"), "recommended": bool(m.get("recommended")), "min_app": MIN_APP,
		})
	return out


# ------------------------------------------------------------------ the two files


def build_library(modules, categories, language_names, language_order):
	"""library.json (without "generated"): the modules sorted as before, empty fields left out.

	language_names: {code: (name, native)}. language_order: codes shown first, in that order; the rest
	follow alphabetically by code.
	"""
	order = {c: i for i, c in enumerate(language_order)}
	cat_order = {c["id"]: i for i, c in enumerate(categories)}
	modules = [dict(m) for m in modules]
	modules.sort(key=lambda x: (cat_order.get(x["category"], 99), order.get(x["language"], 50), x["language"],
								not x["recommended"], x["title"].lower()))
	for x in modules:
		for k in [k for k, v in x.items() if v is None]:
			del x[k]
	used = sorted({x["language"] for x in modules} - {"any"}, key=lambda l: (order.get(l, 50), l))
	return {
		"schema": SCHEMA, "base": BASE,
		"categories": [c for c in categories if any(x["category"] == c["id"] for x in modules)],
		"languages": [{"code": l, "name": language_names.get(l, (l, l))[0], "native": language_names.get(l, (l, l))[1]}
					  for l in used],
		"modules": modules,
	}


def build_databases(bibles):
	"""databases.json: active Bibles in their saved order (rows carry legacy_order)."""
	def place(b):
		o = b.get("legacy_order")
		return (10**6 if o is None or o == "" else int(o), b["code"].lower())

	rows = sorted(bibles, key=place)
	return [legacy_entry(b) for b in rows]


def check_lists(library, databases):
	"""Problems that must stop a publish (an empty list here means it is safe)."""
	problems = []
	ids = [m["id"] for m in library["modules"]]
	dup = {i for i in ids if ids.count(i) > 1}
	if dup:
		problems.append("duplicate ids: " + ", ".join(sorted(dup)))
	codes = [d["id"].lower() for d in databases]
	dup = {i for i in codes if codes.count(i) > 1}
	if dup:
		problems.append("duplicate Bible codes: " + ", ".join(sorted(dup)))
	if not any(d["id"].upper() == "KJV" for d in databases):
		problems.append("KJV is missing: new phones download it on first start")
	if len(databases) < 1:
		problems.append("no Bibles to publish")
	for m in library["modules"]:
		for k in ("download", "sha256", "size", "file"):
			if not m.get(k):
				problems.append(f"{m['id']}: {k} is empty")
	return problems


def dumps_library(catalogue, now=None):
	body = dict(catalogue)
	body["generated"] = (now or datetime.datetime.now(datetime.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
	return json.dumps(body, ensure_ascii=False, separators=(",", ":"))


def dumps_databases(databases):
	return json.dumps(databases, ensure_ascii=False, indent=2)


def same_library(text_a, catalogue_b):
	"""True when the library.json text already holds this catalogue (ignoring "generated")."""
	try:
		a = json.loads(text_a) if text_a else {}
	except ValueError:
		return False
	a.pop("generated", None)
	return a == json.loads(json.dumps(catalogue_b, ensure_ascii=False))


def write_atomic(path, text):
	"""Write next to the target, then swap it in, so nginx never serves half a file."""
	tmp = path + ".tmp"
	with open(tmp, "w", encoding="utf-8") as f:
		f.write(text)
	os.chmod(tmp, 0o644)
	os.replace(tmp, path)
