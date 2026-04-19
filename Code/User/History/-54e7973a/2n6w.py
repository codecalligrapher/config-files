import csv
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By

# Set up a controllable Chrome instance
driver = webdriver.Chrome(service=Service())

# Open the target page in the browser
driver.get(
    "https://de.indeed.com/jobs?q=Data+Scientist&l=&from=searchOnHP&vjk=b01ed8e90635e93d"
    # "https://www.indeed.com/jobs?q=data+scientist&l=Germany%2C+NY&from=searchOnHP%2Cwhatautocomplete&vjk=45d1ba700870fbef"
)

# Scraping logc...
jobs = []
jobs_container_element = driver.find_element(
    By.CSS_SELECTOR, "#mosaic-provider-jobcards"
)
job_elements = jobs_container_element.find_elements(
    By.CSS_SELECTOR, '[data-testid="slider_item"]'
)

for job_element in job_elements:
    # scrape data from each job opening
    title_element = job_element.find_element(By.CSS_SELECTOR, "h2.jobTitle")
    title = title_element.text

    url_element = title_element.find_element(By.CSS_SELECTOR, "a")
    url = url_element.get_attribute("href")

    company_element = job_element.find_element(
        By.CSS_SELECTOR, '[data-testid="company-name"]'
    )
    company = company_element.text

    location_element = job_element.find_element(
        By.CSS_SELECTOR, '[data-testid="text-location"]'
    )
    location = location_element.text
    tags = []
    tags_container_element = job_element.find_element(
        By.CSS_SELECTOR, ".jobMetaDataGroup"
    )
    tag_elements = tags_container_element.find_elements(
        By.CSS_SELECTOR, '[data-testid="attribute_snippet_testid"]'
    )
    for tag_element in tag_elements:
        tag = tag_element.text
        tags.append(tag)
    try:
        job_element.find_element(By.CSS_SELECTOR, '[data-testid="indeedApply"]')
        easily_apply = True
    except Exception:
        easily_apply = False
    description = []
    description_container_element = job_element.find_element(
        By.CSS_SELECTOR, '[role="presentation"]'
    )
    description_elements = description_container_element.find_elements(
        By.CSS_SELECTOR, "ul li"
    )
    for description_element in description_elements:
        description_item_text = description_element.text
        # Ignore empty description strings
        if description_item_text != "":
            description.append(description_item_text)
    job = {
        "title": title,
        "url": url,
        "company": company,
        "location": location,
        "tags": tags,
        "easily_apply": easily_apply,
        "description": description,
    }
    jobs.append(job)
# Close the web driver
driver.quit()


csv_file = "scraped_jobs.csv"
csv_headers = [
    "title",
    "url",
    "company",
    "location",
    "tags",
    "easily_apply",
    "description",
]

with open(csv_file, mode="w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(file, fieldnames=csv_headers)
    writer.writeheader()
    for job in jobs:
        writer.writerow(
            {
                "title": job["title"],
                "url": job["url"],
                "company": job["company"],
                "location": job["location"],
                "tags": ";".join(job["tags"]),
                "easily_apply": "Yes" if job["easily_apply"] else "No",
                "description": ";".join(job["description"]),
            }
        )
