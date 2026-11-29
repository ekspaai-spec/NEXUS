from sqlalchemy.orm import Session

from .models import AuditLog, utcnow


def log_action(
    db: Session,
    user_id: str,
    action: str,
    outcome: str,
    resource: str | None = None,
    detail: dict | None = None,
) -> None:
    db.add(
        AuditLog(
            user_id=user_id,
            action=action,
            outcome=outcome,
            resource=resource,
            detail=detail,
            timestamp=utcnow(),
        )
    )

