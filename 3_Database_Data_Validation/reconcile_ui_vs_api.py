"""
ParaBank - UI vs Backend (REST API) balance reconciliation

Run from the PROJECT ROOT folder:
    pip install selenium requests pandas
    python 3_Database_Data_Validation/reconcile_ui_vs_api.py

Idea:
  - UI value      = balance shown on the Accounts Overview page (read with Selenium)
  - Backend value = balance returned by GET /services/bank/accounts/{id} (read with requests)
  - Both are compared account by account. A difference is a possible defect.
  - If everything matches, that is also a valid result: the report says MATCH.
"""
import os
import time
import xml.etree.ElementTree as ET
from decimal import Decimal, InvalidOperation

import pandas as pd
import requests
from selenium import webdriver
from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = "https://parabank.parasoft.com/parabank"
OUT_DIR = "3_Database_Data_Validation"
os.makedirs(OUT_DIR, exist_ok=True)


def money(text):
    """'-$100.00' -> Decimal('-100.00'),  '$1,457.10' -> Decimal('1457.10')"""
    cleaned = text.replace("$", "").replace(",", "").strip()
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def read_ui_balances():
    driver = webdriver.Chrome()
    driver.maximize_window()
    balances = {}
    try:
        driver.get(f"{BASE_URL}/index.htm")
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, "username"))
        )
        for _ in range(3):
            try:
                driver.find_element(By.NAME, "username").send_keys("john")
                driver.find_element(By.NAME, "password").send_keys("demo")
                driver.find_element(By.XPATH, "//input[@value='Log In']").click()
                break
            except StaleElementReferenceException:
                time.sleep(1)

        WebDriverWait(driver, 15).until(
            lambda d: len(d.find_elements(By.XPATH, "//table[@id='accountTable']//a")) > 0
        )
        time.sleep(1)  # let the table finish loading
        for _ in range(5):  # retry if the table refreshes while we read it
            try:
                balances = {}
                rows = driver.find_elements(By.XPATH, "//table[@id='accountTable']/tbody/tr")
                for row in rows:
                    cells = row.find_elements(By.TAG_NAME, "td")
                    if len(cells) >= 2 and cells[0].text.strip().isdigit():
                        balances[cells[0].text.strip()] = money(cells[1].text)
                break
            except StaleElementReferenceException:
                time.sleep(1)
        driver.save_screenshot(os.path.join(OUT_DIR, "accounts_overview_used_for_reconciliation.png"))
    finally:
        driver.quit()
    return balances


def read_api_balance(account_id):
    url = f"{BASE_URL}/services/bank/accounts/{account_id}"
    resp = requests.get(url, headers={"Accept": "application/xml"}, timeout=15)
    if resp.status_code != 200:
        return None
    root = ET.fromstring(resp.text)
    return money(root.findtext("balance", default=""))


def main():
    ui = read_ui_balances()
    if not ui:
        print("No accounts were read from the UI. Check the login / page and try again.")
        return

    rows = []
    for acc_id, ui_balance in ui.items():
        api_balance = read_api_balance(acc_id)
        if api_balance is None:
            status = "API ERROR"
        elif ui_balance == api_balance:
            status = "MATCH"
        else:
            status = "MISMATCH"
        rows.append(
            {
                "Account_ID": acc_id,
                "UI_Balance": ui_balance,
                "API_Balance": api_balance,
                "Status": status,
            }
        )

    report = pd.DataFrame(rows)
    report[["Account_ID", "UI_Balance"]].to_csv(os.path.join(OUT_DIR, "UI_Accounts.csv"), index=False)
    report[["Account_ID", "API_Balance"]].to_csv(os.path.join(OUT_DIR, "API_Accounts.csv"), index=False)
    report.to_csv(os.path.join(OUT_DIR, "Reconciliation_Report.csv"), index=False)

    print("\n--- UI vs BACKEND (REST API) BALANCE RECONCILIATION ---")
    print(report.to_string(index=False))
    print("\nMATCH:", (report.Status == "MATCH").sum(),
          "| MISMATCH:", (report.Status == "MISMATCH").sum(),
          "| API ERROR:", (report.Status == "API ERROR").sum())
    print(f"Files saved in: {OUT_DIR}")


if __name__ == "__main__":
    main()
