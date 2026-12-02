import os
from pathlib import Path

import psycopg2
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent.parent


def get_connection():
    config = dotenv_values(ROOT / '.env', interpolate=False)
    password = config.get('DB_PASSWORD') or os.getenv('DB_PASSWORD')
    if not password:
        raise ValueError('Укажите DB_PASSWORD в файле .env в корне проекта')
    return psycopg2.connect(
        host=config.get('DB_HOST') or '127.0.0.1',
        port=config.get('DB_PORT') or 5432,
        database=config.get('DB_NAME') or 'chudo_obuv',
        user=config.get('DB_USER') or 'postgres',
        password=password,
        connect_timeout=5
    )


if __name__ == '__main__':
    try:
        conn = get_connection()
        print('Подключение успешно!')
        conn.close()
    except Exception as error:
        print('Ошибка:', error)
