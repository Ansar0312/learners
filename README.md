# Learners — Peer Tutoring Sessions

CSS 225 Web Programming Fundamentals — Final Project, **Topic 5: Peer Tutoring Sessions**.

**Live site:** https://learners-peer-tutoring.vercel.app · **Repository:** https://github.com/Ansar0312/learners

Students who are good at a subject publish tutoring sessions; other students browse them, filter by subject and book a place. Each session has **one tutor and one student place**. A tutor cannot book their own session, and cancelling a booking makes the session available again.

| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, vanilla JavaScript (ES modules), Fetch API + async/await, responsive, light/dark theme |
| Backend | Python 3.11+, FastAPI, Pydantic v2, separate `routers / schemas / models / services` |
| Database | PostgreSQL 16, SQLAlchemy 2.x, Alembic migrations |
| Security | Registration, login, JWT (Bearer), Argon2 password hashing, backend ownership checks, frontend logout |
| Tests | pytest + FastAPI TestClient, 71 tests on a **separate** PostgreSQL database (`learners_test`) |

## Features

- **Auth:** register, log in, log out; JWT is checked on every protected endpoint.
- **Sessions (main resource, full CRUD):** create, list, view, edit, delete. Only the tutor can edit or delete.
- **Subject filter** and "only open places" filter.
- **Booking workflow:** book, cancel (by the student or the tutor), rebook after cancellation.
- **Tutor booking overview** ("I tutor" tab): every session of the tutor with the student who booked it.
- **UI states:** loading skeletons, empty lists, error messages with "Try again", success toasts, disabled buttons while a request runs.

### Extra features (beyond the required scope)

The topic lists *video calls, certification, ratings and recommendations* (and the course lists *live chat*) as **not required**. We added simple, self-contained versions of them (no paid or external APIs) after all required functionality was finished:

