# SEOForge AI – AI-Powered SEO & Digital Marketing Agency Management System

## 1. Project Overview

SEOForge AI is a Python-based AI-powered SEO and Digital Marketing Agency Management System developed using Streamlit.

The system is designed to manage agency operations through specialized AI employee roles, project management, lead generation, client management, task assignment, reporting, and external service integrations.

The application provides role-based dashboards for Admin, Project Manager, Employees, and Clients.

## 2. Main Features

- Admin Dashboard
- Project Management
- Client Management
- Lead Generation and Lead Management
- AI Employee Management
- Task Assignment and Monitoring
- Work Plans and Deliverables
- Proposal Management
- Billing Management
- Reports and Notifications
- Client Communication
- AI-powered SEO assistance
- Google Sheets task synchronization
- Gmail daily report automation
- Supabase database integration

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Streamlit | Web application interface |
| Google Gemini AI | AI-powered assistance |
| Apify | Web data extraction and automation |
| Supabase | Database and backend services |
| Gmail API | Email integration and reporting |
| Google Sheets API | Task information synchronization |
| GitHub | Source code management |
| GitHub Actions | Automated workflow execution |
| Streamlit Community Cloud | Application deployment |

## 4. Eight AI Employee Roles

The system is designed around eight specialized AI employee roles.

1. AGT-01 – SEO Director / Project Manager
2. AGT-02 – Lead Generator / Marketing Agent
3. AGT-03 – SEO Strategist / Consultant
4. AGT-04 – SEO / Web Analytics Specialist
5. AGT-05 – SEO Specialist / Executive
6. AGT-06 – Technical SEO Specialist
7. AGT-07 – SEO Content Writer / Strategist
8. AGT-08 – Link Building / Digital PR Specialist

Proposal generation and billing are application modules, not additional AI employees.

## 5. Project Structure

```text
SEOForge-AI/
│
├── agents/
│   ├── aeo_local_seo.py
│   ├── agency_web_developer.py
│   ├── analytics_specialist.py
│   ├── content_writer.py
│   ├── lead_generator.py
│   ├── link_builder.py
│   ├── seo_director.py
│   ├── seo_executive.py
│   ├── seo_strategist.py
│   └── technical_seo.py
│
├── database/
│   └── schema.sql
│
├── pages/
│   └── Streamlit application pages
│
├── services/
│   ├── apify_service.py
│   ├── auth_service.py
│   ├── gemini_service.py
│   ├── gmail_service.py
│   ├── google_sheets_service.py
│   ├── orchestrator.py
│   └── supabase_service.py
│
├── .github/
│   └── workflows/
│       └── daily_report.yml
│
├── evidence/
├── app.py
├── daily_report.py
├── requirements.txt
├── .env.example
├── .installed.json
└── README.md
```

## 6. Integration and Automation

### 6.1 Google Gemini AI

Google Gemini AI is integrated to provide AI-powered assistance for SEO-related activities, content generation, and agent workflows.

### 6.2 Apify

Apify is used for web data extraction and automation activities, supporting lead generation and online research workflows.

### 6.3 Supabase Database

Supabase is used as the backend database to store and retrieve application information, including relevant client, project, lead, and task records.

### 6.4 Gmail Integration

Gmail API is used for email-related operations and automated reporting.

The daily report workflow has been successfully tested, and a report email was received in the Gmail inbox.

### 6.5 Google Sheets Integration

Google Sheets API is integrated to synchronize task information with a spreadsheet.

The integration supports checking existing task IDs and updating existing records or appending new task records.

### 6.6 GitHub Actions

GitHub Actions is used to execute the daily report workflow through the repository's automation configuration.

## 7. Application User Roles

The application is designed to support different user roles.

### Admin
- Access to agency management features.
- Manage and monitor available modules.
- View relevant agency information.

### Project Manager
- Manage projects.
- Prepare work plans.
- Assign employee tasks.
- Monitor employee progress.
- Manage deliverables.
- Update task statuses.

### Employees
- Access assigned work.
- View task details.
- Perform assigned activities.
- Update task status.

### Clients
- Access their available client dashboard.
- View relevant project information.
- Access available proposals and deliverables.
- Communicate through available messaging features.

The current demonstration includes prepared test accounts for Admin, Project Manager, Lead Generator Employee, and Client.

## 8. Security and Configuration

Sensitive API credentials and passwords are not stored directly in the public GitHub repository.

The application uses:

- Streamlit Community Cloud Secrets for application credentials.
- GitHub Actions Secrets for workflow credentials.
- `.env.example` as a reference for environment variable configuration.

Never upload actual API keys, private keys, passwords, or `.env` files to GitHub.

## 9. Installation and Local Setup

### Requirements

- Python 3.10 or newer
- Git
- Internet connection

### Step 1: Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd SEOForge-AI
```

### Step 2: Create a virtual environment

Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure credentials

Configure the required API credentials using your local environment configuration or the supported secrets configuration.

Do not expose private credentials.

### Step 5: Run the application

```bash
streamlit run app.py
```

## 10. Deployment

The application is deployed using Streamlit Community Cloud.

Deployment steps:

1. Connect the GitHub repository.
2. Select `app.py` as the application entry point.
3. Configure the required credentials in Streamlit Secrets.
4. Deploy the application.
5. Open the hosted application URL.

Supabase is used as a separate backend database service.

## 11. Testing and Verification

The following integrations and application components are included in the project:

- Gemini AI integration.
- Apify integration.
- Supabase database connection.
- Gmail daily report workflow.
- Google Sheets task synchronization.
- GitHub Actions automation.
- Role-based application demonstration.

Integration results should be verified using the actual application, database records, spreadsheet, and email evidence.

## 12. Future Enhancements

- Individual login accounts for all employee roles.
- Advanced employee performance monitoring.
- Improved automated task synchronization.
- Additional SEO analytics integrations.
- Enhanced reporting and visualization.
- Advanced client access controls.
- More comprehensive automated testing.
- Additional data science and machine learning features.

## 13. Project Conclusion

SEOForge AI demonstrates how Python, Streamlit, AI services, databases, and external APIs can be combined to develop an AI-powered digital marketing agency management system.

The project brings together agency management, AI employee workflows, lead generation, project coordination, client services, and selected automation features in a unified application.

It demonstrates practical applications of Python programming, API integration, database management, web application development, and workflow automation.
