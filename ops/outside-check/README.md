# Outside check

Asks the app server, the website and the community every minute from **another machine** and tells the owner on
Telegram: after 3 failed checks in a row, again every 6 hours, and when it works again. Also: a certificate that ends
within 10 days, and once a week a sign of life. No weekly message means the check itself has stopped.

Install (root, on a machine that hosts none of the three):

1. `watch.py` to `/opt/tob-watch/`, the `.service` and `.timer` to `/etc/systemd/system/`.
2. `/etc/tob-watch.env`, mode 600, with `TELEGRAM_BOT=` and `TELEGRAM_CHAT=`. Never in git.
3. `systemctl daemon-reload && systemctl enable --now tob-watch.timer`

Look: `journalctl -u tob-watch -n 20`. Stop: `systemctl disable --now tob-watch.timer`. Test: `python test_watch.py`.
