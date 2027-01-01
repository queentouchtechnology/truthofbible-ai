from . import __version__ as app_version

app_name = "truth_of_bible"
app_title = "Truth Of Bible"
app_publisher = "Queen Touch Technology"
app_description = (
	"Independent multilingual Bible intelligence AI backend for "
	"learn.truthofbible.org. Owns its own AI gateway (provider/model "
	"config, routing, retry/fallback — ported from qtt_platform's proven "
	"design, not imported from it), Bible explanation/Q&A generation, and "
	"LMS AI quiz generation. Deliberately has ZERO dependency on "
	"qtt_platform: this site is not a QTT SaaS product, so no QTT Tenant/"
	"Product Access/AI Provider/AI Model concept is used here. Real Bible "
	"verse text and cross-references already exist on-device in the "
	"truthofbible-app Flutter client (offline SQLite modules) — this app "
	"never stores or serves scripture text itself, only AI-generated "
	"content keyed to a plain reference string the client already knows."
)
app_email = "queentouchtech@gmail.com"
app_license = "Proprietary"

# `lms` is a real, publicly gettable app, so it belongs directly here —
# unlike qtt_platform's own bridge apps, which self-check `lms`/qtt_platform
# via a before_install hook because a private app with no public git
# remote can't be resolved through required_apps. This app has no such
# private dependency at all: it depends on nothing beyond frappe + lms.
required_apps = ["lms"]

# The Language Custom Fields (native_name, direction, script, is_default)
# added to Frappe's own core `Language` doctype — applied by `bench
# migrate` directly from fixtures/custom_field.json, no Python needed for
# this part. See truth_of_bible/language.py for the is_default
# single-default enforcement, registered below via doc_events.
fixtures = ["Custom Field"]

# App sign-ins: each phone has its own secret — see device_auth.py.
auth_hooks = ["truth_of_bible.device_auth.authenticate"]

doc_events = {
	# Every Error Log entry also goes to QTT's GlitchTip — see errors.forward_to_glitchtip.
	"Error Log": {
		"after_insert": "truth_of_bible.errors.forward_to_glitchtip",
	},
	"Language": {
		"validate": "truth_of_bible.language.enforce_single_default",
	},
	# Quiz / support-ticket User-audience notification triggers — see
	# notifications/triggers.py's own docstring for the field-name
	# provenance and why each trigger never lets a failure reach the real
	# LMS/ticket save that fired it.
	"LMS Quiz": {
		"after_insert": "truth_of_bible.notifications.triggers.on_quiz_created",
	},
	"LMS Quiz Submission": {
		"after_insert": [
			"truth_of_bible.notifications.triggers.on_quiz_submission_created",
			"truth_of_bible.api.lms_quiz_hooks.on_submission_created",
		],
	},
	"Communication": {
		"after_insert": "truth_of_bible.notifications.triggers.on_communication_created",
	},
	# Admin-audience events (engine.py fans these out to admin_users()).
	"Issue": {
		"after_insert": "truth_of_bible.notifications.triggers.on_issue_created",
		"on_update": "truth_of_bible.notifications.triggers.on_issue_updated",
	},
	"User": {
		"after_insert": "truth_of_bible.notifications.triggers.on_user_created",
		"on_trash": [
			"truth_of_bible.truth_of_bible.doctype.tob_saved_item.tob_saved_item.remove_for_user",
			"truth_of_bible.truth_of_bible.doctype.tob_activity_log.tob_activity_log.remove_for_user",
			"truth_of_bible.health.api.remove_for_user",
			"truth_of_bible.truth_of_bible.doctype.tob_app_sign_in.tob_app_sign_in.remove_for_user",
		],
	},
	"LMS Enrollment": {
		"after_insert": "truth_of_bible.notifications.triggers.on_enrollment_created",
	},
	# Course/batch lifecycle (NOTIFICATION_ENGINE_PLAN.md "What's still
	# open" item 5) — see triggers.py's own docstring for the field-name
	# provenance.
	"LMS Batch Enrollment": {
		"after_insert": "truth_of_bible.notifications.triggers.on_batch_enrollment_created",
	},
	"Course Lesson": {
		"after_insert": "truth_of_bible.notifications.triggers.on_lesson_created",
	},
	"LMS Batch": {
		"on_update": "truth_of_bible.notifications.triggers.on_batch_updated",
	},
	# Sunday School is closing (memory verses are now for everyone — see
	# memory_verses/), so its assignment/verse notifications are no longer
	# wired here. Its data and read endpoints stay for older app versions.
	# Awards Sunday School points the moment a submission lands for a quiz
	# that's this week's Active assignment — see sunday_school/engine.py::
	# on_lms_quiz_submission's own docstring for why this reacts to the
	# submission rather than the student ever calling a Sunday-School-owned
	# submit endpoint (there isn't one; quizzes are taken entirely through
	# the app's existing LMS Quiz flow).
}

