#!/usr/bin/env python3
"""
STARS Vacancy Checker Bot - Main Entry Point

Monitors CC0006 course indexes for vacancies and alerts when slots open up.

Usage:
    1. Copy env.example to .env and fill in your NTU credentials
    2. Install dependencies: pip install -r requirements.txt
    3. Run: python main.py
"""

import os
import sys
import time
from datetime import datetime

from dotenv import load_dotenv

from config import (
    TARGET_INDEXES,
    POLL_INTERVAL_SECONDS,
    CC0006_CODE,
)
from login import create_driver, login_to_stars
from navigator import go_to_cc0006_page
from scraper import scrape_indexes, scrape_vacancy_dropdown, find_course_indexes, select_index_radio


def main():
    """Main entry point for the vacancy checker."""
    print("=" * 60)
    print("STARS Vacancy Checker Bot")
    print(f"Monitoring {CC0006_CODE} indexes: {TARGET_INDEXES}")
    print("=" * 60)
    
    # Load environment variables
    load_dotenv()
    
    # Validate credentials are set
    if not os.getenv("NTU_USERNAME") or not os.getenv("NTU_PASSWORD"):
        print("\n[ERROR] Credentials not found!")
        print("Please copy env.example to .env and fill in your credentials:")
        print("  cp env.example .env")
        print("  # Edit .env with your NTU username and password")
        sys.exit(1)
    
    driver = None
    consecutive_errors = 0
    max_consecutive_errors = 3
    
    try:
        # Initialize browser and login
        print("\n[INIT] Starting browser...")
        driver = create_driver()
        
        print("[INIT] Logging into STARS...")
        login_to_stars(driver)
        
        print(f"\n[MAIN] Starting monitoring loop (interval: {POLL_INTERVAL_SECONDS}s)")
        print("-" * 60)
        
        # Main monitoring loop
        while True:
            try:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                print(f"\n[{timestamp}] Checking vacancies...")
                
                # Navigate to course page
                if not go_to_cc0006_page(driver):
                    print("[WARN] Navigation failed, will retry next cycle")
                    consecutive_errors += 1
                    
                    if consecutive_errors >= max_consecutive_errors:
                        print("[WARN] Too many errors, attempting re-login...")
                        driver = _attempt_relogin(driver)
                        consecutive_errors = 0
                    
                    time.sleep(POLL_INTERVAL_SECONDS)
                    continue
                
                # Scrape vacancy dropdown on Change Index page
                all_indexes = scrape_vacancy_dropdown(driver)
                
                if not all_indexes:
                    print("[WARN] No vacancy data retrieved from dropdown")
                    consecutive_errors += 1
                    
                    if consecutive_errors >= max_consecutive_errors:
                        print("[WARN] Too many errors, attempting re-login...")
                        driver = _attempt_relogin(driver)
                        consecutive_errors = 0
                    
                    time.sleep(POLL_INTERVAL_SECONDS)
                    continue
                
                # Reset error counter on success
                consecutive_errors = 0
                
                # Check target indexes for vacancies
                found_vacancy = False
                
                print(f"\n[INFO] Checking target indexes: {TARGET_INDEXES}")
                
                for index in TARGET_INDEXES:
                    if index in all_indexes:
                        data = all_indexes[index]
                        vacancy = data.get("vacancy", 0)
                        waitlist = data.get("waitlist", 0)
                        
                        if vacancy > 0:
                            # VACANCY FOUND!
                            found_vacancy = True
                            _alert_vacancy(index, vacancy, waitlist)
                        else:
                            print(f"  [--] Index {index}: No vacancy (waitlist: {waitlist})")
                    else:
                        print(f"  [??] Index {index}: Not found in dropdown")
                
                # Show summary of all indexes with vacancies
                vacancies = {idx: data for idx, data in all_indexes.items() if data["vacancy"] > 0}
                if vacancies:
                    print(f"\n[INFO] All indexes with vacancies:")
                    for idx, data in sorted(vacancies.items()):
                        print(f"  *** {idx}: {data['vacancy']} slot(s) available! ***")
                
                if not found_vacancy:
                    print(f"\n[INFO] No vacancies in target indexes. Checking again in {POLL_INTERVAL_SECONDS}s...")
                
                # Wait before next check
                time.sleep(POLL_INTERVAL_SECONDS)
                
            except KeyboardInterrupt:
                raise
            except Exception as e:
                print(f"[ERROR] Error during check cycle: {e}")
                consecutive_errors += 1
                
                if consecutive_errors >= max_consecutive_errors:
                    print("[WARN] Too many consecutive errors, attempting re-login...")
                    driver = _attempt_relogin(driver)
                    consecutive_errors = 0
                
                time.sleep(POLL_INTERVAL_SECONDS)
    
    except KeyboardInterrupt:
        print("\n\n[EXIT] Interrupted by user. Shutting down...")
    except Exception as e:
        print(f"\n[FATAL] Unexpected error: {e}")
        raise
    finally:
        if driver:
            print("[EXIT] Closing browser...")
            driver.quit()
        print("[EXIT] Goodbye!")


def _alert_vacancy(index: int, vacancy: int, waitlist: int) -> None:
    """
    Alert that a vacancy has been found!
    
    Phase 1: Just print to console with emphasis.
    Phase 2: Add Telegram/email notification here.
    """
    print("\n" + "!" * 60)
    print("!!! VACANCY FOUND !!!")
    print(f"!!! Index: {index}")
    print(f"!!! Vacancies: {vacancy}")
    print(f"!!! Waitlist: {waitlist}")
    print("!" * 60)
    print("\nGo register NOW:")
    print("https://wish.wis.ntu.edu.sg/pls/webexe/ldap_login.login?w_url=https://wish.wis.ntu.edu.sg/pls/webexe/aus_stars_planner.main")
    print("\n")
    
    # TODO: Add notification integration
    # notify_telegram(f"🚨 VACANCY! Index {index} has {vacancy} slot(s)!")
    # notify_email(f"STARS Alert: Index {index} has vacancy!")


def _attempt_relogin(driver) -> 'webdriver.Chrome':
    """
    Attempt to re-login after errors.
    
    Closes the current driver and creates a fresh session.
    """
    print("[RELOGIN] Closing current session...")
    
    try:
        if driver:
            driver.quit()
    except Exception:
        pass
    
    print("[RELOGIN] Starting fresh session...")
    new_driver = create_driver()
    login_to_stars(new_driver)
    
    return new_driver


if __name__ == "__main__":
    main()
