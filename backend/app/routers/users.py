from fastapi import APIRouter

from app.deps import CurrentUser, DbSession
from app.schemas.review import ProfileOut
from app.services import review_service

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("/{user_id}/profile", response_model=ProfileOut)
def profile(user_id: int, _: CurrentUser, db: DbSession):
    """Extra feature: tutor profile with statistics and reviews (also used for the certificate)."""
    return review_service.get_profile(db, user_id)
