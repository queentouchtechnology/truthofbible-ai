"""Bible Library management in Frappe desk: upload, check, publish, archive.

The Bible folder (/var/www/truthofbible/bible on the server, served by tob-web nginx as
https://truthofbible.org/wp-content/uploads/bible/) is mounted into the Frappe container, so Frappe
puts zips there and writes the two lists the apps read:

* library.json   — every module (app 1.4.1+)
* databases.json — the Bibles, in the shape older apps read

Flow: a TOB Library Module row is saved → an uploaded zip is checked in the background and moved into
the folder → a minute after the last change both lists are rebuilt, written whole (never half a file) and
the Cloudflare cache for them is cleared. Every step leaves a comment on the row's timeline.

Nothing is written until TOB Library Settings → "Frappe builds the lists" is on, so the import can be
checked first. Study tools and new modules keep their own pipeline (truthofbible-site deploy); their
entries are read from study/study_tools.json and modules/modules.json in the folder at each publish.
"""

import datetime
import json
import os
import shutil

import frappe
from frappe import _
from frappe.utils import add_days, get_datetime, now_datetime, nowdate

from . import catalogue as C

MODULE = "TOB Library Module"
SETTINGS = "TOB Library Settings"
LOG = "TOB Library Publish"
KEEP_LOGS = 50
QUIET_SECONDS = 60  # publish once, a minute after the last change
LIST_FILES = ("library.json", "databases.json")
FIELDS = ["name", "code", "title", "title_ta", "language", "format", "version", "updated", "file", "size", "size_mb",
		  "installed_size", "db_file", "sha256", "licence", "attribution", "recommended", "min_app", "legacy_category",
		  "legacy_order", "last_modified", "status", "active"]


def _settings():
	return frappe.get_single(SETTINGS)  # fresh: the minute tick must see the latest flags


def _root():
	return (_settings().bible_root or "/var/www/truthofbible/bible").rstrip("/")


def _folder_problem():
	root = _root()
	if not os.path.isdir(root):
		return _("The Bible folder {0} isn't reachable from Frappe (is it mounted into the container?)").format(root)
	if not os.access(root, os.W_OK):
		return _("Frappe can't write to the Bible folder {0} (check its owner).").format(root)
	return None


def _comment(doctype, name, text):
	try:
		frappe.get_doc(doctype, name).add_comment("Info", text)
	except Exception:
		frappe.log_error(title="TOB Library comment")


def mark_changed():
	"""Ask for a publish; the minute tick does it once things are quiet."""
	frappe.db.set_single_value(SETTINGS, {"publish_pending": 1, "last_change": now_datetime()})


def _now_str():
	return now_datetime().strftime("%Y-%m-%d %H:%M:%S")


# ------------------------------------------------------------------ upload check


def enqueue_upload(name):
	frappe.enqueue("truth_of_bible.library.engine.process_upload", name=name, queue="long", timeout=900,
				   job_id=f"tob_library_upload::{name}", deduplicate=True, enqueue_after_commit=True)


