import gspread 
import requests 
from bs4 import BeautifulSoup
from urllib.parse import urljoin 

# Connect to your Google sheet 
gc = gspread.service_account(filename="credentials.json") 
sheet = gc.open("Hallyu Latest Jobs").sheet1 

# 2. Fetch and parse the webpage
url = "https://careers.hybecorp.com/en/india?subsidiaries=HYBE+INDIA"
headers = {"User-Agent": "Mozilla/5.0"} 
response = requests.get(url, headers=headers) 
response.raise_for_status() # Raise an error if the site blocks my requests

soup = BeautifulSoup(response.text, "html.parser")

#find only the <a> tags where the href attribute contains "/o/"
job_links = soup.find_all("a", href=lambda href: href and "/o/" in href) 

existing_links = sheet.col_values(2)

for job_card in job_links[:3]:
  title_tag = job_card.find("span")
  if title_tag:
    job_title = title_tag.get_text(strip=True)
    full_link = urljoin(url, job_card["href"])

    if full_link not in existing_links:
      sheet.append_row([job_title, full_link])
      print("Added to sheet:", job_title)
    else:
      print("Already in sheet (skipped):", job_title) 
