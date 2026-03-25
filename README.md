# Bulk Email Automation System

A Python-based job application mailer with a new Streamlit frontend for:

- uploading a CSV with `hr_email`, `company_name`, `role`, and `resume_path`
- customizing the email subject and HTML template
- previewing personalized emails before sending
- launching the existing SMTP automation from a polished UI

## Files

- `app.py` - Streamlit frontend
- `email_automator.py` - reusable backend mail-sending logic
- `config.py` - SMTP credentials and settings
- `applications.csv` - sample input file
- `resume/` - local resume PDFs referenced by the CSV
- `logs/` - generated log files and tracking CSVs

## Required CSV Columns

The frontend validates these columns on upload:

- `hr_email`
- `company_name`
- `role`
- `resume_path`

Optional:

- `job_id`

Example:

```csv
hr_email,company_name,role,resume_path,job_id
hr@example.com,Acme Labs,Frontend Developer,resume\SDE.pdf,ACM-204
```

## Setup

Install dependencies:

```bash
pip install -r requirements.txt
```

Update `config.py` with your email address, Gmail app password, and SMTP values.

## Run The Frontend

```bash
streamlit run app.py
```

Then open the local Streamlit URL in your browser.

## Run The Script Directly

If you still want the original CLI-style workflow:

```bash
python email_automator.py
```

## Template Variables

You can use these placeholders in the frontend subject/body template editor:

- `{company_name}`
- `{role}`
- `{job_id}`
- `{email_address}`

## Notes

- Resume paths in the CSV should point to files that exist locally.
- Tracking CSVs and logs are saved inside `logs/`.
- `config.py` currently contains live-looking credentials, so rotate them if they are real and keep that file out of version control.
