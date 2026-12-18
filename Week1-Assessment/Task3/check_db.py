import os
from sqlalchemy import create_engine, text

with open(".env", "r") as file:
    for line in file:
        if "=" in line and not line.strip().startswith("#"):
            key, value = line.strip().split("=", 1)
            os.environ[key] = value

engine = create_engine(
    os.environ["DATABASE_URL"],
    pool_size=5,
    max_overflow=2
)

try:
    with engine.connect() as connection:
        result = connection.execute(text("SELECT version()"))
        print("PostgreSQL Connected Successfully!")
        print(result.scalar())
except Exception as error:
    print("Connection Failed:", error)
finally:
    engine.dispose()