| Feature | What it does | Rules / security |
|---|---|---|
| **Ratings & reviews** | After a session took place, the student rates the tutor 1–5★ with an optional comment. Average rating and a 5→1★ breakdown are shown on cards and the profile. The tutor can **reply** to each review once. | Only the booked student; only after the start time; not for cancelled bookings; one review per booking (`UNIQUE booking_id`, 409); `CHECK rating BETWEEN 1 AND 5`; `CHECK author_id <> tutor_id` |
| **Editable profile** | My profile → “Edit profile”: full name, major (with suggestions), year of study, short bio. Shown on the profile; the major appears next to the tutor's name on every session card. | Only your own profile (user taken from the JWT, no id in the URL); unknown fields such as `username` → 422; `CHECK study_year BETWEEN 1 AND 6`; text escaped |
| **Saved sessions (♡)** | Heart on every session card; the “♥ Saved” filter shows only saved ones. | Saves are personal (primary key `(user_id, session_id)`, saving twice is a no-op); deleted session → its saves are removed by `ON DELETE CASCADE` |
| **Waitlist** | A fully booked session shows “⏳ Join waitlist” and your place in line. When the booking is cancelled, the **first in line automatically gets the place** and a 🎉 notification. My bookings lists your waitlist. | Only when the place is taken; not for your own session; once per session (`UNIQUE (session_id, user_id)`, 409); the session row is locked during cancel so the freed place goes to exactly one student |
| **Weekly calendar** | “Calendar” tab: a Monday–Sunday grid with sessions I booked and sessions I tutor, ← / → to change week, “This week”. | Built from my own bookings and sessions only |
| **Change password** | My profile → “🔒 Change password”: current password + new one twice. | Current password required (wrong → 400, you stay logged in); new one ≥ 6 chars, different from the old one; stored as Argon2 hash |
| **Session length & no double-booking** | Tutor picks a length (30 min – 3 h). Nobody can be in two places at once: creating, moving or booking a session that overlaps one you tutor or booked → 409 with the clashing session's name. | Overlap rule `start₁ < end₂ AND start₂ < end₁` checked in SQL; `CHECK duration_minutes BETWEEN 15 AND 240` |
| **Weekly repeats** | “Repeat: every week, N times” creates up to 12 copies of a session one week apart. | All or nothing: if any week clashes, nothing is created |
| **Platform stats & leaderboard** | “Stats” tab: totals, sessions per subject (bar chart), booked sessions per week (column chart), 🏆 tutor leaderboard. Charts are plain HTML/CSS. | Only aggregate numbers; logged-in users only (401) |
| **Achievements** | 8 badges on the profile (First lesson, Mentor, Helper, Top rated, Polymath, Learner, Scholar, Feedback giver), locked ones shown greyed out. | Computed from existing data, nothing stored |
| **Sort, reminders, CSV, shortcut** | Sort sessions by soonest / best-rated tutor / newest; ⏰ banner for my sessions starting within 24 h; “⬇️ Export CSV” of my bookings; press `/` to jump to search. | CSV is built in the browser from my own bookings |
| **Installable app (PWA)** | Web app manifest + service worker: “Install app” in Chrome / “Add to Home Screen” on a phone; the page still opens offline. | Network first (new deploys show at once); `/api/` is never cached |
| **Admin role & moderation** | 🛡 Admin tab (visible only to admins): all users with their counts, search, **Block / Unblock**, **Make / Remove admin**. 🛡 buttons on session cards and under reviews remove spam for everyone (two clicks to confirm); the people affected get a 🛡 notification. Admins have a 🛡 next to their name. | Every `/api/admin/*` route checks `is_admin` **from the database** (403 otherwise). Nobody can make themselves admin through the API (`extra="forbid"`); the first admin is set with `python -m scripts.make_admin <username>`. A blocked user can't log in (403, only after a correct password) and their old token stops working (401). You can't change your own status; admins can't be blocked (`CHECK NOT (is_admin AND is_blocked)`) |
| **Notifications** | Bell icon with an unread badge: new booking, cancellation, changed/deleted session, new review, reply to your review, new message. Mark one or all as read; clicking opens the related page. Polled every 20 s. | Created in the same transaction as the action; users see only their own (someone else's id → 404); `CHECK kind IN (…)` |
| **Chat** | "Messages" tab: one conversation per booking between the tutor and the student, new messages appear every 4 s (polling, no WebSockets), unread badge. "💬 Message" buttons in My bookings and I tutor. | Only the two participants (403 for others); cancelled booking → read-only (400); 1–500 chars, `CHECK` not blank; text is escaped; one unread notification per chat instead of one per message |
| **Online sessions / video call** | Tutor ticks "Online session"; the server generates a private Jitsi Meet room link ("Join video call"). | Link is returned **only to the tutor and the booked student** (`null` for everyone else); `CHECK is_online = (meeting_url IS NOT NULL)` |
| **Recommendations** | "Recommended for you": up to 3 open sessions, scored by subjects you studied before, tutor rating and start time, with the reason shown. | Explainable rules, no ML; never recommends own or full sessions |
| **Tutor profile** | Click any tutor name: stats (sessions taught, students helped, upcoming), subjects, average rating, reviews. "I tutor" shows the same stats as tiles. | Read-only, logged-in users |
| **Certificate** | Printable "Certificate of Peer Tutoring" (Print / save as PDF) for tutors with at least one completed session. | Data computed by the backend from real sessions and reviews |
| **Search** | Search by title, tutor or place (debounced input). | `ILIKE` on the server, max 50 chars |
| **Add to calendar** | `.ics` file for booked sessions (Google / Apple / Outlook). | Generated in the browser |
| **Session history** | Past sessions are hidden from the list, kept in My bookings and I tutor. A past session with a student can't be edited or deleted (keeps reviews consistent). | 400 on edit/delete |

### Business rules and where they are enforced

| Rule | Backend check | Database guarantee |
|---|---|---|
| One student place per session | `booking_service.book_session` (row lock `SELECT … FOR UPDATE`) → 409 | partial unique index `uq_bookings_one_active_per_session` (`session_id WHERE status='active'`) |
| No self-booking | `book_session` → 400 | — |
| No booking of sessions that already started | `book_session` → 400 | — |
| Cancellation frees the place | `cancel_booking` sets `status='cancelled'` (history kept) | index only covers active rows |
| Only the student or the tutor may cancel | `cancel_booking` → 403 | — |
| Only the tutor may edit/delete a session | `session_service._get_owned` → 403 | — |
| The tutor is always the logged-in user | `tutor_id` comes from the JWT; extra fields are rejected (`extra="forbid"`) → 422 | FK `tutor_id → users.id` |
| Valid subject, title, place, future date | Pydantic schemas → 422 | `CHECK` constraints |
| Unique username (case-insensitive) | `auth_service.register` → 409 | unique index on `lower(username)` |

Concurrency was tested manually: 12 parallel booking requests for one session → exactly one `201`, eleven `409`.

## Project structure

```
learners/
├── docker-compose.yml        # PostgreSQL 16 (creates learners + learners_test)
├── vercel.json, .vercelignore, requirements.txt, api/index.py   # Vercel deployment
├── db/init/                  # SQL run once when the Docker volume is created
├── backend/
│   ├── requirements.txt
│   ├── .env.example          # copy to .env — the real .env is never committed
│   ├── alembic.ini, alembic/versions/0001_initial_schema.py
│   ├── app/
│   │   ├── main.py           # FastAPI app, error handlers, serves ../frontend
│   │   ├── config.py, database.py, constants.py, exceptions.py
│   │   ├── security.py       # Argon2 + JWT
│   │   ├── deps.py           # get_db, get_current_user
│   │   ├── models/           # SQLAlchemy: User, TutoringSession, Booking
│   │   ├── schemas/          # Pydantic v2 request/response models
│   │   ├── services/         # business logic
│   │   └── routers/          # HTTP endpoints
│   ├── scripts/seed.py       # demo data
│   └── tests/                # pytest (separate test database)
├── frontend/
│   ├── index.html
│   ├── css/styles.css
│   ├── assets/hero.jpg
│   └── js/  config.js · api.js · ui.js · views.js · app.js
└── docs/  ERD.md · MANUAL_TESTS.md · DEFENCE.md · TEAM_GUIDE_RU.md
```

## Setup

Requirements: **Python 3.11+**, **Docker Desktop** (or a local PostgreSQL 14+), Git.

```bash
# 0. Get the code
git clone https://github.com/Ansar0312/learners.git && cd learners

# 1. Database (from the project root)
docker compose up -d

# 2. Backend
cd backend
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                 # Windows: copy .env.example .env
# edit .env: set JWT_SECRET to a long random string
#   python -c "import secrets; print(secrets.token_urlsafe(48))"

# 3. Create tables and load demo data
alembic upgrade head
python -m scripts.seed               # --reset wipes and reloads; --add-missing only adds new demo data

# 4. Run
uvicorn app.main:app --reload
```

Open **http://localhost:8000** (frontend) and **http://localhost:8000/docs** (Swagger API docs).

> Without Docker: create the databases yourself (`CREATE DATABASE learners; CREATE DATABASE learners_test;`) and put your user/password into `DATABASE_URL` and `TEST_DATABASE_URL` in `backend/.env`.

> The frontend is served by FastAPI on the same origin. If you prefer VS Code Live Server (port 5500), it also works: `frontend/js/config.js` then sends requests to port 8000 and `CORS_ORIGINS` already allows port 5500.

### Demo accounts

| Username | Password | Has |
|---|---|---|
| aigerim | demo1234 | tutors Calculus and Statistics, ★ 5.0, has a certificate |
| dias | demo1234 | tutors Programming and Physics, booked an online English session, has an unread chat message from madina |
| madina | demo1234 | tutors Chemistry, booked Python, **can still review** the past "Chain rule drills" |
| alikhan | demo1234 | tutors English (online) and SQL |

These are demonstration values only.

## Tests

Tests use **`TEST_DATABASE_URL`** (`learners_test`), never the main database: all tables there are dropped and recreated at the start of the run and emptied before each test.

```bash
cd backend
source .venv/bin/activate
pytest            # 71 passed
pytest -v         # list every test
```

| Required test | Test |
|---|---|
| Successful registration | `test_auth.py::test_register_success` |
| Successful login | `test_auth.py::test_login_success` |
| Protected request rejected without valid authentication | `test_auth.py::test_protected_request_without_token_rejected`, `…_with_invalid_token_rejected` |
| Successful creation of the main resource | `test_sessions.py::test_create_session_success` |
| Another user's unauthorized modification rejected | `test_sessions.py::test_other_user_cannot_modify_or_delete`, `test_bookings.py::test_unrelated_user_cannot_cancel` |
| Invalid input / topic rule violation rejected | `test_sessions.py::test_invalid_session_input_rejected`, `test_bookings.py::test_self_booking_rejected`, `…_second_booking_rejected_when_full` |

Plus cancellation & rebooking, tutor overview, subject filter, Argon2 storage, database constraints (`test_database.py`) and the extra features (`test_extras.py`: review rules, meeting-link privacy, recommendations, search, locked past sessions; `test_social.py`: notifications, chat permissions, review replies; `test_profile.py`: editable profile). Manual browser checks: [docs/MANUAL_TESTS.md](docs/MANUAL_TESTS.md).

## API

All endpoints except register/login/subjects/health need `Authorization: Bearer <token>`.

| Method | Path | Description | Success | Errors |
|---|---|---|---|---|
| POST | `/api/auth/register` | Create account, returns token | 201 | 409 taken, 422 |
| POST | `/api/auth/login` | Log in, returns token | 200 | 401 |
| POST | `/api/auth/password` | *Extra:* change my password | 204 | 400 wrong current / same, 401, 422 |
| GET | `/api/auth/me` | Current user | 200 | 401 |
| GET | `/api/subjects` | List of subjects | 200 | — |
| GET | `/api/health` | API + database check | 200 | — |
| GET | `/api/sessions?subject=&available=` | All sessions (filters) | 200 | 401, 422 |
| GET | `/api/sessions/mine` | Tutor booking overview | 200 | 401 |
| GET | `/api/sessions/{id}` | One session | 200 | 404 |
| POST | `/api/sessions` | Create session (*extra:* `duration_minutes` 15–240, `repeat_weeks` 1–12) | 201 | 409 time clash, 422 |
| PATCH | `/api/sessions/{id}` | Edit own session | 200 | 403, 404, 422 |
| DELETE | `/api/sessions/{id}` | Delete own session | 204 | 403, 404 |
| POST | `/api/sessions/{id}/book` | Book a place | 201 | 400 self/started, 404, 409 full |
| PUT · DELETE | `/api/sessions/{id}/save` | *Extra:* save / unsave a session (`GET /api/sessions?saved=true` lists them) | 204 | 401, 404 |
| POST · DELETE | `/api/sessions/{id}/waitlist` | *Extra:* join / leave the waitlist of a fully booked session (`?waiting=true` lists them) | 201 / 204 | 400 free place / own / started, 404, 409 already in line |
| GET | `/api/bookings/me` | My active bookings (upcoming and past, with my review) | 200 | 401 |
| POST | `/api/bookings/{id}/cancel` | Cancel (student or tutor) | 200 | 403, 404, 409 already cancelled |
| GET | `/api/admin/users?q=` | *Extra, admin:* all users with counts | 200 | 401, 403 |
| PUT | `/api/admin/users/{id}/blocked` · `/admin` | *Extra, admin:* `{"value": true/false}` block / give admin | 204 | 400 self / admin, 403, 404 |
| DELETE | `/api/admin/sessions/{id}` · `/api/admin/reviews/{id}` | *Extra, admin:* remove any session or review | 204 | 403, 404 |
| GET | `/api/stats` | *Extra:* totals, by subject, by week, tutor leaderboard | 200 | 401 |
| GET | `/api/sessions/recommended` | *Extra:* 3 recommended sessions with a reason | 200 | 401 |
| POST | `/api/bookings/{id}/review` | *Extra:* rate the tutor 1–5 after the session | 201 | 400 not yet / cancelled, 403 not your booking, 409 already reviewed, 422 |
| GET | `/api/users/{id}/profile` | *Extra:* profile (full name, major, year, bio), stats, rating breakdown, reviews, certificate eligibility | 200 | 404 |
| GET · PATCH | `/api/users/me` | *Extra:* read / edit my full name, major, year of study (1–6) and bio | 200 | 401, 422 |
| POST | `/api/reviews/{id}/reply` | *Extra:* tutor replies to a review once | 200 | 403 not your review, 404, 409 already replied |
| GET | `/api/notifications` | *Extra:* my latest 30 notifications + unread count | 200 | 401 |
| GET | `/api/notifications/unread-count` | *Extra:* `{unread, messages}` for the badges (polled) | 200 | 401 |
| POST | `/api/notifications/{id}/read` · `/api/notifications/read-all` | *Extra:* mark as read | 200 | 404 not yours |
| GET | `/api/chats` | *Extra:* my conversations | 200 | 401 |
| GET | `/api/bookings/{id}/messages?after_id=` | *Extra:* messages (only newer than `after_id` when polling); marks the chat as read | 200 | 403, 404 |
| POST | `/api/bookings/{id}/messages` | *Extra:* send a message | 201 | 400 cancelled, 403, 422 |

`GET /api/sessions` also accepts `q` (search) and `include_past`.

Error responses always look like `{"detail": "Readable message"}`; validation errors also contain `"errors": [{"field", "message"}]`. Unexpected errors return a generic message — stack traces are only written to the server log.

## Admin account

There is no way to become admin through the site. Locally, `python -m scripts.seed --reset` also creates **admin / demo1234**. On a real database run (with that database's `DATABASE_URL`):

```bash
python -m scripts.make_admin <username>            # give the admin role
python -m scripts.make_admin <username> --remove   # take it away
```

After that the user sees the 🛡 Admin tab (log out and in again, or reload the page).

## Deployment (Vercel + Neon PostgreSQL)

Live: **https://learners-peer-tutoring.vercel.app** · API docs: **https://learners-peer-tutoring.vercel.app/docs**

| Part | How it runs on Vercel |
|---|---|
| Frontend | `frontend/` is served as static files (`outputDirectory` in `vercel.json`) |
| Backend | `api/index.py` imports the FastAPI app from `backend/app`; `/api/*`, `/docs`, `/openapi.json` are rewritten to it (Python serverless function, region `fra1`) |
| Database | Neon PostgreSQL from the Vercel Marketplace; `DATABASE_URL` is added to the project automatically |
| Secrets | `JWT_SECRET` is a Vercel environment variable (Sensitive); nothing secret is in Git. `.vercelignore` keeps `.env`, tests and tools out of the upload |

On Vercel (`VERCEL` env var is set) the engine uses `NullPool` and disables prepared statements, because serverless instances are short-lived and Neon pools connections itself.

Redeploy / migrate (needs Node.js and `npm i -g vercel`):

```bash
vercel login && vercel link          # once, from the project root
vercel deploy --prod                 # deploy the current folder
vercel env pull .env.production.local --environment=production   # get DATABASE_URL_UNPOOLED
cd backend && ALEMBIC_DATABASE_URL="postgresql+psycopg://<rest of DATABASE_URL_UNPOOLED>" alembic upgrade head
```

## Database

Eight tables (plus `tutoring_sessions.duration_minutes`): `users`, `tutoring_sessions`, `bookings` (required scope) and `reviews`, `notifications`, `messages`, `favorites`, `waitlist` (extra features). Migrations: `0001_initial_schema`, `0002_reviews_and_online_sessions`, `0003_notifications_chat_review_reply`, `0004_editable_user_profile`, `0005_favorites_and_waitlist`, `0006_session_duration`, `0007_admin_role`. See the ER diagram: **[docs/ERD.md](docs/ERD.md)**. Schema changes go through Alembic:

```bash
alembic revision --autogenerate -m "describe change"
alembic upgrade head
```

## Contribution table

| Member | Primary responsibility | Main files | Reviewed |
|---|---|---|---|
| Student 1 — @dosvinci | Database: models, relationships, migrations, ERD, seed data, DB tests; extra: `reviews`, `notifications`, `messages` tables, `favorites`, `waitlist`, online-session and profile columns, session length, admin flags, migrations 0002–0007 | `app/models/`, `app/database.py`, `app/config.py`, `alembic/`, `docker-compose.yml`, `scripts/seed.py`, `tests/conftest.py`, `tests/test_auth.py`, `tests/test_database.py`, `docs/ERD.md` | Student 2 |
| Student 2 — @abayabay1234 | Backend: CRUD, booking workflow, auth/JWT, ownership checks, API tests; extra: reviews & replies, notifications, chat, recommendations, profile & profile editing, search, saved sessions, waitlist with auto-promotion, password change, time-clash rule, weekly repeats, sorting, stats & leaderboard, achievements, admin role & moderation | `app/main.py`, `app/security.py`, `app/deps.py`, `app/exceptions.py`, `app/schemas/`, `app/services/`, `app/routers/`, `tests/test_sessions.py`, `tests/test_bookings.py`, `tests/test_extras.py`, `tests/test_social.py`, `tests/test_profile.py`, `tests/test_waitlist.py`, `tests/test_password.py`, `tests/test_more_extras.py`, `tests/test_admin.py` | Student 1 |
| Student 3 — _name_ | Frontend: pages, forms, responsive styling, accessibility; extra: star rating input, profile, edit-profile form & rating breakdown, printable certificate, chat and notification screens, heart button, weekly calendar grid, password form, stats charts, leaderboard, achievement cards, app icon, admin table | `frontend/index.html`, `frontend/css/`, `frontend/js/views.js`, `frontend/js/ui.js`, `frontend/assets/`, `docs/MANUAL_TESTS.md` | Student 4 |
| Student 4 — @Ansar0312 | Frontend API/auth integration, UI states, integration checks, README, Vercel deployment; extra: notification/chat polling and badges, saving the profile form, video-call link, calendar export, search, save/waitlist actions, calendar week navigation, password change, sort, reminders, CSV export, `/` shortcut, PWA (manifest + service worker), admin actions with two-click confirm | `frontend/js/api.js`, `frontend/js/app.js`, `frontend/js/config.js`, `vercel.json`, `api/index.py`, `README.md`, `docs/DEFENCE.md` | Student 3 |

All members reviewed at least one pull request of another member and can explain the full request → response flow.

## AI-use statement

AI assistance (Claude) was used to help draft parts of the backend structure, tests, frontend refactoring and documentation. Every member reviewed, ran and tested the code in their area, and can explain it. No real secrets or personal data were shared with AI tools; demo data is fictional. _(Edit this paragraph so it truthfully describes how your team used AI.)_
