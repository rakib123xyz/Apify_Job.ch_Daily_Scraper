import asyncio
from apify import Actor
from datetime import datetime, timedelta
import httpx
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
import traceback
from playwright.async_api import async_playwright
import time
import html2text
import random

# 📝 Initialize HTML to Text converter
text_maker = html2text.HTML2Text()

# ⚙️ Set options to preserve the HTML formatting
text_maker.ignore_links = False  # 🔗 Don't ignore links
text_maker.ignore_images = False  # 🖼️ Don't ignore images
text_maker.body_width = 0  # 📏 No wrapping, keep the original format


global client

TODOY = datetime.now() 


async def fetch_api(client,url: str):
    """
    🌐 Fetches data from the API.
    
    Args:
        client: The HTTP client.
        url: The URL to fetch.
        
    Returns:
        dict: Response data including status and json/text.
    """

    # ip = await client.get("https://httpbin.org/ip")  # Warm up the client
    # print(ip.text)
    headers = {
        "accept": "application/json",
        "accept-language": "de",
        "priority": "u=1, i",
        "sec-ch-ua": '"Google Chrome";v="141", "Not?A_Brand";v="8", "Chromium";v="141"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "x-node-request": "false",
        "x-source": "jobs_ch_desktop",
        # 🕵️ Add a proper browser-like User-Agent (important!)
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/141.0.0.0 Safari/537.36",
    }

    try:
        # 🚀 Sending GET request
        resp = await client.get(url, timeout=100,headers=headers)
        


        if resp.status_code == 200:
            try:
                # ✅ Return successful response
                return {"url": url, "status": resp.status_code, "json": resp.json(), "text": resp.text}
            except Exception as e:
                Actor.log.error(f"❌ Failed to parse JSON for {url}: {e}")
                return {"url": url, "status": resp.status_code, "json": None, "text": resp.text, "error": str(e)}
        else:
            # ⚠️ Non-200 status code
            return {"url": url, "status": resp.status_code, "json": None, "text": None}

        Actor.log.warning(f"⚠️ Request to {url} failed with status {resp.status_code}. Retrying...")

    except Exception as e:
        # 💥 Exception occurred
        return {"url": url, "status": None, "json": None, "text": None, "error": "Failed after multiple retries."}

async def process_single_job(job,http_client,proxy_configuration, Actor, semaphore, total_counter):
    """
    🏗️ Processes a single job entry.
    
    Fetches details from the API, parses the data, and pushes it to the dataset.
    """
    global client

    async with semaphore:
        job_data = {}
        id = job['job_id'].replace('/', '')
        link = job['job_link']
        api_job_link = f"https://www.jobs.ch/api/v1/public/search/job/{id}"

        for i in range(5):  # 🔄 Retry up to 5 times
           
        
            api_response = await fetch_api(http_client,api_job_link)

            if api_response.get("status") != 200 or not(api_response.get("json")):
                Actor.log.warning(f"⚠️ Failed to fetch API data for job {id}. Attempt {i + 1}/5.")
                print(api_response)

                await asyncio.sleep(2 ** i)  # ⏳ Exponential backoff
                # 🔄 Rotate proxy on failure
                client = httpx.AsyncClient(follow_redirects=True,proxy= await proxy_configuration.new_url())

                continue

            resp_data = api_response['json']
            
            # 👤 Extract contact person details
            contact_person_name = None
            contact_person_phone = None
            contact_person_role = None
            contact = resp_data.get("contact_person")
            if contact:
                first_name = contact.get('firstName')
                last_name = contact.get('lastName')
                if first_name or last_name:
                    contact_person_name = f"{first_name or ''} {last_name or ''}".strip()
                if contact.get('phone'):
                    contact_person_phone = f"{contact.get('phone')}".strip()
                if contact.get('role'):
                    contact_person_role = f"{contact.get('role')}".strip()

            # 📦 Construct job data object
            job_data = {
                
                "job_link": link,
                "input_url": job['input_url'],
                "title": resp_data.get("title"),
                "company": resp_data.get("company_name"),
                "location": resp_data.get("place"),
                "Street_address": resp_data.get("street"),
                "Zip_code": resp_data.get("zipcode"),
                "publication_date": resp_data.get("publication_date"),
                "description": text_maker.handle(resp_data.get("template") or ""),
                "industry": resp_data.get("synonym"),
                "Email": resp_data.get("application_email"),
                "website": resp_data.get("external_url"),
                "contact_person_name": contact_person_name,
                "contact_person_phone": contact_person_phone,
               
            }
            # 🔑 Mapping for renaming keys
            key_map = {
                    "company": "company_name",
                    "title": "job_title",
                    "location": "city",
                    "job_link": "job_url",
                    "input_url": "source",
                    "Street_address": "street",
                    "Zip_code": "zip",
                    "publication_date": "published_at",
                    "description": "job_description",
                    "industry": "job_industry",
                    "Country": "country_code",
                    "website": "company_website",
                    "contact_person_name": "contact_person",
                    "contact_person_phone": "contact_tel",
                    "Email": "contact_mail"
                }

            # 🛠️ Function to rename keys
            def rename_keys(d, mapping):
                return {new_key: d.get(old_key, "") for old_key, new_key in mapping.items()}

            # 🔄 Rename keys
            new_data = rename_keys(job_data, key_map)
            
            # 📤 Push data to Actor
            await Actor.push_data(new_data)
            total_counter['scraped'] += 1
            Actor.log.info(f"📈 {total_counter['scraped']} Jobs Scraped from {total_counter['total']} jobs")
            
            return job_data
        
        Actor.log.error(f"❌ All retries failed for job {id}. Skipping.")  

         



