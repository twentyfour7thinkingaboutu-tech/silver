"""
database.py — Async SQLite helpers (aiosqlite).

Tables
------
services   — cached from SilverSMM24 /api/v2?action=services
orders     — local history of every order placed through the bot

All public functions accept / return plain dicts so the rest of the
codebase never has to touch aiosqlite Row objects directly.
"""

import logging
from typing import Any

import aiosqlite

from config import DATABASE_PATH

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

_DDL = """
CREATE TABLE IF NOT EXISTS services (
    service_id   INTEGER PRIMARY KEY,
    name         TEXT    NOT NULL,
    category     TEXT    NOT NULL,
    rate         REAL    NOT NULL,
    min_order    INTEGER NOT NULL DEFAULT 0,
    max_order    INTEGER NOT NULL DEFAULT 0,
    description  TEXT,
    updated_at   DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS orders (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id     INTEGER UNIQUE,           -- SilverSMM24 order-id (may be NULL before confirmed)
    service_id   INTEGER NOT NULL,
    service_name TEXT    NOT NULL,
    link         TEXT    NOT NULL,
    quantity     INTEGER NOT NULL,
    status       TEXT    DEFAULT 'pending',
    charge       REAL,
    created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
);
"""


# ---------------------------------------------------------------------------
# Lifecycle
# ---------------------------------------------------------------------------

async def init_db() -> None:
    """Create tables if they do not exist yet. Called once on bot startup."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.executescript(_DDL)
        await db.commit()
    log.info("Database initialised at '%s'.", DATABASE_PATH)


# ---------------------------------------------------------------------------
# Services
# ---------------------------------------------------------------------------

async def upsert_services(services: list[dict]) -> int:
    """
    Insert or replace a batch of service dicts fetched from the API.
    Returns the number of rows written.
    """
    if not services:
        return 0

    rows = [
        (
            int(s["service"]),
            s.get("name", ""),
            s.get("category", ""),
            float(s.get("rate", 0)),
            int(s.get("min", 0)),
            int(s.get("max", 0)),
            s.get("description", ""),
        )
        for s in services
    ]

    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.executemany(
            """
            INSERT INTO services (service_id, name, category, rate,
                                  min_order, max_order, description, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(service_id) DO UPDATE SET
                name        = excluded.name,
                category    = excluded.category,
                rate        = excluded.rate,
                min_order   = excluded.min_order,
                max_order   = excluded.max_order,
                description = excluded.description,
                updated_at  = CURRENT_TIMESTAMP
            """,
            rows,
        )
        await db.commit()

    log.info("Upserted %d services into database.", len(rows))
    return len(rows)


async def get_all_services() -> list[dict]:
    """Return every service row as a list of dicts."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM services ORDER BY category, name"
        ) as cur:
            rows = await cur.fetchall()
    return [dict(r) for r in rows]


async def get_categories() -> list[str]:
    """Return a sorted list of distinct category names."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute(
            "SELECT DISTINCT category FROM services ORDER BY category"
        ) as cur:
            rows = await cur.fetchall()
    return [r[0] for r in rows]


async def get_services_by_category(category: str) -> list[dict]:
    """Return all services that belong to the given category."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM services WHERE category = ? ORDER BY name",
            (category,),
        ) as cur:
            rows = await cur.fetchall()
    return [dict(r) for r in rows]


async def get_service_by_id(service_id: int) -> dict | None:
    """Return a single service dict or None."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM services WHERE service_id = ?", (service_id,)
        ) as cur:
            row = await cur.fetchone()
    return dict(row) if row else None


async def search_services(keyword: str) -> list[dict]:
    """Full-text search across service name and category (case-insensitive)."""
    pattern = f"%{keyword}%"
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """
            SELECT * FROM services
            WHERE name LIKE ? OR category LIKE ?
            ORDER BY category, name
            """,
            (pattern, pattern),
        ) as cur:
            rows = await cur.fetchall()
    return [dict(r) for r in rows]


async def count_services() -> int:
    """Return total number of cached services."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM services") as cur:
            row = await cur.fetchone()
    return row[0] if row else 0


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------

async def save_order(
    order_id: int | None,
    service_id: int,
    service_name: str,
    link: str,
    quantity: int,
    status: str = "pending",
    charge: float | None = None,
) -> int:
    """
    Insert a new order record. Returns the local auto-increment row id.
    """
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cur = await db.execute(
            """
            INSERT INTO orders
                (order_id, service_id, service_name, link, quantity, status, charge)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (order_id, service_id, service_name, link, quantity, status, charge),
        )
        await db.commit()
        return cur.lastrowid  # type: ignore[return-value]


async def get_all_orders() -> list[dict]:
    """Return all order history rows, newest first."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM orders ORDER BY created_at DESC"
        ) as cur:
            rows = await cur.fetchall()
    return [dict(r) for r in rows]
