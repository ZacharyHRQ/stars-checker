"""
Browser initialization and LDAP authentication for STARS.
"""

import os
import time

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from webdriver_manager.chrome import ChromeDriverManager

from config import (
    STARS_LOGIN_URL,
    STARS_MAIN_URL,
    HEADLESS,
    PAGE_LOAD_TIMEOUT,
    ELEMENT_WAIT_TIMEOUT,
)


def create_driver() -> webdriver.Chrome:
    """
    Initialize and return a Chrome/Chromium WebDriver instance.
    
    Automatically detects Docker environment and uses system Chromium,
    otherwise uses webdriver-manager to download ChromeDriver.
    """
    options = Options()
    
    if HEADLESS:
        options.add_argument("--headless=new")
    
    # Common options for stability
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    
    # Avoid detection as bot
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    
    # Check if running in Docker (system Chromium)
    chromedriver_path = os.getenv("CHROMEDRIVER_PATH")
    chrome_bin = os.getenv("CHROME_BIN")
    
    if chrome_bin:
        options.binary_location = chrome_bin
    
    if chromedriver_path:
        # Use system chromedriver (Docker environment)
        service = Service(executable_path=chromedriver_path)
    else:
        # Use webdriver-manager to download (local environment)
        service = Service(ChromeDriverManager().install())
    
    driver = webdriver.Chrome(service=service, options=options)
    driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT)
    
    return driver


def login_to_stars(driver: webdriver.Chrome) -> webdriver.Chrome:
    """
    Navigate to STARS LDAP login page and authenticate.
    
    Args:
        driver: Chrome WebDriver instance
        
    Returns:
        The authenticated driver on STARS main page
        
    Raises:
        TimeoutException: If login elements are not found or login fails
        ValueError: If credentials are not set
    """
    username = os.getenv("NTU_USERNAME")
    password = os.getenv("NTU_PASSWORD")
    
    if not username or not password:
        raise ValueError(
            "NTU_USERNAME and NTU_PASSWORD must be set in environment variables. "
            "Copy env.example to .env and fill in your credentials."
        )
    
    wait = WebDriverWait(driver, ELEMENT_WAIT_TIMEOUT)
    
    # Step 1: Navigate to STARS LDAP login page
    print(f"[LOGIN] Navigating to STARS login page...")
    driver.get(STARS_LOGIN_URL)
    
    time.sleep(2)
    print(f"[LOGIN] Current URL: {driver.current_url}")
    
    # Step 2: Fill in the LDAP login form
    # NTU LDAP uses a TWO-STEP login:
    #   Step 1: Username + Domain -> Submit
    #   Step 2: Password -> Submit
    
    # Debug: print all input fields on the page
    try:
        inputs = driver.find_elements(By.TAG_NAME, "input")
        print(f"[LOGIN] Found {len(inputs)} input fields:")
        for inp in inputs:
            inp_name = inp.get_attribute("name")
            inp_type = inp.get_attribute("type")
            inp_id = inp.get_attribute("id")
            print(f"  - name='{inp_name}', type='{inp_type}', id='{inp_id}'")
    except Exception as e:
        print(f"[LOGIN] Debug error: {e}")
    
    # ===== STEP 1: Enter Username and Domain =====
    print("[LOGIN] Step 1: Entering username and domain...")
    
    # Find username field (NTU uses 'UID' as field name)
    username_field = None
    username_selectors = [
        (By.NAME, "UID"),
        (By.ID, "UID"),
        (By.NAME, "p_userid"),
        (By.NAME, "userid"),
        (By.NAME, "username"),
        (By.CSS_SELECTOR, "input[type='text']"),
    ]
    
    for by, selector in username_selectors:
        try:
            username_field = driver.find_element(by, selector)
            print(f"[LOGIN] Found username field: {selector}")
            break
        except Exception:
            continue
    
    if username_field:
        username_field.clear()
        username_field.send_keys(username)
        print(f"[LOGIN] Entered username: {username}")
    else:
        print("[LOGIN] ERROR: Could not find username field!")
    
    # Select domain (Student) - REQUIRED for login to work
    try:
        # Find domain select (NTU uses 'DOMAIN' as field name)
        selects = driver.find_elements(By.TAG_NAME, "select")
        print(f"[LOGIN] Found {len(selects)} select element(s)")
        
        for sel in selects:
            sel_name = sel.get_attribute("name")
            domain_select = Select(sel)
            options = [opt.text.strip() for opt in domain_select.options]
            print(f"[LOGIN] Select name='{sel_name}', options={options}")
            
            # Select "Student" domain (first option that contains 'student' but not 'nie')
            for option in domain_select.options:
                opt_text = option.text.strip().lower()
                if "student" in opt_text and "nie" not in opt_text:
                    domain_select.select_by_visible_text(option.text)
                    print(f"[LOGIN] Selected domain: {option.text.strip()}")
                    break
                        
    except Exception as e:
        print(f"[LOGIN] Domain select error: {e}")
    
    # Submit Step 1 (username + domain)
    try:
        submit_button = driver.find_element(By.CSS_SELECTOR, "input[type='submit']")
        submit_button.click()
        print("[LOGIN] Submitted Step 1 (username + domain)")
    except Exception as e:
        print(f"[LOGIN] Could not click submit: {e}")
    
    # Wait for Step 2 (password page)
    time.sleep(3)
    print(f"[LOGIN] After Step 1, URL: {driver.current_url}")
    
    # ===== STEP 2: Enter Password =====
    print("[LOGIN] Step 2: Entering password...")
    
    # Debug: print all input fields on password page
    try:
        inputs = driver.find_elements(By.TAG_NAME, "input")
        print(f"[LOGIN] Password page has {len(inputs)} input fields:")
        for inp in inputs:
            inp_name = inp.get_attribute("name")
            inp_type = inp.get_attribute("type")
            inp_id = inp.get_attribute("id")
            print(f"  - name='{inp_name}', type='{inp_type}', id='{inp_id}'")
    except Exception as e:
        print(f"[LOGIN] Debug error: {e}")
    
    # Find password field
    password_field = None
    password_selectors = [
        (By.NAME, "PWD"),
        (By.ID, "PWD"),
        (By.NAME, "p_password"),
        (By.NAME, "password"),
        (By.NAME, "Password"),
        (By.CSS_SELECTOR, "input[type='password']"),
    ]
    
    for by, selector in password_selectors:
        try:
            password_field = driver.find_element(by, selector)
            print(f"[LOGIN] Found password field: {selector}")
            break
        except Exception:
            continue
    
    if password_field:
        password_field.clear()
        password_field.send_keys(password)
        print("[LOGIN] Entered password")
    else:
        print("[LOGIN] ERROR: Could not find password field!")
    
    # Submit Step 2 (password)
    try:
        submit_button = driver.find_element(By.CSS_SELECTOR, "input[type='submit']")
        submit_button.click()
        print("[LOGIN] Submitted Step 2 (password)")
    except Exception:
        # Try pressing Enter on password field
        if password_field:
            from selenium.webdriver.common.keys import Keys
            password_field.send_keys(Keys.RETURN)
            print("[LOGIN] Pressed Enter to submit password")
    
    # Wait for redirect after login (the w_url parameter should redirect us)
    print("[LOGIN] Waiting for redirect after login...")
    time.sleep(5)  # Give more time for redirect
    
    # Step 3: Verify login success
    current_url = driver.current_url
    print(f"[LOGIN] URL after login: {current_url}")
    
    # Check if we successfully landed on STARS
    if "aus_stars_planner" in current_url or "stars" in current_url.lower():
        print("[LOGIN] Successfully logged into STARS!")
        return driver
    
    # Still on login page - login failed
    if "ldap_login" in current_url.lower():
        print("[LOGIN] ERROR: Still on login page - login failed!")
        
        # Check for error messages
        try:
            page_text = driver.find_element(By.TAG_NAME, "body").text
            print(f"[LOGIN] Page content:\n{page_text[:800]}")
            
            # Look for common error indicators
            if "invalid" in page_text.lower():
                print("[LOGIN] HINT: Invalid username or password")
            elif "incorrect" in page_text.lower():
                print("[LOGIN] HINT: Incorrect credentials")
            elif "domain" in page_text.lower():
                print("[LOGIN] HINT: Check domain selection (Student/NIEStudent)")
        except Exception as e:
            print(f"[LOGIN] Could not read error: {e}")
        
        # DO NOT navigate directly to STARS - it will 404 without auth
        print("[LOGIN] Please check:")
        print("  1. Your NTU_USERNAME in .env (without @e.ntu.edu.sg)")
        print("  2. Your NTU_PASSWORD in .env")
        print("  3. Make sure you can login manually at:")
        print("     https://wish.wis.ntu.edu.sg/pls/webexe/ldap_login.login")
        
        # Return driver anyway - main loop will handle retry
        return driver
    
    # Unknown state
    print(f"[LOGIN] Unknown login state. URL: {current_url}")
    try:
        page_source = driver.page_source[:500]
        print(f"[LOGIN] Page source: {page_source}")
    except Exception:
        pass
    
    return driver


