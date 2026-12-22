from sqlalchemy import create_engine, text

from app.config import get_settings
import redis


def main() -> None:
    engine = create_engine(get_settings().postgres_uri)
    try:
        with engine.connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_name = 'users' ORDER BY ordinal_position"
                )
            ).all()
        print("columns:" + ",".join(row[0] for row in rows))
        try:
            print("redis:" + str(bool(redis.Redis.from_url(get_settings().redis_url).ping())))
        except Exception as exc:
            print("redis:" + type(exc).__name__)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