def process_upload(name):
	"""Check the uploaded zip, move it into the Bible folder, fill in the row from the file."""
	doc = frappe.get_doc(MODULE, name)
	url = doc.upload
	if not url:
		return
	file_name = frappe.db.get_value("File", {"file_url": url, "attached_to_doctype": MODULE, "attached_to_name": name}) \
		or frappe.db.get_value("File", {"file_url": url})
	try:
		problem = _folder_problem()
		if problem:
			raise ValueError(problem)
		if not file_name:
			raise ValueError(_("The uploaded file can't be found. Please upload it again."))
		src = frappe.get_doc("File", file_name).get_full_path()
		if not src.lower().endswith(".zip"):
			raise ValueError(_("Upload a .zip file (the same kind the app downloads)."))
		details = C.read_bible(src)
		digest = C.sha256(src)
		size = os.path.getsize(src)
		rel = f"{doc.folder or 'global'}/{doc.code}.zip"
		root = _root()
		dest = os.path.join(root, rel)
		os.makedirs(os.path.dirname(dest), exist_ok=True)
		changed = digest != (doc.sha256 or "") or rel != (doc.file or "")
		if changed:
			old = os.path.join(root, doc.file) if doc.file else dest
			if os.path.isfile(old):
				doc.archive_path = _archive(old)
			tmp = dest + ".tmp"
			shutil.copyfile(src, tmp)
			os.chmod(tmp, 0o644)
			if C.sha256(tmp) != digest:
				os.remove(tmp)
				raise ValueError(_("The copy in the Bible folder didn't match the upload. Nothing was changed."))
			os.replace(tmp, dest)
			doc.version = (int(doc.version or 0) + 1) if doc.sha256 else 1
			doc.updated = nowdate()
			doc.last_modified = _now_str()
			doc.size_mb = round(size / (1024 * 1024), 2)
		doc.file = rel
		doc.size = size
		doc.sha256 = digest
		doc.installed_size = details.get("installed_size")
		doc.db_file = details.get("db_file")
		doc.format = details.get("format")
		doc.title = doc.title or details.get("title") or doc.code
		doc.licence = doc.licence or details.get("licence")
		doc.attribution = doc.attribution or details.get("attribution")
		doc.legacy_category = doc.folder or "global"
		if doc.legacy_order in (None, ""):
			doc.legacy_order = (frappe.db.sql(f"select max(legacy_order) from `tab{MODULE}`")[0][0] or 0) + 1
		doc.min_app = doc.min_app or C.MIN_APP
		doc.upload = None
		doc.last_error = None
		doc.status = "Checking" if doc.active else "Draft"
		doc.flags.from_engine = True
		doc.save(ignore_permissions=True)
		frappe.delete_doc("File", file_name, ignore_permissions=True, force=True)
		note = ""
		if details.get("language") and details["language"] != doc.language:
			note = _(" The file says its language is “{0}”; the row says “{1}”.").format(details["language"], doc.language)
		_comment(MODULE, name, _("File checked and placed at {0} · {1} MB · version {2}.{3}").format(
			rel, round(size / (1024 * 1024), 2), doc.version, note) if changed else
			_("Same file as before: nothing to replace.{0}").format(note))
		if doc.active:
			mark_changed()
		frappe.db.commit()
	except Exception as e:
		frappe.db.rollback()
		if not isinstance(e, ValueError):
			frappe.log_error(title=f"TOB Library upload {name}")
		frappe.db.set_value(MODULE, name, {"status": "Failed", "last_error": str(e)[:1000]}, update_modified=False)
		_comment(MODULE, name, _("Check failed: {0}. The live file and lists were not changed.").format(e))
		frappe.db.commit()


def _archive(path):
	"""Move a file into <root>/_archive/ (not served: nginx denies it) and return the new relative path."""
	root = _root()
	rel = os.path.relpath(path, root)
	stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
	target = os.path.join(root, "_archive", f"{rel}.{stamp}")
	os.makedirs(os.path.dirname(target), exist_ok=True)
	shutil.move(path, target)
	return os.path.relpath(target, root)


def unarchive(name):
	"""A row made Active again after its file was archived: put the file back."""
	doc = frappe.get_doc(MODULE, name)
	if not (doc.archived and doc.archive_path and doc.file):
		return
	root = _root()
	src, dest = os.path.join(root, doc.archive_path), os.path.join(root, doc.file)
	if os.path.isfile(src) and not os.path.exists(dest):
		os.makedirs(os.path.dirname(dest), exist_ok=True)
		shutil.move(src, dest)
	frappe.db.set_value(MODULE, name, {"archived": 0, "archive_path": None}, update_modified=False)
	_comment(MODULE, name, _("File put back from the archive."))
	mark_changed()
	frappe.db.commit()


# ------------------------------------------------------------------ publish


def _lists(s):
	"""Both lists from the rows and the folder; problems stop the publish."""
	root = _root()
	rows = frappe.get_all(MODULE, filters={"active": 1}, fields=FIELDS, order_by="legacy_order asc")
	problems, bibles = [], []
	for r in rows:
		for k, v in r.items():
			if isinstance(v, (datetime.date, datetime.datetime)):
				r[k] = v.isoformat()  # Date fields come back as dates; the lists hold "YYYY-MM-DD" text
		if not r.file or not r.sha256:
			continue  # not uploaded yet
		path = os.path.join(root, r.file)
		if not os.path.isfile(path):
			problems.append(_("{0}: file {1} is missing on the server").format(r.code, r.file))
			continue
		if os.path.getsize(path) != int(r.size or 0):
			problems.append(_("{0}: file {1} has a different size from the row").format(r.code, r.file))
			continue
		bibles.append(r)
	state = json.loads(s.state_json or "{}")
	today = nowdate()
	entries = [C.bible_entry(b) for b in bibles]
	study_path = os.path.join(root, "study", "study_tools.json")
	if os.path.isfile(study_path):
		entries += C.study_entries(json.load(open(study_path, encoding="utf-8")), json.loads(s.meta_study or "{}"), state, today)
	mods_path = os.path.join(root, "modules", "modules.json")
	if os.path.isfile(mods_path):
		entries += C.module_entries(json.load(open(mods_path, encoding="utf-8")), json.loads(s.meta_modules or "{}"), state, today)
	names = {l.code: (l.language_name or l.code, l.native_name or l.language_name or l.code) for l in s.languages}
	order = [c.strip() for c in (s.language_order or "").split(",") if c.strip()]
	library = C.build_library(entries, json.loads(s.categories or "[]"), names, order)
	databases = C.build_databases(bibles)
	problems += C.check_lists(library, databases)
	return library, databases, bibles, state, problems


@frappe.whitelist()
def publish_now():
	frappe.only_for("System Manager")
	return publish(reason="Published by " + (frappe.session.user or "?"))


def publish(reason="auto"):
	s = frappe.get_doc(SETTINGS)
	if not s.enabled:
		return {"ok": False, "message": _("Switched off: TOB Library Settings → Frappe builds the lists.")}
	cache = frappe.cache()
	if not cache.set("tob_library_publishing", 1, nx=True, ex=300):
		return {"ok": False, "message": _("A publish is already running.")}
	started = now_datetime()
	try:
		problem = _folder_problem()
		if problem:
			return _finish(False, problem)
		library, databases, bibles, state, problems = _lists(s)
		if problems:
			return _finish(False, _("Not published: ") + "; ".join(problems[:10]))
		root = _root()
		lib_path, db_path = os.path.join(root, "library.json"), os.path.join(root, "databases.json")
		old_lib = open(lib_path, encoding="utf-8").read() if os.path.exists(lib_path) else ""
		old_db = open(db_path, encoding="utf-8").read() if os.path.exists(db_path) else ""
		lib_changed = not C.same_library(old_lib, library)
		try:
			db_changed = json.loads(old_db or "null") != databases
		except ValueError:
			db_changed = True
		lib_text = C.dumps_library(library) if lib_changed else old_lib
		db_text = C.dumps_databases(databases) if db_changed else old_db
		if lib_changed or db_changed:
			_backup(old_lib, old_db, f"Before: {reason}")
			if db_changed:
				C.write_atomic(db_path, db_text)
			if lib_changed:
				C.write_atomic(lib_path, lib_text)
			log = frappe.get_doc({"doctype": LOG, "published_at": now_datetime(), "published_by": frappe.session.user,
								  "reason": reason[:140], "bible_count": len(databases), "module_count": len(library["modules"]),
								  "library_json": lib_text, "databases_json": db_text, "kind": "Published"})
			log.insert(ignore_permissions=True)
			purge = _purge_cloudflare()
		else:
			purge = ""
		frappe.db.set_single_value(SETTINGS, "state_json", json.dumps(state, ensure_ascii=False))
		_mark_rows(bibles, reason)
		changed = ", ".join(n for n, c in (("library.json", lib_changed), ("databases.json", db_changed)) if c) or _("no change")
		return _finish(True, _("{0}: {1} Bibles, {2} modules · {3}{4}").format(
			reason, len(databases), len(library["modules"]), changed, purge), started)
	except Exception:
		frappe.log_error(title="TOB Library publish")
		return _finish(False, _("Publish failed; see Error Log. The live lists were not changed."))
	finally:
		cache.delete("tob_library_publishing")


