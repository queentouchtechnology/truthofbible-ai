"""The posting service behind Post for Me (api.postforme.dev). Internal: the app never sees its name, key or tokens.

Every account a person connects is tagged with their plan's random id (external_id), never their email, so no one
else's account can be used and nothing personal leaves the server. The key lives in TOB Share Settings (Password)."""

from urllib.parse import parse_qs, urlsplit

import frappe
import requests
from frappe import _

from truth_of_bible import errors
from truth_of_bible.share import rules as R

API = "https://api.postforme.dev/v1"
TIMEOUT = 30
SETTINGS = "TOB Share Settings"


class ServiceError(Exception):
	pass


def key() -> str | None:
	if not frappe.db.get_single_value(SETTINGS, "post_for_me_api_key"):
		return None
	return frappe.get_single(SETTINGS).get_password("post_for_me_api_key", raise_exception=False)


def ready() -> bool:
	return bool(frappe.db.get_single_value(SETTINGS, "post_for_me_enabled") and key())


def call(method: str, path: str, *, params=None, body=None, timeout=TIMEOUT, hide: str = "") -> dict:
	"""One request. Raises ServiceError (logged, without the key and without `hide`) when the service can't be reached
	or says no."""
	k = key()
	if not k:
		raise ServiceError("not configured")
	try:
		r = requests.request(method, f"{API}{path}", params=params, json=body, timeout=timeout,
							 headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"})
	except requests.RequestException as e:
		errors.log_error(title="Post for Me: service unreachable", message=frappe.get_traceback())
		raise ServiceError("unreachable") from e
	if not r.ok:
		text = r.text.replace(hide, "***") if hide else r.text
		errors.log_error(title=f"Post for Me: {method} {path} → {r.status_code}", message=text[:2000])
		raise ServiceError(f"{r.status_code}")
	return r.json() if r.content else {}


def user_call(method: str, path: str, **kw) -> dict:
	"""For app requests: a plain message instead of a stack."""
	try:
		return call(method, path, **kw)
	except ServiceError as e:
		if str(e) == "not configured":
			frappe.throw(_("Post for me isn't switched on yet."))
		frappe.throw(_("Couldn't reach the posting service. Try again in a minute."))


def accounts(external_id: str) -> list[dict]:
	"""This person's connected accounts (only ever filtered by their own id)."""
	data = call("GET", "/social-accounts", params={"external_id": external_id, "limit": 50})
	return [a for a in data.get("data") or [] if a.get("external_id") == external_id]


def account_out(a: dict, labels: dict) -> dict:
	"""Never the tokens: id, service, name, photo and whether it still works."""
	return {"id": a.get("id"), "platform": a.get("platform"), "label": labels.get(a.get("platform"), a.get("platform")),
			"username": a.get("username"), "photo": a.get("profile_photo_url"), "connected": a.get("status") == "connected"}


def auth_url(platform: str, external_id: str, connection_type: str = "", reconnect: bool = False) -> str:
	body = {"platform": platform, "external_id": external_id, "permissions": ["posts", "feeds"]}
	if reconnect:
		body["force_reauth"] = True
	if connection_type:
		body["platform_data"] = {platform: {"connection_type": connection_type}}
	data = user_call("POST", "/social-accounts/auth-url", body=body)
	if not data.get("url"):
		frappe.throw(_("Couldn't start connecting. Try again."))
	return data["url"]


def sign_in(platform: str, external_id: str, handle: str, app_password: str) -> str:
	"""Connects a service that takes a username and an app password. "" when connected, else why not
	(rules.sign_in_problem). The password goes to the posting service only: never saved or logged here."""
	try:
		url = call("POST", "/social-accounts/auth-url", timeout=12, hide=app_password, body={
			"platform": platform, "external_id": external_id, "permissions": ["posts", "feeds"],
			"platform_data": {platform: {"handle": handle, "app_password": app_password}}}).get("url") or ""
		to = urlsplit(url)
		if to.scheme != "https" or not (to.hostname or "").endswith(".postforme.dev"):
			raise ServiceError("no address")
		# What a browser would open: it signs in and answers with a redirect that says how it went (not followed).
		r = requests.get(url, allow_redirects=False, timeout=15)
		said = parse_qs(urlsplit(r.headers.get("location") or "").query)
	except (ServiceError, requests.RequestException) as e:
		errors.log_error(title=f"Post for Me: {platform} sign-in", message=type(e).__name__)
		return "service"
	if (said.get("isSuccess") or [""])[0] == "true":
		return ""
	error = (said.get("error") or [""])[0]
	why = R.sign_in_problem(error)
	if why == "service":
		errors.log_error(title=f"Post for Me: {platform} sign-in", message=f"HTTP {r.status_code}: {error.replace(app_password, '***')[:500]}")
	return why


def disconnect(account_id: str) -> None:
	user_call("POST", f"/social-accounts/{account_id}/disconnect")


def upload_url() -> dict:
	"""{upload_url, media_url}: PUT the picture to upload_url; posts use media_url."""
	data = call("POST", "/media/create-upload-url")
	return {"upload_url": data.get("upload_url"), "media_url": data.get("media_url")}


def put_picture(upload: str, data: bytes, content_type: str = "image/jpeg") -> None:
	r = requests.put(upload, data=data, headers={"Content-Type": content_type}, timeout=TIMEOUT)
	if not r.ok:
		raise ServiceError(f"upload {r.status_code}")


def post(caption: str, account_ids: list[str], media_url: str, external_id: str, captions: dict | None = None) -> str | None:
	"""Posts now on these accounts; `captions` = a different caption per account (its service's limit)."""
	body = {"caption": caption, "social_accounts": account_ids, "media": [{"url": media_url}] if media_url else [],
			"external_id": external_id}
	if captions:
		body["account_configurations"] = [{"social_account_id": a, "configuration": {"caption": t}}
										  for a, t in captions.items() if t != caption]
		if not body["account_configurations"]:
			body.pop("account_configurations")
	return call("POST", "/social-posts", body=body).get("id")


def results(provider_post: str) -> list[dict]:
	data = call("GET", "/social-post-results", params={"post_id": provider_post, "limit": 50})
	return [{"account": r.get("social_account_id"), "success": bool(r.get("success")), "error": r.get("error"),
			 "url": (r.get("platform_data") or {}).get("url")} for r in data.get("data") or []]
