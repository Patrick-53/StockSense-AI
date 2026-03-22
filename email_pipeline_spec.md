# Project Specification: Automated B2B Cold Outreach Pipeline

## 1. Project Overview
Build a Python-based automated email outreach system. The script will read a list of leads from a CSV, generate highly personalized and varied email copy using a "Spintax" engine (to avoid spam filters), and dispatch the emails via the Resend API with randomized human-like delays.

## 2. Environment & Dependencies
* **Language:** Python 3.10+
* **Core Libraries:** `csv`, `time`, `random`, `re`, `logging`
* **External Packages:** `resend` (official Resend Python SDK), `python-dotenv`
* **Environment Variables (`.env`):**
    * `RESEND_API_KEY`: The API key for authentication.
    * `SENDER_EMAIL`: The authenticated domain email (e.g., `founder@trymyforecasting.io`).
    * `SENDER_NAME`: The display name.

## 3. System Architecture (Modules)
The application should be split into the following modular files:

### Module A: `config.py`
* **Task:** Load environment variables using `python-dotenv`.
* **Task:** Configure a global `logging` setup (write to `outreach.log` and standard output) to track successful sends and errors.

### Module B: `data_handler.py`
* **Task:** Create a function `load_leads(filepath)` that reads `leads.csv`.
* **Expected CSV Columns:** `first_name`, `company_name`, `email`.
* **Task:** Return a list of dictionaries. Skip any rows where the email is missing or malformed.

### Module C: `spintax_engine.py`
* **Task:** Create a function `parse_spintax(text)` that processes traditional spintax formatting. 
    * *Example input:* `{Hi|Hello|Hey} {first_name}, I noticed {company_name} has a large catalog.`
    * *Logic:* Use regular expressions to find text within `{}` separated by `|`, and randomly select one of the options.
* **Task:** Create a function `generate_email_content(lead_dict)` that takes the lead's data, injects it into a master Spintax template, and returns the final `subject_line` and `body_text`.
* **Master Template Content (Draft):**
    * *Subject:* `{Quick question about {company_name}'s inventory|{company_name} Q3 forecasting|Thoughts on {company_name}'s stockouts?}`
    * *Body:* `{Hi|Hello|Hey} {first_name},\n\nI'm an AI engineer building a new predictive inventory model. I noticed {company_name} {has a massive catalog|moves a lot of volume}.\n\nI'm looking for beta testers to prove my architecture works. If you give me an export of your 2024 sales data, I will run it through my system for free and show you exactly how much revenue was lost to stockouts last year, and what to order for Q3.\n\n{No catch, I just need to test my system.|Completely free, I just need real-world data to test my load capacity.}\n\n{Best|Cheers|Thanks},\n[Your Name]`

### Module D: `mailer.py`
* **Task:** Initialize the Resend client.
* **Task:** Create a function `send_email(to_address, subject, html_body)`.
* **Logic:** Wrap the API call in a `try/except` block. Catch API errors, log them using the configured logger, and return a boolean (`True` for success, `False` for failure).

### Module E: `main.py` (The Orchestrator)
* **Task:** Tie everything together.
* **Execution Flow:**
    1.  Load leads from `leads.csv`.
    2.  Loop through each lead.
    3.  Pass lead data to the Spintax engine to generate unique copy.
    4.  Pass the generated copy to the Mailer module.
    5.  Log the success/failure (e.g., `[SUCCESS] Sent to john@example.com`).
    6.  **CRITICAL:** Implement a randomized delay using `time.sleep()`. The delay should be a random integer between 300 seconds (5 minutes) and 720 seconds (12 minutes) to simulate human sending patterns.

## 4. Error Handling & Safety Constraints
* If the Resend API throws a rate limit error (429), the script should pause for 15 minutes before retrying.
* Include a "Dry Run" flag in `main.py` (`DRY_RUN = True`). When `True`, the script should do everything (parse leads, generate Spintax, calculate sleep time) but skip the actual `mailer.py` execution, printing the output to the console instead.