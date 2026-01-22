"""
Configuration for STARS Vacancy Checker Bot.
"""

import os

# Direct STARS LDAP Login URL (bypasses Microsoft SSO)
# The w_url parameter redirects to STARS Planner after successful login
STARS_LOGIN_URL = "https://wish.wis.ntu.edu.sg/pls/webexe/ldap_login.login?w_url=https://wish.wis.ntu.edu.sg/pls/webexe/aus_stars_planner.main"

# STARS Planner page (after login) - note the uppercase and .planner extension
STARS_MAIN_URL = "https://wish.wis.ntu.edu.sg/pls/webexe/AUS_STARS_PLANNER.planner"

# Target course code
CC0006_CODE = "CC0006"

# Target index numbers to monitor
# CC0006 indexes are 5 digits (e.g., 86049, 86050, 86051, 86052)
# Can override via STARS_TARGET_INDEXES env var (comma-separated)
_target_indexes_env = os.getenv("STARS_TARGET_INDEXES")
if _target_indexes_env:
    TARGET_INDEXES = [int(x.strip()) for x in _target_indexes_env.split(",")]
else:
    TARGET_INDEXES = [86049, 86050, 86051, 86052]

# Polling interval in seconds
# Can override via STARS_POLL_INTERVAL env var
POLL_INTERVAL_SECONDS = int(os.getenv("STARS_POLL_INTERVAL", "60"))

# Browser settings
# In Docker, always use headless mode
HEADLESS = os.getenv("STARS_HEADLESS", "true").lower() in ("true", "1", "yes")

# Direct URL to index page (fill in after manual navigation)
# Set to None to use menu navigation instead
# Can override via STARS_INDEX_PAGE_URL env var
INDEX_PAGE_URL = os.getenv("STARS_INDEX_PAGE_URL") or None

# Timeout settings (seconds)
PAGE_LOAD_TIMEOUT = int(os.getenv("STARS_PAGE_LOAD_TIMEOUT", "30"))
ELEMENT_WAIT_TIMEOUT = int(os.getenv("STARS_ELEMENT_WAIT_TIMEOUT", "15"))