# Idempotent — safe to run on every migrate, matching qmp_lms_bridge's own
# documented reasoning for why this is a plain function call and not a
# Frappe patch (patches.txt).
after_install = [
	"truth_of_bible.install.seed_default_prompts",
	"truth_of_bible.install.seed_ai_model_routing",
	"truth_of_bible.install.seed_language_metadata",
	"truth_of_bible.install.seed_bible_battle_questions",
	"truth_of_bible.install.seed_blessing_verses",
	"truth_of_bible.install.seed_notification_templates",
	"truth_of_bible.install.backfill_notification_template_metadata",
	"truth_of_bible.install.seed_otp_email_template",
	"truth_of_bible.install.seed_notification_email_template",
	"truth_of_bible.install.seed_encouragement_messages",
	"truth_of_bible.install.seed_whatsapp_quick_replies",
	"truth_of_bible.install.seed_reading_plans",
	"truth_of_bible.reading_plans.catalog.seed_catalog_plans",
	"truth_of_bible.reading_plans.notes.ensure_unique_notes",
	"truth_of_bible.install.seed_bible_places",
	"truth_of_bible.install.seed_bible_characters",
	"truth_of_bible.install.seed_bible_events",
	"truth_of_bible.install.seed_bible_themes",
	"truth_of_bible.install.ensure_social_worker_role",
	"truth_of_bible.install.ensure_sunday_school_role",
	"truth_of_bible.install.seed_social_content",
]
after_migrate = [
	"truth_of_bible.install.seed_default_prompts",
	"truth_of_bible.install.seed_ai_model_routing",
	"truth_of_bible.install.seed_language_metadata",
	"truth_of_bible.install.seed_bible_battle_questions",
	"truth_of_bible.install.seed_blessing_verses",
	"truth_of_bible.install.seed_notification_templates",
	"truth_of_bible.install.backfill_notification_template_metadata",
	"truth_of_bible.install.seed_otp_email_template",
	"truth_of_bible.install.seed_notification_email_template",
	"truth_of_bible.install.seed_encouragement_messages",
	"truth_of_bible.install.seed_whatsapp_quick_replies",
	"truth_of_bible.install.seed_reading_plans",
	"truth_of_bible.reading_plans.catalog.seed_catalog_plans",
	"truth_of_bible.reading_plans.notes.ensure_unique_notes",
	"truth_of_bible.install.seed_bible_places",
	"truth_of_bible.install.seed_bible_characters",
	"truth_of_bible.install.seed_bible_events",
	"truth_of_bible.install.seed_bible_themes",
	"truth_of_bible.install.ensure_social_worker_role",
	"truth_of_bible.install.ensure_sunday_school_role",
	"truth_of_bible.install.seed_social_content",
	"truth_of_bible.communication.newsletter.seed",
	# App-wide XP: adds any missing TOB XP Rule / default missions; never
	# changes what an admin saved.
	"truth_of_bible.xp.engine.seed",
	# Share tab / Post for Me: fills an empty TOB Share Settings once.
	"truth_of_bible.share.engine.seed",
	# Walk with Jesus: zips truth_of_bible/life/bundle into a public file when it changed (TOB Life Settings).
	"truth_of_bible.life.engine.sync_bundle",
]

