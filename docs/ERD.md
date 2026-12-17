# ER diagram

```mermaid
erDiagram
    users ||--o{ tutoring_sessions : "tutors (tutor_id)"
    users ||--o{ bookings : "books (student_id)"
    tutoring_sessions ||--o{ bookings : "has (session_id)"
    bookings ||--o| reviews : "rated by (booking_id, unique)"
    users ||--o{ reviews : "writes (author_id)"
    users ||--o{ reviews : "receives (tutor_id)"
    users ||--o{ notifications : "receives (user_id)"
    bookings ||--o{ messages : "chat (booking_id)"
    users ||--o{ messages : "sends (sender_id)"
    users ||--o{ favorites : "saves (user_id)"
    tutoring_sessions ||--o{ favorites : "saved as (session_id)"
    users ||--o{ waitlist : "waits (user_id)"
    tutoring_sessions ||--o{ waitlist : "queue (session_id)"

    users {
        int id PK
        varchar(20) username "unique, case-insensitive"
        varchar(255) password_hash "Argon2"
        varchar(60) full_name "nullable, extra"
        varchar(60) major "nullable, extra"
        smallint study_year "nullable, CHECK 1-6"
        varchar(300) bio "nullable, extra"
        timestamptz created_at
    }
    tutoring_sessions {
        int id PK
        int tutor_id FK "→ users.id, ON DELETE CASCADE"
        varchar(80) title "CHECK not blank"
        varchar(30) subject "CHECK in subject list"
        timestamptz starts_at
        varchar(60) place "CHECK not blank"
        smallint duration_minutes "15–240, default 60, extra"
        boolean is_online "extra"
        varchar(200) meeting_url "extra, only for participants"
        timestamptz created_at
        timestamptz updated_at
    }
    bookings {
        int id PK
        int session_id FK "→ tutoring_sessions.id, ON DELETE CASCADE"
        int student_id FK "→ users.id, ON DELETE CASCADE"
        varchar(10) status "active | cancelled"
        timestamptz created_at
        timestamptz cancelled_at "nullable"
    }
    reviews {
        int id PK
        int booking_id FK "UNIQUE → bookings.id"
        int author_id FK "→ users.id (student)"
        int tutor_id FK "→ users.id"
        smallint rating "CHECK 1..5"
        varchar(300) comment "nullable"
        varchar(300) tutor_reply "nullable, extra"
        timestamptz replied_at "nullable"
        timestamptz created_at
    }
    notifications {
        int id PK
        int user_id FK "→ users.id (recipient)"
        varchar(20) kind "CHECK in known kinds"
        varchar(200) text
        int session_id FK "nullable, ON DELETE SET NULL"
        int booking_id FK "nullable, ON DELETE SET NULL"
        boolean is_read
        timestamptz created_at
    }
    messages {
        int id PK
        int booking_id FK "→ bookings.id, ON DELETE CASCADE"
        int sender_id FK "→ users.id"
        varchar(500) body "CHECK not blank"
        timestamptz created_at
    }
    favorites {
        int user_id PK,FK "→ users.id, ON DELETE CASCADE"
        int session_id PK,FK "→ tutoring_sessions.id, ON DELETE CASCADE"
        timestamptz created_at
    }
    waitlist {
        int id PK "order in the queue"
        int session_id FK "→ tutoring_sessions.id, ON DELETE CASCADE"
        int user_id FK "→ users.id, ON DELETE CASCADE"
        timestamptz created_at
    }
```

`reviews`, `notifications`, `messages`, `favorites`, `waitlist`, the online-session columns and the profile columns of `users` (`full_name`, `major`, `study_year`, `bio`) are **extra features** (migrations `0002_reviews_and_online_sessions`, `0003_notifications_chat_review_reply`, `0004_editable_user_profile`, `0005_favorites_and_waitlist`, `0006_session_duration`).

## Keys, constraints and indexes

| Table | Constraint / index | Purpose |
|---|---|---|
| users | `uq_users_username_lower` UNIQUE on `lower(username)` | "Dias" and "dias" cannot both exist |
| tutoring_sessions | `ck_sessions_subject` CHECK | only the six known subjects |
| tutoring_sessions | `ck_sessions_title_not_blank`, `ck_sessions_place_not_blank` | no empty text |
| tutoring_sessions | indexes on `tutor_id`, `subject`, `starts_at` | fast filter, tutor overview, ordering |
| bookings | `ck_bookings_status` CHECK | only `active` / `cancelled` |
| bookings | **`uq_bookings_one_active_per_session`** UNIQUE `(session_id) WHERE status = 'active'` | **capacity = 1**: two concurrent requests can never both book the same session |
| tutoring_sessions | `ck_sessions_duration_15_240` CHECK `duration_minutes BETWEEN 15 AND 240` | session length; the overlap rule (no one in two sessions at once) is checked in the service with `starts_at + make_interval(mins => duration_minutes)` |
| tutoring_sessions | `ck_sessions_online_has_link` CHECK `is_online = (meeting_url IS NOT NULL)` | an online session always has a call link, an offline one never |
| reviews | UNIQUE `booking_id` | one review per booking |
| reviews | `ck_reviews_rating_1_5`, `ck_reviews_not_self` | rating 1–5; a tutor can't review themselves |
| users | `ck_users_study_year_1_6` | year of study 1–4 (bachelor) or 5–6 (master) |
| notifications | `ck_notifications_kind`, index `(user_id, is_read)` | only known kinds; fast unread count for the bell |
| notifications | FKs `ON DELETE SET NULL` | a notification survives when its session/booking is deleted |
| favorites | PRIMARY KEY `(user_id, session_id)` | a session is saved at most once per user |
| waitlist | `uq_waitlist_session_user` UNIQUE `(session_id, user_id)` | one place in line per student; the smallest `id` is next |
| messages | `ck_messages_body_not_blank`, index `(booking_id, id)` | no empty messages; fast "messages after id N" polling |

## Relationships

- One **user** can tutor many **sessions** (`tutoring_sessions.tutor_id`).
- One **user** can have many **bookings** as a student (`bookings.student_id`).
- One **session** can have many bookings over time, but **at most one active** booking. Cancelled bookings are kept as history, so after a cancellation the session can be booked again.

- One **booking** can have at most one **review** (written by its student about the session's tutor).

- One **booking** has one **chat**: many **messages** between its student and its tutor.
- Every **user** has many **notifications**.
- A **user** can save many **sessions** (`favorites`, many-to-many) and wait in line for many fully booked sessions (`waitlist`). When the active booking is cancelled, the first `waitlist` row becomes a new booking.

Migrations: `backend/alembic/versions/0001_initial_schema.py`, `0002_reviews_and_online_sessions.py`, `0003_notifications_chat_review_reply.py`, `0004_editable_user_profile.py`, `0005_favorites_and_waitlist.py`, `0006_session_duration.py`.
