"""
Base scraper utilities.

Provides:
- BaseScraper: common dataframe schema, saving, and helpers.
"""

from pathlib import Path
import pandas as pd
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)


class BaseScraper:
    """
    Base class for job scrapers.

    Attributes:
        out_file (Path): Path to CSV file where results are stored.
        df (pd.DataFrame): In-memory buffer of recently-scraped rows.
    """

    COLUMNS: List[str] = [
        "source_site",
        "title",
        "salary_start_from",
        "salary_upto",
        "location",
        "company",
        "job_info",
        "job_type",
        "experience_require",
        "languages",
        "employment_type",
        "qualification",
        "posted_time",
        "job_start_timing",
        "job_end_timing",
        "Skills",
        "tag",
        "job_address",
        "job_url",
        "industry_type",
        "shift_and_schedule",
        "mobile_number",
        "email_id",
    ]

    def __init__(self, out_file: str = "jobs.csv") -> None:
        """
        Initialize BaseScraper.

        Args:
            out_file: CSV filename to append results to.
        """
        self.out_file = Path(out_file)
        self.df = pd.DataFrame(columns=self.COLUMNS)
        # Ensure file exists with header (if not present)
        if not self.out_file.exists():
            logger.info("Creating output CSV: %s", str(self.out_file))
            self._write_header()

    def _write_header(self) -> None:
        """Create CSV with header only."""
        pd.DataFrame(columns=self.COLUMNS).to_csv(self.out_file, index=False, encoding="utf-8-sig")

    def append_row(self, row: Dict[str, Any], save: bool = True) -> None:
        """
        Append a single row (dict) to internal DataFrame and optionally save to disk.

        Args:
            row: Mapping column->value. Missing columns are filled with empty strings.
            save: Whether to immediately append to CSV file.
        """
        # Normalize row to DataFrame (each value should be scalar or list -> convert to str)
        normalized = {col: row.get(col, "") for col in self.COLUMNS}
        self.df = pd.concat([self.df, pd.DataFrame([normalized])], ignore_index=True)

        if save:
            self.save_to_csv()

    def save_to_csv(self) -> None:
        """
        Append the in-memory buffer to the CSV and clear it.

        This avoids re-writing the whole CSV and ensures incremental saves (safe for long runs).
        """
        if self.df.empty:
            logger.debug("No new rows to save.")
            return

        # Append to CSV without header
        try:
            self.df.to_csv(self.out_file, mode="a", header=False, index=False, encoding="utf-8-sig")
            logger.info("Saved %d rows to %s", len(self.df), str(self.out_file))
            # Clear buffer
            self.df = pd.DataFrame(columns=self.COLUMNS)
        except Exception as exc:
            logger.exception("Failed to save to CSV: %s", exc)

    def scrape(self, field_name: str, city_name: str) -> None:
        """
        Abstract scrape method — must be implemented by subclasses.

        Args:
            field_name: job/role keyword (e.g. "sales", "python-developer")
            city_name: city (e.g. "mumbai")
        """
        raise NotImplementedError("Subclasses must implement scrape()")
