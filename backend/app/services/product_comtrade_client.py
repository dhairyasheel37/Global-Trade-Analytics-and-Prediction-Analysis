"""
Asynchronous UN Comtrade API Client for HS-2 Product Analysis Module.
Exclusively retrieves and normalizes observations for the 12 selected HS-2 chapters:
10, 27, 29, 30, 39, 61, 62, 71, 72, 84, 85, 87.
Strictly rejects 'TOTAL' aggregate requests.
"""
from __future__ import annotations

import os
import asyncio
import logging
from typing import Dict, List, Any, Optional
import httpx

from app.utils.logger import logger

COMTRADE_PREVIEW_URL = "https://comtradeapi.un.org/public/v1/preview/C/A/HS"
COMTRADE_AUTH_URL = "https://comtradeapi.un.org/data/v1/get/C/A/HS"

VALID_HS2_CODES = {
    "10": "Cereals",
    "27": "Mineral fuels and oils",
    "29": "Organic chemicals",
    "30": "Pharmaceutical products",
    "39": "Plastics and articles thereof",
    "61": "Knitted apparel",
    "62": "Woven apparel",
    "71": "Precious metals and stones",
    "72": "Iron and steel",
    "84": "Machinery and mechanical appliances",
    "85": "Electrical machinery and electronics",
    "87": "Vehicles and automotive products",
}

DEFAULT_HEADERS = {
    "User-Agent": "GlobalTradeAnalytics-ProductModule/1.0 (academic-research; Python/httpx)"
}