def _finish(ok, message, started=None):
	values = {"last_result": message[:1000]}
	if ok:
		values["last_published_at"] = now_datetime()
		# a change saved while this publish ran keeps its pending flag
		last = frappe.db.get_single_value(SETTINGS, "last_change")
		if not last or not started or get_datetime(last) <= started:
			values["publish_pending"] = 0
	frappe.db.set_single_value(SETTINGS, values)
	_comment(SETTINGS, SETTINGS, message)
	frappe.db.commit()
	return {"ok": ok, "message": message}


def _mark_rows(bibles, reason):
	live = {b.name for b in bibles}
	now = now_datetime()
	for r in frappe.get_all(MODULE, fields=["name", "status", "active"]):
		if r.name in live and r.status != "Published":
			frappe.db.set_value(MODULE, r.name, {"status": "Published", "published_at": now, "last_error": None},
								update_modified=False)
			_comment(MODULE, r.name, _("Live on phones. {0}.").format(reason))
		elif not r.active and r.status == "Published":
			frappe.db.set_value(MODULE, r.name, "status", "Inactive", update_modified=False)
			_comment(MODULE, r.name, _("Taken out of both lists. Phones that have it keep it. {0}.").format(reason))


def _backup(lib_text, db_text, reason):
	"""The lists as they were, so "Restore this version" can always go back one step."""
	if not (lib_text or db_text):
		return
	if frappe.db.exists(LOG, {"library_json": lib_text, "databases_json": db_text}):
		return
	frappe.get_doc({"doctype": LOG, "published_at": now_datetime(), "published_by": frappe.session.user,
					"reason": reason[:140], "library_json": lib_text, "databases_json": db_text, "kind": "Backup"}
				   ).insert(ignore_permissions=True)


def _purge_cloudflare():
	s = _settings()
	zone = (s.cloudflare_zone_id or "").strip()
	token = s.get_password("cloudflare_token", raise_exception=False) if s.cloudflare_token else None
	if not (zone and token):
		return _(" · Cloudflare not set: phones see it within a day")
	import requests
	urls = [C.BASE + f for f in LIST_FILES]
	try:
		r = requests.post(f"https://api.cloudflare.com/client/v4/zones/{zone}/purge_cache",
						  headers={"Authorization": f"Bearer {token}"}, json={"files": urls}, timeout=20)
		if r.ok and r.json().get("success"):
			return _(" · Cloudflare cache cleared")
		return _(" · Cloudflare purge failed ({0}): phones see it within a day").format(r.status_code)
	except Exception as e:
		return _(" · Cloudflare purge failed ({0}): phones see it within a day").format(type(e).__name__)


# ------------------------------------------------------------------ restore


@frappe.whitelist()
def restore(log_name):
	"""Put a saved version of both lists back, and pause auto-publish so it stays."""
	frappe.only_for("System Manager")
	log = frappe.get_doc(LOG, log_name)
	problem = _folder_problem()
	if problem:
		frappe.throw(problem)
	root = _root()
	lib_path, db_path = os.path.join(root, "library.json"), os.path.join(root, "databases.json")
	current_lib = open(lib_path, encoding="utf-8").read() if os.path.exists(lib_path) else ""
	current_db = open(db_path, encoding="utf-8").read() if os.path.exists(db_path) else ""
	_backup(current_lib, current_db, f"Before restoring {log_name}")
	if log.databases_json:
		json.loads(log.databases_json)
		C.write_atomic(db_path, log.databases_json)
	if log.library_json:
		json.loads(log.library_json)
		C.write_atomic(lib_path, log.library_json)
	purge = _purge_cloudflare()
	frappe.db.set_single_value(SETTINGS, {"auto_publish": 0, "publish_pending": 0})
	msg = _("Restored the lists from {0} ({1}){2}. Auto-publish is paused: fix the rows, then turn it back on.").format(
		log_name, log.reason or "", purge)
	_comment(SETTINGS, SETTINGS, msg)
	frappe.db.commit()
	return msg


