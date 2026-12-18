-- ==========================================
-- WEEK 1 ASSESSMENT
-- TASK 2: PERFORMANCE AND SAFETY
-- PostgreSQL
-- ==========================================

CREATE SCHEMA IF NOT EXISTS w1_task2;

SET search_path TO w1_task2;

-- ==========================================
-- 1. CREATE PERFORMANCE TABLE
-- ==========================================

CREATE TABLE IF NOT EXISTS performance_orders (
    id INT PRIMARY KEY,
    customer_id INT NOT NULL,
    amount NUMERIC(10,2) NOT NULL
);

-- ==========================================
-- 2. INSERT 200000 ROWS
-- ==========================================

INSERT INTO performance_orders (id, customer_id, amount)
SELECT
    gs,
    gs % 10000,
    (gs % 5000) + 100
FROM generate_series(1, 200000) AS gs
ON CONFLICT (id) DO NOTHING;

-- Update statistics
ANALYZE performance_orders;

-- Verify row count
SELECT COUNT(*) AS total_rows
FROM performance_orders;

-- ==========================================
-- 3. EXPLAIN ANALYZE BEFORE INDEX
-- ==========================================

EXPLAIN ANALYZE
SELECT *
FROM performance_orders
WHERE customer_id = 7777;

-- ==========================================
-- 4. CREATE INDEX
-- ==========================================

CREATE INDEX IF NOT EXISTS idx_performance_customer
ON performance_orders(customer_id);

ANALYZE performance_orders;

-- ==========================================
-- 5. EXPLAIN ANALYZE AFTER INDEX
-- ==========================================

EXPLAIN ANALYZE
SELECT *
FROM performance_orders
WHERE customer_id = 7777;

-- ==========================================
-- 6. CONSTRAINTS
-- ==========================================

CREATE TABLE IF NOT EXISTS constraint_customers (
    id INT PRIMARY KEY,
    name VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS constraint_demo (
    id INT PRIMARY KEY,
    email VARCHAR(150) NOT NULL UNIQUE,
    customer_id INT,
    age INT,
    CONSTRAINT fk_customer
        FOREIGN KEY (customer_id)
        REFERENCES constraint_customers(id),
    CONSTRAINT chk_age
        CHECK (age >= 18)
);

INSERT INTO constraint_customers (id, name)
VALUES (1, 'Arun')
ON CONFLICT (id) DO NOTHING;

INSERT INTO constraint_demo (id, email, customer_id, age)
VALUES (1, 'arun@example.com', 1, 25)
ON CONFLICT (id) DO NOTHING;

-- ==========================================
-- 7. NOT NULL VIOLATION
-- ==========================================

DO $$
BEGIN
    INSERT INTO constraint_demo
    VALUES (2, NULL, 1, 25);

EXCEPTION
    WHEN not_null_violation THEN
        RAISE NOTICE 'NOT NULL ERROR: %', SQLERRM;
END $$;

-- ==========================================
-- 8. UNIQUE VIOLATION
-- ==========================================

DO $$
BEGIN
    INSERT INTO constraint_demo
    VALUES (3, 'arun@example.com', 1, 25);

EXCEPTION
    WHEN unique_violation THEN
        RAISE NOTICE 'UNIQUE ERROR: %', SQLERRM;
END $$;

-- ==========================================
-- 9. FOREIGN KEY VIOLATION
-- ==========================================

DO $$
BEGIN
    INSERT INTO constraint_demo
    VALUES (4, 'rahul@example.com', 999, 25);

EXCEPTION
    WHEN foreign_key_violation THEN
        RAISE NOTICE 'FOREIGN KEY ERROR: %', SQLERRM;
END $$;

-- ==========================================
-- 10. CHECK CONSTRAINT VIOLATION
-- ==========================================

DO $$
BEGIN
    INSERT INTO constraint_demo
    VALUES (5, 'divya@example.com', 1, 15);

EXCEPTION
    WHEN check_violation THEN
        RAISE NOTICE 'CHECK ERROR: %', SQLERRM;
END $$;

-- ==========================================
-- 11. VERIFY CONSTRAINT TABLE
-- ==========================================

SELECT * FROM constraint_customers;

SELECT * FROM constraint_demo;