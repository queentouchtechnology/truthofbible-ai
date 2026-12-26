"""Post for me: posts that are already planned get the App Link placeholder in place of the link they were planned
with (the old truthofbible.org/app web link or today's App Link), so they go out with the App Link in TOB Share
Settings."""
import frappe

from truth_of_bible.share.autopost import LINK, POST


def execute():
	link = frappe.db.get_single_value("TOB Share Settings", "app_link") or ""
	for old in {"https://truthofbible.org/app", link} - {""}:
		frappe.db.sql(f"""update `tab{POST}` set caption = replace(caption, %s, %s)
			where status in ('Planned', 'Waiting approval', 'Approved')""", (old, LINK))
