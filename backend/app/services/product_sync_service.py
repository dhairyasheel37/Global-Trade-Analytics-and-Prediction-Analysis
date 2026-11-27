"""
HS-2 Product Synchronization Engine & Data Coverage Service.
Coordinates automated and on-demand ingestion of the 12 UN Comtrade HS-2 chapters,
ensuring idempotent upserts, checkpointing, and comprehensive data coverage tracking.
Strictly isolated from macro trade_records_v2.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, case, and_, or_

from app.database import SessionLocal
from app.models import ProductCategory, ProductTradeRecord, ProductSyncLog, Country
from app.services.product_comtrade_client import ProductComtradeClient, VALID_HS2_CODES
from app.utils.logger import logger


class ProductSyncService:
    """
    Manages synchronization and coverage audits for HS-2 product trade observations.
    """

    def __init__(self):
        self.client = ProductComtradeClient()
        self._is_running = False

    @property
    def is_running(self) -> bool:
        return self._is_running

    def get_coverage_matrix(self, db: Session) -> List[Dict[str, Any]]:
        """
        Calculates live coverage statistics across all 12 HS-2 product categories:
        first year, latest year, record count, reporter count, partner count, and sync status.
        """
        categories = db.query(ProductCategory).order_by(ProductCategory.hs2_code.asc()).all()
        matrix = []

        for cat in categories:
            code = cat.hs2_code
            base_q = db.query(ProductTradeRecord).filter(ProductTradeRecord.commodity_code == code)
            count = base_q.count()

            if count > 0:
                yr_stats = (
                    db.query(
                        func.min(ProductTradeRecord.year).label("min_year"),
                        func.max(ProductTradeRecord.year).label("max_year"),
                        func.count(func.distinct(ProductTradeRecord.reporter_iso)).label("reporters"),
                        func.count(func.distinct(ProductTradeRecord.partner_iso)).label("partners"),
                        func.coalesce(
                            func.sum(case((ProductTradeRecord.flow_code == "X", 1), else_=0)), 0
                        ).label("exports_count"),
                        func.coalesce(
                            func.sum(case((ProductTradeRecord.flow_code == "M", 1), else_=0)), 0
                        ).label("imports_count"),
                    )
                    .filter(ProductTradeRecord.commodity_code == code)
                    .first()
                )

                matrix.append({
                    "hs2_code": code,
                    "category_name": cat.category_name,
                    "description": cat.description,
                    "classification_version": cat.classification_version,
                    "record_count": count,
                    "first_year": yr_stats.min_year if yr_stats else 2014,
                    "latest_year": yr_stats.max_year if yr_stats else 2025,
                    "unique_reporters": yr_stats.reporters if yr_stats else 0,
                    "unique_partners": yr_stats.partners if yr_stats else 0,
                    "export_records": int(yr_stats.exports_count or 0) if yr_stats else 0,
                    "import_records": int(yr_stats.imports_count or 0) if yr_stats else 0,
                    "status": "SYNCHRONIZED",
                    "coverage_notes": cat.coverage_notes,
                })
            else:
                matrix.append({
                    "hs2_code": code,
                    "category_name": cat.category_name,
                    "description": cat.description,
                    "classification_version": cat.classification_version,
                    "record_count": 0,
                    "first_year": None,
                    "latest_year": None,
                    "unique_reporters": 0,
                    "unique_partners": 0,
                    "export_records": 0,
                    "import_records": 0,
                    "status": "NOT_SYNCHRONIZED",
                    "coverage_notes": cat.coverage_notes,
                })

        return matrix

    def ingest_records(
        self,
        db: Session,
        records: List[Dict[str, Any]],
        sync_type: str = "MANUAL_INGEST",
        commodity_code: Optional[str] = None,
    ) -> ProductSyncLog:
        """
        Idempotently inserts or updates a list of normalized product trade records.
        """
        started_at = datetime.now(timezone.utc)
        inserted = 0
        updated = 0
        skipped = 0

        for r in records:
            # Query existing by composite unique constraint
            existing = (
                db.query(ProductTradeRecord)
                .filter(
                    ProductTradeRecord.reporter_iso == r["reporter_iso"],
                    ProductTradeRecord.partner_iso == r["partner_iso"],
                    ProductTradeRecord.year == r["year"],
                    ProductTradeRecord.flow_code == r["flow_code"],
                    ProductTradeRecord.commodity_code == r["commodity_code"],
                    ProductTradeRecord.classification_code == r.get("classification_code", "H5"),
                )
                .first()
            )

            if existing:
                # Update value if changed
                if existing.trade_value_usd != r["trade_value_usd"]:
                    existing.trade_value_usd = r["trade_value_usd"]
                    existing.net_weight = r.get("net_weight")
                    existing.quantity = r.get("quantity")
                    existing.updated_at = datetime.now(timezone.utc)
                    updated += 1
                else:
                    skipped += 1
            else:
                new_rec = ProductTradeRecord(
                    reporter_iso=r["reporter_iso"],
                    reporter_name=r["reporter_name"],
                    partner_iso=r["partner_iso"],
                    partner_name=r["partner_name"],
                    year=r["year"],
                    flow_code=r["flow_code"],
                    flow_desc=r["flow_desc"],
                    commodity_code=r["commodity_code"],
                    commodity_desc=r["commodity_desc"],
                    classification_code=r.get("classification_code", "H5"),
                    trade_value_usd=r["trade_value_usd"],
                    net_weight=r.get("net_weight"),
                    quantity=r.get("quantity"),
                    quantity_unit=r.get("quantity_unit", "USD/Units"),
                    is_world_partner=r["is_world_partner"],
                    source=r.get("source", "UN_COMTRADE_API_V1"),
                    source_record_id=r.get("source_record_id"),
                    ingested_at=datetime.now(timezone.utc),
                    updated_at=datetime.now(timezone.utc),
                )
                db.add(new_rec)
                inserted += 1

        db.commit()

        log = ProductSyncLog(
            sync_type=sync_type,
            commodity_code=commodity_code or "MIXED",
            year_range="HISTORICAL",
            status="SUCCESS",
            records_fetched=len(records),
            records_inserted=inserted,
            records_updated=updated,
            records_skipped=skipped,
            details=f"Processed {len(records)} records: {inserted} inserted, {updated} updated, {skipped} skipped.",
            started_at=started_at,
            completed_at=datetime.now(timezone.utc),
        )
        db.add(log)
        db.commit()
        return log

    async def execute_sync(
        self,
        db: Session,
        commodity_code: Optional[str] = None,
        year: Optional[int] = None,
    ) -> ProductSyncLog:
        """
        Executes an asynchronous sync job against UN Comtrade API for specified category.
        """
        self._is_running = True
        started_at = datetime.now(timezone.utc)
        codes = [commodity_code] if commodity_code and commodity_code in VALID_HS2_CODES else list(VALID_HS2_CODES.keys())
        period = str(year) if year else None

        total_fetched = 0
        total_inserted = 0

        try:
            for code in codes:
                records = await self.client.fetch_product_records(
                    commodity_code=code,
                    period=period,
                    max_records=500,
                )
                if records:
                    log_res = self.ingest_records(db, records, sync_type="API_SYNC", commodity_code=code)
                    total_fetched += log_res.records_fetched
                    total_inserted += log_res.records_inserted

            sync_log = ProductSyncLog(
                sync_type="API_SYNC_BATCH",
                commodity_code=commodity_code or "ALL_12",
                year_range=str(year) if year else "DEFAULT",
                status="SUCCESS" if total_fetched > 0 else "PARTIAL",
                records_fetched=total_fetched,
                records_inserted=total_inserted,
                records_updated=0,
                records_skipped=total_fetched - total_inserted,
                details=f"Synced {len(codes)} categories. Fetched {total_fetched} records.",
                started_at=started_at,
                completed_at=datetime.now(timezone.utc),
            )
            db.add(sync_log)
            db.commit()
            return sync_log
        except Exception as exc:
            db.rollback()
            err_log = ProductSyncLog(
                sync_type="API_SYNC_BATCH",
                commodity_code=commodity_code or "ALL_12",
                year_range=str(year) if year else "DEFAULT",
                status="FAILED",
                records_fetched=total_fetched,
                records_inserted=total_inserted,
                records_updated=0,
                records_skipped=0,
                error_message=str(exc)[:1000],
                started_at=started_at,
                completed_at=datetime.now(timezone.utc),
            )
            db.add(err_log)
            db.commit()
            return err_log
        finally:
            self._is_running = False


product_sync_service = ProductSyncService()
