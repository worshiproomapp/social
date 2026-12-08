# Deploying signup attribution (revalidated 2026-12-07)

## What was checked

- **Where it lives.** The coming-soon site is `~/worshiproom-coming-soon` on the MacBook Pro (not a Git repo). Its
  `proposals/attribution/` folder and this folder hold byte-identical `attribution.patch`, `0002_add_attribution.sql` and
  `e2e_test.py` (only the README header differs).
- **Live Worker** `worshiproom-coming-soon` runs the same code as `~/worshiproom-coming-soon/src/worker.js` (read through
  the Cloudflare API).
- **Live database** `worshiproom-waitlist`: only migration `0001_create_subscribers.sql` applied; table `subscribers`
  (id, email, source, created_at).
- **Patch** applies cleanly to the current site files (`patch --dry-run`, no fuzz).
- **Migration safety.** Only `ALTER TABLE ... ADD COLUMN` (nullable) and `CREATE TABLE IF NOT EXISTS landings`. Existing
  rows get NULLs. The OLD Worker code keeps working against the NEW schema (tested), so the order is: migrate, then deploy.
  The NEW code against the OLD schema would fail its insert, so never deploy before migrating.
- **End to end.** `wrangler dev --local` with the patch and migration: 12/12 passed (tracked pin link, two guide-to-guide
  navigations, reload, signup stores platform/campaign/post/guide/landing/signup page; first touch wins; untracked visits
  store nulls; bio link; fresh tab; junk labels dropped; one landing count per tracked landing; no cookie set).
- **Privacy.** No cookie, no IP, no device identifier. Labels live in sessionStorage for one tab. The privacy policy's
  "What we keep" list gains one clause and one bullet in the same deploy. No individual subscriber data is read by the
  social pipeline: the health check reads aggregate counts only and never the email column.

## Steps (MacBook Pro, Terminal; about 10 minutes)

These need your Cloudflare login, so they run on your laptop.

1. Open Terminal and go to the site folder:
   ```
   cd ~/worshiproom-coming-soon
   ```
2. Back up the files the patch touches:
   ```
   mkdir -p ~/wr-backup-coming-soon-2026-12 && cp -R public src package.json migrations wrangler.jsonc ~/wr-backup-coming-soon-2026-12/
   ```
3. Apply the patch and add the migration:
   ```
   patch -p1 < proposals/attribution/attribution.patch
   cp proposals/attribution/0002_add_attribution.sql migrations/
   ```
   You should see four "patching file" lines and nothing else.
4. Update the live database FIRST (it asks you to confirm; type `y`):
   ```
   npm run db:migrate
   ```
   It should list `0002_add_attribution.sql` with a check mark.
5. Deploy the site:
   ```
   npm run deploy
   ```
6. Check it in a private browser window: open
   `https://worshiproom.com/guides/how-to-pray?utm_source=test&utm_content=check`. The address bar should drop the
   `?utm_...` part. Then in Terminal:
   ```
   npm run list:landings
   ```
   A `test` row with 1 visit should appear.
7. Reply "attribution is live" in the chat. The next health check starts reporting signups by platform and pin.

## Undo

```
cd ~/worshiproom-coming-soon
patch -R -p1 < proposals/attribution/attribution.patch
npm run deploy
```
The new columns and table can stay; old code ignores them. (Or restore from `~/wr-backup-coming-soon-2026-12/`.)