def _try_alternative_login(
    driver: webdriver.Chrome,
    wait: WebDriverWait,
    username: str,
    password: str
) -> None:
    """
    Try alternative selectors for the login form.
    """
    # Try various username field selectors
    username_selectors = [
        (By.NAME, "p_userid"),
        (By.NAME, "userid"),
        (By.NAME, "username"),
        (By.ID, "userid"),
        (By.CSS_SELECTOR, "input[type='text']"),
    ]
    
    for by, selector in username_selectors:
        try:
            field = WebDriverWait(driver, 3).until(
                EC.presence_of_element_located((by, selector))
            )
            field.clear()
            field.send_keys(username)
            print(f"[LOGIN] Found username field with: {selector}")
            break
        except TimeoutException:
            continue
    
    # Try various password field selectors
    password_selectors = [
        (By.NAME, "p_password"),
        (By.NAME, "password"),
        (By.ID, "password"),
        (By.CSS_SELECTOR, "input[type='password']"),
    ]
    
    for by, selector in password_selectors:
        try:
            field = WebDriverWait(driver, 3).until(
                EC.presence_of_element_located((by, selector))
            )
            field.clear()
            field.send_keys(password)
            print(f"[LOGIN] Found password field with: {selector}")
            break
        except TimeoutException:
            continue
    
    # Try to submit
    submit_selectors = [
        (By.CSS_SELECTOR, "input[type='submit']"),
        (By.CSS_SELECTOR, "button[type='submit']"),
        (By.XPATH, "//input[@value='Login']"),
        (By.XPATH, "//button[contains(text(), 'Login')]"),
    ]
    
    for by, selector in submit_selectors:
        try:
            btn = WebDriverWait(driver, 3).until(
                EC.element_to_be_clickable((by, selector))
            )
            btn.click()
            print(f"[LOGIN] Clicked submit with: {selector}")
            break
        except TimeoutException:
            continue
    
    time.sleep(3)
