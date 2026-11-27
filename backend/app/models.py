from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    DateTime,
    Index,
    ForeignKey,
    Text,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class User(Base):
    """
    SQLAlchemy model representing an application user with role-based authorization.
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="USER")  # "ADMIN" or "USER"
    is_active = Column(Boolean, default=True, nullable=False)
    createdAt = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "role": self.role,
            "is_active": bool(self.is_active),
            "createdAt": self.createdAt.isoformat() if self.createdAt else None,
        }


class TradeRecord(Base):
    """
    SQLAlchemy model representing a single global trade observation record.
    Matches UN Comtrade-style schema with exact data typing and composite indexing.
    """
    __tablename__ = "trade_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    refYear = Column(Integer, nullable=False, doc="Reference year of the trade data")
    reporterISO = Column(String(10), nullable=False, doc="ISO 3-letter code of reporting country")
    reporterDesc = Column(String(255), nullable=False, doc="Full name of reporting country")
    flowCode = Column(String(5), nullable=False, doc="Trade flow code (e.g. 'M' for Import, 'X' for Export)")
    flowDesc = Column(String(50), nullable=False, doc="Trade flow description ('Import', 'Export')")
    partnerISO = Column(String(10), nullable=False, doc="ISO code of partner (e.g. 'W00' for World)")
    partnerDesc = Column(String(255), nullable=False, doc="Partner name ('World')")
    cmdCode = Column(String(20), nullable=False, doc="Commodity/Product classification code ('TOTAL')")
    cmdDesc = Column(String(255), nullable=False, doc="Commodity description ('All Commodities')")
    aggrLevel = Column(Integer, nullable=True, default=0, doc="Aggregation level (0 for total)")
    isLeaf = Column(Boolean, nullable=True, default=False, doc="Is leaf commodity flag")
    qty = Column(Float, nullable=True, doc="Quantity traded (genuine 0 or NULL)")
    netWgt = Column(Float, nullable=True, doc="Net weight in kg (genuine 0 or NULL)")
    grossWgt = Column(Float, nullable=True, doc="Gross weight in kg (genuine 0 or NULL)")
    cifvalue = Column(Float, nullable=True, doc="Cost, Insurance, and Freight value in USD (genuine 0 or NULL)")
    fobvalue = Column(Float, nullable=True, doc="Free on Board value in USD (genuine 0 or NULL)")
    primaryValue = Column(Float, nullable=False, doc="Primary trade value in USD")
    tradeValue = Column(Float, nullable=True, doc="Reported trade value in USD")
    createdAt = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    __table_args__ = (
        Index(
            "idx_trade_dedup",
            "refYear",
            "reporterISO",
            "partnerISO",
            "flowCode",
            "cmdCode",
        ),
    )

    def to_dict(self) -> dict:
        """Converts the record to a dictionary representation."""
        return {
            "id": self.id,
            "refYear": self.refYear,
            "reporterISO": self.reporterISO,
            "reporterDesc": self.reporterDesc,
            "flowCode": self.flowCode,
            "flowDesc": self.flowDesc,
            "partnerISO": self.partnerISO,
            "partnerDesc": self.partnerDesc,
            "cmdCode": self.cmdCode,
            "cmdDesc": self.cmdDesc,
            "aggrLevel": self.aggrLevel,
            "isLeaf": self.isLeaf,
            "qty": self.qty,
            "netWgt": self.netWgt,
            "grossWgt": self.grossWgt,
            "cifvalue": self.cifvalue,
            "fobvalue": self.fobvalue,
            "primaryValue": self.primaryValue,
            "tradeValue": self.tradeValue,
            "createdAt": self.createdAt.isoformat() if self.createdAt else None,
        }


class Country(Base):
    """
    Reference table for sovereign reporting economies and partner territories.
    """
    __tablename__ = "countries"

    country_id = Column(Integer, primary_key=True, autoincrement=True)
    iso_code = Column(String(10), unique=True, nullable=False, index=True)
    country_name = Column(String(255), nullable=False)

    def to_dict(self) -> dict:
        return {
            "country_id": self.country_id,
            "iso_code": self.iso_code,
            "country_name": self.country_name,
        }


class Product(Base):
    """
    Reference table for product / commodity classifications.
    """
    __tablename__ = "products"

    product_id = Column(Integer, primary_key=True, autoincrement=True)
    product_code = Column(String(20), unique=True, nullable=False, index=True)
    product_name = Column(String(255), nullable=False)
    product_level = Column(String(50), nullable=False)

    def to_dict(self) -> dict:
        return {
            "product_id": self.product_id,
            "product_code": self.product_code,
            "product_name": self.product_name,
            "product_level": self.product_level,
        }


class TradeRecordV2(Base):
    """
    Normalized trade observation record supporting granular partner and product dimensions.
    """
    __tablename__ = "trade_records_v2"

    id = Column(Integer, primary_key=True, autoincrement=True)
    year = Column(Integer, nullable=False, index=True)
    reporter_id = Column(Integer, ForeignKey("countries.country_id"), nullable=False, index=True)
    partner_id = Column(Integer, ForeignKey("countries.country_id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.product_id"), nullable=False, index=True)
    flow_code = Column(String(10), nullable=False, index=True)
    flow_name = Column(String(50), nullable=True)
    primary_value = Column(Float, nullable=False)
    fob_value = Column(Float, nullable=True)
    cif_value = Column(Float, nullable=True)
    quantity = Column(Float, nullable=True)
    source = Column(String(50), default="UN_COMTRADE", nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    is_reported = Column(Boolean, default=False, nullable=True)
    is_aggregate = Column(Boolean, default=True, nullable=True)
    legacy_estimation_flag = Column(Integer, default=0, nullable=True)

    reporter = relationship("Country", foreign_keys=[reporter_id])
    partner = relationship("Country", foreign_keys=[partner_id])
    product = relationship("Product", foreign_keys=[product_id])

    __table_args__ = (
        Index(
            "idx_tr_v2_composite",
            "year",
            "reporter_id",
            "partner_id",
            "product_id",
            "flow_code",
        ),
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "year": self.year,
            "reporter_id": self.reporter_id,
            "partner_id": self.partner_id,
            "product_id": self.product_id,
            "flow_code": self.flow_code,
            "flow_name": self.flow_name,
            "primary_value": self.primary_value,
            "fob_value": self.fob_value,
            "cif_value": self.cif_value,
            "quantity": self.quantity,
            "source": self.source,
            "is_reported": self.is_reported,
            "is_aggregate": self.is_aggregate,
            "legacy_estimation_flag": self.legacy_estimation_flag,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class DataSyncLog(Base):
    """
    SQLAlchemy model tracking automated and manual trade data sync executions.
    """
    __tablename__ = "data_sync_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    sync_type = Column(String(50), nullable=False)     # "API_PULL", "SCHEDULED_CRON", "CSV_UPLOAD"
    status = Column(String(20), nullable=False)        # "RUNNING", "SUCCESS", "FAILED"
    started_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    completed_at = Column(DateTime, nullable=True)
    records_processed = Column(Integer, default=0, nullable=False)
    records_inserted = Column(Integer, default=0, nullable=False)
    records_skipped = Column(Integer, default=0, nullable=False)
    records_rejected = Column(Integer, default=0, nullable=False)
    source_name = Column(String(255), nullable=True)   # "UN_COMTRADE_API_V1", filename, etc.
    error_message = Column(String(1000), nullable=True)
    details = Column(String(2000), nullable=True)      # JSON formatted execution metadata

    def to_dict(self) -> dict:
        duration_sec = None
        if self.started_at and self.completed_at:
            duration_sec = round((self.completed_at - self.started_at).total_seconds(), 2)

        return {
            "id": self.id,
            "sync_type": self.sync_type,
            "status": self.status,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_seconds": duration_sec,
            "records_processed": self.records_processed,
            "records_inserted": self.records_inserted,
            "records_skipped": self.records_skipped,
            "records_rejected": self.records_rejected,
            "source_name": self.source_name,
            "error_message": self.error_message,
            "details": self.details,
        }


class BriefingSchedule(Base):
    """
    SQLAlchemy model representing a recurring automated executive PDF briefing subscription.
    """
    __tablename__ = "briefing_schedules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    frequency = Column(String(20), nullable=False, default="MONTHLY")  # "DAILY", "WEEKLY", "MONTHLY", "ON_SYNC"
    reporter_iso = Column(String(10), nullable=True)  # None for Global, or "USA", etc.
    flow_code = Column(String(10), nullable=True, default="TOTAL")
    include_prediction = Column(Boolean, default=True, nullable=False)
    forecast_years = Column(Integer, default=3, nullable=False)
    recipients = Column(String(500), nullable=False)  # Comma-separated emails
    is_active = Column(Boolean, default=True, nullable=False)
    last_run_at = Column(DateTime, nullable=True)
    next_run_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "frequency": self.frequency,
            "reporter_iso": self.reporter_iso,
            "flow_code": self.flow_code,
            "include_prediction": self.include_prediction,
            "forecast_years": self.forecast_years,
            "recipients": self.recipients,
            "is_active": self.is_active,
            "last_run_at": self.last_run_at.isoformat() if self.last_run_at else None,
            "next_run_at": self.next_run_at.isoformat() if self.next_run_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class AlertRule(Base):
    """
    SQLAlchemy model representing an automated trade anomaly and risk alert rule.
    """
    __tablename__ = "alert_rules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(255), nullable=False)
    rule_type = Column(String(50), nullable=False)  # "DEFICIT_EXPANSION_YOY", "EXPORT_CONTRACTION_YOY", "IMPORT_SURGE_YOY", "BALANCE_REVERSAL"
    reporter_iso = Column(String(10), nullable=False, default="ALL")  # Country ISO or "ALL"
    comparison_operator = Column(String(5), nullable=False, default=">")  # ">", "<", ">=", "<="
    threshold_value = Column(Float, nullable=False)  # e.g. 20.0 for 20%
    severity = Column(String(20), nullable=False, default="WARNING")  # "CRITICAL", "WARNING", "INFO"
    recipients = Column(String(500), nullable=True)  # Comma-separated email addresses
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "rule_type": self.rule_type,
            "reporter_iso": self.reporter_iso,
            "comparison_operator": self.comparison_operator,
            "threshold_value": self.threshold_value,
            "severity": self.severity,
            "recipients": self.recipients,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class AlertNotification(Base):
    """
    SQLAlchemy model tracking triggered alert instances and their resolution lifecycle.
    """
    __tablename__ = "alert_notifications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    rule_id = Column(Integer, ForeignKey("alert_rules.id", ondelete="CASCADE"), nullable=True)
    reporter_iso = Column(String(10), nullable=False)
    severity = Column(String(20), nullable=False)  # "CRITICAL", "WARNING", "INFO"
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    observed_value = Column(Float, nullable=True)
    baseline_value = Column(Float, nullable=True)
    delta_pct = Column(Float, nullable=True)
    status = Column(String(20), nullable=False, default="TRIGGERED")  # "TRIGGERED", "ACKNOWLEDGED", "RESOLVED"
    triggered_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    resolved_at = Column(DateTime, nullable=True)

    rule = relationship("AlertRule", backref="notifications")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "rule_id": self.rule_id,
            "reporter_iso": self.reporter_iso,
            "severity": self.severity,
            "title": self.title,
            "message": self.message,
            "observed_value": self.observed_value,
            "baseline_value": self.baseline_value,
            "delta_pct": self.delta_pct,
            "status": self.status,
            "triggered_at": self.triggered_at.isoformat() if self.triggered_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }


class EmailOutboxLog(Base):
    """
    SQLAlchemy model logging all outgoing email dispatches and briefing attachments.
    """
    __tablename__ = "email_outbox_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email_type = Column(String(30), nullable=False)  # "BRIEFING", "ALERT", "TEST"
    subject = Column(String(255), nullable=False)
    recipients = Column(String(500), nullable=False)
    status = Column(String(30), nullable=False)  # "SENT", "SIMULATED_DEV_OUTBOX", "FAILED"
    has_attachment = Column(Boolean, default=False, nullable=False)
    attachment_filename = Column(String(255), nullable=True)
    attachment_path = Column(String(500), nullable=True)
    error_message = Column(String(1000), nullable=True)
    sent_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "email_type": self.email_type,
            "subject": self.subject,
            "recipients": self.recipients,
            "status": self.status,
            "has_attachment": self.has_attachment,
            "attachment_filename": self.attachment_filename,
            "attachment_path": self.attachment_path,
            "error_message": self.error_message,
            "sent_at": self.sent_at.isoformat() if self.sent_at else None,
        }


class CommodityPriceRecord(Base):
    """
    SQLAlchemy model storing physical commodity benchmark prices (World Bank Pink Sheet & futures).
    Supports multi-year time-series for macroeconomic co-movement and econometric correlation.
    """
    __tablename__ = "commodity_prices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    commodity_id = Column(String(50), nullable=False, index=True)
    commodity_name = Column(String(100), nullable=False)
    category = Column(String(50), nullable=False)
    unit = Column(String(50), nullable=False)
    year = Column(Integer, nullable=False, index=True)
    price_usd = Column(Float, nullable=False)
    index_base_2014 = Column(Float, nullable=False)
    source = Column(String(100), default="WORLD_BANK_PINK_SHEET", nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    __table_args__ = (
        Index("idx_commodity_year", "commodity_id", "year", unique=True),
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "commodity_id": self.commodity_id,
            "commodity_name": self.commodity_name,
            "category": self.category,
            "unit": self.unit,
            "year": self.year,
            "price_usd": self.price_usd,
            "index_base_2014": self.index_base_2014,
            "source": self.source,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ==============================================================================
# Pipeline B: Dedicated HS-2 Product Analysis Models (12 Selected Chapters)
# Strictly isolated from macro trade_records_v2 (cmdCode == 'TOTAL').
# ==============================================================================

class ProductCategory(Base):
    """
    Reference table for the 12 selected UN Comtrade HS-2 product chapters.
    Never mixed with macro TOTAL aggregate.
    """
    __tablename__ = "product_categories"

    hs2_code = Column(String(10), primary_key=True)
    category_name = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    classification_version = Column(String(50), default="HS2017 / H5", nullable=False)
    coverage_notes = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self) -> dict:
        return {
            "hs2_code": self.hs2_code,
            "category_name": self.category_name,
            "description": self.description,
            "classification_version": self.classification_version,
            "coverage_notes": self.coverage_notes,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ProductTradeRecord(Base):
    """
    Dedicated granular trade observation store for the 12 selected HS-2 chapters.
    Strictly isolated from Pipeline A macro trade records.
    """
    __tablename__ = "product_trade_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    reporter_iso = Column(String(10), nullable=False, index=True)
    reporter_name = Column(String(255), nullable=False)
    partner_iso = Column(String(10), nullable=False, index=True)
    partner_name = Column(String(255), nullable=False)
    year = Column(Integer, nullable=False, index=True)
    flow_code = Column(String(5), nullable=False, index=True)  # 'M' (Import) or 'X' (Export)
    flow_desc = Column(String(50), nullable=False)
    commodity_code = Column(String(10), ForeignKey("product_categories.hs2_code"), nullable=False, index=True)
    commodity_desc = Column(String(255), nullable=False)
    classification_code = Column(String(20), default="H5", nullable=False)
    trade_value_usd = Column(Float, nullable=False)
    net_weight = Column(Float, nullable=True)
    quantity = Column(Float, nullable=True)
    quantity_unit = Column(String(50), nullable=True)
    is_world_partner = Column(Boolean, default=False, nullable=False, index=True)
    source = Column(String(50), default="UN_COMTRADE", nullable=True)
    source_record_id = Column(String(100), nullable=True)
    ingested_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    category = relationship("ProductCategory", foreign_keys=[commodity_code])

    __table_args__ = (
        Index(
            "idx_product_trade_unique",
            "reporter_iso",
            "partner_iso",
            "year",
            "flow_code",
            "commodity_code",
            "classification_code",
            unique=True,
        ),
        Index(
            "idx_product_trade_query",
            "commodity_code",
            "year",
            "flow_code",
            "reporter_iso",
        ),
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "reporter_iso": self.reporter_iso,
            "reporter_name": self.reporter_name,
            "partner_iso": self.partner_iso,
            "partner_name": self.partner_name,
            "year": self.year,
            "flow_code": self.flow_code,
            "flow_desc": self.flow_desc,
            "commodity_code": self.commodity_code,
            "commodity_desc": self.commodity_desc,
            "classification_code": self.classification_code,
            "trade_value_usd": self.trade_value_usd,
            "net_weight": self.net_weight,
            "quantity": self.quantity,
            "quantity_unit": self.quantity_unit,
            "is_world_partner": self.is_world_partner,
            "source": self.source,
            "source_record_id": self.source_record_id,
            "ingested_at": self.ingested_at.isoformat() if self.ingested_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class ProductSyncLog(Base):
    """
    Audit log specifically for HS-2 Product Analysis synchronization executions.
    """
    __tablename__ = "product_sync_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    sync_type = Column(String(50), nullable=False)     # "FULL_SYNC", "CATEGORY_SYNC", "MANUAL"
    commodity_code = Column(String(10), nullable=True) # None for all, or specific code
    year_range = Column(String(50), nullable=True)     # "2014-2025"
    status = Column(String(20), nullable=False)        # "RUNNING", "SUCCESS", "PARTIAL", "FAILED"
    records_fetched = Column(Integer, default=0, nullable=False)
    records_inserted = Column(Integer, default=0, nullable=False)
    records_updated = Column(Integer, default=0, nullable=False)
    records_skipped = Column(Integer, default=0, nullable=False)
    error_message = Column(String(1000), nullable=True)
    details = Column(Text, nullable=True)
    started_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    completed_at = Column(DateTime, nullable=True)

    def to_dict(self) -> dict:
        duration_sec = None
        if self.started_at and self.completed_at:
            duration_sec = round((self.completed_at - self.started_at).total_seconds(), 2)

        return {
            "id": self.id,
            "sync_type": self.sync_type,
            "commodity_code": self.commodity_code,
            "year_range": self.year_range,
            "status": self.status,
            "records_fetched": self.records_fetched,
            "records_inserted": self.records_inserted,
            "records_updated": self.records_updated,
            "records_skipped": self.records_skipped,
            "duration_seconds": duration_sec,
            "error_message": self.error_message,
            "details": self.details,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


class SchemaMigration(Base):
    """Tracks applied additive schema migrations cleanly across database upgrades."""
    __tablename__ = "schema_migrations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    version = Column(String(40), unique=True, index=True, nullable=False)
    description = Column(String(255), nullable=False)
    applied_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)


class RevokedToken(Base):
    """Persistent JWT revocation ledger enforcing real server-side logout invalidation."""
    __tablename__ = "revoked_tokens"

    id = Column(Integer, primary_key=True, autoincrement=True)
    jti = Column(String(64), unique=True, index=True, nullable=False)
    username = Column(String(50), index=True, nullable=False)
    expires_at = Column(DateTime, nullable=True)
    revoked_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)


class AuditLog(Base):
    """Security and administrative event trail (logins, password updates, user mutations)."""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    actor_username = Column(String(50), index=True, nullable=False)
    action = Column(String(64), index=True, nullable=False)
    target = Column(String(128), nullable=True)
    details = Column(Text, nullable=True)
    ip_address = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "actor_username": self.actor_username,
            "action": self.action,
            "target": self.target,
            "details": self.details,
            "ip_address": self.ip_address,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class SavedScenario(Base):
    """User-saved Armington policy shock simulation scenarios for rapid comparison & recall."""
    __tablename__ = "saved_scenarios"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), index=True, nullable=False)
    name = Column(String(120), nullable=False)
    reporter_iso = Column(String(10), nullable=False)
    partner_iso = Column(String(10), nullable=False)
    product_code = Column(String(10), nullable=False)
    tariff_pct = Column(Float, nullable=False)
    demand_shock_pct = Column(Float, default=0.0, nullable=False)
    custom_elasticity = Column(Float, nullable=True)
    baseline_year = Column(Integer, nullable=True)
    baseline_imports_usd = Column(Float, nullable=True)
    simulated_imports_usd = Column(Float, nullable=True)
    annual_tariff_revenue_usd = Column(Float, nullable=True)
    notes = Column(String(400), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "name": self.name,
            "reporter_iso": self.reporter_iso,
            "partner_iso": self.partner_iso,
            "product_code": self.product_code,
            "tariff_pct": self.tariff_pct,
            "demand_shock_pct": self.demand_shock_pct,
            "custom_elasticity": self.custom_elasticity,
            "baseline_year": self.baseline_year,
            "baseline_imports_usd": self.baseline_imports_usd,
            "simulated_imports_usd": self.simulated_imports_usd,
            "annual_tariff_revenue_usd": self.annual_tariff_revenue_usd,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class WatchlistItem(Base):
    """Pinned analyst economies and bilateral/HS-2 trade corridors."""
    __tablename__ = "watchlist_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), index=True, nullable=False)
    item_type = Column(String(20), nullable=False, default="COUNTRY")  # COUNTRY | CORRIDOR
    reporter_iso = Column(String(10), nullable=False)
    partner_iso = Column(String(10), nullable=True)
    product_code = Column(String(10), nullable=True, default="TOTAL")
    label = Column(String(120), nullable=False)
    notes = Column(String(300), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "item_type": self.item_type,
            "reporter_iso": self.reporter_iso,
            "partner_iso": self.partner_iso,
            "product_code": self.product_code,
            "label": self.label,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }




