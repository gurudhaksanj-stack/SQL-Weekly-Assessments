-- ==========================================
-- WEEK 1 ASSESSMENT
-- TASK 1: SQL ANALYSIS
-- PostgreSQL
-- ==========================================

-- Create separate schema
CREATE SCHEMA IF NOT EXISTS w1_task1;

-- Set schema
SET search_path TO w1_task1;

-- ==========================================
-- 1. CREATE TABLES
-- ==========================================

CREATE TABLE IF NOT EXISTS customers (
    id INT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    city VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id INT PRIMARY KEY,
    customer_id INT REFERENCES customers(id),
    amount NUMERIC(10,2) NOT NULL,
    ordered_at DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    id INT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    attrs JSONB
);

-- ==========================================
-- 2. INSERT CUSTOMERS
-- ==========================================

INSERT INTO customers (id, name, city)
VALUES
(1, 'Arun', 'Chennai'),
(2, 'Priya', 'Mumbai'),
(3, 'Rahul', 'Chennai'),
(4, 'Divya', 'Bangalore')
ON CONFLICT (id) DO NOTHING;

-- ==========================================
-- 3. INSERT ORDERS
-- Original 3 + 6 additional orders
-- ==========================================

INSERT INTO orders (id, customer_id, amount, ordered_at)
VALUES
(101, 1, 700, '2026-01-05'),
(102, 1, 600, '2026-02-10'),
(103, 2, 300, '2026-01-20'),

-- Additional 6 orders
(104, 1, 900, '2026-03-15'),
(105, 2, 800, '2026-03-20'),
(106, 3, 1200, '2026-03-25'),
(107, 1, 400, '2026-04-01'),
(108, 2, 500, '2026-04-05'),
(109, 3, 300, '2026-04-10')
ON CONFLICT (id) DO NOTHING;

-- ==========================================
-- 4. INSERT PRODUCTS (JSONB)
-- ==========================================

INSERT INTO products (id, name, attrs)
VALUES
(1, 'Laptop A', '{"brand":"Dell","ram":16}'),
(2, 'Laptop B', '{"brand":"HP","ram":8}')
ON CONFLICT (id) DO NOTHING;

-- ==========================================
-- 5. TOTAL SALES PER CUSTOMER
-- JOIN + GROUP BY + HAVING
-- ==========================================

SELECT
    c.id,
    c.name,
    SUM(o.amount) AS total_sales
FROM customers c
JOIN orders o
    ON c.id = o.customer_id
GROUP BY c.id, c.name
HAVING SUM(o.amount) > 1000
ORDER BY total_sales DESC;


-- ==========================================
-- 6. CUSTOMERS WHO NEVER ORDERED
-- LEFT JOIN
-- ==========================================

SELECT
    c.id,
    c.name,
    c.city
FROM customers c
LEFT JOIN orders o
    ON c.id = o.customer_id
WHERE o.id IS NULL;


-- ==========================================
-- 7. TOP CUSTOMER PER CITY
-- CTE + ROW_NUMBER
-- ==========================================

WITH customer_sales AS (
    SELECT
        c.id,
        c.name,
        c.city,
        COALESCE(SUM(o.amount), 0) AS total_sales
    FROM customers c
    LEFT JOIN orders o
        ON c.id = o.customer_id
    GROUP BY c.id, c.name, c.city
),
ranked_customers AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY city
            ORDER BY total_sales DESC, id
        ) AS city_rank
    FROM customer_sales
)
SELECT
    id,
    name,
    city,
    total_sales
FROM ranked_customers
WHERE city_rank = 1
ORDER BY city;


-- ==========================================
-- 8. RANK ORDERS PER CUSTOMER
-- ROW_NUMBER + LAG
-- ==========================================

SELECT
    id AS order_id,
    customer_id,
    amount,
    ordered_at,

    ROW_NUMBER() OVER (
        PARTITION BY customer_id
        ORDER BY amount DESC
    ) AS order_rank,

    LAG(amount) OVER (
        PARTITION BY customer_id
        ORDER BY ordered_at, id
    ) AS previous_order_amount

FROM orders
ORDER BY customer_id, ordered_at;


-- ==========================================
-- 9. VERIFY TABLE DATA
-- ==========================================

SELECT * FROM customers ORDER BY id;

SELECT * FROM orders ORDER BY id;

SELECT * FROM products ORDER BY id;


-- ==========================================
-- 10. JSONB OPERATIONS
-- Find Dell products and extract RAM
-- ==========================================

SELECT
    id,
    name,
    attrs ->> 'ram' AS ram
FROM products
WHERE attrs @> '{"brand": "Dell"}'::jsonb;
