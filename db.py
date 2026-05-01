import aiosqlite

DB_NAME = "bot.db"

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            name TEXT,
            timezone TEXT,
            streak INTEGER DEFAULT 0,
            total_chars INTEGER DEFAULT 0,
            last_active TEXT
        )
        """)
        await db.commit()
