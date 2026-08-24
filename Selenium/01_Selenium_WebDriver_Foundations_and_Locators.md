# 🌐 Selenium Core: Architecture, Driver Control & Locators Strategy

This guide covers the internal mechanics of **Selenium WebDriver**, browser window management, frame/alert switching, locator strategy trade-offs, and best practices for writing non-fragile selectors.

---

## 🗺️ What This Guide Covers

```
    Selenium Architecture & Locators
    ─────────────────────────────────────────────────────────────────────────────────
     1. Architecture            →  W3C WebDriver Protocol, Browser Drivers, Client API
     2. Driver Control          →  Navigation, Window sizing, Tabs, Frames, Alerts
     3. Locators Strategy       →  ID, Name, Class Name, CSS Selectors & XPath
     4. Selector Fragility      →  Static IDs vs Auto-generated classes vs Robust XPaths
    ─────────────────────────────────────────────────────────────────────────────────
```

---

## 1. Selenium WebDriver Architecture

Selenium uses the **W3C WebDriver Protocol** to send HTTP requests directly to browser-specific drivers (`chromedriver`, `geckodriver`), which control native browser instances.

```
       ┌─────────────────────────────────────────────────────────────┐
       │                 SELENIUM W3C ARCHITECTURE                   │
       └─────────────────────────────────────────────────────────────┘

    Python Script (selenium.webdriver)
               │
               │ HTTP REST Requests (W3C Standard Commands)
               ▼
    Browser Driver (chromedriver / geckodriver)
               │
               │ Native Browser Automation API
               ▼
    Browser Instance (Chrome / Firefox / Edge)
```

---

## 2. Core `driver` Control Methods

```python
from selenium import webdriver

# Initialize Chrome driver instance
driver = webdriver.Chrome()
```

### Browser Navigation & Window Sizing

| Method | Purpose |
| :--- | :--- |
| `driver.get("https://example.com")` | Navigate to specified URL |
| `driver.refresh()` | Reload current page |
| `driver.back()` / `driver.forward()` | Navigate back/forward in history |
| `driver.maximize_window()` / `minimize_window()` | Adjust browser window state |
| `driver.set_window_size(1920, 1080)` | Enforce standard desktop resolution |
| `driver.current_url` / `driver.title` | Inspect page URL and title |

---

### Window & Tab Management (`switch_to`)

Selenium tracks open windows/tabs using unique **Window Handles** (hashes).

```python
# Store current tab handle
main_window = driver.current_window_handle

# Get list of all open window handles
all_windows = driver.window_handles  # ['handle_1', 'handle_2']

# Switch driver focus to second tab
driver.switch_to.window(all_windows[1])

# Close current active tab
driver.close()

# Return focus back to main window
driver.switch_to.window(main_window)
```

---

### Frame & Alert Switching

```python
# 1. Switch to an iframe (by ID, index, or WebElement)
driver.switch_to.frame("login_iframe")
# Interact with elements inside iframe...

# Return to main page document root
driver.switch_to.default_content()

# 2. Interact with JavaScript Dialogs (Alert / Confirm / Prompt)
alert = driver.switch_to.alert
print("Alert text:", alert.text)
alert.accept()   # Click OK
# alert.dismiss() # Click Cancel
```

---

## 3. Locators Strategy & Fragility Analysis

Selecting elements reliably is the single most critical aspect of browser automation.

```
                          LOCATOR SPEED & STABILITY RANKING
                          ─────────────────────────────────

   Fastest & Safest                          Slowest & Most Fragile
   ────────────────                          ──────────────────────
   By.ID  ──►  By.CSS_SELECTOR  ──►  By.NAME  ──►  By.XPATH (Absolute)
```

### Locator Types Comparison

| Locator Method | Syntax Example | Best Use Case | Fragility Rating |
| :--- | :--- | :--- | :--- |
| **`By.ID`** | `driver.find_element(By.ID, "login-btn")` | Unique static element IDs | 🟢 Very Low (Best) |
| **`By.CSS_SELECTOR`** | `driver.find_element(By.CSS_SELECTOR, "form.login > input[name='user']")` | Complex DOM structures, classes, attributes | 🟢 Low |
| **`By.XPATH`** | `driver.find_element(By.XPATH, "//button[contains(text(), 'Submit')]")` | Text-based matching, parent/sibling traversal | 🟡 Medium |
| **`By.NAME`** | `driver.find_element(By.NAME, "username")` | Form input fields | 🟢 Low |
| **`By.CLASS_NAME`** | `driver.find_element(By.CLASS_NAME, "btn-primary")` | Styling classes (Caution: often non-unique) | 🔴 High |
| **`By.LINK_TEXT`** | `driver.find_element(By.LINK_TEXT, "Click Here")` | Anchor `<a>` tags with exact text | 🔴 High |

---

## 4. Avoiding Brittle Locators

Modern frontend frameworks (React, Vue, Tailwind) generate dynamic class names (e.g., `<button class="css-1x4v8q2">`). **Never use auto-generated dynamic class names in automated scripts.**

```python
# ❌ BRITTLE: Hardcoded absolute XPath (Breaks if page layout changes slightly)
element = driver.find_element(By.XPATH, "/html/body/div[1]/div[2]/div[3]/form/button")

# ❌ BRITTLE: Auto-generated framework class name
element = driver.find_element(By.CLASS_NAME, "css-1x4v8q2")

# ✅ ROBUST: Relative XPath searching by stable data attribute or visible text
element = driver.find_element(By.XPATH, "//button[@data-testid='submit-button']")
element = driver.find_element(By.XPATH, "//button[contains(text(), 'Log In')]")

# ✅ ROBUST: Clean CSS Selector matching specific input attributes
element = driver.find_element(By.CSS_SELECTOR, "input[type='email'][name='user_email']")
```
