"""App sign-in with one secret per phone (device_auth.py). Needs a real Frappe
site (`bench --site <site> run-tests --module
truth_of_bible.tests.test_app_sign_in`): each call is a full request through
Frappe's own authentication, because what has to hold is that Frappe's handling
of the Authorization header, which changed in v15.133.0 / v16.69.0, lets these
keys in. Run it on both sides of that change.
"""

import base64
import unittest
from threading import Thread

import frappe
from frappe.utils.password import set_encrypted_password, update_password
from werkzeug.test import Client

API = "truth_of_bible.api.app_auth."
USER = "app-sign-in-test@example.com"
PASSWORD = "Sign-in-Test-4711x"


class Phone:
	"""Keeps its own cookies and key, like a phone with the app."""

	def __init__(self):
		from frappe.app import application

		self.http = Client(application)
		self.auth = None

	def request(self, method: str, auth=None, **data):
		headers = {"X-Frappe-Site-Name": frappe.local.site}
		if auth or self.auth:
			headers["Authorization"] = auth or self.auth
		verb = self.http.post if method.startswith(API) else self.http.get
		out = []
		# Own thread: a request starts and ends its own frappe.local.
		t = Thread(
			target=lambda: out.append(verb(f"/api/method/{method}", headers=headers, data=data or None))
		)
		t.start()
		t.join()
		return out[0]

	def sign_in(self, password=PASSWORD, keep_cookie=False):
		reply = self.request(API + "login", usr=USER, pwd=password).json["message"]
		self.auth = reply["auth"]
		if not keep_cookie:
			self.http = Client(self.http.application)
		return reply

	def status(self, auth=None) -> int:
		return self.request("frappe.auth.get_logged_user", auth=auth).status_code


