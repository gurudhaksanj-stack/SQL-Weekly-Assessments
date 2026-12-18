import psycopg2
from getpass import getpass


def get_orders(customer_id):

    # Validate input before database query
    if not str(customer_id).isdigit():
        return []

    conn = psycopg2.connect(
        host="localhost",
        database="w2d1_task1",
        user="postgres",
        password=DB_PASSWORD,
        port=5432
    )

    try:
        with conn.cursor() as cur:

            query = """
                SELECT id, customer_id, amount
                FROM w1_task2.performance_orders
                WHERE customer_id = %s
                ORDER BY id;
            """

            cur.execute(query, (int(customer_id),))

            return cur.fetchall()

    finally:
        conn.close()


if __name__ == "__main__":

    DB_PASSWORD = getpass("PostgreSQL Password: ")

    print("\nNormal Input: 1")

    normal_result = get_orders(1)

    print("Rows returned:", len(normal_result))
    print(normal_result[:5])

    print("\nSQL Injection Input: 1 OR 1=1")

    injection_result = get_orders("1 OR 1=1")

    print("Rows returned:", len(injection_result))
    print(injection_result)