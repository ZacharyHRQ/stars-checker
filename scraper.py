"""
Scraping logic for STARS index vacancy data.
"""

import re
from typing import Dict, Any, Optional, List

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from config import ELEMENT_WAIT_TIMEOUT, CC0006_CODE


def scrape_vacancy_dropdown(driver: webdriver.Chrome) -> Dict[int, Dict[str, Any]]:
    """
    Scrape the "New Index Number" dropdown on the Change Index page.
    
    The dropdown contains options like:
        "86020 / 1 / 0" = Index / Vacancy / Waitlist
    
    Returns:
        Dictionary mapping index numbers to vacancy info:
        {
            86020: {"vacancy": 1, "waitlist": 0, "raw": "86020 / 1 / 0"},
            86021: {"vacancy": 0, "waitlist": 0, "raw": "86021 / 0 / 0"},
            ...
        }
    """
    results = {}
    
    try:
        # Find the dropdown with name="new_index_nmbr"
        select_elem = driver.find_element(By.NAME, "new_index_nmbr")
        select = Select(select_elem)
        
        print(f"[SCRAPE] Found 'New Index Number' dropdown with {len(select.options)} options")
        
        for option in select.options:
            text = option.text.strip()
            value = option.get_attribute("value")
            
            # Skip empty or header options
            if not value or "Index / Vacancy" in text:
                continue
            
            # Parse format: "86020 / 1 / 0" (Index / Vacancy / Waitlist)
            match = re.match(r'(\d+)\s*/\s*(\d+)\s*/\s*(\d+)', text)
            if match:
                index_num = int(match.group(1))
                vacancy = int(match.group(2))
                waitlist = int(match.group(3))
                
                results[index_num] = {
                    "vacancy": vacancy,
                    "waitlist": waitlist,
                    "raw": text,
                }
                
                # Log indexes with vacancies
                if vacancy > 0:
                    print(f"[SCRAPE] *** VACANCY: Index {index_num} has {vacancy} slot(s)! ***")
        
        print(f"[SCRAPE] Parsed {len(results)} indexes from dropdown")
        
        # Summary of vacancies
        vacancies = {idx: data for idx, data in results.items() if data["vacancy"] > 0}
        if vacancies:
            print(f"[SCRAPE] Indexes with vacancies: {list(vacancies.keys())}")
        else:
            print("[SCRAPE] No vacancies found in any index")
            
    except NoSuchElementException:
        print("[SCRAPE] 'New Index Number' dropdown not found on this page")
    except Exception as e:
        print(f"[SCRAPE] Error parsing dropdown: {e}")
    
    return results


def scrape_indexes(driver: webdriver.Chrome) -> Dict[int, Dict[str, Any]]:
    """
    Scrape the STARS table and return course/index information.
    
    Args:
        driver: WebDriver positioned on the STARS page
        
    Returns:
        Dictionary mapping index numbers to their data:
        {
            86078: {"course": "CC0006", "status": "Registered", "title": "...", "radio_value": "86078"},
            ...
        }
    """
    results = {}
    
    try:
        # Wait for table to be present
        WebDriverWait(driver, ELEMENT_WAIT_TIMEOUT).until(
            EC.presence_of_element_located((By.TAG_NAME, "table"))
        )
        
        # Find all tables
        tables = driver.find_elements(By.TAG_NAME, "table")
        print(f"[SCRAPE] Found {len(tables)} table(s) on page")
        
        for table_idx, table in enumerate(tables):
            table_results = _parse_stars_table(table)
            if table_results:
                print(f"[SCRAPE] Table {table_idx}: Found {len(table_results)} index entries")
                results.update(table_results)
        
        if not results:
            print("[SCRAPE] No index data found in any table")
            _debug_page_structure(driver)
            
    except TimeoutException:
        print("[SCRAPE] No table found on page")
    except Exception as e:
        print(f"[SCRAPE] Error scraping: {e}")
    
    return results


