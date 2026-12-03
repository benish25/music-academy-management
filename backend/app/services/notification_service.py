from typing import Optional

from sqlalchemy.orm import Session

from app.models.notification import Notification
from app.models.user import User, UserRole


def notify_user(
    db: Session,
    *,
    recipient_user_id: int,
    title: str,
    message: str,
    category: str,
    entity_type: Optional[str] = None,
    entity_id: Optional[int] = None,
) -> Notification:
    notif = Notification(
        recipient_user_id=recipient_user_id,
        title=title,
        message=message,
        category=category,
        entity_type=entity_type,
        entity_id=entity_id,
        is_read=False,
    )
    db.add(notif)
    return notif


def notify_main_admin(
    db: Session,
    *,
    title: str,
    message: str,
    category: str,
    entity_type: Optional[str] = None,
    entity_id: Optional[int] = None,
) -> None:
    admins = (
        db.query(User)
        .filter(
            User.role.in_([UserRole.MAIN_ADMIN.value, UserRole.MANAGER.value]),
            User.is_active.is_(True),
        )
        .all()
    )
    for admin in admins:
        notify_user(
            db,
            recipient_user_id=admin.id,
            title=title,
            message=message,
            category=category,
            entity_type=entity_type,
            entity_id=entity_id,
        )
