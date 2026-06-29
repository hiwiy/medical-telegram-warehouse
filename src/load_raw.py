import os
import json
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = BASE_DIR / "data" / "raw" / "telegram_messages"


def get_connection():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST"),
        port=os.getenv("POSTGRES_PORT", 5432),
        dbname=os.getenv("POSTGRES_DB"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD"),
        sslmode=os.getenv("POSTGRES_SSLMODE", "require"),
    )


def create_raw_table(conn):
    with conn.cursor() as cur:
        cur.execute("CREATE SCHEMA IF NOT EXISTS raw;")

        cur.execute("""
            CREATE TABLE IF NOT EXISTS raw.telegram_messages (
                id SERIAL PRIMARY KEY,
                message_id BIGINT,
                channel_name TEXT,
                message_date TIMESTAMP,
                message_text TEXT,
                has_media BOOLEAN,
                image_path TEXT,
                views INTEGER,
                forwards INTEGER,
                raw JSONB,
                loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        cur.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_raw_telegram_unique
            ON raw.telegram_messages (message_id, channel_name);
        """)

    conn.commit()


def load_json_files(conn):
    files = list(RAW_DATA_DIR.glob("*/*.json"))

    with conn.cursor() as cur:
        for file_path in files:
            with open(file_path, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue

                    record = json.loads(line)

                    cur.execute("""
                        INSERT INTO raw.telegram_messages (
                            message_id,
                            channel_name,
                            message_date,
                            message_text,
                            has_media,
                            image_path,
                            views,
                            forwards,
                            raw
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (message_id, channel_name) DO NOTHING;
                    """, (
                        record.get("message_id"),
                        record.get("channel_name"),
                        record.get("message_date"),
                        record.get("message_text"),
                        record.get("has_media"),
                        record.get("image_path"),
                        record.get("views"),
                        record.get("forwards"),
                        json.dumps(record.get("raw", {}), default=str),
                    ))

    conn.commit()


def main():
    conn = get_connection()
    create_raw_table(conn)
    load_json_files(conn)
    conn.close()
    print("Raw Telegram data loaded into PostgreSQL.")


if __name__ == "__main__":
    main()