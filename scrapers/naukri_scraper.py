"""
Naukri.com scraper.

"""

import json
import time
import logging
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import undetected_chromedriver as uc
from .base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class NaukriScraper(BaseScraper):
    """Scraper for https://www.naukri.com"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.driver = uc.Chrome()
        self.driver.maximize_window()

    def _extract_job(self, job_url: str) -> dict:
        """Extract data from a single Naukri job URL."""
        driver = self.driver
        driver.get(job_url)
        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.XPATH, '//h1[contains(@class, "jd-header-title")]'))
            )
        except Exception:
            logger.warning("Timeout loading job page: %s", job_url)
            return {}

        soup = BeautifulSoup(driver.page_source, "html.parser")

        try:
            script_tag = soup.find("script", type="application/ld+json").text.strip()
            data = json.loads(script_tag)
        except Exception:
            data = {}

        return {
            "source_site": "naukri.com",
            "title": data.get("title"),
            "company": data.get("hiringOrganization", {}).get("name"),
            "location": data.get("jobLocation", {}).get("address", {}).get("addressLocality"),
            "salary_start_from": data.get("baseSalary", {}).get("value", {}).get("minValue"),
            "salary_upto": data.get("baseSalary", {}).get("value", {}).get("maxValue"),
            "job_url": job_url,
        }

    def scrape(self, field_name: str, city_name: str) -> None:
        """Scrape Naukri job listings."""
        driver = self.driver
        page = 1
        while True:
            url = f"https://www.naukri.com/{field_name}-jobs-in-{city_name}-{page}"
            logger.info("Scraping Naukri page %d: %s", page, url)
            driver.get(url)
            time.sleep(3)

            soup = BeautifulSoup(driver.page_source, "html.parser")
            script_blocks = soup.find_all("script")
            data_block = None
            for script in script_blocks:
                if "itemListElement" in script.text:
                    data_block = script.text.strip()
                    break

            if not data_block:
                break

            try:
                json_data = json.loads(data_block)
                items = json_data.get("itemListElement", [])
            except Exception:
                break

            if not items:
                break

            for job in items:
                job_url = job.get("url")
                if job_url:
                    details = self._extract_job(job_url)
                    if details:
                        self.append_row(details)

            page += 1

        logger.info("Naukri scraping finished.")
        driver.quit()
