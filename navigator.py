"""
Navigation logic to reach CC0006 index page in STARS.
"""

import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, UnexpectedAlertPresentException

from selenium.webdriver.support.ui import Select

from config import (
    INDEX_PAGE_URL,
    CC0006_CODE,
    ELEMENT_WAIT_TIMEOUT,
    STARS_MAIN_URL,
)


def go_to_cc0006_page(driver: webdriver.Chrome) -> bool:
    """
    Navigate to the Change Index page for CC0006 to see all available indexes.
    
    Flow:
    1. On STARS Planner, find CC0006 and click its radio button
    2. Select "Change Index" from dropdown
    3. Click "Go" button
    4. This shows all CC0006 indexes with vacancies
    
    Args:
        driver: Authenticated Chrome WebDriver
        
    Returns:
        True if navigation successful, False otherwise
    """
    current_url = driver.current_url
    print(f"[NAV] Current URL: {current_url}")
    
    # If we have a direct INDEX_PAGE_URL configured (not login page), use it
    if INDEX_PAGE_URL and "ldap_login" not in INDEX_PAGE_URL.lower():
        print(f"[NAV] Using direct URL: {INDEX_PAGE_URL}")
        driver.get(INDEX_PAGE_URL)
        time.sleep(2)
        if _verify_course_table(driver):
            return True
    
    # Check if we're on the Change Index results page already
    if "change_index" in current_url.lower() or "aus_stars_menu" in current_url.lower():
        print(f"[NAV] Already on Change Index page")
        return _verify_course_table(driver)
    
    # Check if we're on STARS planner page
    if "stars_planner" in current_url.lower() or "planner" in current_url.lower():
        print(f"[NAV] On STARS Planner page, will select CC0006 and Change Index")
        return _select_course_and_change_index(driver, CC0006_CODE)
    elif "ldap_login" in current_url.lower():
        # Still on login page - need to navigate
        print(f"[NAV] Still on login page, navigating to STARS: {STARS_MAIN_URL}")
        driver.get(STARS_MAIN_URL)
        time.sleep(3)
        return _select_course_and_change_index(driver, CC0006_CODE)
    
    print(f"[NAV] On page: {driver.current_url}")
    
    # Debug: Print what's on the page
    _debug_page_content(driver)
    
    # Check if we're already on a page with course table (Change Index results)
    if _verify_course_table(driver):
        print("[NAV] Course table found on current page")
        return True
    
    # Try to select course and change index from current page
    if _select_course_and_change_index(driver, CC0006_CODE):
        return True
    
    # Try to navigate to find courses
    return _navigate_to_courses(driver)


def _debug_page_content(driver: webdriver.Chrome) -> None:
    """Print debug info about page content."""
    try:
        # Check for frames/iframes FIRST - this is critical for STARS
        frames = driver.find_elements(By.TAG_NAME, "frame")
        iframes = driver.find_elements(By.TAG_NAME, "iframe")
        framesets = driver.find_elements(By.TAG_NAME, "frameset")
        
        print(f"[NAV] Found {len(framesets)} framesets, {len(frames)} frames, {len(iframes)} iframes")
        
        # List frame names/sources
        for i, frame in enumerate(frames):
            name = frame.get_attribute("name") or f"unnamed_{i}"
            src = frame.get_attribute("src") or "no src"
            print(f"[NAV]   Frame {i}: name='{name}', src='{src[:60]}...'")
        
        # Find all links
        links = driver.find_elements(By.TAG_NAME, "a")
        link_texts = [l.text.strip() for l in links if l.text.strip()]
        if link_texts:
            print(f"[NAV] Links on page: {link_texts[:15]}")
        
        # Find all buttons/inputs
        buttons = driver.find_elements(By.CSS_SELECTOR, "input[type='submit'], input[type='button'], button")
        button_texts = []
        for btn in buttons:
            text = btn.get_attribute("value") or btn.text
            if text:
                button_texts.append(text.strip())
        if button_texts:
            print(f"[NAV] Buttons on page: {button_texts}")
        
        # Check for tables
        tables = driver.find_elements(By.TAG_NAME, "table")
        print(f"[NAV] Found {len(tables)} tables")
        
        # Check for radio buttons
        radios = driver.find_elements(By.CSS_SELECTOR, "input[type='radio']")
        print(f"[NAV] Found {len(radios)} radio buttons")
        
        # Print page source snippet to help debug
        page_source = driver.page_source[:1000]
        print(f"[NAV] Page source preview: {page_source[:500]}")
        
    except Exception as e:
        print(f"[NAV] Debug error: {e}")


