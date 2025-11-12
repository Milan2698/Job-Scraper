"""
Apna.co job scraper.

Requires manual login (OTP based).
"""

import time
import logging
import random
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import undetected_chromedriver as uc
from bs4 import BeautifulSoup
from .base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class ApnaScraper(BaseScraper):
    """Scraper for https://apna.co/"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.driver = uc.Chrome()
        self.driver.maximize_window()

    def _manual_login(self):
        """Ask user to log in manually via OTP."""
        logger.info("Please log in manually to Apna.co...")
        self.driver.get("https://apna.co/login")
        input("After successful login, press ENTER to continue...")

    def scrape(self, field_name: str, city_name: str) -> None:
        """Scrape jobs from Apna.co."""
        self._manual_login()
        driver = self.driver

        driver.find_element(By.XPATH, '//*[@id="navbar"]/div/div/div[2]/p').click()
        time.sleep(1)

        # Search job field
        job_input = driver.find_element(
            By.XPATH, '//*[@id="__next"]/div/main/div[1]/div/div/div/div[1]/div/input'
        )
        job_input.send_keys(field_name)
        time.sleep(1)

        # Search city
        city_input = driver.find_element(
            By.XPATH, '//*[@id="__next"]/div/main/div[1]/div/div/div/div[2]/div/input'
        )
        city_input.click()
        city_input.send_keys(Keys.CONTROL + "a")
        city_input.send_keys(Keys.DELETE)
        city_input.send_keys(city_name)
        time.sleep(2)
        city_input.send_keys(Keys.ARROW_DOWN)
        city_input.send_keys(Keys.ENTER)

        driver.find_element(By.XPATH, '//*[@id="__next"]/div/main/div[1]/div/div/button').click()
        time.sleep(3)

        soup = BeautifulSoup(driver.page_source, "html.parser")
        try:
            pages = int(soup.find("ul").find_all("li")[-2].text)
        except Exception:
            pages = 1

        for page in range(pages):
            logger.info(f"Scraping page {page + 1} / {pages}")
            html = driver.page_source
            soup_page = BeautifulSoup(html, "html.parser")
            job_cards = driver.find_elements(By.XPATH, '//div[@data-testid="job-card"]')

            for i in range(len(job_cards)):
                try:
                    job_card = job_cards[i]
                    driver.execute_script("arguments[0].scrollIntoView();", job_card)
                    job_card.click()
                    time.sleep(2)

                    all_tabs = driver.window_handles
                    driver.switch_to.window(all_tabs[-1])
                    job_url = driver.current_url

                    job_soup = BeautifulSoup(driver.page_source, "html.parser")
                    title = (
                        job_soup.find("p", class_="m-0 text-xl font-bold text-[#190A28]").text
                        if job_soup.find("p", class_="m-0 text-xl font-bold text-[#190A28]")
                        else None
                    )
                    company = (
                        job_soup.find("p", class_="m-0 text-sm text-[#8C8594] md:text-md").text
                        if job_soup.find("p", class_="m-0 text-sm text-[#8C8594] md:text-md")
                        else None
                    )
                    location = (
                        job_soup.find_all("div", class_="flex items-center gap-[8px]")[0].text
                        if job_soup.find_all("div", class_="flex items-center gap-[8px]")
                        else None
                    )

                    di = dict(
                        source_site="apna.co",
                        title=title,
                        company=company,
                        location=location,
                        job_url=job_url,
                    )

                    self.append_row(di)
                    driver.close()
                    driver.switch_to.window(all_tabs[0])

                except Exception:
                    logger.exception("Failed to extract a job card.")
                    continue

            # Move to next page if available
            try:
                next_btn = driver.find_element(By.XPATH, "//button[text()='Next']")
                if next_btn.is_enabled():
                    time.sleep(random.randint(2, 5))
                    next_btn.click()
                else:
                    break
            except Exception:
                break

        logger.info("Apna scraping complete.")
        driver.quit()