def _parse_stars_table(table) -> Dict[int, Dict[str, Any]]:
    """
    Parse the STARS-specific table format.
    
    STARS table columns (0-indexed):
    0: Radio button (for selection)
    1: Course code
    2: Title
    3: AU
    4: Course Type
    5: S/U Grade option
    6: GER Type
    7: Index Number
    8: Status
    9: Choice
    10: Class Type
    11: Group
    12: Day
    13: Time
    14: Venue
    15: Remark
    16: Exam
    """
    results = {}
    
    try:
        rows = table.find_elements(By.TAG_NAME, "tr")
        
        if len(rows) < 2:
            return results
        
        # Check if this looks like a STARS table by examining header
        header_row = rows[0]
        header_text = header_row.text.lower()
        
        # STARS tables have these columns
        if "index" not in header_text and "course" not in header_text:
            return results
        
        print(f"[SCRAPE] Parsing STARS table with {len(rows)} rows")
        
        current_course = None
        current_index = None
        
        for row_idx, row in enumerate(rows[1:], start=1):  # Skip header
            cells = row.find_elements(By.TAG_NAME, "td")
            
            if len(cells) < 10:
                continue
            
            # Get cell texts (handling font tags inside cells)
            cell_texts = []
            for cell in cells:
                # Get text, stripping whitespace
                text = cell.text.strip()
                # Also try getting text from font elements if direct text is empty
                if not text:
                    fonts = cell.find_elements(By.TAG_NAME, "font")
                    if fonts:
                        text = fonts[0].text.strip()
                cell_texts.append(text)
            
            # Check if this row has a radio button (main course row)
            radio_buttons = row.find_elements(By.CSS_SELECTOR, "input[type='radio'][name='index_nmbr']")
            
            if radio_buttons:
                # This is a main course row with index info
                radio_value = radio_buttons[0].get_attribute("value")
                
                # Extract data from columns
                course_code = cell_texts[1] if len(cell_texts) > 1 else ""
                title = cell_texts[2] if len(cell_texts) > 2 else ""
                au = cell_texts[3] if len(cell_texts) > 3 else ""
                index_str = cell_texts[7] if len(cell_texts) > 7 else ""
                status = cell_texts[8] if len(cell_texts) > 8 else ""
                
                # Try to parse index number
                index_num = _extract_index_number(index_str)
                if not index_num and radio_value:
                    index_num = _extract_index_number(radio_value)
                
                if index_num:
                    current_course = course_code
                    current_index = index_num
                    
                    results[index_num] = {
                        "course": course_code,
                        "title": title,
                        "au": au,
                        "status": status,
                        "index_str": index_str,
                        "radio_value": radio_value,
                        "row_index": row_idx,
                    }
                    
                    # print(f"[SCRAPE] Found: Index {index_num}, Course {course_code}, Status: {status}")
        
        # Print summary
        if results:
            courses = set(r["course"] for r in results.values() if r["course"])
            print(f"[SCRAPE] Parsed {len(results)} indexes for courses: {courses}")
                    
    except Exception as e:
        print(f"[SCRAPE] Error parsing STARS table: {e}")
    
    return results


def find_course_indexes(driver: webdriver.Chrome, course_code: str) -> Dict[int, Dict[str, Any]]:
    """
    Find all indexes for a specific course code.
    
    Args:
        driver: WebDriver on STARS page
        course_code: Course code to find (e.g., "CC0006")
        
    Returns:
        Dictionary of indexes for that course
    """
    all_indexes = scrape_indexes(driver)
    
    course_indexes = {
        idx: data for idx, data in all_indexes.items()
        if data.get("course", "").upper() == course_code.upper()
    }
    
    print(f"[SCRAPE] Found {len(course_indexes)} indexes for {course_code}")
    return course_indexes


def select_index_radio(driver: webdriver.Chrome, index_number: int) -> bool:
    """
    Select the radio button for a specific index number.
    
    Args:
        driver: WebDriver on STARS page
        index_number: The index number to select
        
    Returns:
        True if radio button was found and clicked, False otherwise
    """
    try:
        # Find radio button by value
        radio = driver.find_element(
            By.CSS_SELECTOR, 
            f"input[type='radio'][name='index_nmbr'][value='{index_number}']"
        )
        radio.click()
        print(f"[SCRAPE] Selected radio button for index {index_number}")
        return True
    except NoSuchElementException:
        print(f"[SCRAPE] Radio button not found for index {index_number}")
        return False
    except Exception as e:
        print(f"[SCRAPE] Error selecting radio for index {index_number}: {e}")
        return False


def _extract_index_number(text: str) -> Optional[int]:
    """
    Extract a 5-6 digit index number from text.
    """
    if not text:
        return None
    
    # Clean the text
    text = text.strip()
    
    # Look for 5-6 digit numbers (STARS indexes)
    match = re.search(r'\b(\d{5,6})\b', text)
    if match:
        return int(match.group(1))
    
    # Try parsing the whole text as a number
    try:
        num = int(text.replace(",", "").strip())
        if 10000 <= num <= 999999:
            return num
    except ValueError:
        pass
    
    return None


def _debug_page_structure(driver: webdriver.Chrome) -> None:
    """Print debug information about the page structure."""
    print("\n[DEBUG] Page structure analysis:")
    print(f"[DEBUG] Current URL: {driver.current_url}")
    print(f"[DEBUG] Page title: {driver.title}")
    
    # Check for tables
    tables = driver.find_elements(By.TAG_NAME, "table")
    print(f"[DEBUG] Found {len(tables)} tables")
    
    for i, table in enumerate(tables[:3]):  # Only check first 3 tables
        rows = table.find_elements(By.TAG_NAME, "tr")
        if rows:
            header_text = rows[0].text[:100] if rows[0].text else "(empty)"
            print(f"[DEBUG] Table {i}: {len(rows)} rows, header: {header_text}")
    
    # Check for radio buttons
    radios = driver.find_elements(By.CSS_SELECTOR, "input[type='radio']")
    print(f"[DEBUG] Found {len(radios)} radio buttons")
    
    # Sample page text
    try:
        body_text = driver.find_element(By.TAG_NAME, "body").text[:300]
        print(f"[DEBUG] Page text sample: {body_text}")
    except Exception:
        pass