# ------------------------------------------------------------------ scheduler


def tick():
	"""Every minute: publish once nothing has changed for a minute."""
	try:
		s = _settings()
		if not (s.enabled and s.auto_publish and s.publish_pending):
			return
		if s.last_change and (now_datetime() - get_datetime(s.last_change)).total_seconds() < QUIET_SECONDS:
			return
		publish(reason="Auto-published")
	except Exception:
		frappe.log_error(title="TOB Library tick")


def archive_sweep():
	"""Daily: files of rows switched off for N days go to the archive (never deleted)."""
	s = _settings()
	if not s.enabled or _folder_problem():
		return
	days = int(s.archive_after_days or 7)
	cutoff = add_days(now_datetime(), -days)
	root = _root()
	for r in frappe.get_all(MODULE, filters={"active": 0, "archived": 0, "inactive_since": ["<", cutoff]},
							fields=["name", "file"]):
		path = os.path.join(root, r.file) if r.file else None
		if path and os.path.isfile(path):
			rel = _archive(path)
			frappe.db.set_value(MODULE, r.name, {"archived": 1, "archive_path": rel}, update_modified=False)
			_comment(MODULE, r.name, _("File moved to the archive after {0} days switched off.").format(days))
		else:
			frappe.db.set_value(MODULE, r.name, "archived", 1, update_modified=False)
	frappe.db.commit()
	# old backups beyond the last KEEP_LOGS
	old = frappe.get_all(LOG, order_by="creation desc", pluck="name", start=KEEP_LOGS, page_length=1000)
	for n in old:
		frappe.delete_doc(LOG, n, ignore_permissions=True, force=True)
	frappe.db.commit()


@frappe.whitelist()
def delete_permanently(name):
	"""Only for a row that is switched off and archived: removes the archived file and the row."""
	frappe.only_for("System Manager")
	doc = frappe.get_doc(MODULE, name)
	if doc.active or not doc.archived:
		frappe.throw(_("Untick Active and wait for the archive first."))
	if doc.archive_path:
		path = os.path.join(_root(), doc.archive_path)
		if os.path.isfile(path):
			os.remove(path)
	doc.flags.allow_delete = True
	doc.delete(ignore_permissions=True)
	frappe.db.commit()
	return _("{0} deleted.").format(name)


# ------------------------------------------------------------------ deploy + import


def publish_from_deploy():
	"""Called by the site deploy after study tools / modules change (bench execute)."""
	result = publish(reason="Site deploy (study tools / modules)")
	print(result.get("message"))
	return result


def _seed():
	return json.load(open(os.path.join(os.path.dirname(__file__), "meta_seed.json"), encoding="utf-8"))