# Bible Battle's only background-job-shaped mechanism: a cron backstop for
# question advancement/forfeit, used only when nobody has polled an
# In Progress battle recently enough for check_and_advance() to run
# opportunistically (both apps died mid-question). Mirrors qtt_platform's
# own scheduler_events convention — the only cron precedent in this
# codebase; frappe.enqueue has none, so V1 deliberately doesn't introduce it.
#
# "hourly" runs the spiritual/reading notification scan (see
# notifications/reading.py) — checked every hour rather than via a finer
# cron because a per-user reminder "hour" (not minute) is all the product
# ever promises (see NOTIFICATION_ENGINE_PLAN.md Phase 35).
scheduler_events = {
	"cron": {
		"* * * * *": [
			"truth_of_bible.games.bible_battle.engine.sweep_stale_battles",
			# Bible Library: publishes library.json + databases.json a minute after the last
			# TOB Library Module change (does nothing until TOB Library Settings is switched on).
			"truth_of_bible.library.engine.tick",
		],
		# Communication Center campaign queue (Decision 10): every 2 minutes
		# is small/frequent enough that a "Send Now" campaign starts moving
		# almost immediately, while staying a bounded, batch-per-tick job
		# rather than the HTTP request that creates a campaign ever blocking
		# on its own size — see communication/campaign.py's own docstring.
		"*/2 * * * *": ["truth_of_bible.communication.campaign.process_queue"],
		# Post for Me: plan ahead, ask "Ask me first" people, send what's due, learn results (share/autopost.py).
		"*/5 * * * *": ["truth_of_bible.share.autopost.tick", "truth_of_bible.health.server.check"],
		# App Health: crashes and freezes from Play Console, once a day (Google renews them once a day).
		"30 6 * * *": ["truth_of_bible.health.play.refresh"],
		# App Health: tells the admins when the app can't open, a new version is worse or it gets slow.
		"*/10 * * * *": ["truth_of_bible.health.alerts.check"],
	},
	"hourly": [
		# App Health: update reminders, at the hour in TOB App Health Settings, while switched on.
		"truth_of_bible.health.reminders.check",
		# sends only on the chosen day/hour, once a week, while switched on (TOB Newsletter Settings)
		"truth_of_bible.communication.newsletter.scheduled_check",
		"truth_of_bible.notifications.reading.daily_scan",
		"truth_of_bible.notifications.reading_plan.daily_scan",
		"truth_of_bible.notifications.prayer.daily_scan",
		"truth_of_bible.notifications.bible_study.daily_scan",
		"truth_of_bible.notifications.encouragement.daily_scan",
		# Seller marketplace order safety net — catches any order the
		# WooCommerce webhook missed (or before that webhook is even
		# registered on edenza.org) and notifies the owning student. See
		# marketplace/engine.py's module docstring.
		"truth_of_bible.marketplace.engine.poll_recent_orders",
	],
	# Meta token health: verify, renew where Meta allows it, warn ahead of
	# expiry (see social/meta_connection.py).
	"daily": [
		"truth_of_bible.social.meta_connection.check_connection",
		# Bible Library: files of Bibles switched off for a week go to the archive (never deleted).
		"truth_of_bible.library.engine.archive_sweep",
		# Keeps the next 30 Verses of the Day pinned (verse, background, feature) — see verse_of_the_day.py.
		"truth_of_bible.verse_of_the_day.pin_ahead",
		# XP fair play: lists accounts whose XP came faster than a person could (TOB XP Review).
		"truth_of_bible.xp.engine.daily_review",
		# Members' activity: drops rows past TOB Activity Settings → Keep for (days) / Most rows per member.
		"truth_of_bible.api.activity.daily_cleanup",
		# App Health: reports past TOB App Health Settings → Keep reports for (days).
		"truth_of_bible.health.api.daily_cleanup",
		# NOTIFICATION_ENGINE_PLAN.md "What's still open" items 3/4 — a
		# slow-moving trend signal each, daily is enough for both (see each
		# module's own docstring for why).
		"truth_of_bible.notifications.stock.daily_check",
		"truth_of_bible.notifications.selfcheck.daily_check",
		# (Sunday School's weekly reset and points-expiry scans are off:
		# Sunday School is closing, and students keep their unspent points
		# under Rewards and coupons instead of losing them to expiry.)
		# Per-seller low stock — distinct from stock.daily_check's global
		# admin summary above, which doesn't know which product belongs to
		# which student (see marketplace/engine.py::check_low_stock).
		"truth_of_bible.marketplace.engine.check_low_stock",
	],
}
