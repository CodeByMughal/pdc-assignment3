"""
Selenium test cases for the Notes web application.

They run inside a Docker container on the same Docker network as the app,
so the app is reached by its container name: http://webapp:5000
Results are written as JUnit XML to reports/report.xml (see Dockerfile CMD).
"""
import os
import time

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

APP_URL = os.environ.get("APP_URL", "http://webapp:5000")


@pytest.fixture
def driver():
    """Start a headless Chromium browser for each test, close it afterwards."""
    options = Options()
    options.binary_location = "/usr/bin/chromium"
    options.add_argument("--headless=new")        # no screen inside a container
    options.add_argument("--no-sandbox")          # required when running in Docker
    options.add_argument("--disable-dev-shm-usage")  # avoid /dev/shm memory crashes
    options.add_argument("--window-size=1280,800")
    service = Service("/usr/bin/chromedriver")
    drv = webdriver.Chrome(service=service, options=options)
    yield drv
    drv.quit()


def test_homepage_loads(driver):
    """Test 1: the home page opens and shows the correct title and heading."""
    driver.get(APP_URL)
    assert driver.title == "Wrong Title"
    heading = driver.find_element(By.ID, "heading").text
    assert heading == "Notes App"


def test_add_note_is_saved(driver):
    """Test 2: adding a note stores it in MySQL and shows it in the list."""
    note_text = f"Selenium note {int(time.time())}"  # unique text every run

    driver.get(APP_URL)
    driver.find_element(By.ID, "note-input").send_keys(note_text)
    driver.find_element(By.ID, "add-btn").click()

    # Wait until the page reloads and the new note appears
    WebDriverWait(driver, 10).until(
        EC.text_to_be_present_in_element((By.ID, "notes-list"), note_text)
    )
    notes = [li.text for li in driver.find_elements(By.CLASS_NAME, "note-item")]
    assert note_text in notes


def test_empty_note_not_added(driver):
    """Test 3: submitting an empty note does not add anything."""
    driver.get(APP_URL)
    before = len(driver.find_elements(By.CLASS_NAME, "note-item"))

    # Remove the HTML 'required' check so the empty form is actually submitted
    box = driver.find_element(By.ID, "note-input")
    driver.execute_script("arguments[0].removeAttribute('required')", box)
    driver.find_element(By.ID, "add-btn").click()

    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "notes-list"))
    )
    after = len(driver.find_elements(By.CLASS_NAME, "note-item"))
    assert after == before
