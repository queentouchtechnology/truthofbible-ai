# Bible Library in Frappe: switching it on

Frappe manages the Bibles the apps download: upload a zip on a **TOB Library Module** row and Frappe checks it,
puts it in the Bible folder and rewrites `library.json` + `databases.json` (code: `truth_of_bible/library/`).

The Bible folder stays where it is: `/var/www/truthofbible/bible/` on the VPS, served by tob-web nginx as
`https://truthofbible.org/wp-content/uploads/bible/`. Download links do not change.

Nothing is written until step 6, so steps 1–5 are safe to do in any order and can be undone.

## 1. Deploy the code

Merge `feature/library-catalogue` into `main` and push. The deploy runs `bench migrate`, which creates the four
doctypes (TOB Library Module, TOB Library Settings, TOB Library Language, TOB Library Publish). The minute
job does nothing while the settings are off.

## 2. Mount the Bible folder into Frappe (server)

The folder must have **the same path inside the container** as on the host.

```sh
# where the compose file is
docker inspect docker-frappe-1 --format '{{ index .Config.Labels "com.docker.compose.project.working_dir" }}'
```

In that compose file, add to the Frappe service (and to any worker / scheduler service, if they are separate
containers):

```yaml
    volumes:
      - /var/www/truthofbible/bible:/var/www/truthofbible/bible
```

Then `docker compose up -d` in that folder (about a minute of downtime for learn.truthofbible.org).

Frappe runs as user `frappe` (uid 1000 in the standard image) and must be able to write the folder; tob-web
only reads it:

```sh
docker exec docker-frappe-1 id -u frappe          # usually 1000
chown -R 1000:1000 /var/www/truthofbible/bible
docker exec docker-frappe-1 sh -c 'touch /var/www/truthofbible/bible/.w && rm /var/www/truthofbible/bible/.w && echo writable'
```

## 3. Upload size

```sh
docker exec -w /home/frappe/frappe-bench docker-frappe-1 bench --site learn.truthofbible.org set-config max_file_size 52428800
```

In nginx-proxy-manager, for learn.truthofbible.org → Advanced: `client_max_body_size 50m;`

## 4. Site nginx: never serve the archive

Apply the change in truthofbible-site `deploy/web/nginx.conf` (branch `feature/library-from-frappe`): the
`_archive/` and `*.tmp` rules. Copy it to tob-web's config, then `docker exec tob-web nginx -t && docker exec tob-web nginx -s reload`.

## 5. Import and check (Frappe desk)

1. **TOB Library Settings → Lists → Import current lists.** One row per Bible (154), from the lists already in
   the folder. Nothing is re-uploaded.
2. **Lists → Dry run.** Expect: 154 Bibles, `library.json: no change`, `databases.json: no change`, no problems.
   "No change" proves Frappe rebuilds exactly what phones have today.
3. Fill **Cloudflare zone id** and **Cloudflare token** (Zone · Cache Purge only). Without them phones see changes
   within a day instead of minutes.

## 6. Switch on (both at the same time)

1. TOB Library Settings: tick **Frappe builds the lists** (leave **Publish automatically** on). Save.
2. GitHub → truthofbible-site → Settings → Variables: `LIBRARY_FROM_FRAPPE` = `true`, and merge
   `feature/library-from-frappe`. From then on the site deploy asks Frappe to republish instead of running
   `build_library.py`, so there is only one builder.

## Using it

- **Add a Bible:** TOB Library Module → New → code, language, folder → Save → attach the zip → Save, Active ticked.
  Status: Checking → Published (about a minute). Every step is a comment on the row.
- **Update a Bible:** attach the new zip on the same row. The old file goes to `_archive/`, the version goes up,
  apps offer the update.
- **Remove a Bible:** untick Active. It leaves both lists at once; phones that have it keep it. After 7 days
  (setting) its file moves to `_archive/`. Ticking Active again brings the file back. **Delete permanently** only
  appears once it is archived.
- **Something wrong:** TOB Library Publish lists every version written (and the one before it).
  **Restore this version** puts it back and pauses auto-publish until you turn it on again.
- A failed check (bad zip, no database inside, folder not writable) shows **Failed** with the reason; the live
  file and lists stay as they were.

## Undo

Untick **Frappe builds the lists** and set `LIBRARY_FROM_FRAPPE` to `false`: the site deploy's `build_library.py`
takes over again. The files Frappe wrote stay valid.
