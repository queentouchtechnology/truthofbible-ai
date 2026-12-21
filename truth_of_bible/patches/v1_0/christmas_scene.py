"""The moving scene at the top of the app's Explore: the road to Bethlehem, for the Christmas festivals in the list.
The videos and pictures come with the app (truth_of_bible/festivals/media) and become ordinary public files, so an
admin can replace them in TOB Festival Theme. A festival that already has a moving scene is not changed."""

from pathlib import Path

import frappe

MEDIA = Path(__file__).resolve().parents[2] / "festivals" / "media"
FILES = {
	"scene_still": "christmas-road-still.webp",
	"scene_loop": "christmas-road-loop.mp4",
	"open_still": "christmas-road-open.webp",
	"open_video": "christmas-road-open.mp4",
}
WORDS = {
	"scene_line": "Follow the star",
	"scene_line_ta": "நட்சத்திரத்தைப் பின்தொடருங்கள்",
	"page_title": "A Saviour is born",
	"page_title_ta": "இரட்சகர் பிறந்திருக்கிறார்",
}


def public_file(name: str) -> str:
	url = frappe.db.get_value("File", {"file_name": name, "is_private": 0}, "file_url")
	if url:
		return url
	doc = frappe.get_doc({"doctype": "File", "file_name": name, "is_private": 0, "content": (MEDIA / name).read_bytes()})
	doc.insert(ignore_permissions=True)
	return doc.file_url


def execute():
	# Patches run before the doctype sync, so the new fields have to be loaded here first.
	for doctype in ("tob_festival_text", "tob_festival_theme"):
		frappe.reload_doc("truth_of_bible", "doctype", doctype)

	rows = frappe.get_all("TOB Festival Theme", filters={"scene": "Christmas"}, fields=["name", "scene_loop", *WORDS])
	rows = [r for r in rows if not r.scene_loop]
	if not rows:
		return
	files = {field: public_file(name) for field, name in FILES.items()}
	for r in rows:
		frappe.db.set_value("TOB Festival Theme", r.name, {
			"moving_scene": 1, **files, "open_seconds": 2.6, "close_seconds": 2.6, "scene_height": 106.3, "spare_sky": 12.6,
			"title_color": "#FFE3A3", "sky_color": "#0C143A",
			**{field: text for field, text in WORDS.items() if not r.get(field)},
		})
