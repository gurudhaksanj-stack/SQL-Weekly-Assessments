from decimal import Decimal

from sqlalchemy import select
from pymongo import MongoClient

from models import (
    Base,
    engine,
    SessionLocal,
    Customer,
    Product,
    Order
)


# --------------------------------
# DATABASE INITIAL DATA
# --------------------------------

def setup_database():

    with SessionLocal() as session:
        with session.begin():

            customer = session.get(Customer, 1)

            if not customer:
                customer = Customer(
                    id=1,
                    name="Arun",
                    phone="9876543210"
                )
                session.add(customer)

            product = session.get(Product, 1)

            if not product:
                product = Product(
                    id=1,
                    name="Laptop",
                    stock=10,
                    price=Decimal("650.00")
                )
                session.add(product)

    print("Database setup completed.")


# --------------------------------
# PLACE ORDER TRANSACTION
# --------------------------------

def place_order(customer_id, product_id, qty, force_error=False):

    try:
        with SessionLocal() as session:

            with session.begin():

                product = session.execute(
                    select(Product)
                    .where(Product.id == product_id)
                    .with_for_update()
                ).scalar_one()

                if product.stock < qty:
                    raise ValueError("Insufficient stock")

                old_stock = product.stock

                product.stock -= qty

                session.flush()

                if force_error:
                    raise RuntimeError("Forced transaction failure")

                total = product.price * qty

                order = Order(
                    customer_id=customer_id,
                    product_id=product_id,
                    qty=qty,
                    total_amount=total
                )

                session.add(order)

            return old_stock, product.stock, total

    except Exception as error:
        if force_error:
            print("Forced failure: rolled back")
        else:
            print("Order failed:", error)

        return None


# --------------------------------
# VERIFY STOCK
# --------------------------------

def get_stock(product_id):

    with SessionLocal() as session:
        product = session.get(Product, product_id)
        return product.stock


# --------------------------------
# MONGODB EVENTS
# --------------------------------

def mongodb_aggregation():

    client = MongoClient(
        "mongodb://127.0.0.1:27017/",
        serverSelectionTimeoutMS=5000
    )

    client.admin.command("ping")

    database = client["week1_task3"]
    collection = database["order_events"]

    collection.delete_many({})

    events = [
        {"customer_id": 1, "amount": 500},
        {"customer_id": 1, "amount": 300},
        {"customer_id": 1, "amount": 200},
        {"customer_id": 1, "amount": 200},
        {"customer_id": 1, "amount": 100}
    ]

    collection.insert_many(events)

    pipeline = [
        {
            "$group": {
                "_id": "$customer_id",
                "total": {"$sum": "$amount"}
            }
        },
        {
            "$sort": {"_id": 1}
        }
    ]

    results = collection.aggregate(pipeline)

    for result in results:
        print(
            f"Mongo totals: customer "
            f"{result['_id']} -> {result['total']}"
        )

    client.close()


# --------------------------------
# MAIN EXECUTION
# --------------------------------

if __name__ == "__main__":

    setup_database()

    # Reset stock to 10 for repeatable demonstration
    with SessionLocal() as session:
        with session.begin():
            product = session.get(Product, 1)
            product.stock = 10

    # Successful transaction
    result = place_order(1, 1, 2)

    if result:
        old_stock, new_stock, total = result

        print(
            f"Order placed: stock {old_stock} -> {new_stock}"
        )

        print(f"Order total: {total}")

    # Reset stock for rollback demonstration
    with SessionLocal() as session:
        with session.begin():
            product = session.get(Product, 1)
            product.stock = 10

    # Forced failure
    place_order(1, 1, 2, force_error=True)

    print(
        "Forced failure: rolled back, "
        f"stock still {get_stock(1)}"
    )

    # MongoDB
    mongodb_aggregation()

    engine.dispose()