"""Поиск продаж книг по издательству (задания 2 и 3)."""

import json
import os
from datetime import datetime
from decimal import Decimal
from getpass import getpass
from pathlib import Path

import sqlalchemy as sq
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session

from models import Book, Publisher, Sale, Shop, Stock, create_tables

DATA_FILE = Path(__file__).parent / "fixtures" / "tests_data.json"

# Порядок загрузки учитывает внешние ключи.
MODELS = {
    "publisher": Publisher,
    "shop": Shop,
    "book": Book,
    "stock": Stock,
    "sale": Sale,
}


def create_db_engine():
    """Подключиться к отдельной учебной базе PostgreSQL."""
    password = os.getenv("DB_PASSWORD")
    if password is None:
        password = getpass("Введите пароль PostgreSQL: ")

    url = URL.create(
        drivername="postgresql+psycopg2",
        username=os.getenv("DB_USER", "postgres"),
        password=password,
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "book_publishers_db"),
    )
    return sq.create_engine(url)


def load_test_data(session, path=DATA_FILE):
    """Загрузить данные из JSON. Повторный запуск не добавляет дубликаты."""
    with open(path, encoding="utf-8") as file:
        records = json.load(file)

    added = 0

    with session.begin():
        for model_name, model in MODELS.items():
            table_added = 0

            for record in records:
                if record["model"] != model_name:
                    continue

                record_id = record["pk"]
                # Не заменяем уже существующие строки.
                if session.get(model, record_id) is not None:
                    continue

                fields = dict(record["fields"])
                if model is Sale:
                    fields["price"] = Decimal(fields["price"])
                    fields["date_sale"] = datetime.fromisoformat(
                        fields["date_sale"].replace("Z", "+00:00")
                    )

                session.add(model(id=record_id, **fields))
                table_added += 1

            # Родительские строки должны существовать перед дочерними.
            session.flush()
            added += table_added

            # JSON содержит явные ID. В PostgreSQL синхронизируем SERIAL
            # после добавления данных, чтобы следующие ID не конфликтовали.
            if table_added and session.bind.dialect.name == "postgresql":
                max_id = session.scalar(sq.select(sq.func.max(model.id)))
                session.execute(
                    sq.text(
                        "SELECT setval("
                        "pg_get_serial_sequence(:table_name, 'id'), "
                        ":max_id, true)"
                    ),
                    {"table_name": model.__tablename__, "max_id": max_id},
                )

    return added


def get_sales(session, publisher):
    """Вернуть факты продажи книг издателя по имени или ID."""
    publisher = publisher.strip()
    if not publisher:
        return []

    # Sale -> Stock -> Book -> Publisher; Stock -> Shop.
    query = (
        sq.select(Book.title, Shop.name, Sale.price, Sale.date_sale)
        .select_from(Sale)
        .join(Sale.stock)
        .join(Stock.book)
        .join(Book.publisher)
        .join(Stock.shop)
    )

    if publisher.isdecimal():
        query = query.where(Publisher.id == int(publisher))
    else:
        # Поддержка обычного и типографского апострофов в O’Reilly.
        normalized_name = publisher.lower().replace("’", "'")
        query = query.where(
            sq.func.replace(sq.func.lower(Publisher.name), "’", "'")
            == normalized_name
        )

    query = query.order_by(Sale.date_sale.desc(), Sale.id.desc())
    return session.execute(query).all()


def main():
    engine = create_db_engine()

    try:
        create_tables(engine)

        with Session(engine) as session:
            added = load_test_data(session)
            print(f"Тестовые данные: добавлено записей — {added}.")

            print("\nИздатели:")
            query = sq.select(Publisher).order_by(Publisher.id)
            for publisher in session.scalars(query):
                print(f"{publisher.id}. {publisher.name}")

            choice = input("\nВведите имя или ID издателя: ")
            sales = get_sales(session, choice)

            if not sales:
                print("Продажи книг этого издателя не найдены.")
                return

            print("\nКнига | Магазин | Стоимость | Дата покупки")
            for title, shop, price, date_sale in sales:
                print(
                    f"{title} | {shop} | {price:.2f} | "
                    f"{date_sale:%d-%m-%Y}"
                )

            print(f"\nНайдено фактов продажи: {len(sales)}")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