def _select_course_and_change_index(driver: webdriver.Chrome, course_code: str) -> bool:
    """
    Select a course's radio button and navigate to Change Index page.
    
    Steps:
    1. Find the course in the table and click its radio button
    2. Select "Change Index" from the action dropdown
    3. Click "Go" button
    4. Wait for Change Index page to load with all indexes
    
    Args:
        driver: WebDriver on STARS Planner page
        course_code: Course code to find (e.g., "CC0006")
        
    Returns:
        True if successfully navigated to Change Index page, False otherwise
    """
    print(f"[NAV] Looking for {course_code} to select Change Index...")
    
    try:
        # Step 1: Find all radio buttons and their associated course codes
        radios = driver.find_elements(By.CSS_SELECTOR, "input[type='radio'][name='index_nmbr']")
        print(f"[NAV] Found {len(radios)} course radio buttons")
        
        # Find the radio button for our course
        target_radio = None
        target_index = None
        
        for radio in radios:
            # Get the radio button's value (index number)
            index_value = radio.get_attribute("value")
            
            # Find the row containing this radio button
            try:
                # Navigate up to find the table row
                row = radio.find_element(By.XPATH, "./ancestor::tr")
                row_text = row.text
                
                # Check if this row contains our course code
                if course_code.upper() in row_text.upper():
                    target_radio = radio
                    target_index = index_value
                    print(f"[NAV] Found {course_code} with index {index_value}")
                    break
            except Exception:
                continue
        
        if not target_radio:
            print(f"[NAV] ERROR: Could not find {course_code} in course table")
            # List available courses for debugging
            print("[NAV] Available courses in table:")
            for radio in radios[:10]:  # First 10
                try:
                    row = radio.find_element(By.XPATH, "./ancestor::tr")
                    cells = row.find_elements(By.TAG_NAME, "td")
                    if len(cells) > 1:
                        course = cells[1].text.strip() if cells[1].text else "?"
                        print(f"  - {radio.get_attribute('value')}: {course}")
                except Exception:
                    pass
            return False
        
        # Click the radio button
        target_radio.click()
        print(f"[NAV] Clicked radio button for {course_code} (index {target_index})")
        time.sleep(1)
        
        # Step 2: Find the action dropdown and select "Change Index"
        try:
            # Find the select element with name="opt"
            opt_select = driver.find_element(By.NAME, "opt")
            select = Select(opt_select)
            
            # Print available options for debugging
            options = [opt.text for opt in select.options]
            print(f"[NAV] Action dropdown options: {options}")
            
            # Select "Change Index" (value="C")
            select.select_by_value("C")
            print("[NAV] Selected 'Change Index' from dropdown")
            
        except NoSuchElementException:
            print("[NAV] ERROR: Could not find action dropdown (name='opt')")
            return False
        
        time.sleep(1)
        
        # Step 3: Click the "Go" button
        try:
            # Find the Go button
            go_button = driver.find_element(By.CSS_SELECTOR, "input[type='submit'][value='Go']")
            go_button.click()
            print("[NAV] Clicked 'Go' button")
            
        except NoSuchElementException:
            # Try finding by onclick attribute
            try:
                go_button = driver.find_element(By.CSS_SELECTOR, "input[onclick*='menu_option']")
                go_button.click()
                print("[NAV] Clicked 'Go' button (via onclick)")
            except NoSuchElementException:
                print("[NAV] ERROR: Could not find 'Go' button")
                return False
        
        # Wait for Change Index page to load
        time.sleep(3)
        
        # Handle any alerts (e.g., "Registration not open")
        try:
            alert = driver.switch_to.alert
            alert_text = alert.text
            print(f"[NAV] Alert detected: {alert_text}")
            alert.accept()
            
            # Check if it's a registration closed message
            if "not allowed" in alert_text.lower() or "registration" in alert_text.lower():
                print("[NAV] STARS registration is currently CLOSED")
                print("[NAV] The bot will keep trying - registration may open later")
                return False
        except Exception:
            pass  # No alert present
        
        new_url = driver.current_url
        print(f"[NAV] After clicking Go, URL: {new_url}")
        
        # Check if we're on the Change Index page
        # Look for the "new_index_nmbr" dropdown which has all vacancies
        try:
            dropdown = driver.find_element(By.NAME, "new_index_nmbr")
            print("[NAV] Successfully loaded Change Index page with vacancy dropdown!")
            return True
        except NoSuchElementException:
            print("[NAV] Change Index page loaded but vacancy dropdown not found")
            _debug_page_content(driver)
            return False
    
    except UnexpectedAlertPresentException as e:
        # Handle alert that appeared
        alert_text = str(e)
        print(f"[NAV] STARS Alert: {alert_text}")
        
        try:
            alert = driver.switch_to.alert
            alert.accept()
        except Exception:
            pass
        
        if "not allowed" in alert_text.lower() or "registration" in alert_text.lower():
            print("[NAV] STARS registration is currently CLOSED")
            print("[NAV] The bot will keep trying until registration opens")
        return False
            
    except Exception as e:
        print(f"[NAV] Error in select_course_and_change_index: {e}")
        return False


