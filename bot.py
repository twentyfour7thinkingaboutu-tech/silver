"""
bot.py — Application entry point.

Responsibilities
----------------
1. Configure structured logging.
2. Build the Bot + Dispatcher with FSMContext (MemoryStorage).
3. Register an owner-only middleware so unauthorized users are silently
   rejected before any handler runs.
4. Include handler routers.
5. Initialise the SQLite database.
6. Start long-polling.

Run
---
    python bot.py
"""

import asyncio
import logging
import sys
from typing import Any, Awaitable, Callable

from aiogram import Bot, Dispatcher, BaseMiddleware
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import TelegramObject, Message, CallbackQuery

import database as db
from config import BOT_TOKEN, OWNER_ID, LOG_LEVEL
from handlers import admin as admin_handler
from handlers import order as order_handler


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    stream=sys.stdout,
)
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Owner-only middleware
# ---------------------------------------------------------------------------

class OwnerOnlyMiddleware(BaseMiddleware):
    """
    Intercepts every incoming update and checks whether the originating
    user is OWNER_ID.  Unauthorized users receive a single rejection
    message; the update is then dropped (handler is never called).
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        # Resolve sender user-id from Message or CallbackQuery
        user = None
        if isinstance(event, Message):
            user = event.from_user
        elif isinstance(event, CallbackQuery):
            user = event.from_user

        if user is None:
            # Non-user events (channel posts, etc.) — skip silently
            return await handler(event, data)

        if user.id != OWNER_ID:
            log.warning(
                "Unauthorized access attempt by user_id=%d username=%s",
                user.id,
                user.username,
            )
            # Reply and stop propagation
            if isinstance(event, Message):
                await event.answer("❌ You are not authorized to use this bot.")
            elif isinstance(event, CallbackQuery):
                await event.answer(
                    "❌ You are not authorized to use this bot.",
                    show_alert=True,
                )
            return  # do NOT call handler

        return await handler(event, data)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

async def main() -> None:
    log.info("Starting SilverSMM24 Bot (owner_id=%d)…", OWNER_ID)

    # Initialise SQLite tables
    await db.init_db()

    # Create bot instance with HTML parse mode as the default
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    # Dispatcher with in-memory FSM storage
    # (swap MemoryStorage for RedisStorage in production if needed)
    dp = Dispatcher(storage=MemoryStorage())

    # Register owner-only middleware on all incoming messages and callbacks
    dp.message.middleware(OwnerOnlyMiddleware())
    dp.callback_query.middleware(OwnerOnlyMiddleware())

    # Include routers — order matters: more-specific routers first
    dp.include_router(order_handler.router)
    dp.include_router(admin_handler.router)

    # Drop any updates accumulated while the bot was offline
    await bot.delete_webhook(drop_pending_updates=True)

    log.info("Bot is running. Press Ctrl-C to stop.")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        log.info("Bot stopped.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("Interrupted by user.")
