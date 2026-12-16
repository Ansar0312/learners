from fastapi import APIRouter

from app.deps import CurrentUser, DbSession
from app.schemas.notification import NotificationList, NotificationOut, UnreadCounts
from app.services import notification_service

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("", response_model=NotificationList)
def list_notifications(user: CurrentUser, db: DbSession):
    """Extra feature: my latest 30 notifications and the unread count."""
    return notification_service.list_for(db, user)


@router.get("/unread-count", response_model=UnreadCounts)
def unread_count(user: CurrentUser, db: DbSession):
    """Cheap endpoint the frontend polls every ~20 s for the bell badge."""
    return notification_service.unread_counts(db, user)


@router.post("/read-all", response_model=UnreadCounts)
def read_all(user: CurrentUser, db: DbSession):
    return notification_service.mark_all_read(db, user)


@router.post("/{notification_id}/read", response_model=NotificationOut)
def read_one(notification_id: int, user: CurrentUser, db: DbSession):
    return notification_service.mark_read(db, user, notification_id)
