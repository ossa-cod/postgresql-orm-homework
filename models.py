"""ORM-модели книжного магазина (задание 1)."""

import sqlalchemy as sq
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Publisher(Base):
    __tablename__ = "publisher"

    id = sq.Column(sq.Integer, primary_key=True)
    name = sq.Column(sq.String(200), nullable=False)

    books = relationship("Book", back_populates="publisher")


class Book(Base):
    __tablename__ = "book"

    id = sq.Column(sq.Integer, primary_key=True)
    title = sq.Column(sq.String(255), nullable=False)
    id_publisher = sq.Column(
        sq.Integer, sq.ForeignKey("publisher.id"), nullable=False
    )

    publisher = relationship("Publisher", back_populates="books")
    stocks = relationship("Stock", back_populates="book")


class Shop(Base):
    __tablename__ = "shop"

    id = sq.Column(sq.Integer, primary_key=True)
    name = sq.Column(sq.String(200), nullable=False)

    stocks = relationship("Stock", back_populates="shop")


class Stock(Base):
    __tablename__ = "stock"
    __table_args__ = (
        sq.CheckConstraint("count >= 0", name="stock_count_nonnegative"),
        sq.UniqueConstraint("id_book", "id_shop", name="uq_stock_book_shop"),
    )

    id = sq.Column(sq.Integer, primary_key=True)
    id_book = sq.Column(
        sq.Integer, sq.ForeignKey("book.id"), nullable=False
    )
    id_shop = sq.Column(
        sq.Integer, sq.ForeignKey("shop.id"), nullable=False
    )
    count = sq.Column(sq.Integer, nullable=False)

    book = relationship("Book", back_populates="stocks")
    shop = relationship("Shop", back_populates="stocks")
    sales = relationship("Sale", back_populates="stock")


class Sale(Base):
    __tablename__ = "sale"
    __table_args__ = (
        sq.CheckConstraint("price >= 0", name="sale_price_nonnegative"),
        sq.CheckConstraint("count > 0", name="sale_count_positive"),
    )

    id = sq.Column(sq.Integer, primary_key=True)
    price = sq.Column(sq.Numeric(12, 2), nullable=False)
    date_sale = sq.Column(sq.DateTime(timezone=True), nullable=False)
    id_stock = sq.Column(
        sq.Integer, sq.ForeignKey("stock.id"), nullable=False
    )
    count = sq.Column(sq.Integer, nullable=False)

    stock = relationship("Stock", back_populates="sales")


def create_tables(engine):
    """Создать недостающие таблицы, не удаляя существующие."""
    Base.metadata.create_all(engine)
