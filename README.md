# Bulk Email Automation System

## Description
Bulk Email Automation System is a Python-based application that helps automate sending job application emails. It allows users to upload application data, customize email templates, preview messages, and send emails efficiently in bulk.

## Features
- Send bulk emails using CSV input
- Customize email subject and message
- Preview emails before sending
- Simple and user-friendly interface

## Tech Stack
- Python
- Streamlit
- SMTP

## Installation

1. Clone the repository:
git clone <your-repo-link>
cd <your-project-folder>

2. Install dependencies:
pip install -r requirements.txt

## Configuration
- Add your email credentials in the configuration file
- Use an App Password for better security
- Do not share your credentials publicly

## Usage

Run the application:
streamlit run app.py

Open the local URL shown in the terminal in your browser.

## Input Format

The CSV file must contain the following columns:
- hr_email
- company_name
- role
- resume_path

Example:
hr_email,company_name,role,resume_path
hr@example.com,Acme Labs,Frontend Developer,resume.pdf

## Notes
- Ensure all file paths are correct
- Keep your credentials secure
- Logs are generated automatically

## Author
Sonu Pal

## License
This project is for educational and personal use.

## ⭐ Support
If you found this project useful, consider giving it a star ⭐ on GitHub
