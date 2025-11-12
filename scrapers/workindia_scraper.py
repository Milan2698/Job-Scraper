"""
WorkIndia scraper implementation.
"""

from typing import Optional
import logging
import requests
from bs4 import BeautifulSoup
from .base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class WorkindiaScraper(BaseScraper):
    """
    Scraper for https://www.workindia.in
    """

    BASE = "https://www.workindia.in"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (X11; Ubuntu; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0 Safari/537.36"
            }
        )

    def _get_soup(self, url: str) -> Optional[BeautifulSoup]:
        """Fetch URL and return BeautifulSoup or None on error."""
        try:
            resp = self.session.get(url, timeout=15)
            resp.raise_for_status()
            return BeautifulSoup(resp.text, "html.parser")
        except Exception:
            logger.exception("Failed to fetch %s", url)
            return None

    def _extract_job_details(self, job_url: str) -> dict:
        """Extract structured job data from an individual job page."""
        logger.debug("Extracting job details from %s", job_url)
        soup = self._get_soup(job_url)
        if not soup:
            return {}

        # Use safe lookups with fallbacks
        def text_or_none(el):
            return el.text.strip() if el else None

        title = text_or_none(soup.find("h1"))
        company = text_or_none(soup.find("div", class_="JobDetail CompanyDetail text-secondary"))
        try:
            salary_div = soup.find("div", class_="f14 f-bold")
            if salary_div and " - " in salary_div.text:
                s_from, s_to = [s.strip() for s in salary_div.text.split(" - ", 1)]
            else:
                s_from, s_to = None, None
        except Exception:
            s_from, s_to = None, None

        location = text_or_none(soup.find("div", class_="JobDetail LocationDetail text-secondary"))
        job_type = text_or_none(soup.find("div", class_="JobDetail JobTypeDetail text-secondary"))
        experience = text_or_none(soup.find("div", class_="JobDetail ExperienceDetail text-secondary"))
        qualification = text_or_none(soup.find("div", class_="JobDetail QualificationDetail text-secondary"))
        posted_time = None
        try:
            posted_time = text_or_none(soup.find("div", class_="JobDetail JobPostedOnDetail text-secondary"))
            if posted_time and ":" in posted_time:
                posted_time = posted_time.split(": ", 1)[-1]
        except Exception:
            pass

        # Job description (attempt to grab JSON-LD description if present)
        job_info = None
        try:
            script_tag = soup.find("script", type="application/ld+json")
            if script_tag:
                import json

                payload = json.loads(script_tag.string)
                if isinstance(payload, dict):
                    job_info = payload.get("description")
        except Exception:
            logger.debug("No json-ld description available")

        # Fallback to visible content
        if not job_info:
            desc_block = soup.find("section", class_="JobDetailContainer")
            if desc_block:
                job_info = desc_block.get_text(separator="\n").strip()

        data = {
            "source_site": "workindia.com",
            "title": title,
            "salary_start_from": s_from,
            "salary_upto": s_to,
            "location": location,
            "company": company,
            "job_info": job_info,
            "job_type": job_type,
            "experience_require": experience,
            "qualification": qualification,
            "posted_time": posted_time,
            "job_url": job_url,
        }
        return data

    def scrape(self, field_name: str, city_name: str) -> None:
        """
        Main scraping entry for WorkIndia.

        Args:
            field_name: (Optional) not used here but kept for compatibility.
            city_name: city slug used in the WorkIndia URL, e.g. 'mumbai'
        """
        logger.info("Starting WorkIndia scraper for city=%s", city_name)
        index_url = f"{self.BASE}/jobs-in-{city_name}"
        soup = self._get_soup(index_url)
        if not soup:
            logger.error("Could not load index page: %s", index_url)
            return

        # Find category links (FilterSectionCollapsed)
        try:
            filter_div = soup.find("div", class_="FilterSectionCollapsed")
            links = []
            if filter_div:
                for a in filter_div.find_all("a", href=True):
                    href = a["href"]
                    # if it's a relative link, make absolute
                    if href.startswith("/"):
                        href = self.BASE + href
                    links.append(href)
            # Fallback to main page if no categories found
            if not links:
                links = [index_url]
        except Exception:
            logger.exception("Failed to gather industry links; defaulting to index page")
            links = [index_url]

        # Iterate category pages
        for category_url in links:
            page_num = 1
            while True:
                page_url = f"{category_url}?pg={page_num}"
                logger.info("Fetching listing page: %s", page_url)
                page_soup = self._get_soup(page_url)
                if not page_soup:
                    break

                job_items = page_soup.find_all("div", class_="JobItemV2")
                if not job_items:
                    logger.info("No more job items on page %s", page_url)
                    break

                # Collect job links from page
                job_links = []
                for item in job_items:
                    a_tag = item.find("a", href=True)
                    if a_tag:
                        href = a_tag["href"]
                        if href.startswith("/"):
                            href = self.BASE + href
                        job_links.append(href)

                # Visit each job link
                for job_link in job_links:
                    try:
                        details = self._extract_job_details(job_link)
                        if details:
                            # append and save immediately for safety
                            self.append_row(details, save=True)
                    except Exception:
                        logger.exception("Failed to extract or save job: %s", job_link)
                        continue

                page_num += 1

        logger.info("WorkIndia scraping completed.")
