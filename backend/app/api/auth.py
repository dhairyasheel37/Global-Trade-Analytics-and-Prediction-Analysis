from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import (
    LoginRequest,
    TokenResponse,
    UserResponse,
    LogoutResponse,
    ChangePasswordRequest,
)
from app.utils.auth import (
    verify_password,
    hash_password,
    create_access_token,
    revoke_token_jti,
    record_audit_event,
)
from app.utils.rate_limit import login_rate_limiter
from app.dependencies import get_current_user, security
from app.utils.logger import logger

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/login", response_model=TokenResponse)
def login(request_payload: LoginRequest, http_request: Request, db: Session = Depends(get_db)):
    """
    Authenticates username and password.
    Returns JWT access token on success.
    Returns generic 401 on failure without revealing which field was incorrect.
    Enforces brute-force sliding-window throttling after repeated failed logins.
    """
    client_ip = http_request.client.host if http_request.client else "unknown"
    username_clean = request_payload.username.strip()
    rate_key = f"{client_ip}:{username_clean.lower()}"

    if login_rate_limiter.is_blocked(rate_key):
        logger.warning(f"Rate limit triggered on login for key='{rate_key}'")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed login attempts. Please wait 60 seconds before retrying.",
            headers={"Retry-After": "60"},
        )

    user = db.query(User).filter(User.username == username_clean).first()

    # Generic check to prevent user enumeration
    if not user or not verify_password(request_payload.password, user.hashed_password):
        login_rate_limiter.record_failure(rate_key)
        logger.warning(f"Failed login attempt for username: '{request_payload.username}'")
        record_audit_event(
            db,
            actor_username=username_clean or "anonymous",
            action="LOGIN_FAILED",
            ip_address=client_ip,
            details="Invalid credentials rejected.",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if getattr(user, "is_active", True) is False:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated. Contact an administrator.",
        )

    login_rate_limiter.reset(rate_key)

    # Issue JWT token
    access_token = create_access_token(
        data={"sub": user.username, "role": user.role}
    )
    logger.info(f"Successful login for user '{user.username}' (Role: '{user.role}')")
    record_audit_event(
        db,
        actor_username=user.username,
        action="LOGIN_SUCCESS",
        ip_address=client_ip,
        details=f"Role={user.role}",
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.post("/logout", response_model=LogoutResponse)
def logout(
    http_request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db),
):
    """
    Revokes the active JWT jti server-side when supplied and closes the session.
    Remains idempotent when called without credentials so stateless clients still succeed cleanly.
    """
    if credentials and credentials.credentials:
        revoked = revoke_token_jti(db, credentials.credentials)
        if revoked:
            client_ip = http_request.client.host if http_request.client else "unknown"
            record_audit_event(
                db,
                actor_username="authenticated_session",
                action="TOKEN_REVOKED",
                ip_address=client_ip,
                details="Session token invalidated on logout.",
            )
    return LogoutResponse(message="Logged out successfully")


@router.post("/change-password", response_model=LogoutResponse)
def change_password(
    payload: ChangePasswordRequest,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Allows the authenticated user to rotate their own password cleanly."""
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )
    if payload.new_password == payload.current_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must differ from the current password.",
        )

    current_user.hashed_password = hash_password(payload.new_password)
    db.commit()
    client_ip = http_request.client.host if http_request.client else "unknown"
    record_audit_event(
        db,
        actor_username=current_user.username,
        action="PASSWORD_CHANGED",
        target=current_user.username,
        ip_address=client_ip,
        details="Self-service password rotation completed.",
    )
    return LogoutResponse(message="Password updated successfully.")


@router.get("/me", response_model=UserResponse)
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    """
    Returns the currently authenticated user's profile and role.
    Requires a valid JWT Bearer token.
    """
    return UserResponse.model_validate(current_user)