class ProductComtradeClient:
    """
    Dedicated client for UN Comtrade HS-2 product chapter ingestion.
    Enforces rate limits, exponential backoff, and product schema validation.
    """

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("UN_COMTRADE_API_KEY")
        self.is_authenticated = bool(self.api_key)
        self.base_url = COMTRADE_AUTH_URL if self.is_authenticated else COMTRADE_PREVIEW_URL
        self.min_request_interval = 0.2 if self.is_authenticated else 2.5
        self._last_request_time = 0.0

    def _get_headers(self) -> Dict[str, str]:
        headers = dict(DEFAULT_HEADERS)
        if self.api_key:
            headers["Ocp-Apim-Subscription-Key"] = self.api_key
        return headers

    async def _rate_limit_throttle(self) -> None:
        """Enforces safe delay between outgoing requests to comply with UN API limits."""
        now = asyncio.get_event_loop().time()
        elapsed = now - self._last_request_time
        if elapsed < self.min_request_interval:
            wait_time = self.min_request_interval - elapsed
            await asyncio.sleep(wait_time)
        self._last_request_time = asyncio.get_event_loop().time()

    def validate_commodity_code(self, cmd_code: str) -> str:
        """Validates that the commodity code belongs to the 12 supported HS-2 chapters."""
        code_clean = str(cmd_code).strip()
        if code_clean.upper() == "TOTAL":
            raise ValueError("Macro code 'TOTAL' is strictly forbidden in ProductComtradeClient.")
        if code_clean not in VALID_HS2_CODES:
            raise ValueError(
                f"Unsupported HS-2 code '{code_clean}'. "
                f"Supported chapters are: {', '.join(sorted(VALID_HS2_CODES.keys()))}"
            )
        return code_clean

    def normalize_record(self, raw: Dict[str, Any], default_cmd_code: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Normalizes a raw UN Comtrade API record into the ProductTradeRecord schema.
        Validates the commodity code, reporter, partner, flow, and primary value.
        """
        # Commodity code validation
        raw_cmd = raw.get("cmdCode") or default_cmd_code
        if not raw_cmd:
            return None
        cmd_clean = str(raw_cmd).strip()
        if cmd_clean.upper() == "TOTAL" or cmd_clean not in VALID_HS2_CODES:
            return None

        # Period / Year
        period = raw.get("period") or raw.get("refYear")
        try:
            year = int(period)
        except (ValueError, TypeError):
            return None

        # Flow Code ('M' or 'X')
        flow = str(raw.get("flowCode") or "").strip().upper()
        if flow in ("M", "1"):
            flow_code = "M"
            flow_desc = "Import"
        elif flow in ("X", "2"):
            flow_code = "X"
            flow_desc = "Export"
        else:
            return None

        # Reporter and Partner
        rep_iso = str(raw.get("reporterCodeIsoAlpha3") or raw.get("reporterISO") or "").strip().upper()
        rep_desc = str(raw.get("reporterDesc") or rep_iso).strip()
        part_iso = str(raw.get("partnerCodeIsoAlpha3") or raw.get("partnerISO") or "").strip().upper()
        part_desc = str(raw.get("partnerDesc") or part_iso).strip()

        if not rep_iso:
            return None
        if not part_iso:
            part_iso = "W00"
            part_desc = "World"

        is_world = part_iso in ("W00", "WORLD", "0")

        # Monetary value (USD)
        val = raw.get("primaryValue") if raw.get("primaryValue") is not None else raw.get("tradeValue")
        if val is None:
            return None
        try:
            trade_val = float(val)
        except (ValueError, TypeError):
            return None

        # Physical quantities
        qty = raw.get("qty")
        net_wgt = raw.get("netWgt")

        return {
            "reporter_iso": rep_iso,
            "reporter_name": rep_desc,
            "partner_iso": part_iso,
            "partner_name": part_desc,
            "year": year,
            "flow_code": flow_code,
            "flow_desc": flow_desc,
            "commodity_code": cmd_clean,
            "commodity_desc": VALID_HS2_CODES[cmd_clean],
            "classification_code": str(raw.get("classificationCode") or "H5").strip(),
            "trade_value_usd": trade_val,
            "net_weight": float(net_wgt) if net_wgt is not None else None,
            "quantity": float(qty) if qty is not None else None,
            "quantity_unit": str(raw.get("qtyUnitDesc") or "USD/Units"),
            "is_world_partner": is_world,
            "source": "UN_COMTRADE_API_V1",
            "source_record_id": str(raw.get("id") or f"HS2_{cmd_clean}_{rep_iso}_{part_iso}_{year}_{flow_code}"),
        }

    async def fetch_product_records(
        self,
        commodity_code: str,
        reporter_code: Optional[str] = None,
        partner_code: Optional[str] = None,
        period: Optional[str] = None,
        flow_code: Optional[str] = None,
        max_records: int = 500,
    ) -> List[Dict[str, Any]]:
        """
        Queries UN Comtrade API for a specific HS-2 commodity chapter.
        Applies exponential backoff on HTTP 429 or 5xx.
        """
        valid_cmd = self.validate_commodity_code(commodity_code)
        params: Dict[str, Any] = {
            "cmdCode": valid_cmd,
            "maxRecords": max_records,
        }
        if reporter_code:
            params["reporterCode"] = reporter_code
        if partner_code:
            params["partnerCode"] = partner_code
        if period:
            params["period"] = period
        if flow_code:
            params["flowCode"] = flow_code

        retries = 3
        backoff = 2.0

        for attempt in range(retries):
            await self._rate_limit_throttle()
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    resp = await client.get(self.base_url, params=params, headers=self._get_headers())
                    if resp.status_code == 200:
                        data = resp.json()
                        raw_data = data.get("data", [])
                        normalized = []
                        for item in raw_data:
                            norm = self.normalize_record(item, default_cmd_code=valid_cmd)
                            if norm:
                                normalized.append(norm)
                        return normalized
                    elif resp.status_code == 429:
                        logger.warning(f"Comtrade API rate limit (429) hit. Backing off {backoff}s...")
                        await asyncio.sleep(backoff)
                        backoff *= 2.0
                    elif resp.status_code in (500, 502, 503, 504):
                        logger.warning(f"Comtrade server error ({resp.status_code}). Retrying in {backoff}s...")
                        await asyncio.sleep(backoff)
                        backoff *= 2.0
                    else:
                        logger.error(f"Comtrade API returned {resp.status_code}: {resp.text[:200]}")
                        break
            except (httpx.RequestError, httpx.TimeoutException) as exc:
                logger.warning(f"HTTP request failed on attempt {attempt+1}: {exc}. Backing off {backoff}s...")
                await asyncio.sleep(backoff)
                backoff *= 2.0

        return []