async def main():
    """
    🚀 Main function to run the scraper.
    """
    global client


    async with Actor:
        # 🛡️ Configure Proxy
        proxy_configuration = await Actor.create_proxy_configuration(password='YOUR_APIFY_PROXY_PASSWORD_HERE')

        client = httpx.AsyncClient(proxy= await proxy_configuration.new_url())

        # 📥 Get Input
        input_data = await Actor.get_input() or {}
        start_urls = input_data.get("start_urls", [])
        if not start_urls:
            Actor.log.error("❌ No start URLs provided in the input.")
            return

        # Extract just the URL strings
        urls = [item["url"] for item in start_urls if "url" in item]

        days_to_scrape = input_data.get("Noumber_of_days", "1")
        # # calculate publication date from today - days_to_scrape
        # publicationDateFrom = (datetime.now() - timedelta(days=int(days_to_scrape))).strftime('%Y-%m-%d')

        # # Get custom proxy from input, fall back to None if not provided
        # custom_proxy = input_data.get("customProxyUrl")


        


        for url_index, url in enumerate(urls):
            try:
                Actor.log.info(f"🔎 Processing URL {url_index + 1}/{len(urls)}: {url}")

                
                url_query_params = parse_qs(urlparse(url).query)
                
                

                url_query_params['page'] = ["1"]
                url_query_params['publication-date'] = [str(days_to_scrape) ]
                url_query_params['term'] = url_query_params['term'] 

                new_query_string = urlencode(url_query_params, doseq=True)
                search_url = urlunparse((
                    'https',
                    'www.jobs.ch',
                '/de/stellenangebote',
                '',
                new_query_string,
                ''
                ))
                # print(search_url)
                job_list = [] 
                
                # 🎭 Launch Playwright
                async with async_playwright() as p:
                    browser = await p.firefox.launch(headless=True)
                    context =await browser.new_context()
                    page = await context.new_page()

                    await page.goto(search_url,timeout=120000)
                    time.sleep(5)
                    try:
                       # 🍪 Handle Cookie Consent
                       await (await page.wait_for_selector('xpath=//div[@aria-labelledby="cookie-dialog-title"]//button[1]|//button[@data-cy="cookie-consent-modal-primary"]',timeout=60000)).click()
                    except:
                        traceback.print_exc()
                        pass

                       
                    page_count = 0
                    
                    while page_count is not False:
                        page_count += 1
                        Actor.log.info(f'📄 Scraping page {page_count}')


                        # 🔗 Collect property links on the page
                        Jobs_elements =await page.query_selector_all(
                                                                'xpath=//*[@data-cy="serp-item"]//a[@data-cy="job-link"]')
                        for job_elm in Jobs_elements:
                            
                            try:
                                # time.sleep(random.choice(range(0,10)))
                                await asyncio.sleep(1)

                                job = {}
                                job['input_url'] = url

                                
                                joblink= await job_elm.get_attribute('href')
                                job["job_link"] = f"https://www.jobs.ch{joblink}"
                                job["job_id"] = joblink.split('detail/')[-1]
                                # print(joblink)

                                # print(data)
                                job_list.append(job)
                                
                                
                            
                                
                            except:
                                pass
                    
                        Actor.log.info(f"✅ {len(job_list)} Job url Found from  Input {url_index + 1}")


                        
                        # ⏭️ Check if the "Next" button is clickable and go to the next page
                        nxt_retry = 1
                        while True:
                            try:
                                next_button = await page.query_selector('xpath=//a[@data-cy="paginator-next"]')
                                await next_button.evaluate('el=>el.click()')
                                await page.wait_for_selector('xpath=//*[@data-cy="serp-item"]//a[@data-cy="job-link"]',timeout=100000)

                                await asyncio.sleep(random.randint(10,15))
                                break

                            except:
                                nxt_retry += 1
                                # traceback.print_exc()
                                if nxt_retry >= 3:
                                    Actor.log.info('🏁 All page Scraping Complete')
                                    page_count = False
                                    break

                                Actor.log.info(f'⚠️ Problem loading next page retrying.. ({nxt_retry + 1})')
                                continue
                        
                        
                    await browser.close()

                    
                    
               
                    

                    Actor.log.info(f"🎉 Finished processing input {url_index + 1}. Found {len(job_list)} jobs.")

            
            
                Actor.log.info(f"📊 Finished collecting urls form input {url_index + 1}/{len(urls)}. Total jobs found: {len(job_list)}")
                Actor.log.info("🚀 Starting to process collected urls...")



                client = httpx.AsyncClient(proxy= await proxy_configuration.new_url())
                semaphore = asyncio.Semaphore(5)
                total_counter = {'scraped': 0, 'total': len(job_list)}

                tasks = [
                    process_single_job(job,client,proxy_configuration ,Actor, semaphore, total_counter) 
                    for job in job_list
                ]
                await asyncio.gather(*tasks)

               

            except Exception as e:
                traceback.print_exc()
                Actor.log.error(f"❌ Exception processing URL {url}: {str(e)}")

            Actor.log.info(f"🏁 Input {url_index+1} Scraping finished. Total jobs found: {len(job_list)}")

        Actor.log.info(f"🎉 All Input scraping complete")
if __name__ == "__main__":
    asyncio.run(main())
