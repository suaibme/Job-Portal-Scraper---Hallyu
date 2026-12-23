import gspread 
import requests 
from bs4 import BeautifulSoup
from urllib.parse import urljoin 
from playwright.sync_api import sync_playwright  

SITES = [
    {
      "company": "HYBE India",
      "method": "static",
      "url": "https://careers.hybecorp.com/en/india?subsidiaries=HYBE+INDIA",
      "selector": "a[href*='/o/']",
    },
    {
      "company": "CJ ENM America",
      "method": "playwright", 
      "url": "https://workforcenow.adp.com/mascsr/default/mdf/recruitment/recruitment.html?cid=c92809f0-fedc-41b0-b713-e25e50187422&ccId=19000101_000001&lang=en_US",
      "selector": "sdf-link[id^='lblTitle_']",
    },
]

def scrape_static(site): 
  headers = {"user-Agent": "Mozilla/5.0"}
  response = requests.get(site["url"], headers=headers) 
  response.raise_for_status()
  soup = BeautifulSoup(response.text, "html.parser")

  jobs = []
  job_links = soup.select(site["selector"])

  for job_card in job_links[:3]:
      title = job_card.get_text(strip=True)

      if title:
          jobs.append({
              "company": site["company"],
              "title": title,
              "link": urljoin(site["url"], job_card["href"]),
          })
  return jobs



def scrape_playwright(site):

    jobs = []

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        # Open the careers page
        page.goto(
            site["url"],
            wait_until="domcontentloaded",
            timeout=60000
        )

        # Wait for job listings
        page.wait_for_selector(
            site["selector"],
            timeout=60000
        )

        # Count the available jobs
        job_count = page.locator(site["selector"]).count()

        print(f"Found {job_count} jobs at {site['company']}")

        # Loop through each job
        for i in range(job_count):

            # Reload the main careers page
            page.goto(
                site["url"],
                wait_until="domcontentloaded",
                timeout=60000
            )

            page.wait_for_selector(
                site["selector"],
                timeout=60000
            )

            # Select the current job
            job_element = page.locator(site["selector"]).nth(i)

            # Extract the job title
            title = job_element.inner_text().strip()

            # Click the job title
            job_element.click()

            # Wait for the URL to contain a jobId
            page.wait_for_function(
                "() => new URL(window.location.href).searchParams.has('jobId')",
                timeout=15000
            )

            # Capture the job description URL
            job_link = page.url

            # Store the job information
            jobs.append({
                "company": site["company"],
                "title": title,
                "link": job_link,
            })

            print("Scraped:", title)
            print("Job link:", job_link)

        browser.close()

    return jobs


gc = gspread.service_account(filename="credentials.json")
sheet = gc.open("Hallyu Latest Jobs").sheet1
existing_links = sheet.col_values(3)


for site in SITES:
   if site["method"] == "static":
      found_jobs = scrape_static(site)
   elif site["method"] == "playwright":
      found_jobs = scrape_playwright(site)

   for job in found_jobs:
      if job["link"] not in existing_links:
          sheet.append_row([
                job["company"],
                job["title"],
                job["link"]
            ])
          existing_links.append(job["link"])
          print("Added to sheet:", job["title"])
      else:
          print("Already in sheet (skipped):", job["title"])
