"""Reacts to a new `LMS Quiz Submission` (any submission, from any app
user, via the app's existing quiz-taking flow) and awards Sunday School
points if — and only if — that quiz is this week's Active
`TOB Sunday School Quiz Assignment`. See sunday_school/engine.py::
on_lms_quiz_submission for the actual logic; this is just the doc_event
wrapper (hooks.py), matching every other trigger in notifications/
triggers.py: never let a failure here touch the real submission save
that fired it.
"""

import frappe

from truth_of_bible.sunday_school import engine
from truth_of_bible import errors


def on_submission_created(doc, method=None):
	try:
		engine.on_lms_quiz_submission(doc.member, doc.quiz, doc.score)
	except Exception:
		errors.log_error(title="Sunday School: on_lms_quiz_submission failed", message=frappe.get_traceback())
	# App-wide XP for finishing a quiz (TOB XP Rule "quiz_completed"),
	# scaled by the score. Paid once per submission; never raises.
	try:
		from truth_of_bible.xp import engine as xp_engine

		percentage = doc.get("percentage")
		if percentage is None and doc.get("score_out_of"):
			percentage = 100 * (doc.get("score") or 0) / doc.get("score_out_of")
		xp_engine.quiz_xp(doc.member, doc.name, percentage)
	except Exception:
		errors.log_error(title="XP: quiz submission failed", message=frappe.get_traceback())
