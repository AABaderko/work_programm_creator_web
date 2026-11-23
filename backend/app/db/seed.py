"""Ручной запуск сидов: python -m app.db.seed."""

import asyncio
import logging

from app.core.config import get_settings
from app.db.init_db import init_db
from app.db.session import async_session_maker, engine


async def main() -> None:
    async with async_session_maker() as session:
        await init_db(session, get_settings())
    await engine.dispose()
    logging.getLogger(__name__).info("Seed completed")


if __name__ == "__main__":
    asyncio.run(main())
