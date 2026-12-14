"""Strong's Greek and Hebrew meanings in the reader's own language.

A meaning is translated once per word and language, then kept in `TOB Content Translation`
(source_doctype "Strongs") and shown to everyone, guests too. The English always comes from
truth_of_bible/strongs, never from the app. Guests can also cause a translation, within a rate limit:
there are only so many words and languages, so the total work is bounded."""

import json

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from truth_of_bible import errors
from truth_of_bible.ai import service
from truth_of_bible.ai.core.exceptions import AiProviderException
from truth_of_bible.ai.core.request import AiMessage, AiRequest
from truth_of_bible.ai.prompts import language_instruction
from truth_of_bible.api.translation import _hash, feature_enabled, requires_approval
from truth_of_bible.strongs import entries

SOURCE = "Strongs"
_TASK = "translate_content"
MAX_GLOSSES = 60

_PROMPT = (
	"You translate entries of a Bible dictionary of Greek and Hebrew words. The user message is a JSON object. "
	"Return a JSON object with exactly the same keys, each value translated. Translate the meaning of the dictionary "
	"entry plainly and faithfully, using the words a Bible in that language uses. Keep the line breaks and the spaces at the "
	"start of lines. Keep Strong's numbers such as H7225 or G26 as they are. Add nothing."
)


def _language(language: str) -> str | None:
	"""A language the site knows, or None for English and unknown ones (the app then shows English)."""
	language = (language or "").strip()
	if not language or language.split("-")[0] == "en" or not frappe.db.exists("Language", language):
		return None
	return language


def _cached(codes: list[str], field: str, language: str, source: dict[str, str]) -> dict[str, str]:
	if not codes:
		return {}
	rows = frappe.get_all(
		"TOB Content Translation",
		filters={"source_doctype": SOURCE, "source_name": ["in", codes], "field": field, "language": language},
		fields=["source_name", "translated_text", "translation_status", "source_hash"],
		limit_page_length=0,
	)
	gated = requires_approval()
	return {
		r.source_name: r.translated_text
		for r in rows
		if r.source_hash == _hash(source[r.source_name])
		and (r.translation_status == "Published" if gated else r.translation_status != "Needs Revision")
	}


def _translate(texts: dict[str, str], language: str) -> tuple[dict[str, str], str, str]:
	response = service.generate(
		AiRequest(
			task=_TASK,
			language=language,
			messages=[
				AiMessage(role="system", content=_PROMPT + language_instruction(language)),
				AiMessage(role="user", content=json.dumps(texts, ensure_ascii=False)),
			],
			structured_output=True,
		)
	)
	content = response.content.strip()
	start, end = content.find("{"), content.rfind("}")
	data = json.loads(content[start : end + 1])
	if not isinstance(data, dict):
		raise ValueError("not a JSON object")
	return {k: v.strip("\n") for k, v in data.items() if k in texts and isinstance(v, str) and v.strip()}, response.provider, response.model


def _store(code: str, field: str, language: str, source: str, text: str, provider: str, model: str) -> None:
	key = {"source_doctype": SOURCE, "source_name": code, "field": field, "language": language}
	values = {"translated_text": text, "source_hash": _hash(source), "translation_status": "Machine Translated",
			  "provider": provider, "model": model, "translated_by": "AI"}
	name = frappe.db.get_value("TOB Content Translation", key, "name")
	if name:
		frappe.db.set_value("TOB Content Translation", name, values)
		return
	try:
		frappe.get_doc({"doctype": "TOB Content Translation", **key, **values}).insert(ignore_permissions=True)
	except (frappe.DuplicateEntryError, frappe.ValidationError):
		frappe.clear_messages()  # two readers opened the same word at once; the first one is stored


def _make(wanted: dict[str, tuple[str, str, str]], language: str) -> dict[str, str]:
	"""wanted: {json key: (code, field, English)}. Translates, stores, returns what came back."""
	try:
		done, provider, model = _translate({k: v[2] for k, v in wanted.items()}, language)
	except AiProviderException as exc:
		errors.log("Strong's translation failed", exc, language=language, words=", ".join(sorted({v[0] for v in wanted.values()}))[:200])
		return {}
	except ValueError as exc:
		errors.log("Strong's translation was not readable", exc, language=language)
		return {}
	for k, text in done.items():
		code, field, source = wanted[k]
		_store(code, field, language, source, text, provider, model)
	return {} if requires_approval() else done


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=600, seconds=3600)
def meaning(code: str, language: str) -> dict:
	"""{gloss, meaning} in `language`; empty when only the English can be shown."""
	code, language = entries.normal_code(code), _language(language)
	entry = entries.get(code) if code else None
	if not entry or not language or not feature_enabled():
		return {}
	gloss, text = entry
	out = {}
	for field, source in (("gloss", gloss), ("meaning", text)):
		hit = _cached([code], field, language, {code: source})
		if code in hit:
			out[field] = hit[code]
	missing = {f: (code, f, s) for f, s in (("gloss", gloss), ("meaning", text)) if f not in out}
	if missing:
		out.update(_make(missing, language))
	return out


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=600, seconds=3600)
def glosses(codes, language: str) -> dict:
	"""Short meanings for many words at once (a verse's words, a search page): {code: gloss}."""
	codes = json.loads(codes) if isinstance(codes, str) else codes
	language = _language(language)
	if not isinstance(codes, list) or not language or not feature_enabled():
		return {}
	source = {}
	for raw in codes[:MAX_GLOSSES]:
		code = entries.normal_code(raw)
		entry = entries.get(code) if code else None
		if entry:
			source[code] = entry[0]
	out = _cached(list(source), "gloss", language, source)
	missing = {c: (c, "gloss", s) for c, s in source.items() if c not in out}
	if missing:
		out.update(_make(missing, language))
	return out


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=60, seconds=3600)
def search_terms(query: str, language: str) -> dict:
	"""The English words to look for when someone searches the dictionary in their own language."""
	if frappe.session.user == "Guest":
		frappe.throw(_("Please sign in."), frappe.PermissionError)
	query, language = " ".join((query or "").split())[:60], _language(language)
	if not query or not language:
		return {"terms": []}
	key = f"strongs_terms|{language}|{query.lower()}"
	terms = frappe.cache().get_value(key)
	if terms is None:
		prompt = (
			"The user gives one word or short phrase from a Bible in another language. Return a JSON object "
			'{"terms": [...]} with up to 4 single English words an English Bible dictionary would use for it, best first.'
		)
		try:
			response = service.generate(AiRequest(
				task=_TASK, language="en", structured_output=True,
				messages=[AiMessage(role="system", content=prompt), AiMessage(role="user", content=f"Language: {language}\nWord: {query}")],
			))
			content = response.content
			data = json.loads(content[content.find("{") : content.rfind("}") + 1])
			terms = [str(t).strip().lower()[:30] for t in data.get("terms", []) if str(t).strip()][:4]
		except (AiProviderException, ValueError, AttributeError) as exc:
			errors.log("Strong's search words failed", exc, language=language)
			return {"terms": []}
		frappe.cache().set_value(key, terms, expires_in_sec=90 * 86400)
	return {"terms": terms}
