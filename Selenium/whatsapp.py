import schedule
import time
import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import csv

def send_whatsapp_message():
    print(f"Starting WhatsApp sending at {datetime.datetime.now().strftime('%H:%M:%S')}")
    
    driver = webdriver.Chrome()
    driver.get("https://web.whatsapp.com/")
    print("Scan QR code and press Enter...")
    input()

    try:
        continue_button = WebDriverWait(driver, 20).until(
            EC.element_to_be_clickable((By.XPATH, '//div[contains(text(), "Continue")]'))
        )
        time.sleep(0.5)
        continue_button.click()
        print("Clicked 'Continue' button.")
    except Exception as e:
        print("No 'Continue' popup appeared or error occurred:", e)

    with open('contact.csv', newline='', encoding='utf-8') as csvfile:
        reader = csv.reader(csvfile)
        for row in reader:
            phone = row[0].strip()
            msg = row[1].strip()
            url = f'https://web.whatsapp.com/send?phone={phone}&text={msg}'
            driver.get(url)
            time.sleep(10)

            try:
                ok_button = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, '//div[text()="OK"]'))
                )
                print(f"Invalid number for {phone}. Skipping.")
                ok_button.click()
                time.sleep(2)
                continue
            except:
                pass

            try:
                send_button = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, '//button[@aria-label="Send"]'))
                )
                send_button.click()
                print(f'Message sent to: {phone}')
                time.sleep(2)
            except Exception as e:
                print(f'Failed to send message to {phone}: {e}')
    
    driver.quit()
    print(f"Finished sending messages at {datetime.datetime.now().strftime('%H:%M:%S')}")

# -- Set the time you want to run the task here (24-hour format "HH:MM") --
scheduled_time = "19:10"  # Change this to your desired time

schedule.every().day.at(scheduled_time).do(send_whatsapp_message)

print(f"Scheduler started, will run at {scheduled_time} every day.")

while True:
    schedule.run_pending()
    # print current time to confirm script is running
    print("Checking schedule at:", datetime.datetime.now().strftime("%H:%M:%S"))
    time.sleep(1)
