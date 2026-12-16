# Defence plan (15 minutes)

Before the slot: open **https://learners-peer-tutoring.vercel.app** 5 minutes early (the free database wakes up in 1–2 s), plus the local version as a backup (`docker compose up -d`, `uvicorn app.main:app`, `python -m scripts.seed --reset`). Open the app in **two browser windows** (normal: `dias`, private: `madina`), the GitHub repository (https://github.com/Ansar0312/learners), `/docs`, and the slides.

> Order: show the **required** features first (the extra features don't replace them), then the extras if time allows.

| Time | Who | What |
|---|---|---|
| 0–2 | Student 4 | Problem, users (students as tutors and learners), architecture: browser → Fetch → FastAPI (routers → services) → SQLAlchemy → PostgreSQL |
| 2–7 | Student 3 drives, Student 4 explains | Live demo (below) |
| 7–13 | Each student ~1.5 min | Own part + questions |
| 13–15 | All | Extra questions |

## Live demo script (5 min)

1. Register a new user → logged in (Argon2 + JWT).
2. I tutor → create a session → edit it → reload the page (persistence).
3. Other window (madina) → Sessions → filter "Calculus" → book it.
4. First window → I tutor → see "Student: madina" (tutor booking overview).
5. Third user/alikhan tries to book the same session → **rejected 409** (capacity).
6. Tutor tries to book own session in `/docs` → **400**; PATCH another user's session → **403**; no token → **401**.
7. madina cancels → session open again → another user rebooks.
8. Delete the session. Optionally restart the backend and reload — data stays.
9. Show `pytest` output (71 passed) against `learners_test`.

### Extra features (1–2 min, if time allows)

10. **Recommendations** — Sessions tab as `dias`: "Recommended for you" with the reason (subject studied before, top-rated tutor).
11. **Search** — type "sql" in the search box.
12. **Ratings** — as `madina`: My bookings → Past sessions → "Chain rule drills" → 4★ + comment → the rating on aigerim's cards changes.
13. **Profile & certificate** — click tutor `aigerim` → stats and reviews; log in as aigerim → My profile → "Open my tutoring certificate" → Print / save as PDF.
14. **Video call** — I tutor → create a session with "Online session" → "Join video call". Explain: the link is returned only to the tutor and the booked student (show in `/docs` that another user gets `"meeting_url": null`).
15. **Add to calendar** — My bookings → "Add to calendar" downloads an `.ics` file.
16. **Notifications** — window 2 (`madina`) books a session of `dias` → in window 1 the bell badge shows **1** within ~20 s → open the bell → click the notification.
17. **Chat** — `dias` → Messages → madina → write a message → it appears in madina's open chat in ~4 s. Show the Messages badge. Show that a third user gets **403** for this chat in `/docs`.
18. **Reply to review** — `aigerim` → My profile → reply to a review → `madina` gets a "replied to your review" notification; rating breakdown bars on the profile.
19. **Edit profile** — My profile → “Edit profile” → set major “Computer Science”, 3rd year, a bio → Save → the major now appears next to your name on session cards. In `/docs`: `PATCH /api/users/me` with `{"username": "x"}` → **422** (can't change username), `{"study_year": 9}` → **422**.
20. **Save + waitlist** — `madina`: ♡ a session → “♥ Saved” filter. Then on a *Taken* session → “⏳ Join waitlist” → “You are #1 in line”. Log in as the student who booked it → Cancel booking → back as `madina`: 🎉 notification, the session is now in My bookings.
21. **Calendar** — “Calendar” tab → this week's bookings (light) and sessions I tutor (dark), → next week.
22. **Change password** — My profile → “🔒 Change password” → wrong current password shows an error and you stay logged in; correct one → log out → log in with the new password.
23. **No double-booking** — `aigerim` → I tutor → create a session at the same time as an existing one → red message “You already have … times overlap” (409). Weekly repeat: “Every week, 4 times” → 4 sessions appear.
24. **Stats** — “Stats” tab: totals, bars by subject, columns per week (this week highlighted), 🏆 leaderboard.
25. **Achievements** — any profile → 8 badges, earned ones coloured.
26. **Small extras** — Sort “Best-rated tutor”; ⏰ reminder banner for a session within 24 h; My bookings → ⬇️ Export CSV; press `/` → search; Chrome address bar → “Install app”.
27. **Admin** — log in as an admin (locally `admin` / `demo1234`; on the site Ansar0312) → 🛡 Admin tab: block `alikhan` → try to log in as alikhan → “blocked by an administrator”. Unblock. On a session card “🛡 Remove session” → “Confirm” → the tutor gets a 🛡 notification. Log in as a normal user → no Admin tab, and in `/docs` `GET /api/admin/users` → 403.

## Each member must be able to answer

**Everyone:** trace "Book session" click: `views.js` button → `app.js` handler → `api.book()` (fetch POST with Bearer token) → `routers/sessions.py::book_session` → `deps.get_current_user` (JWT) → `booking_service.book_session` (lock, rules) → INSERT → 201 JSON → `refresh()` → DOM re-render.

- **Student 1 (DB):** migration 0007: `is_admin`/`is_blocked` with `server_default false` (existing users stay normal), CHECK that an admin is never blocked, `moderation` added to the notification kinds. migration 0006 adds `duration_minutes` with `server_default 60` so existing rows stay valid, plus a CHECK 15–240. `notifications` (FK `ON DELETE SET NULL`, index on `(user_id, is_read)`) and `messages` (index `(booking_id, id)` for polling); migration 0003; migration 0005: `favorites` with a composite primary key (many-to-many), `waitlist` with `UNIQUE (session_id, user_id)` and `id` as queue order, widening the `ck_notifications_kind` CHECK; migration 0004 adds nullable profile columns to `users` + `CHECK study_year BETWEEN 1 AND 6` (why nullable: existing users have no profile yet). Why `reviews` references `bookings` (proves the student attended) and is UNIQUE per booking; the `is_online = (meeting_url IS NOT NULL)` check; migration 0002 (`ALTER TABLE … ADD COLUMN`). Why `bookings` is a separate table; partial unique index and what happens with two simultaneous bookings; why cancelled rows are kept; `ON DELETE CASCADE`; how Alembic migration works; why tests use another database.
- **Student 2 (Backend):** `AdminUser` dependency reads `is_admin` from the database on every request (so taking the role away works at once, unlike a role inside the JWT); a blocked user gets 401 in `get_current_user`, and 403 at login only after a correct password (no leaking which accounts exist); you can't change your own status; `scripts/make_admin.py` because there must be no API to become admin. time-clash rule `busy_with()` — two ranges overlap when each starts before the other ends; used on create, edit and book; weekly repeat is all-or-nothing (`flush` each week, `rollback` on a clash); `/api/stats` uses `GROUP BY` and `date_trunc('week', …)`; badges are computed, not stored. waitlist auto-promotion in `cancel_booking` (row lock → cancel → `flush` so the partial unique index sees it → `promote_next` creates the booking for the first in line, in one transaction); `PUT /save` is idempotent (`ON CONFLICT DO NOTHING`); password change returns 400, not 401, for a wrong current password so the app does not log you out. `PATCH /api/users/me` — why there is no user id in the URL (you can only edit yourself), `extra="forbid"` blocks `username`, `exclude_unset` = partial update. notifications are created in the same transaction as the action (`notify()` before `commit`); chat permissions (participants only, read-only after cancel); one unread notification per chat. Review rules (who/when/once) and their status codes; how recommendations are scored (`session_service.recommended`); why `meeting_url` is hidden from non-participants in `to_out`. Router vs service vs schema; how ownership is checked (`tutor_id` from JWT, never from the request body); status codes 400/401/403/404/409/422; `SELECT … FOR UPDATE`; Argon2 vs plain SHA-256; JWT structure and expiry.
- **Student 3 (Frontend):** admin table (`<th scope="col">`, horizontal scroll on phones), 🛡 badge next to admin names. charts without a library (bar width / column height = value ÷ max in %), `role="img"` + `aria-label` for the column chart, badge cards with a hidden “earned / not earned” text for screen readers. ♡ button with `aria-pressed`, weekly calendar grid (CSS grid, one column on phones), password form. edit-profile form (labels, `datalist` for majors, live 0/300 counter, field errors). chat bubbles and `role="log"`; notification list; rating breakdown bars. Accessible star rating (radio buttons in a `fieldset`); `@media print` for the certificate. Responsive grid/media queries; semantic HTML, labels, `aria-pressed`, `aria-live`, focus styles, skip link; why `esc()` is used before `innerHTML` (XSS).
- **Student 4 (Integration):** the Admin tab is only *hidden* for others — security is the server's 403; two-click confirm for removing; search with 350 ms debounce. PWA — manifest + service worker, network-first so a new deploy is used at once, `/api/` never cached; CSV built in the browser (`Blob`, quotes escaped, BOM for Excel); `/` shortcut ignored while typing. save/waitlist actions and toasts, calendar week navigation (Monday start), password form checks that both new passwords match before calling the API. saving the profile form (`PATCH`, keep typed values on error, show 422 messages next to fields). polling (`setInterval` 20 s for badges, 4 s for an open chat with `after_id`, paused when the tab is hidden), keeping the typed draft while new messages arrive; why polling instead of WebSockets on Vercel serverless. Debounced search (350 ms) and keeping focus after re-render; `.ics` data URL; Vercel deployment (static frontend + Python function + Neon). `api.js` request wrapper: headers, status check, 401 → logout, network errors; loading/empty/error/success states; token storage and logout; CORS vs same-origin serving.

**One real problem we investigated and fixed** (examples — use your own): 1) two users could book the same session at the same moment → added row lock + partial unique index, verified with 12 parallel requests; 2) times from `datetime-local` were shifted → frontend now sends UTC ISO strings, backend stores `timestamptz`; 3) `import app.models` in `conftest.py` shadowed the FastAPI `app` object → removed the import.

## Slides (6–7)

1. Title, team, topic
2. Problem & users, 3 user scenarios
3. Architecture diagram
4. ER diagram + business rules table
5. Security: Argon2, JWT, ownership checks, DB constraints
6. Testing: 71 automated tests + manual checklist
7. Contributions & AI-use statement