def _try_switch_to_content_frame(driver: webdriver.Chrome) -> bool:
    """
    Try to switch to a frame that contains content.
    STARS Planner uses HTML frames.
    """
    try:
        # First, switch back to main content
        driver.switch_to.default_content()
        
        # Find all frames
        frames = driver.find_elements(By.TAG_NAME, "frame")
        
        if not frames:
            print("[NAV] No frames found, staying on main page")
            return False
        
        print(f"[NAV] Found {len(frames)} frames, trying each...")
        
        for i, frame in enumerate(frames):
            frame_name = frame.get_attribute("name") or f"frame_{i}"
            frame_src = frame.get_attribute("src") or ""
            
            print(f"[NAV] Trying frame '{frame_name}' (src: {frame_src[:50]})")
            
            try:
                # Switch to this frame
                driver.switch_to.frame(frame)
                
                # Check what's in this frame
                tables = driver.find_elements(By.TAG_NAME, "table")
                radios = driver.find_elements(By.CSS_SELECTOR, "input[type='radio']")
                links = driver.find_elements(By.TAG_NAME, "a")
                
                print(f"[NAV]   Frame '{frame_name}': {len(tables)} tables, {len(radios)} radios, {len(links)} links")
                
                # If this frame has tables or links, it's likely the content frame
                if tables or links:
                    link_texts = [l.text.strip() for l in links[:10] if l.text.strip()]
                    print(f"[NAV]   Links in frame: {link_texts}")
                    
                    # Check if this has course content
                    if radios or any("course" in t.lower() or "index" in t.lower() for t in link_texts):
                        print(f"[NAV] Staying in frame '{frame_name}' - looks like content frame")
                        return True
                
                # Switch back to try next frame
                driver.switch_to.default_content()
                
            except Exception as e:
                print(f"[NAV]   Error with frame '{frame_name}': {e}")
                driver.switch_to.default_content()
                continue
        
        # If no frame had content, try the first frame with tables/links
        for i, frame in enumerate(frames):
            try:
                driver.switch_to.frame(frame)
                tables = driver.find_elements(By.TAG_NAME, "table")
                links = driver.find_elements(By.TAG_NAME, "a")
                
                if tables or links:
                    frame_name = frame.get_attribute("name") or f"frame_{i}"
                    print(f"[NAV] Using frame '{frame_name}' as content frame")
                    return True
                    
                driver.switch_to.default_content()
            except Exception:
                driver.switch_to.default_content()
                
    except Exception as e:
        print(f"[NAV] Frame switch error: {e}")
        driver.switch_to.default_content()
    
    return False


