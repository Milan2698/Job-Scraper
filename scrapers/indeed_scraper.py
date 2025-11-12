"""
Indeed.com scraper.

Manual login required.
"""

import time
import re
import logging
import random
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import undetected_chromedriver as uc
from .base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class IndeedScraper(BaseScraper):
    """Scraper for https://in.indeed.com"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.driver = uc.Chrome()
        self.driver.maximize_window()

    def _manual_login(self):
        """Ask user to log in manually."""
        logger.info("Open Indeed login and perform manual login...")
        self.driver.get("https://secure.indeed.com/auth")
        input("Press ENTER after login manually...")

    def scrape(self, field_name: str, city_name: str) -> None:
        """Scrape Indeed job listings."""
        self._manual_login()
        driver = self.driver

        base_url = f"https://in.indeed.com/jobs?q={field_name}&l={city_name}"
        driver.get(base_url)
        time.sleep(random.uniform(3, 6))

        while True:
            soup = BeautifulSoup(driver.page_source, "html.parser")
            job_cards = soup.find_all("a", attrs={"data-jk": True})

            if not job_cards:
                logger.info("No job cards found — possibly end of listings.")
                break

            for card in job_cards:
                job_jk = card["data-jk"]
                job_url = f"https://in.indeed.com/viewjob?jk={job_jk}"
                logger.info("Scraping job: %s", job_url)

                try:
                    driver.get(job_url)
                    WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.ID, "jobDescriptionText"))
                    )

                    soup_job = BeautifulSoup(driver.page_source, "html.parser")

                    title = soup_job.find("h1")
                    company = soup_job.find("div", {"data-testid": "companyInfo"})
                    desc = soup_job.find("div", id="jobDescriptionText")

                    data = dict(
                        source_site="indeed.com",
                        title=title.text.strip() if title else None,
                        company=company.text.strip() if company else None,
                        job_info=desc.text.strip() if desc else None,
                        job_url=job_url,
                    )

                    # extract optional contact info
                    desc_text = data.get("job_info", "")
                    if desc_text:
                        mobile_match = re.search(r"\b[6789]\d{9}\b", desc_text)
                        email_match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", desc_text)
                        data["mobile_number"] = mobile_match.group() if mobile_match else None
                        data["email_id"] = email_match.group() if email_match else None

                    self.append_row(data)

                except Exception:
                    logger.exception("Failed to scrape Indeed job: %s", job_url)
                    continue

            # move to next page if available
            try:
                next_btn = driver.find_element(By.CSS_SELECTOR, 'a[data-testid="pagination-page-next"]')
                if next_btn:
                    next_url = next_btn.get_attribute("href")
                    if not next_url:
                        break
                    driver.get(next_url)
                    time.sleep(random.uniform(3, 6))
                else:
                    break
            except Exception:
                logger.info("No next page found, ending.")
                break

        logger.info("Indeed scraping finished.")
        driver.quit()