@frappe.whitelist()
def import_current():
	"""One time: rows from the lists already in the Bible folder. Nothing is re-uploaded."""
	frappe.only_for("System Manager")
	if frappe.db.count(MODULE):
		frappe.throw(_("Rows exist already: the import runs only once."))
	problem = _folder_problem()
	root = _root()
	if problem and not os.path.isdir(root):
		frappe.throw(problem)
	library = json.load(open(os.path.join(root, "library.json"), encoding="utf-8"))
	legacy = json.load(open(os.path.join(root, "databases.json"), encoding="utf-8"))
	seed = _seed()
	in_library = {m["code"]: m for m in library["modules"] if m["category"] == "bible"}
	added, read_again = 0, []
	for i, b in enumerate(legacy):
		m = in_library.get(b["id"])
		rel = b["download"].split("/wp-content/uploads/bible/", 1)[1]
		row = {"doctype": MODULE, "code": b["id"], "folder": rel.split("/", 1)[0] if "/" in rel else "global",
			   "file": rel, "size": b["size"], "size_mb": b.get("size_mb"), "legacy_category": b["category"],
			   "legacy_order": i, "last_modified": b.get("last_modified"), "active": 1, "status": "Published",
			   "published_at": now_datetime()}
		if m:
			row.update(title=m.get("title"), title_ta=m.get("title_ta"), language=m.get("language"), format=m.get("format"),
					   version=m.get("version"), updated=m.get("updated"), installed_size=m.get("installed_size"),
					   db_file=m.get("db_file"), sha256=m.get("sha256"), licence=m.get("licence"),
					   attribution=m.get("attribution"), recommended=1 if m.get("recommended") else 0,
					   min_app=m.get("min_app"))
		else:  # in the old list only: read the file itself
			path = os.path.join(root, rel)
			d = C.read_bible(path) if os.path.isfile(path) else {}
			row.update(title=d.get("title") or b["id"], language=d.get("language") or "und", format=d.get("format"),
					   version=1, updated=(b.get("last_modified") or nowdate())[:10], installed_size=d.get("installed_size"),
					   db_file=d.get("db_file"), sha256=C.sha256(path) if os.path.isfile(path) else None,
					   licence=d.get("licence"), attribution=d.get("attribution"), min_app=C.MIN_APP)
			read_again.append(b["id"])
		doc = frappe.get_doc(row)
		doc.flags.from_engine = True
		doc.insert(ignore_permissions=True)
		added += 1
	# settings: categories, languages and the study/module details from the site's meta.json
	s = frappe.get_doc(SETTINGS)
	s.categories = json.dumps(seed["categories"], ensure_ascii=False, indent=1)
	s.language_order = ",".join(seed["language_order"])
	s.set("languages", [])
	for code, (name, native) in seed["languages"].items():
		s.append("languages", {"code": code, "language_name": name, "native_name": native})
	s.meta_study = json.dumps(seed.get("study", {}), ensure_ascii=False, indent=1)
	s.meta_modules = json.dumps(seed.get("modules", {}), ensure_ascii=False, indent=1)
	s.state_json = json.dumps({m["id"]: {"sha256": m["sha256"], "updated": m["updated"]}
							   for m in library["modules"] if m["category"] != "bible"}, ensure_ascii=False)
	s.bible_root = root
	s.flags.ignore_permissions = True
	s.save()
	_backup(open(os.path.join(root, "library.json"), encoding="utf-8").read(),
			open(os.path.join(root, "databases.json"), encoding="utf-8").read(), "Lists at import")
	msg = _("Imported {0} Bibles.").format(added) + (
		_(" Read from their files (not in library.json): {0}.").format(", ".join(read_again)) if read_again else "")
	_comment(SETTINGS, SETTINGS, msg)
	frappe.db.commit()
	return msg


@frappe.whitelist()
def dry_run():
	"""What a publish would write, without writing: counts and whether each file would change."""
	frappe.only_for("System Manager")
	s = frappe.get_doc(SETTINGS)
	problem = _folder_problem()
	if problem:
		return {"ok": False, "message": problem}
	library, databases, bibles, state, problems = _lists(s)
	root = _root()
	lib_path, db_path = os.path.join(root, "library.json"), os.path.join(root, "databases.json")
	old_lib = open(lib_path, encoding="utf-8").read() if os.path.exists(lib_path) else ""
	old_db = open(db_path, encoding="utf-8").read() if os.path.exists(db_path) else ""
	try:
		db_same = json.loads(old_db or "null") == databases
	except ValueError:
		db_same = False
	return {"ok": not problems, "problems": problems, "bibles": len(databases), "modules": len(library["modules"]),
			"library_json_changes": not C.same_library(old_lib, library), "databases_json_changes": not db_same}
