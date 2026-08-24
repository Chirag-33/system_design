# 🌐 Selenium Advanced: Waits, ActionChains & Session Persistence

This guide covers implicit vs. explicit synchronization waits, complex user gestures via `ActionChains`, JavaScript execution, cookie serialization (`pickle`), and network request interception.

---

## 🗺️ What This Guide Covers

```
    Advanced Synchronization & Interactivity
    ─────────────────────────────────────────────────────────────────────────────────
     1. Waits Deep Dive         →  Implicit Wait vs. Explicit Wait (WebDriverWait)
     2. Expected Conditions     →  presence, visibility, clickability, text verification
     3. ActionChains & JS       →  Drag-and-drop, Hover, Right-click, execute_script()
     4. Session Persistence     →  Cookie serialization via pickle/JSON (Bypassing Logins)
     5. Proxy Interception      →  Modifying Request Headers via selenium-wire & Options
    ─────────────────────────────────────────────────────────────────────────────────
```

---

## 1. Waits Deep Dive: Implicit vs. Explicit

Modern single-page applications (SPAs) load content asynchronously. Interacting with unrendered elements throws `NoSuchElementException` or `ElementNotInteractableException`.

```
                         SELENIUM WAITING STRATEGIES
                         ───────────────────────────

   Implicit Wait (Global, Dumb)               Explicit Wait (Scoped, Smart)
   ──────────────────────────                ─────────────────────────────
   • Applied globally to ALL queries          • Scoped to a SPECIFIC element & condition
   • Only waits for DOM presence              • Waits for visibility, clickability, text
   • Cannot handle animation/loading states   • Stops waiting immediately once condition is Met
```

---

## 2. Explicit Waits (`WebDriverWait` & `expected_conditions`)

Explicit wait is the **gold standard** for production automation scripts.

```python
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

driver = webdriver.Chrome()
driver.get("https://example.com/login")

# Define a smart wait timeout (10 seconds)
wait = WebDriverWait(driver, 10)

# Wait until the email field is VISIBLE in the viewport
email_field = wait.until(
    EC.visibility_of_element_located((By.ID, "username"))
)
email_field.send_keys("user@example.com")

# Wait until the submit button is CLICKABLE (Visible + Enabled + Unblocked)
submit_btn = wait.until(
    EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit']"))
)
submit_btn.click()
```

### Essential `expected_conditions` (EC) Reference

| Expected Condition | Purpose |
| :--- | :--- |
| `EC.presence_of_element_located((By, val))` | Element exists in the DOM (may not be visible on screen) |
| `EC.visibility_of_element_located((By, val))` | Element exists in DOM AND is visible (height/width > 0) |
| `EC.element_to_be_clickable((By, val))` | Element is visible AND enabled for clicking |
| `EC.text_to_be_present_in_element((By, val), text)` | Waits until element text contains expected string |
| `EC.alert_is_present()` | Waits for a JavaScript alert dialog to open |
| `EC.invisibility_of_element_located((By, val))` | Waits until a loading spinner or modal disappears |

---

## 3. ActionChains & JavaScript Execution

### Mouse & Keyboard Gestures (`ActionChains`)

`ActionChains` builds low-level user interactions like hover menus, drag-and-drop, and right-clicks.

```python
from selenium.webdriver.common.action_chains import ActionChains

actions = ActionChains(driver)

# 1. Mouse Hover (Tooltip / Dropdown menu)
menu_item = driver.find_element(By.ID, "category-menu")
actions.move_to_element(menu_item).perform()

# 2. Right-Click (Context Click)
actions.context_click(menu_item).perform()

# 3. Drag and Drop
source = driver.find_element(By.ID, "draggable-item")
target = driver.find_element(By.ID, "drop-zone")
actions.drag_and_drop(source, target).perform()
```

---

### Executing JavaScript (`driver.execute_script`)

Bypasses DOM restrictions, scrolls pages, or interacts with hidden elements.

```python
# 1. Scroll to bottom of page (Infinite Scroll)
driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")

# 2. Scroll element into view
element = driver.find_element(By.ID, "footer")
driver.execute_script("arguments[0].scrollIntoView(true);", element)

# 3. Direct JavaScript Click (Bypasses element overlapping errors)
btn = driver.find_element(By.ID, "hidden-submit")
driver.execute_script("arguments[0].click();", btn)
```

---

## 4. Session Persistence: Saving & Loading Cookies via `pickle`

Re-authenticating (scanning QR codes, solving CAPTCHAs, 2FA) on every test run is slow and unreliable. We can **serialize browser cookies** to disk using Python's built-in `pickle` module.

```
                  COOKIE SESSION PERSISTENCE FLOW
                  ───────────────────────────────

   Run 1: Login manually ──► driver.get_cookies() ──► pickle.dump() ──► cookies.pkl
                                                                             │
   Run 2: driver.get(domain) ◄── pickle.load() ◄── driver.add_cookie() ◄────┘
   (Bypasses Login Screen Instantly!)
```

### Save Session Cookies Script

```python
import pickle
from selenium import webdriver

driver = webdriver.Chrome()
driver.get("https://web.whatsapp.com")

input("Press ENTER after completing manual QR login...")

# Save authenticated cookies dictionary to binary file
with open("cookies.pkl", "wb") as f:
    pickle.dump(driver.get_cookies(), f)

print("✅ Session cookies saved successfully!")
driver.quit()
```

### Restore Session Cookies Script

```python
import pickle
from selenium import webdriver

driver = webdriver.Chrome()

# MUST visit domain first before adding cookies matching that domain!
driver.get("https://web.whatsapp.com")

# Load and inject cookies into browser session
with open("cookies.pkl", "rb") as f:
    cookies = pickle.load(f)
    for cookie in cookies:
        driver.add_cookie(cookie)

# Refresh page to apply authenticated state
driver.refresh()
print("✅ Authenticated session restored!")
```

---

## 5. Header Modification & Proxy Interception

By default, standard Selenium cannot modify custom request headers.

### Method 1: Chrome Options (User-Agent spoofing)

```python
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

options = Options()
options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
driver = webdriver.Chrome(options=options)
```

### Method 2: Network Request Interception (`selenium-wire`)

For full header injection (Authorization tokens, custom headers):

```python
from seleniumwire import webdriver  # Requires pip install selenium-wire

driver = webdriver.Chrome()

# Interceptor function to modify outgoing HTTP requests
def add_custom_headers(request):
    request.headers['Authorization'] = 'Bearer my_secret_token'
    request.headers['X-Custom-Header'] = 'AutomationBot'

driver.request_interceptor = add_custom_headers
driver.get("https://api.example.com/dashboard")
```
