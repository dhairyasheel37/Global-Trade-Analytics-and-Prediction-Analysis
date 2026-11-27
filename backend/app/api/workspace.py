"""
Analyst Workspace API Router:
Persists per-user Saved Armington Policy Scenarios and Pinned Country/Corridor Watchlists.
"""
from typing import List
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User, SavedScenario, WatchlistItem
from app.schemas import (
    SavedScenarioCreate,
    SavedScenarioResponse,
    WatchlistItemCreate,
    WatchlistItemResponse,
)
from app.utils.auth import record_audit_event

router = APIRouter(prefix="/workspace", tags=["Analyst Workspace"])


@router.get("/scenarios", response_model=List[SavedScenarioResponse])
def list_saved_scenarios(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Returns saved Armington policy scenarios owned by the current authenticated user."""
    rows = (
        db.query(SavedScenario)
        .filter(SavedScenario.username == current_user.username)
        .order_by(SavedScenario.created_at.desc())
        .all()
    )
    return [SavedScenarioResponse(**r.to_dict()) for r in rows]


@router.post("/scenarios", response_model=SavedScenarioResponse, status_code=status.HTTP_201_CREATED)
def create_saved_scenario(
    payload: SavedScenarioCreate,
    http_request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Saves an evaluated tariff policy scenario cleanly to the database."""
    row = SavedScenario(
        username=current_user.username,
        name=payload.name.strip(),
        reporter_iso=payload.reporter_iso.strip().upper(),
        partner_iso=payload.partner_iso.strip().upper(),
        product_code=payload.product_code.strip().upper(),
        tariff_pct=float(payload.tariff_pct),
        demand_shock_pct=float(payload.demand_shock_pct),
        custom_elasticity=payload.custom_elasticity,
        baseline_year=payload.baseline_year,
        baseline_imports_usd=payload.baseline_imports_usd,
        simulated_imports_usd=payload.simulated_imports_usd,
        annual_tariff_revenue_usd=payload.annual_tariff_revenue_usd,
        notes=payload.notes.strip() if payload.notes else None,
        created_at=datetime.now(timezone.utc),
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    ip_addr = http_request.client.host if http_request.client else "unknown"
    record_audit_event(
        db,
        actor_username=current_user.username,
        action="SCENARIO_SAVED",
        target=f"{row.reporter_iso}<-{row.partner_iso} HS {row.product_code}",
        ip_address=ip_addr,
        details=f"name='{row.name}', tariff={row.tariff_pct}%",
    )
    return SavedScenarioResponse(**row.to_dict())


@router.delete("/scenarios/{scenario_id}")
def delete_saved_scenario(
    scenario_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Deletes a saved scenario owned by the requesting user (or any for ADMIN)."""
    row = db.query(SavedScenario).filter(SavedScenario.id == scenario_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Saved scenario not found.")
    if row.username != current_user.username and current_user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="Cannot delete another user's saved scenario.")
    db.delete(row)
    db.commit()
    return {"deleted": True, "id": scenario_id}


@router.get("/watchlists", response_model=List[WatchlistItemResponse])
def list_watchlist_items(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Lists pinned economies and bilateral corridors for the active user."""
    rows = (
        db.query(WatchlistItem)
        .filter(WatchlistItem.username == current_user.username)
        .order_by(WatchlistItem.created_at.desc())
        .all()
    )
    return [WatchlistItemResponse(**r.to_dict()) for r in rows]


@router.post("/watchlists", response_model=WatchlistItemResponse, status_code=status.HTTP_201_CREATED)
def create_watchlist_item(
    payload: WatchlistItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Pins an economy or bilateral HS-2 corridor to the analyst's persistent watchlist."""
    rep_iso = payload.reporter_iso.strip().upper()
    par_iso = payload.partner_iso.strip().upper() if payload.partner_iso else None
    prod_code = (payload.product_code or "TOTAL").strip().upper()

    existing = (
        db.query(WatchlistItem)
        .filter(
            WatchlistItem.username == current_user.username,
            WatchlistItem.item_type == payload.item_type,
            WatchlistItem.reporter_iso == rep_iso,
            WatchlistItem.partner_iso == par_iso,
            WatchlistItem.product_code == prod_code,
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="This entity is already pinned in your watchlist.")

    item = WatchlistItem(
        username=current_user.username,
        item_type=payload.item_type,
        reporter_iso=rep_iso,
        partner_iso=par_iso,
        product_code=prod_code,
        label=payload.label.strip(),
        notes=payload.notes.strip() if payload.notes else None,
        created_at=datetime.now(timezone.utc),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return WatchlistItemResponse(**item.to_dict())


@router.delete("/watchlists/{item_id}")
def delete_watchlist_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Removes an entry from the user's watchlist."""
    item = db.query(WatchlistItem).filter(WatchlistItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Watchlist item not found.")
    if item.username != current_user.username and current_user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="Cannot remove another user's watchlist entry.")
    db.delete(item)
    db.commit()
    return {"deleted": True, "id": item_id}
