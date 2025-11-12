# Job Scraper (WorkIndia, Apna, Naukri, Indeed)

This Python tool scrapes job listings from popular Indian job sites and saves them to a single CSV file (jobs.csv).
It supports WorkIndia, Apna, Naukri, and Indeed, using Selenium, BeautifulSoup, and optional WebShare proxies.

## Setup

### 1. Clone the repo  
   ```bash
   git clone https://github.com/yourusername/job_scraper.git
   cd job_scraper
   ```
### 2. Create venv
`python -m venv venv`

### 3. Activate env
- On Linux/macOS:
`source venv/bin/activate`

- On Windows
`.\venv\Scripts\activate`

### 4. Install dependencies
`pip install -r requirements.txt`

### 5. Add your WebShare API key
Edit your .env file (or create one based on .env.example):
`WEBSHARE_API_KEY=your_webshare_api_key_here`

## Usage
Run the scraper from the terminal:
`python main.py [site] [city] [field_name]`

Examples:
`python main.py workindia mumbai sales`
`python main.py apna delhi data-entry`
`python main.py naukri pune python-developer`
`python main.py indeed bangalore software-engineer`

To scrape all sites:
`python main.py all hyderabad accountant`

Note: For Apna and Indeed, log in manually when prompted, then press ENTER to continue.

## Output
All results are saved in jobs.csv with details like:

- Job title
- Salary range
- Company
- Location
- Experience, skills, qualification
- Contact info (if available)
- Job URL

### Notes
- Requires manual login for Apna & Indeed.
- Automatically handles pagination & avoids overwriting data.
- Use proxies or VPN for large-scale scraping.

# ⚠️ Disclaimer
For educational purposes only.
Respect each website’s Terms of Service and avoid excessive scraping. 