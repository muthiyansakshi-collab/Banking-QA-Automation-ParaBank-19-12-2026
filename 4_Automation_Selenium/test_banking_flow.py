"""
ParaBank - Selenium UI checks (Python)

Run from the PROJECT ROOT folder (the folder that contains 1_Test_Cases, 2_API_Testing ...):
    python 4_Automation_Selenium/test_banking_flow.py

What it does:
  1. Logs in with john / demo
  2. Tries 3 invalid transfers (-500, 0, same From/To account)
  3. Each check PASSES only if the application BLOCKS the invalid transfer.
     If the application accepts it, the check FAILS and the bug is confirmed.
  4. Saves a screenshot for every check in 4_Automation_Selenium/screenshots
"""
import os
import sys
import time

from selenium import webdriver
from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

BASE_URL = "https://parabank.parasoft.com/parabank"
SHOT_DIR = os.path.join("4_Automation_Selenium", "screenshots")
os.makedirs(SHOT_DIR, exist_ok=True)


def body_text(driver):
    """Page text. Retries because the page can refresh while we read it."""
    for _ in range(5):
        try:
            return driver.find_element(By.TAG_NAME, "body").text
        except StaleElementReferenceException:
            time.sleep(0.5)
    return ""


def dropdown_ready(driver):
    try:
        return len(Select(driver.find_element(By.ID, "fromAccountId")).options) > 0
    except StaleElementReferenceException:
        return False


def shot(driver, name):
    driver.save_screenshot(os.path.join(SHOT_DIR, name))


def login(driver, user="john", password="demo"):
    driver.get(f"{BASE_URL}/index.htm")
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.NAME, "username"))
    )
    for _ in range(3):
        try:
            driver.find_element(By.NAME, "username").send_keys(user)
            driver.find_element(By.NAME, "password").send_keys(password)
            driver.find_element(By.XPATH, "//input[@value='Log In']").click()
            break
        except StaleElementReferenceException:
            time.sleep(1)
    WebDriverWait(driver, 15).until(lambda d: "Accounts Overview" in body_text(d))


def do_transfer(driver, amount, same_account=False):
    """Open Transfer Funds, fill the form, click Transfer, return the page text."""
    driver.find_element(By.LINK_TEXT, "Transfer Funds").click()
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "amount")))
    # the From/To dropdowns are filled by the page after it loads
    WebDriverWait(driver, 10).until(dropdown_ready)
    for _ in range(3):  # retry if the page refreshes while we fill the form
        try:
            from_dd = Select(driver.find_element(By.ID, "fromAccountId"))
            to_dd = Select(driver.find_element(By.ID, "toAccountId"))
            from_dd.select_by_index(0)
            if same_account or len(to_dd.options) == 1:
                to_dd.select_by_index(0)
            else:
                to_dd.select_by_index(1)

            amount_box = driver.find_element(By.ID, "amount")
            amount_box.clear()
            amount_box.send_keys(str(amount))
            driver.find_element(By.XPATH, "//input[@value='Transfer']").click()
            break
        except StaleElementReferenceException:
            time.sleep(1)

    # wait until the page shows either a success page or an error message
    try:
        WebDriverWait(driver, 10).until(
            lambda d: "Transfer Complete" in body_text(d)
            or "Error" in body_text(d)
            or "required" in body_text(d).lower()
        )
    except TimeoutException:
        pass
    return body_text(driver)


# ---------------- checks: return True when the application behaves correctly ----------------

def check_valid_login(driver):
    login(driver)
    shot(driver, "TC_01_login_accounts_overview.png")
    return "Accounts Overview" in body_text(driver)


def check_negative_amount_blocked(driver):
    text = do_transfer(driver, -500)
    shot(driver, "BUG_02_negative_transfer.png")
    return "Transfer Complete" not in text


def check_zero_amount_blocked(driver):
    text = do_transfer(driver, 0)
    shot(driver, "BUG_04_zero_transfer.png")
    return "Transfer Complete" not in text


def check_same_account_blocked(driver):
    text = do_transfer(driver, 50, same_account=True)
    shot(driver, "BUG_05_same_account_transfer.png")
    return "Transfer Complete" not in text


CHECKS = [
    ("TC_01  Valid login opens Accounts Overview", check_valid_login, None),
    ("TC_11  Negative amount (-500) must be blocked", check_negative_amount_blocked, "BUG_02"),
    ("TC_12  Zero amount (0) must be blocked", check_zero_amount_blocked, "BUG_04"),
    ("TC_15  Same From/To account must be blocked", check_same_account_blocked, "BUG_05"),
]


def main():
    driver = webdriver.Chrome()
    driver.maximize_window()
    results = []
    try:
        for title, func, bug_id in CHECKS:
            try:
                ok = func(driver)
                if ok:
                    results.append((title, "PASS"))
                elif bug_id:
                    results.append((title, f"FAIL -> BUG CONFIRMED ({bug_id})"))
                else:
                    results.append((title, "FAIL"))
            except Exception as exc:  # keep running the remaining checks
                shot(driver, "ERROR_" + title.split()[0] + ".png")
                results.append((title, f"ERROR: {type(exc).__name__}"))
                if func is check_valid_login:
                    break  # no point continuing without a login
    finally:
        driver.quit()

    print("\n=== PARABANK SELENIUM RESULT ===")
    for title, status in results:
        print(f"{title:<50} {status}")
    print(f"\nScreenshots saved in: {SHOT_DIR}")
    failed = [r for r in results if not r[1].startswith("PASS")]
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
