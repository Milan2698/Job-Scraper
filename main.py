"""
main.py — entrypoint for the job_scraper package.

Usage:
    python main.py workindia mumbai
    python main.py apna delhi sales
    python main.py naukri pune "python developer"
    python main.py indeed bengaluru "data analyst"
    python main.py all hyderabad developer   # runs all scrapers (site = all)

Notes:
- Put secrets (if any) in a .env file in repo root and install python-dotenv:
    pip install python-dotenv
- Example .env:
    WEBSHARE_API_KEY=your_webshare_api_key
    INDEED_EMAIL=you@example.com
"""

from typing import Optional
import logging
import os
import sys

import click
from dotenv import load_dotenv

from scrapers.workindia_scraper import WorkindiaScraper
from scrapers.apna_scraper import ApnaScraper
from scrapers.naukri_scraper import NaukriScraper
from scrapers.indeed_scraper import IndeedScraper

# Load environment variables from .env (if present)
load_dotenv()

# Configure root logger
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=LOG_LEVEL,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


SCRAPERS = {
    "workindia": WorkindiaScraper,
    "apna": ApnaScraper,
    "naukri": NaukriScraper,
    "indeed": IndeedScraper,
    "all": None,
}


def _create_scraper(name: str, out_file: Optional[str] = None):
    """Factory to create scraper instance. Pass out_file if you want custom CSV."""
    cls = SCRAPERS.get(name)
    if cls is None:
        return None
    kwargs = {}
    if out_file:
        kwargs["out_file"] = out_file
    return cls(**kwargs)


@click.command()
@click.argument(
    "site",
    type=click.Choice(["workindia", "apna", "naukri", "indeed", "all"], case_sensitive=False),
)
@click.argument("city", type=str)
@click.argument("field_name", required=False, default="")
@click.option("--out", "out_file", default="jobs.csv", help="CSV file to append results to.")
def cli(site: str, city: str, field_name: str, out_file: str) -> None:
    """
    Run scrapers.

    SITE: which scraper to run (workindia | apna | naukri | indeed | all)
    CITY: city slug/name used by the site (e.g. mumbai, delhi)
    FIELD_NAME: optional job keyword (e.g. sales, python-developer)
    """
    site = site.lower()
    field_name = field_name or ""
    logger.info("Starting scraper. site=%s city=%s field=%s out=%s", site, city, field_name, out_file)

    try:
        if site == "all":
            # Run scrapers sequentially
            for key in ("workindia", "apna", "naukri", "indeed"):
                try:
                    logger.info("Launching %s scraper...", key)
                    scraper = _create_scraper(key, out_file=out_file)
                    if scraper is None:
                        logger.warning("No scraper available for %s", key)
                        continue
                    scraper.scrape(field_name, city)
                except KeyboardInterrupt:
                    logger.warning("Interrupted during %s; stopping.", key)
                    return
                except Exception:
                    logger.exception("Error running %s scraper — continuing to next.", key)
            logger.info("All scrapers finished.")
        else:
            scraper = _create_scraper(site, out_file=out_file)
            if scraper is None:
                logger.error("Unknown scraper: %s", site)
                return
            scraper.scrape(field_name, city)
            logger.info("%s scraper finished.", site)

    except KeyboardInterrupt:
        logger.warning("User aborted (KeyboardInterrupt). Exiting.")
    except Exception:
        logger.exception("Unexpected error while running scrapers.")


if __name__ == "__main__":
    cli()
