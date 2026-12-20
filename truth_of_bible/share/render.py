"""Post for Me's fallback picture, made on the server only when the app hasn't made one (the person hasn't opened the
app since the post was planned). The app's own picture is always preferred: it is drawn in the person's Bible, fonts
and wallpaper look.

The fallback draws the verse from the web Bible (TOB Website Settings → Bible Database Path) in the person's version,
on the day's background, with Pillow's own font — so only Latin-script text is drawn here; anything else returns None
and the person is asked to open the app. Nothing is ever drawn in a different Bible than theirs, except KJV for an
English plan whose version the web Bible doesn't have."""

import io
import os

import frappe

from truth_of_bible import errors
from truth_of_bible.share import postforme as S
from truth_of_bible.share import rules as R

W, H = 1080, 1350


def _verse_text(p, plan) -> str | None:
	from truth_of_bible.api import bible_web
	from truth_of_bible.share.engine import _location

	loc = _location(p.reference)
	if not loc:
		return None
	try:
		con = bible_web._db()
	except Exception:
		return None
	codes = [c for c in ((plan.bible_version or "").upper(), (plan.bible_version or "")) if c]
	if (plan.language or "en").lower() == "en":
		codes.append("KJV")
	for code in dict.fromkeys(codes):
		rows = con.execute(
			"SELECT text FROM verses WHERE version=? AND book=? AND chapter=? AND verse BETWEEN ? AND ? ORDER BY verse",
			(code, loc["book_id"], loc["chapter"], loc["verse_start"], loc["verse_end"] or loc["verse_start"]),
		).fetchall()
		if rows:
			return " ".join(r[0] for r in rows if r[0]).strip()
	return None


def _background(p):
	from PIL import Image

	from truth_of_bible.share.autopost import _background_for

	bg = _background_for(p, p.scheduled_for)
	url = (bg or {}).get("url") or ""
	path = None
	for prefix, parts in (("/private/files/", ("private", "files")), ("/files/", ("public", "files"))):
		i = url.find(prefix)
		if i >= 0:
			path = frappe.get_site_path(*parts, url[i + len(prefix):])
			break
	if path and os.path.exists(path):
		return Image.open(path).convert("RGB")
	return Image.new("RGB", (W, H), (40, 32, 24))


def _cover(img):
	from PIL import Image

	scale = max(W / img.width, H / img.height)
	img = img.resize((int(img.width * scale) + 1, int(img.height * scale) + 1), Image.LANCZOS)
	left, top = (img.width - W) // 2, (img.height - H) // 2
	return img.crop((left, top, left + W, top + H))


def _font(size):
	from PIL import ImageFont

	try:
		return ImageFont.load_default(size=size)
	except Exception:
		return None


def _wrap(draw, text, font, width):
	words, lines, cur = text.split(), [], ""
	for w in words:
		test = f"{cur} {w}".strip()
		if draw.textlength(test, font=font) <= width:
			cur = test
		else:
			if cur:
				lines.append(cur)
			cur = w
	if cur:
		lines.append(cur)
	return lines


def picture_bytes(text: str, reference: str, p) -> bytes | None:
	from PIL import Image, ImageDraw

	size = 64 if len(text) < 160 else (52 if len(text) < 300 else 42)
	font, small = _font(size), _font(34)
	if not font or not small:
		return None
	img = _cover(_background(p))
	shade = Image.new("L", (1, H))
	for y in range(H):  # darker towards the bottom, like the app's pictures
		shade.putpixel((0, y), int(90 + 140 * (y / H)))
	img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, shade.resize((W, H)))
	draw = ImageDraw.Draw(img)
	lines = _wrap(draw, f"“{text}”", font, W - 160)
	line_h = int(size * 1.35)
	y = H - 220 - line_h * len(lines)
	for line in lines:
		draw.text((80, y), line, font=font, fill=(255, 248, 234))
		y += line_h
	draw.text((80, y + 24), reference or "", font=small, fill=(255, 255, 255))
	draw.text((W - 80 - draw.textlength("Truth of Bible", font=small), y + 24), "Truth of Bible", font=small, fill=(230, 230, 230))
	out = io.BytesIO()
	img.save(out, "JPEG", quality=88)
	return out.getvalue()


def server_picture(p, plan) -> str | None:
	"""Makes and uploads the fallback picture; its media url, or None when it can't be made truthfully."""
	try:
		# A verse is drawn only from the person's own Bible; typed text only for items without a verse.
		text = _verse_text(p, plan) if p.reference else (p.image_text or "").strip()
		if not text or not R.latin_only(text + (p.reference or "")):
			return None
		data = picture_bytes(text, p.reference or p.title or "", p)
		if not data:
			return None
		u = S.upload_url()
		S.put_picture(u["upload_url"], data)
		return u["media_url"]
	except Exception:
		errors.log_error(title="Post for Me: server picture failed", message=frappe.get_traceback())
		return None
