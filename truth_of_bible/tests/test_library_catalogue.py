"""Bible Library lists (pure functions; no site or database needed).

    python -m unittest truth_of_bible.tests.test_library_catalogue
"""

import json
import os
import sqlite3
import tempfile
import unittest
import zipfile

from truth_of_bible.library import catalogue as C


def bible_row(code, **kw):
	row = {"code": code, "title": code, "language": "en", "format": "translations", "version": 1, "updated": "2026-07-14",
		   "file": f"global/{code}.zip", "size": 1000, "installed_size": 5000, "db_file": f"{code}.db",
		   "sha256": "ab" * 32, "recommended": False, "min_app": "1.4.1", "legacy_category": "global",
		   "last_modified": "2026-07-14 11:18:26"}
	row.update(kw)
	return row


def make_zip(folder, name, build_db):
	db = os.path.join(folder, name + ".db")
	c = sqlite3.connect(db)
	build_db(c)
	c.commit()
	c.close()
	path = os.path.join(folder, name + ".zip")
	with zipfile.ZipFile(path, "w") as z:
		z.write(db, name + ".db")
	return path


class ReadBibleTest(unittest.TestCase):
	def test_mybible_layout(self):
		with tempfile.TemporaryDirectory() as d:
			def db(c):
				c.execute("create table info (name text, value text)")
				c.executemany("insert into info values (?, ?)", [("description", "Hindi Bible"), ("language", "HI"),
																   ("detailed_info", "<p>Public Domain</p>"), ("origin", "see https://example.org/x.")])
				c.execute("create table verses (book_number int, chapter int, verse int, text text)")
			d_ = C.read_bible(make_zip(d, "hindi", db))
			self.assertEqual((d_["format"], d_["title"], d_["language"], d_["licence"]), ("mybible", "Hindi Bible", "hi", "Public Domain"))
			self.assertEqual(d_["attribution"], "Source: https://example.org/x")
			self.assertEqual(d_["db_file"], "hindi.db")

	def test_translations_layout(self):
		with tempfile.TemporaryDirectory() as d:
			def db(c):
				c.execute("create table translations (translation text, title text, license text)")
				c.execute("insert into translations values ('KJV', '# KJV: King James Version', 'Public Domain')")
				c.execute("create table KJV_verses (id int)")
			d_ = C.read_bible(make_zip(d, "KJV", db))
			self.assertEqual((d_["format"], d_["title"], d_["licence"]), ("translations", "King James Version", "Public Domain"))

	def test_not_a_zip(self):
		with tempfile.TemporaryDirectory() as d:
			p = os.path.join(d, "x.zip")
			open(p, "wb").write(b"hello")
			with self.assertRaises(ValueError):
				C.read_bible(p)

	def test_zip_without_database(self):
		with tempfile.TemporaryDirectory() as d:
			p = os.path.join(d, "x.zip")
			with zipfile.ZipFile(p, "w") as z:
				z.writestr("readme.txt", "no db")
			with self.assertRaises(ValueError):
				C.read_bible(p)


class ListsTest(unittest.TestCase):
	def test_old_list_keeps_order_and_shape(self):
		rows = [bible_row("KJV", legacy_order=1), bible_row("ACV", legacy_order=0, size_mb=1.55), bible_row("NEW")]
		out = C.build_databases(rows)
		self.assertEqual([b["id"] for b in out], ["ACV", "KJV", "NEW"])  # position 0 counts; new ones last
		self.assertEqual(list(out[0]), ["id", "category", "filename", "size", "size_mb", "last_modified", "download"])
		self.assertEqual(out[0]["size_mb"], 1.55)  # kept as imported
		self.assertEqual(out[0]["download"], C.BASE + "global/ACV.zip")

	def test_library_order_and_empty_fields(self):
		entries = [C.bible_entry(bible_row("BBB", language="hi")), C.bible_entry(bible_row("AAA", recommended=True)),
				   C.bible_entry(bible_row("KJV", title="King James"))]
		cat = C.build_library(entries, [{"id": "bible", "title": "Bibles"}], {"en": ("English", "English"), "hi": ("Hindi", "हिन्दी")}, ["en"])
		self.assertEqual([m["code"] for m in cat["modules"]], ["AAA", "KJV", "BBB"])  # language order, recommended, title
		self.assertNotIn("title_ta", cat["modules"][0])
		self.assertEqual([l["code"] for l in cat["languages"]], ["en", "hi"])
		self.assertEqual(cat["languages"][1]["native"], "हिन्दी")

	def test_problems_stop_a_publish(self):
		dbs = C.build_databases([bible_row("ACV"), bible_row("acv")])
		problems = C.check_lists({"modules": []}, dbs)
		self.assertTrue(any("duplicate" in p for p in problems))
		self.assertTrue(any("KJV" in p for p in problems))
		self.assertEqual(C.check_lists({"modules": [C.bible_entry(bible_row("KJV"))]}, C.build_databases([bible_row("KJV")])), [])

	def test_same_library_ignores_generated(self):
		cat = C.build_library([C.bible_entry(bible_row("KJV"))], [{"id": "bible", "title": "Bibles"}], {}, ["en"])
		self.assertTrue(C.same_library(C.dumps_library(cat), cat))
		changed = json.loads(json.dumps(cat))
		changed["modules"][0]["version"] = 2
		self.assertFalse(C.same_library(C.dumps_library(cat), changed))

	def test_bible_codes(self):
		for ok in ("KJV", "hindi", "TAMIRV2019", "FreJND"):
			self.assertTrue(C.CODE_RE.match(ok), ok)
		for bad in ("1KJV", "k-jv", "a b", "x;drop", ""):
			self.assertFalse(C.CODE_RE.match(bad), bad)


if __name__ == "__main__":
	unittest.main()
