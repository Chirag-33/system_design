# 🌐 Selenium Production: Bot Design, Anti-Detection & Headless CI/CD

This guide covers production bot design patterns, headless execution in CI/CD environments (Jenkins/Docker), stealth anti-detection, exception handling strategies, and structured practical automation scripts.

---

## 🗺️ What This Guide Covers

```
    Production Bot Architecture & CI/CD
    ─────────────────────────────────────────────────────────────────────────────────
     1. Headless Engine         →  Chrome Options, Headless mode, Memory flags
     2. Anti-Detection Stealth  →  Bypassing navigator.webdriver bot detection flags
     3. Exception Architecture  →  Handling NoSuchElement, Timeout, StaleElement
     4. Refactored Automation   →  Production WhatsApp / CSV scheduled bot design
     5. Headless Docker Runner  →  Running Selenium inside Docker in Jenkins CI
    ─────────────────────────────────────────────────────────────────────────────────
```

---

## 1. Production Chrome Options & Stealth Setup

To run Selenium reliably on servers (without a GUI display), configure Chrome Options in headless mode with anti-detection flags.

```python
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def create_stealth_driver(headless=True):
    options = Options()

    if headless:
        options.add_argument("--headless=new")  # Modern Chrome headless mode
    
    # Required for running inside Docker / Linux servers
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")

    # Anti-Detection Flags (Disables automation bar & navigator.webdriver flag)
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    driver = webdriver.Chrome(options=options)

    # Spoof navigator.webdriver property via CDP (Chrome DevTools Protocol)
    driver.execute_cdp_cmd(
        "Page.addScriptToEvaluateOnNewDocument",
        {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"}
    )
    return driver
```

---

## 2. Production Exception Handling Strategy

```python
from selenium.common.exceptions import (
    NoSuchElementException,
    TimeoutException,
    StaleElementReferenceException,
    ElementClickInterceptedException
)

def safe_click(driver, by_locator, timeout=10):
    """Retries click if element is momentarily stale or intercepted."""
    wait = WebDriverWait(driver, timeout)
    for attempt in range(3):
        try:
            element = wait.until(EC.element_to_be_clickable(by_locator))
            element.click()
            return True
        except StaleElementReferenceException:
            print(f"Retrying stale element click (Attempt {attempt + 1})...")
            time.sleep(1)
        except ElementClickInterceptedException:
            # Fallback to JavaScript click if overlapping UI blocks click
            element = wait.until(EC.presence_of_element_located(by_locator))
            driver.execute_script("arguments[0].click();", element)
            return True
        except TimeoutException:
            print(f"Element {by_locator} not found within {timeout}s.")
            return False
    return False
```

---

## 3. Practical Production Bot Pattern (Refactored WhatsApp Automated Dispatcher)

```python
import csv
import time
import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

class WhatsAppDispatcher:
    def __init__(self, csv_file="contact.csv"):
        self.csv_file = csv_file
        self.driver = None

    def start_session(self):
        options = webdriver.ChromeOptions()
        options.add_argument("--start-maximized")
        self.driver = webdriver.Chrome(options=options)
        self.driver.get("https://web.whatsapp.com")
        print("⚡ Please scan QR Code on browser...")
        
        # Wait until chat list loads (indicating login success)
        WebDriverWait(self.driver, 60).until(
            EC.presence_of_element_located((By.XPATH, '//div[@id="side"]'))
        )
        print("✅ Authenticated successfully!")

    def dispatch_messages(self):
        with open(self.csv_file, mode='r', encoding='utf-8') as f:
            reader = csv.reader(f)
            for row in reader:
                if len(row) < 2:
                    continue
                phone, message = row[0].strip(), row[1].strip()
                self._send_single_message(phone, message)

    def _send_single_message(self, phone, message):
        url = f"https://web.whatsapp.com/send?phone={phone}&text={message}"
        self.driver.get(url)
        
        try:
            # Check for invalid number popup
            invalid_popup = WebDriverWait(self.driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, '//div[text()="OK"]'))
            )
            print(f"⚠️ Invalid phone number: {phone}")
            invalid_popup.click()
            return
        except Exception:
            pass  # Number is valid

        try:
            # Wait for send button and click
            send_btn = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, '//button[@aria-label="Send"]'))
            )
            send_btn.click()
            print(f"✉️ Message sent successfully to {phone}")
            time.sleep(2)
        except Exception as e:
            print(f"❌ Failed sending to {phone}: {e}")

    def close(self):
        if self.driver:
            self.driver.quit()

if __name__ == "__main__":
    bot = WhatsAppDispatcher("contact.csv")
    try:
        bot.start_session()
        bot.dispatch_messages()
    finally:
        bot.close()
```

---

## 4. Running Headless Selenium inside Docker in CI/CD

To execute Selenium tests in Jenkins/GitHub Actions pipelines:

```dockerfile
FROM python:3.11-slim

# Install Chrome browser & dependencies
RUN apt-get update && apt-get install -y \
    wget \
    gnupg \
    unzip \
    curl \
    google-chrome-stable \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Run pytest headless test suite
CMD ["pytest", "--headless"]
```
