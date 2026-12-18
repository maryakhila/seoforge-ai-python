
import re

from services.supabase_service import get_supabase_client


AGENT_ID = "AGT-01"
NAME = "Lead Generator Agent"
ROLE = (
    "Finds and qualifies potential clients by researching approved sources, "
    "extracting business details, evaluating SEO opportunities, and filtering "
    "invalid emails and existing clients."
)


def normalize_website(website):
    if not website:
        return ""

    website = website.strip().lower()
    website = re.sub(r"^https?://", "", website)
    website = website.rstrip("/")
    return website.removeprefix("www.")


def is_valid_email(email):
    if not email:
        return True

    pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    return bool(re.match(pattern, email.strip()))


def save_leads_to_database(discovered_leads):
    """
    Save discovered leads to Supabase.
    Skip invalid emails, existing clients, and duplicate leads.

    Each lead may contain:
    company_name, website, email, niche, city
    """

    supabase = get_supabase_client()

    if supabase is None:
        return {
            "success": False,
            "message": "Supabase connection is not configured.",
            "saved": 0,
            "skipped": 0,
        }

    try:
        clients_result = (
            supabase.table("clients")
            .select("website,email")
            .execute()
        )

        leads_result = (
            supabase.table("leads")
            .select("website,email")
            .execute()
        )

        existing_client_websites = {
            normalize_website(row.get("website"))
            for row in (clients_result.data or [])
            if row.get("website")
        }

        existing_client_emails = {
            row.get("email", "").strip().lower()
            for row in (clients_result.data or [])
            if row.get("email")
        }

        existing_lead_websites = {
            normalize_website(row.get("website"))
            for row in (leads_result.data or [])
            if row.get("website")
        }

        existing_lead_emails = {
            row.get("email", "").strip().lower()
            for row in (leads_result.data or [])
            if row.get("email")
        }

        rows_to_insert = []
        skipped = 0

        for lead in discovered_leads:
            company_name = (lead.get("company_name") or "").strip()
            website = (lead.get("website") or "").strip()
            email = (lead.get("email") or "").strip().lower()

            normalized_website = normalize_website(website)

            if not company_name:
                skipped += 1
                continue

            if not is_valid_email(email):
                skipped += 1
                continue

            if not website and not email:
                skipped += 1
                continue

            if (
                normalized_website in existing_client_websites
                or email in existing_client_emails
            ):
                skipped += 1
                continue

            if (
                normalized_website in existing_lead_websites
                or email in existing_lead_emails
            ):
                skipped += 1
                continue

            rows_to_insert.append({
                "company_name": company_name,
                "website": website or None,
                "email": email or None,
                "niche": lead.get("niche"),
                "city": lead.get("city"),
                "status": "New",
            })

            if normalized_website:
                existing_lead_websites.add(normalized_website)

            if email:
                existing_lead_emails.add(email)

        if rows_to_insert:
            supabase.table("leads").insert(rows_to_insert).execute()

        return {
            "success": True,
            "message": "Lead processing completed.",
            "saved": len(rows_to_insert),
            "skipped": skipped,
        }

    except Exception as error:
        return {
            "success": False,
            "message": str(error),
            "saved": 0,
            "skipped": 0,
        }
