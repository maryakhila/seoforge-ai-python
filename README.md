# SEOForge AI — Python + Streamlit

A Python-first college project starter for an AI-powered SEO agency management system.

## Run locally

1. Install Python 3.10 or newer.
2. Extract this project and open a terminal in its root folder.
3. Create and activate a virtual environment:
   - Windows: `python -m venv .venv` then `.venv\Scripts\activate`
   - macOS/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
4. Install dependencies: `pip install -r requirements.txt`
5. Copy `.env.example` to `.env` and add your own API credentials.
6. Start the app: `streamlit run app.py`

## Exactly 8 AI employees

1. AGT-01 SEO Director / Project Manager
2. AGT-02 Lead Generator / Marketing Agent
3. AGT-03 SEO Strategist / Consultant
4. AGT-04 SEO / Web Analytics Specialist
5. AGT-05 SEO Specialist / Executive
6. AGT-06 Technical SEO Specialist
7. AGT-07 SEO Content Writer / Strategist
8. AGT-08 Link Building / Digital PR Specialist

Proposal generation and billing are system modules, not additional employees. The central workflow/orchestrator is also a backend component, not a ninth employee.

## Important implementation status

This is a Python + Streamlit starter scaffold, not a completed production system.
- Gemini service includes a real API call when a valid key is configured.
- Supabase service includes a connection helper; database schema is a starting point.
- Apify, Gmail, Stripe, GA4 and Search Console still need credentials, API-specific implementation, testing and permissions.
- PDF export, Gmail OAuth/send, Stripe webhooks, client authentication, client-scoped Row Level Security, durable task orchestration and production audit controls are not yet complete.
- Public publishing, outreach, website changes and financial actions must require explicit human approval.
- Do not commit `.env` or API keys to GitHub.
- Do not present placeholder values as real metrics. Show unavailable values until connected to verified sources.

## Deployment

Streamlit Community Cloud can deploy this Python app from GitHub. Select `app.py` as the app entry point and add secrets in the platform's Secrets settings. Supabase remains a separate backend/database service.
