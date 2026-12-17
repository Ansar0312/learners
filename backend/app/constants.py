"""Values shared by models, schemas and services."""

SUBJECTS: tuple[str, ...] = (
    "Calculus",
    "Programming",
    "Statistics",
    "Physics",
    "English",
    "Chemistry",
)

BOOKING_ACTIVE = "active"
BOOKING_CANCELLED = "cancelled"

# Extra feature: in-app notifications
NOTIFICATION_KINDS: tuple[str, ...] = (
    "booking_created",   # tutor: someone booked your session
    "booking_cancelled", # the other side cancelled
    "session_changed",   # student: tutor changed time/place
    "session_deleted",   # student: tutor deleted a booked session
    "review_received",   # tutor: new rating
    "review_reply",      # student: tutor replied to your review
    "message_received",  # chat message
    "waitlist_promoted", # student: a place opened and you got it from the waitlist
)
