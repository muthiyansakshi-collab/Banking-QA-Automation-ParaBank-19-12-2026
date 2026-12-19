# Banking QA & Automation - ParaBank (demo banking application)

A QA project on **ParaBank** (https://parabank.parasoft.com), a demo banking web application.
I used AI assistance to speed up the setup, and I reviewed and reproduced every test case and defect myself.

## What I tested
- Login, Accounts Overview, Open New Account, Fund Transfer, Bill Pay, Find Transactions, Request Loan, Session/Logout
- Banking rules: no negative or zero transfers, no transfer to the same account, no overdraft, no negative balance

## Folder structure
| Folder | Contents |
|---|---|
| `1_Test_Cases/` | `ParaBank_Test_Cases.xlsx` - 21 manual test cases (positive, negative, boundary, security) with Linked Bug ID |
| `2_API_Testing/` | Postman requests (`GET /accounts/{id}`) with screenshots and exported collection |
| `3_Database_Data_Validation/` | `reconcile_ui_vs_api.py` (UI vs REST API balances) and `parabank_ledger.sql` (SQL validation on a sample ledger) |
| `4_Automation_Selenium/` | `test_banking_flow.py` - Selenium checks with pass/fail result and screenshots |
| `5_Bug_Reports/` | `ParaBank_Defect_Report.xlsx` - 6 defects with severity, priority, test case link and screenshot |

## How the parts connect
1. **Manual test cases** find the problems in the website (UI).
2. **Selenium** repeats the key negative checks automatically and reports PASS/FAIL.
3. **Postman / API** reads the backend value of an account (`GET /accounts/{id}`).
4. **Reconciliation script** compares the balance shown in the UI with the balance returned by the API.
5. **SQL** shows how the same checks are done on a ledger database (negative balances, zero/negative amounts, self transfers, duplicates, balance recalculation).
6. **Defect report** records every failed test case with a Bug ID.

## Important notes (honest scope)
- ParaBank is a shared public demo site, so balances change between runs. Every defect records the date and environment.
- ParaBank's own database is not accessible. The SQL file uses a **small sample ledger with planted problems** to demonstrate the validation queries. It is not ParaBank's real data.
- Expected results such as "balance must not be negative" are based on standard banking logic, because no requirement document is available.
- `test_banking_flow.py` is an automation script with pass/fail checks, not a full framework.

## How to run
```
pip install selenium requests pandas
python 4_Automation_Selenium/test_banking_flow.py
python 3_Database_Data_Validation/reconcile_ui_vs_api.py
```
Run both commands from the project root folder. For SQL, open `3_Database_Data_Validation/parabank_ledger.sql` in MySQL Workbench and execute it.

## Tools
Excel, Postman, Python (Selenium, Requests, Pandas), MySQL Workbench, Google Chrome
