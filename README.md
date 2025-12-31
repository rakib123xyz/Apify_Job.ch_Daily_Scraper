<img width="808" height="412" alt="image" src="https://github.com/user-attachments/assets/2ae1c25c-bc30-4e66-a1b8-d71f4e579ca9" />
# 🇨🇭 Job.ch Daily Scraper (Apify Actor)

![Apify](https://img.shields.io/badge/Apify-Actor-orange?style=for-the-badge&logo=apify)
![Python](https://img.shields.io/badge/Python-3.9%2B-blue?style=for-the-badge&logo=python)
![Playwright](https://img.shields.io/badge/Playwright-Enabled-green?style=for-the-badge&logo=playwright)

## 👋 Overview

**Looking for an Apify Developer?** This project demonstrates a production-ready **Apify Actor** built for high-volume lead generation.

It monitors **jobs.ch** (Switzerland's #1 job board) to identify companies hiring for specific roles. The data is extracted, normalized, and pushed to Apify Datasets, ready to fuel sales pipelines.

## ⚡ Apify Skills Demonstrated

This actor showcases advanced usage of the **Apify SDK for Python**:

*   **Hybrid Architecture**: Combines **Playwright** (for complex UI interactions/cookies) with **HTTPX** (for high-speed API scraping), optimizing cost and speed on the Apify platform.
*   **Apify Proxy & Anti-Blocking**: Implements smart proxy rotation and session management to bypass anti-bot protections.
*   **Typed Input Schema**: Uses a strict `input_schema.json` for validation in the Apify Console.
*   **Resilient Error Handling**: Features exponential backoff and automatic retries for network stability.
*   **Structured Storage**: Outputs clean, normalized JSON to **Apify Datasets**.

## 🚀 How to Run

### Option 1: Deploy to Apify (Recommended)
1.  Install the Apify CLI: `npm install -g apify-cli`
2.  Login: `apify login`
3.  Push to the platform:
    ```bash
    apify push
    ```

### Option 2: Local Development
1.  Clone and install:
    ```bash
    git clone https://github.com/yourusername/Job-ch-daily-scraper.git
    cd Job-ch-daily-scraper
    pip install -r requirements.txt
    playwright install firefox
    ```
2.  Set your Apify Proxy password in `src/main.py` or environment variables.
3.  Run:
    ```bash
    python src/main.py
    ```

## 📦 Output Data
The actor produces a structured dataset ideal for CRM integration:
*   **Company Info**: Name, Website, Industry
*   **Job Details**: Title, Description (Markdown), Location
*   **Lead Contacts**: Name, Phone, Email (when available)

### Sample JSON Output

```json
{
  "job_title": "Head of National Sales Management",
  "company_name": "Fronius Schweiz AG",
  "city": "Rümlang",
  "zip": "8153",
  "published_at": "2025-10-16T12:33:58+02:00",
  "job_description": "# Aufgaben und Verantwortlichkeiten\n\n**Fachliche Aufgaben...",
  "job_industry": "Verkaufsleiter",
  "contact_mail": "jobs@example.com",
  "company_website": "https://fronius.wd3.myworkdayjobs.com/...",
  "contact_person": "Max Mustermann",
  "contact_tel": "+41 44 123 45 67",
  "job_url": "https://www.jobs.ch/de/stellenangebote/detail/.
..",
  "source": "https://www.jobs.ch/de/stellenangebote/?term=elektriker"
}
```
<img width="1615" height="823" alt="Screenshot 2025-12-31 101905" src="https://github.com/user-attachments/assets/634bbef1-7048-4836-8a67-af9f8bce338f" />

---
*Built to demonstrate Apify Actor development capabilities.*
