import secrets
from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import _auth_user_cache_key
from app.models.auth.user import User
from app.models.auth.user_session import UserSession
from app.models.club.club import Club
from app.models.club.club_join_request import ClubJoinRequest
from app.models.club.club_member import ClubMember
from app.models.club.event import ClubEvent
from app.models.club.message import ClubMessage
from app.models.club.post import ClubPost
from app.models.club.post_comment import ClubPostComment
from app.models.club.post_image import ClubPostImage
from app.models.club.post_like import ClubPostLike
from app.models.moderation.user_block import UserBlock
from app.models.notification.notification import Notification
from app.services.cache_service import cache_service
from app.services.storage_service import storage_service


async def delete_account(db: Session, user: User) -> None:
    """Borra el contenido personal y anonimiza lo que se conserva por auditoría."""
    post_ids = list(
        db.execute(select(ClubPost.id).where(ClubPost.id_author == user.id)).scalars()
    )
    post_image_keys = (
        list(
            db.execute(
                select(ClubPostImage.url).where(ClubPostImage.id_post.in_(post_ids))
            ).scalars()
        )
        if post_ids
        else []
    )

    public_object_keys = [user.photo, *post_image_keys]
    for object_key in public_object_keys:
        if object_key and not object_key.startswith(("http://", "https://")):
            await storage_service.delete_file(
                settings.R2_BUCKET_PUBLIC,
                object_key,
            )

    led_clubs = list(
        db.execute(select(Club).where(Club.id_leader == user.id)).scalars()
    )
    for club in led_clubs:
        successor_id = db.execute(
            select(ClubMember.id_user)
            .join(User, User.id == ClubMember.id_user)
            .where(
                ClubMember.id_club == club.id,
                ClubMember.id_user != user.id,
                User.is_active.is_(True),
            )
            .order_by(ClubMember.joined_at.asc(), ClubMember.id.asc())
            .limit(1)
        ).scalar_one_or_none()
        if successor_id is None:
            club.archived_at = datetime.now(UTC)
        else:
            club.id_leader = successor_id

    # Social content and personal relationships are not retained.
    if post_ids:
        db.execute(delete(ClubPost).where(ClubPost.id.in_(post_ids)))
    db.execute(delete(ClubPostComment).where(ClubPostComment.id_user == user.id))
    db.execute(delete(ClubPostLike).where(ClubPostLike.id_user == user.id))
    db.execute(delete(ClubMessage).where(ClubMessage.id_user == user.id))
    db.execute(delete(ClubEvent).where(ClubEvent.id_author == user.id))
    db.execute(delete(ClubJoinRequest).where(ClubJoinRequest.id_user == user.id))
    db.execute(delete(ClubMember).where(ClubMember.id_user == user.id))
    db.execute(delete(Notification).where(Notification.id_user == user.id))
    db.execute(
        delete(UserBlock).where(
            (UserBlock.blocker_id == user.id) | (UserBlock.blocked_id == user.id)
        )
    )
    db.execute(delete(UserSession).where(UserSession.id_user == user.id))

    tombstone = secrets.token_urlsafe(18)
    user.email = f"deleted-{user.id}-{tombstone}@deleted.invalid"
    user.oauth_provider = "deleted"
    user.oauth_sub = tombstone
    user.name = "Cuenta eliminada"
    user.photo = None
    user.id_career = None
    user.is_active = False

    db.commit()

    cache_service.delete(f"users:me:v1:{user.id}")
    cache_service.delete(_auth_user_cache_key(user.id))
