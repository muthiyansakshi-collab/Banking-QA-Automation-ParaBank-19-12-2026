-- =====================================================================
-- ParaBank QA - SQL ledger validation (SAMPLE DATA)
-- ParaBank's real database is not accessible, so this script builds a small
-- sample ledger that follows the same banking rules and plants a few known
-- problems. The queries show how I would validate a real ledger.
-- Run in MySQL Workbench.
-- =====================================================================
CREATE DATABASE IF NOT EXISTS parabank_qa;
USE parabank_qa;

DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS accounts;

CREATE TABLE accounts (
    account_id     INT PRIMARY KEY,
    customer_name  VARCHAR(50),
    account_type   VARCHAR(20),
    stored_balance DECIMAL(12,2)          -- balance shown to the customer
);

CREATE TABLE transactions (
    txn_id       INT PRIMARY KEY,
    from_account INT NULL,                -- NULL for deposits
    to_account   INT NULL,
    amount       DECIMAL(12,2),
    txn_type     VARCHAR(20),             -- DEPOSIT / TRANSFER
    txn_date     DATE,
    FOREIGN KEY (from_account) REFERENCES accounts(account_id),
    FOREIGN KEY (to_account)   REFERENCES accounts(account_id)
);

INSERT INTO accounts VALUES
(13344, 'John Smith', 'CHECKING', -100.00),
(13455, 'John Smith', 'SAVINGS',  4561.00),   -- planted: should be 4560.00
(13677, 'John Smith', 'CHECKING', 1640.00);

INSERT INTO transactions VALUES
(1,  NULL,  13344, 1000.00, 'DEPOSIT',  '2026-12-01'),
(2,  NULL,  13455, 5000.00, 'DEPOSIT',  '2026-12-01'),
(3,  NULL,  13677,  100.00, 'DEPOSIT',  '2026-12-01'),
(4,  13344, 13455,  100.00, 'TRANSFER', '2026-12-02'),  -- valid transfer
(5,  13455, 13455,   50.00, 'TRANSFER', '2026-12-02'),  -- planted: self transfer
(6,  13344, 13677, 1000.00, 'TRANSFER', '2026-12-03'),  -- leaves 13344 negative
(7,  13677, 13455, -500.00, 'TRANSFER', '2026-12-03'),  -- planted: negative amount
(8,  13455, 13677,    0.00, 'TRANSFER', '2026-12-04'),  -- planted: zero amount
(9,  13455, 13677,   20.00, 'TRANSFER', '2026-12-05'),
(10, 13455, 13677,   20.00, 'TRANSFER', '2026-12-05');  -- planted: duplicate of txn 9

-- ---------------------------------------------------------------------
-- Q1. Balance reconciliation: stored balance vs balance recalculated from transactions
--     (money in - money out).   Related defect type: UI/backend balance mismatch
-- ---------------------------------------------------------------------
SELECT account_id,
       stored_balance,
       computed_balance,
       stored_balance - computed_balance AS difference,
       CASE WHEN stored_balance = computed_balance THEN 'MATCH' ELSE 'MISMATCH' END AS status
FROM (
    SELECT a.account_id,
           a.stored_balance,
           COALESCE((SELECT SUM(t.amount) FROM transactions t WHERE t.to_account   = a.account_id), 0)
         - COALESCE((SELECT SUM(t.amount) FROM transactions t WHERE t.from_account = a.account_id), 0)
           AS computed_balance
    FROM accounts a
) x;

-- ---------------------------------------------------------------------
-- Q2. Negative balances                              (BUG_01 / BUG_03 type)
-- ---------------------------------------------------------------------
SELECT * FROM accounts WHERE stored_balance < 0;

-- ---------------------------------------------------------------------
-- Q3. Transfers with zero or negative amount         (BUG_02 / BUG_04 type)
-- ---------------------------------------------------------------------
SELECT * FROM transactions
WHERE txn_type = 'TRANSFER' AND amount <= 0;

-- ---------------------------------------------------------------------
-- Q4. Self transfers (same From and To account)      (BUG_05 type)
-- ---------------------------------------------------------------------
SELECT * FROM transactions
WHERE from_account = to_account;

-- ---------------------------------------------------------------------
-- Q5. Duplicate transactions (same accounts, amount, type and date)
-- ---------------------------------------------------------------------
SELECT from_account, to_account, amount, txn_type, txn_date, COUNT(*) AS times_repeated
FROM transactions
GROUP BY from_account, to_account, amount, txn_type, txn_date
HAVING COUNT(*) > 1;

-- ---------------------------------------------------------------------
-- Q6. Transaction count and total per type (quick sanity check)
-- ---------------------------------------------------------------------
SELECT txn_type, COUNT(*) AS total_txns, SUM(amount) AS total_amount
FROM transactions
GROUP BY txn_type;
