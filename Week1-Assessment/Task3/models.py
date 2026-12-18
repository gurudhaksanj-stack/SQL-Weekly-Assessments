import os
from datetime import datetime

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    ForeignKey,
    Numeric,
    DateTime
)

from sqlalchemy.orm import (
    declarative_base,
    relationship,
    sessionmaker
)


# Load database configuration
def load_env():
    env_path = os.path.join(os.path.dirname(__file__), ".env")

    with open(env_path, "r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()

            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ[key.strip()] = value.strip()


load_env()

DATABASE_URL = os.environ["DATABASE_URL"]


# Database connection pool
engine = create_engine(
    DATABASE_URL,
    echo=True,
    pool_size=5,
    max_overflow=2
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)

Base = declarative_base()


# Customer table
class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    phone = Column(String(20), nullable=True)

    orders = relationship(
        "Order",
        back_populates="customer"
    )


# Product table
class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    stock = Column(Integer, nullable=False)
    price = Column(Numeric(10, 2), nullable=False)

    orders = relationship(
        "Order",
        back_populates="product"
    )


# Order table
class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True)

    customer_id = Column(
        Integer,
        ForeignKey("customers.id"),
        nullable=False
    )

    product_id = Column(
        Integer,
        ForeignKey("products.id"),
        nullable=False
    )

    qty = Column(Integer, nullable=False)
    total_amount = Column(Numeric(10, 2), nullable=False)

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    customer = relationship(
        "Customer",
        back_populates="orders"
    )

    product = relationship(
        "Product",
        back_populates="orders"
    )