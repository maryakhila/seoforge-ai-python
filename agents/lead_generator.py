
from services.supabase_service import get_supabase_client


AGENT_ID = "AGT-01"
NAME = "Lead Generator Agent"
ROLE = (
    "Finds and qualifies potential clients by researching Google Search "
    "and Maps using approved sources such as Apify, extracting business "
    "domains and contact details, evaluating SEO gaps, and filtering "
    "invalid emails and existing clients."
)


def normalize(value):
    """Normalize text for duplicate checking."""
    return str(value or "").strip().lower()


def normalize_website(website):
    website = normalize(website)
    website = website.replace("https://", "").replace("http://", "")
    return website.rstrip("/").removeprefix("www.")


def save_leads_to_database(leads):
    """
    Save discovered leads to Supabase.
    Skip existing clients and duplicate leads.

    Each lead should contain:
    company_name, website, email, niche, city
    """

    supabase = get_supabase_client()

    if supabase is None:
        return {
            "success": False,
            "saved": 0,
            "skipped": 0,
            "message": "Supabase connection is not configured."
        }

    try:
        existing_leads = (
            supabase.table("leads")
            .select("company_name, website, email")
            .execute()
        ).data or []

        existing_clients = (
            supabase.table("clients")
            .select("company_name, website, email")
            .execute()
        ).data or []

        known_records = existing_leads + existing_clients

        saved = 0
        skipped = 0

        for lead in leads:
            company_name = str(lead.get("company_name") or "").strip()
            website = str(lead.get("website") or "").strip()
            email = str(lead.get("email") or "").strip()
            niche = str(lead.get("niche") or "").strip()
            city = str(lead.get("city") or "").strip()

            if not company_name:
                skipped += 1
                continue

            if email and (
                "@" not in email or email.startswith("@")
                or email.endswith("@")
            ):
                skipped += 1
                continue

            duplicate = False

            for record in known_records:
                same_email = (
                    email and normalize(email) == normalize(record.get("email"))
                )
                same_website = (
                    website
                    and normalize_website(website)
                    == normalize_website(record.get("website"))
                )
                same_company = (
                    normalize(company_name)
                    == normalize(record.get("company_name"))
                )

                if same_email or same_website or same_company:
                    duplicate = True
                    break

            if duplicate:
                skipped += 1
                continue

            new_lead = {
                "company_name": company_name,
                "website": website or None,
                "email": email or None,
                "niche": niche or None,
                "city": city or None,
                "status": "New"
            }

            supabase.table("leads").insert(new_lead).execute()

            known_records.append(new_lead)
            saved += 1

        return {
            "success": True,
            "saved": saved,
            "skipped": skipped,
            "message": "Lead processing completed."
        }

    except Exception as error:
        return {
            "success": False,
            "saved": 0,
            "skipped": 0,
            "message": str(error)
        }