def _verify_course_table(driver: webdriver.Chrome) -> bool:
    """
    Check if current page has a course table with radio buttons.
    """
    try:
        # Look for radio buttons with name='index_nmbr' (STARS format)
        radios = driver.find_elements(By.CSS_SELECTOR, "input[type='radio'][name='index_nmbr']")
        if radios:
            print(f"[NAV] Found {len(radios)} course index radio buttons")
            return True
        
        # Also check for any table with Index column
        tables = driver.find_elements(By.TAG_NAME, "table")
        for table in tables:
            text = table.text.lower()
            if "index" in text and "course" in text:
                print("[NAV] Found table with Index and Course columns")
                return True
                
    except Exception as e:
        print(f"[NAV] Verify error: {e}")
    
    return False


def _navigate_to_courses(driver: webdriver.Chrome) -> bool:
    """
    Try to navigate to a page showing courses.
    """
    wait = WebDriverWait(driver, ELEMENT_WAIT_TIMEOUT)
    
    # FIRST: Try switching to frames - STARS uses frames!
    if _try_switch_to_content_frame(driver):
        if _verify_course_table(driver):
            return True
    
    # Common STARS menu items that lead to course listings
    menu_items = [
        "Registered Courses",
        "My Courses", 
        "Plan",
        "My Plan",
        "Class Schedule",
        "View Registered",
        "Course Registration",
        "Add/Drop Courses",
        "Add Course",
        "Drop Course",
        "Swap Index",
        "Change Index",
    ]
    
    print("[NAV] Looking for menu items to navigate to courses...")
    
    for menu_text in menu_items:
        try:
            link = driver.find_element(By.PARTIAL_LINK_TEXT, menu_text)
            print(f"[NAV] Found link: '{menu_text}', clicking...")
            link.click()
            time.sleep(3)
            
            # Check if this page has courses
            if _verify_course_table(driver):
                print(f"[NAV] Success! Found course table after clicking '{menu_text}'")
                return True
            else:
                print(f"[NAV] '{menu_text}' page doesn't have course table")
                # Go back and try next
                driver.back()
                time.sleep(2)
                
        except NoSuchElementException:
            continue
        except Exception as e:
            print(f"[NAV] Error clicking '{menu_text}': {e}")
            continue
    
    # Try clicking on any link that might contain course info
    try:
        links = driver.find_elements(By.TAG_NAME, "a")
        for link in links:
            href = link.get_attribute("href") or ""
            text = link.text.strip().lower()
            
            # Skip external links and empty links
            if not href or "javascript:void" in href:
                continue
            
            # Look for promising links
            keywords = ["course", "plan", "schedule", "register", "index", "class"]
            if any(kw in text or kw in href.lower() for kw in keywords):
                print(f"[NAV] Trying link: '{link.text.strip()}'")
                link.click()
                time.sleep(3)
                
                if _verify_course_table(driver):
                    print(f"[NAV] Found course table!")
                    return True
                    
                driver.back()
                time.sleep(2)
                
    except Exception as e:
        print(f"[NAV] Error exploring links: {e}")
    
    # Check for frames - STARS might use frames
    try:
        frames = driver.find_elements(By.TAG_NAME, "frame")
        for i, frame in enumerate(frames):
            frame_name = frame.get_attribute("name") or f"frame_{i}"
            print(f"[NAV] Switching to frame: {frame_name}")
            driver.switch_to.frame(frame)
            
            if _verify_course_table(driver):
                print(f"[NAV] Found course table in frame {frame_name}")
                return True
            
            driver.switch_to.default_content()
            
    except Exception as e:
        print(f"[NAV] Frame error: {e}")
        driver.switch_to.default_content()
    
    print("[NAV] Could not find course table")
    print(f"[NAV] Current URL: {driver.current_url}")
    print("[NAV] TIP: Navigate manually to the page showing your courses,")
    print("[NAV]      then copy that URL and set it as STARS_INDEX_PAGE_URL in .env")
    
    return False


def wait_for_index_table(driver: webdriver.Chrome) -> bool:
    """
    Wait for the index table to be present and loaded.
    """
    wait = WebDriverWait(driver, ELEMENT_WAIT_TIMEOUT)
    
    try:
        wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='radio'][name='index_nmbr']"))
        )
        return True
    except TimeoutException:
        return False
