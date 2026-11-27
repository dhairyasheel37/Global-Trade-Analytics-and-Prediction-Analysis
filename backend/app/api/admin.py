from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, AuditLog, SchemaMigration
from app.schemas import (
    AdminPingResponse,
    AdminUserCreate,
    AdminUserUpdate,
    AuditLogItem,
    UserResponse,
)
from app.dependencies import require_admin
from app.utils.auth import hash_password, record_audit_event

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/ping", response_model=AdminPingResponse)
def admin_ping(admin: User = Depends(require_admin)):
    """
    Protected admin-only verification endpoint.
    Returns 200 for ADMIN role.
    Returns 403 Forbidden with 'Admin access required.' for non-admin users.
    Returns 401 Unauthorized for unauthenticated requests.
    """
    return AdminPingResponse(
        message="Admin access granted.",
        admin_user=admin.username,
        role=admin.role,
    )


@router.get("/users", response_model=List[UserResponse])
def list_users(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Lists all platform user accounts with role and active status (Admin only)."""
    users = db.query(User).order_by(User.id.asc()).all()
    return [UserResponse.model_validate(u) for u in users]


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: AdminUserCreate,
    http_request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Provisions a new USER or ADMIN analyst account (Admin only)."""
    clean_username = payload.username.strip()
    if db.query(User).filter(User.username == clean_username).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Username '{clean_username}' already exists.",
        )

    new_user = User(
        username=clean_username,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    client_ip = http_request.client.host if http_request.client else "unknown"
    record_audit_event(
        db,
        actor_username=admin.username,
        action="USER_CREATED",
        target=clean_username,
        ip_address=client_ip,
        details=f"Provisioned role={payload.role}",
    )
    return UserResponse.model_validate(new_user)


@router.patch("/users/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    payload: AdminUserUpdate,
    http_request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Updates user role or active status while guarding against self-lockout."""
    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found.")

    if target_user.id == admin.id and payload.is_active is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot deactivate their own active account.",
        )
    if target_user.id == admin.id and payload.role == "USER":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot demote their own active role.",
        )

    if payload.role is not None:
        target_user.role = payload.role
    if payload.is_active is not None:
        target_user.is_active = payload.is_active

    db.commit()
    db.refresh(target_user)

    client_ip = http_request.client.host if http_request.client else "unknown"
    record_audit_event(
        db,
        actor_username=admin.username,
        action="USER_UPDATED",
        target=target_user.username,
        ip_address=client_ip,
        details=f"role={target_user.role}, is_active={target_user.is_active}",
    )
    return UserResponse.model_validate(target_user)


@router.get("/audit-logs", response_model=List[AuditLogItem])
def get_audit_logs(
    limit: int = Query(50, ge=1, le=250),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Returns recent authentication & administrative audit events (Admin only)."""
    rows = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(limit).all()
    return [AuditLogItem(**r.to_dict()) for r in rows]


@router.get("/migrations")
def get_schema_migrations(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Lists applied idempotent database schema migrations (Admin only)."""
    rows = db.query(SchemaMigration).order_by(SchemaMigration.id.asc()).all()
    return [
        {
            "version": r.version,
            "description": r.description,
            "applied_at": r.applied_at.isoformat() if r.applied_at else None,
        }
        for r in rows
    ]