class TestAppSignIn(unittest.TestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.cache().delete_keys("rl:")  # each run makes more sign-ins than the rate limit allows
		if not frappe.db.exists("User", USER):
			frappe.get_doc(
				{"doctype": "User", "email": USER, "first_name": "Sign-in", "send_welcome_email": 0}
			).insert(ignore_permissions=True)
		update_password(USER, PASSWORD)
		frappe.db.commit()

	def tearDown(self):
		frappe.db.rollback()
		frappe.delete_doc("User", USER, force=True, ignore_permissions=True)
		frappe.db.commit()

	def _old_key(self) -> str:
		"""A key from before sign-ins had their own secret, as this Frappe version stores it."""
		try:
			from frappe.utils.password import set_api_secret
		except ImportError:
			set_encrypted_password("User", USER, "oldsecret", "api_secret")
		else:
			set_api_secret(USER, "oldsecret")
		frappe.db.set_value("User", USER, {"api_key": "oldkey-app-test", "api_secret": "*" * 9})
		frappe.db.commit()
		return "token oldkey-app-test:oldsecret"

	def test_two_phones_stay_signed_in(self):
		one, two = Phone(), Phone()
		reply = one.sign_in()
		self.assertEqual(reply["auth"], f"token {reply['api_key']}:{reply['api_secret']}")
		self.assertEqual(one.request("frappe.auth.get_logged_user").json["message"], USER)
		two.sign_in()
		self.assertNotEqual(one.auth, two.auth)
		self.assertEqual((one.status(), two.status()), (200, 200))

	def test_basic_header(self):
		phone = Phone()
		r = phone.sign_in()
		pair = base64.b64encode(f"{r['api_key']}:{r['api_secret']}".encode()).decode()
		self.assertEqual(phone.status(auth=f"Basic {pair}"), 200)

	def test_wrong_keys_are_refused(self):
		one = Phone()
		r = one.sign_in()
		name, secret = r["api_secret"].split(":")
		for bad in (
			f"token {r['api_key']}:{name}:{'0' * 64}",
			f"token {r['api_key']}:{name}:",
			f"token {r['api_key']}::{secret}",
			f"token nobody:{name}:{secret}",
			f"token :{name}:{secret}",
			f"token {r['api_key']}:{secret}",
		):
			self.assertEqual(one.status(auth=bad), 401, bad)

	def test_another_members_key_id_is_refused(self):
		one = Phone()
		r = one.sign_in()
		frappe.db.set_value("User", "Administrator", "api_key", "admin-app-test")
		frappe.db.commit()
		try:
			self.assertEqual(one.status(auth=f"token admin-app-test:{r['api_secret']}"), 401)
		finally:
			frappe.db.set_value("User", "Administrator", "api_key", None)
			frappe.db.commit()

	def test_disabled_member_is_refused(self):
		one = Phone()
		one.sign_in()
		frappe.db.set_value("User", USER, "enabled", 0)
		frappe.db.commit()
		self.assertEqual(one.status(), 401)

	def test_request_parameters_survive(self):
		one = Phone()
		one.sign_in()
		r = one.request(API + "update_profile", first_name="Changed")
		self.assertEqual(r.json["message"]["data"]["first_name"], "Changed")
		self.assertEqual(one.status(), 200)  # saving the User doesn't break the key

	def test_old_key_survives_a_new_phone(self):
		old = self._old_key()
		self.assertEqual(Phone().status(auth=old), 200)
		two = Phone()
		two.sign_in()
		self.assertEqual((Phone().status(auth=old), two.status()), (200, 200))

	def test_get_credentials(self):
		phone = Phone()
		phone.sign_in(keep_cookie=True)
		first, phone.auth = phone.auth, None
		new = phone.request(API + "get_credentials").json["message"]["auth"]  # cookie only
		self.assertEqual((phone.status(auth=first), phone.status(auth=new)), (200, 200))
		signed_in = Phone()
		signed_in.auth = new
		self.assertEqual(signed_in.request(API + "get_credentials").json["message"]["auth"], new)

	def _assert_others_are_out(self, method: str, **data):
		old = self._old_key()
		this, other, with_cookie = Phone(), Phone(), Phone()
		this.sign_in()
		other.sign_in()
		with_cookie.sign_in(keep_cookie=True)
		before = this.auth
		reply = this.request(API + method, **data)
		self.assertEqual(reply.status_code, 200)
		this.auth = reply.json["message"]["auth"]
		self.assertEqual(this.status(), 200)
		self.assertEqual([this.status(auth=a) for a in (before, old, other.auth)], [401] * 3)
		with_cookie.auth = None
		self.assertIn(with_cookie.status(), (401, 403))  # v16 says 401
		self.assertIn(with_cookie.request(API + "get_credentials").status_code, (401, 403))

	def test_sign_out_other_devices(self):
		self._assert_others_are_out("sign_out_other_devices")

	def test_change_password(self):
		self._assert_others_are_out("change_password", new_password="Another-Pass-815x")

	def test_cookie_of_this_phone_is_kept(self):
		phone = Phone()
		phone.sign_in(keep_cookie=True)
		phone.auth = phone.request(API + "sign_out_other_devices").json["message"]["auth"]
		self.assertEqual(phone.status(), 200)
		phone.auth = None
		self.assertEqual(phone.status(), 200)

	def test_reset_password(self):
		old = self._old_key()
		one = Phone()
		one.sign_in(keep_cookie=True)
		frappe.cache().set_value("tob_pw_reset:app-test", USER, expires_in_sec=60)
		r = Phone().request(API + "reset_password", reset_token="app-test", new_password="Reset-Pass-815x")
		self.assertEqual(r.status_code, 200)
		self.assertEqual((one.status(), one.status(auth=old)), (401, 401))
		one.auth = None
		self.assertIn(one.status(), (401, 403))
		one.sign_in(password="Reset-Pass-815x")
		self.assertEqual(one.status(), 200)

	def test_last_used_is_kept_after_a_get(self):
		one = Phone()
		one.sign_in()
		one.status()
		frappe.db.rollback()
		self.assertTrue(frappe.db.get_value("TOB App Sign-in", {"user": USER}, "last_used"))

	def test_deleted_member_leaves_nothing(self):
		one = Phone()
		one.sign_in()
		frappe.db.rollback()
		frappe.delete_doc("User", USER, force=True, ignore_permissions=True)
		self.assertFalse(frappe.db.exists("TOB App Sign-in", {"user": USER}))
