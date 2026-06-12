"""
api.py — Async wrapper around the SilverSMM24 REST API (v2).

All methods raise SmmApiError on non-OK HTTP responses or unexpected
JSON shapes so callers only need to handle one exception type.

Reference: https://silversmm24.com/api/v2  (POST-only, form-encoded)
"""

import logging
from typing import Any

import aiohttp

from config import SMM_API_KEY, SMM_API_URL

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Custom exception
# ---------------------------------------------------------------------------

class SmmApiError(Exception):
    """Raised when the SilverSMM24 API returns an error or an unexpected shape."""


# ---------------------------------------------------------------------------
# Low-level POST helper
# ---------------------------------------------------------------------------

async def _post(payload: dict[str, Any]) -> Any:
    """
    Send a POST request to the API and return the parsed JSON body.
    Injects the API key automatically.
    Raises SmmApiError on HTTP errors or when the API signals an error.
    """
    payload["key"] = SMM_API_KEY

    log.debug("SilverSMM24 API request → %s", {k: v for k, v in payload.items() if k != "key"})

    async with aiohttp.ClientSession() as session:
        try:
            async with session.post(
                SMM_API_URL,
                data=payload,
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                if resp.status != 200:
                    raise SmmApiError(
                        f"HTTP {resp.status} from SilverSMM24 API"
                    )
                data = await resp.json(content_type=None)
        except aiohttp.ClientError as exc:
            raise SmmApiError(f"Network error: {exc}") from exc

    log.debug("SilverSMM24 API response ← %s", data)

    # The API wraps errors in {"error": "message"}
    if isinstance(data, dict) and "error" in data:
        raise SmmApiError(data["error"])

    return data


# ---------------------------------------------------------------------------
# Public API methods
# ---------------------------------------------------------------------------

async def fetch_services() -> list[dict]:
    """
    Retrieve the full service catalogue.
    Returns a list of service dicts from the API.
    """
    data = await _post({"action": "services"})

    if not isinstance(data, list):
        raise SmmApiError(f"Expected list from 'services' action, got: {type(data).__name__}")

    return data


async def get_balance() -> dict:
    """
    Fetch account balance.
    Returns a dict with at least 'balance' and 'currency' keys.
    """
    data = await _post({"action": "balance"})

    if not isinstance(data, dict):
        raise SmmApiError(f"Expected dict from 'balance' action, got: {type(data).__name__}")

    return data


async def get_order_status(order_id: int) -> dict:
    """
    Fetch the status of a specific order by its SilverSMM24 order-id.
    Returns a dict with 'charge', 'start_count', 'status', 'remains', 'currency'.
    """
    data = await _post({"action": "status", "order": order_id})

    if not isinstance(data, dict):
        raise SmmApiError(
            f"Expected dict from 'status' action, got: {type(data).__name__}"
        )

    return data


async def place_order(service_id: int, link: str, quantity: int) -> dict:
    """
    Submit a new order to the API.
    Returns a dict that should include an 'order' key with the new order-id.
    """
    data = await _post(
        {
            "action": "add",
            "service": service_id,
            "link": link,
            "quantity": quantity,
        }
    )

    if not isinstance(data, dict):
        raise SmmApiError(
            f"Expected dict from 'add' action, got: {type(data).__name__}"
        )

    return data
