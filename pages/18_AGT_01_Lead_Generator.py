
import streamlit as st
import pandas as pd
import requests
import json
from datetime import datetime, timezone

from services.supabase_service import get_supabase_client


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AGT-01 Lead Generator",
    page_icon="🎯",
    layout="wide"
)

st.title("🎯 AGT-01 Lead Generator")
st.caption("AI Employee Dashboard")

# Chat with Project Manager
st.page_link(
    "pages/20_Common_Messages.py",
    label="💬 Common Messages",
    icon="💬"
)

st.divider()


# ==========================================
# DATABASE CONNECTION
# ==========================================

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection failed.")
    st.stop()


# ==========================================
# ASSIGNED TASKS (AGT-01)
# ==========================================

from datetime import datetime, timezone


def load_assigned_tasks():
    try:
        response = (
            supabase.table("agent_tasks")
            .select("*")
            .eq("agent_id", "AGT-01")
            .order("created_at", desc=True)
            .execute()
        )
        return response.data or []
    except Exception as e:
        st.error(f"Could not load assigned tasks: {e}")
        return []


def update_assigned_task(task_id, updates):
    response = (
        supabase.table("agent_tasks")
        .update(updates)
        .eq("task_id", task_id)
        .eq("agent_id", "AGT-01")
        .select("task_id")
        .execute()
    )
    if not response.data:
        raise RuntimeError(
            "Task update was not confirmed. Check Supabase permissions/RLS."
        )


st.subheader("📌 My Assigned Tasks")

assigned_tasks = load_assigned_tasks()

if not assigned_tasks:
    st.info("No tasks are currently assigned to AGT-01.")
    selected_task = None
else:
    task_labels = {
        (
            f"{task.get('title', 'Untitled Task')} "
            f"({str(task.get('status', 'Unknown'))}) "
            f"— {str(task.get('task_id', ''))[:8]}"
        ): task
        for task in assigned_tasks
    }
    selected_task_label = st.selectbox(
        "Select a task to work on",
        options=list(task_labels.keys()),
        key="lead_generator_selected_task"
    )
    selected_task = task_labels[selected_task_label]

    with st.container(border=True):
        st.markdown(f"**{selected_task.get('title', 'Untitled Task')}**")
        st.write(selected_task.get("description") or "No task description provided.")
        st.caption(
            f"Priority: {selected_task.get('priority', 'Not set')} · "
            f"Status: {selected_task.get('status', 'Unknown')}"
        )

        task_input = selected_task.get("input_payload") or {}
        if isinstance(task_input, str):
            try:
                task_input = json.loads(task_input)
            except Exception:
                task_input = {}

        if task_input:
            with st.expander("Task / client information"):
                st.json(task_input)

        current_status = str(selected_task.get("status", "")).strip().lower()
        task_col1, task_col2 = st.columns(2)

        if current_status not in {"completed", "complete", "done", "approved"}:
            if task_col1.button(
                "▶️ Start / Mark In Progress",
                key=f"start_lead_task_{selected_task['task_id']}"
            ):
                try:
                    update_assigned_task(
                        selected_task["task_id"],
                        {"status": "In Progress"}
                    )
                    st.success("Task marked In Progress.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Could not update task: {e}")

            if task_col2.button(
                "✅ Mark Task Completed",
                key=f"complete_lead_task_{selected_task['task_id']}"
            ):
                try:
                    update_assigned_task(
                        selected_task["task_id"],
                        {
                            "status": "Completed",
                            "completed_at": datetime.now(timezone.utc).isoformat()
                        }
                    )
                    st.success("Task marked Completed.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Could not complete task: {e}")
        else:
            st.success("This task is completed. Its task history is retained.")

st.divider()



# ==========================================
# APIFY CONFIGURATION
# ==========================================

def get_apify_token():
    try:
        return st.secrets.get("APIFY_API_TOKEN")
    except Exception:
        return None


# ==========================================
# LOAD LEADS
# ==========================================

def load_leads():
    try:
        response = (
            supabase.table("leads")
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )

        return response.data or []

    except Exception as e:
        st.error(f"Could not load leads: {e}")
        return []


leads = load_leads()


# ==========================================
# DASHBOARD METRICS
# ==========================================

total_leads = len(leads)

new_leads = sum(
    1 for lead in leads
    if str(lead.get("status", "")).lower() == "new"
)

qualified_leads = sum(
    1 for lead in leads
    if str(lead.get("status", "")).lower() == "qualified"
)

col1, col2, col3 = st.columns(3)

col1.metric("Total Leads", total_leads)
col2.metric("New Leads", new_leads)
col3.metric("Qualified Leads", qualified_leads)

st.divider()


# ==========================================
# NORMALIZE APIFY RESULTS
# ==========================================

def normalize_lead(item, niche, location):

    company_name = (
        item.get("title")
        or item.get("name")
        or item.get("companyName")
        or item.get("company_name")
    )

    website = (
        item.get("website")
        or item.get("websiteUrl")
        or item.get("url")
    )

    email = (
        item.get("email")
        or item.get("emailAddress")
    )

    if not email:
        emails = item.get("emails") or []

        if isinstance(emails, list) and emails:
            first_email = emails[0]

            if isinstance(first_email, dict):
                email = first_email.get("email")

            elif isinstance(first_email, str):
                email = first_email

    city = (
        item.get("city")
        or item.get("address")
        or location
    )

    if not company_name:
        return None

    return {
        "company_name": str(company_name).strip(),
        "website": str(website).strip() if website else None,
        "email": str(email).strip() if email else None,
        "niche": niche,
        "city": str(city).strip() if city else location,
        "status": "New"
    }


# ==========================================
# DUPLICATE CHECK AND SAVE
# ==========================================

def save_new_leads(new_leads):

    existing_response = (
        supabase.table("leads")
        .select("company_name, website, email, city")
        .execute()
    )

    existing = existing_response.data or []

    existing_keys = set()

    for lead in existing:

        website = (
            lead.get("website") or ""
        ).strip().lower().rstrip("/")

        email = (
            lead.get("email") or ""
        ).strip().lower()

        name = (
            lead.get("company_name") or ""
        ).strip().lower()

        city = (
            lead.get("city") or ""
        ).strip().lower()

        if website:
            existing_keys.add(("website", website))

        elif email:
            existing_keys.add(("email", email))

        elif name:
            existing_keys.add(("name", name, city))

    rows_to_insert = []

    for lead in new_leads:

        website = (
            lead.get("website") or ""
        ).strip().lower().rstrip("/")

        email = (
            lead.get("email") or ""
        ).strip().lower()

        name = (
            lead.get("company_name") or ""
        ).strip().lower()

        city = (
            lead.get("city") or ""
        ).strip().lower()

        if website:
            key = ("website", website)

        elif email:
            key = ("email", email)

        else:
            key = ("name", name, city)

        if key in existing_keys:
            continue

        existing_keys.add(key)
        rows_to_insert.append(lead)

    if rows_to_insert:
        supabase.table("leads").insert(
            rows_to_insert
        ).execute()

    return len(rows_to_insert)


# ==========================================
# GENERATE LEADS WITH APIFY
# ==========================================

st.subheader("🔍 Generate New Leads")

if selected_task:
    st.caption(
        "Working against the selected assigned task. "
        "Generated lead results will be saved to that task's output details."
    )
    with st.expander("Selected task instructions", expanded=True):
        st.write(selected_task.get("description") or "No instructions provided.")

with st.form("lead_generation_form"):

    niche = st.text_input(
        "Business Niche",
        placeholder="Example: Dental Clinics"
    )

    location = st.text_input(
        "Location",
        placeholder="Example: Riga, Latvia"
    )

    max_leads = st.number_input(
        "Maximum leads to collect",
        min_value=1,
        max_value=20,
        value=5,
        step=1
    )

    website_required = st.checkbox(
        "Prefer businesses with websites",
        value=True
    )

    email_required = st.checkbox(
        "Collect email addresses when available",
        value=True
    )

    generate = st.form_submit_button(
        "🚀 Generate Leads",
        type="primary"
    )


if generate:

    if not niche.strip() or not location.strip():

        st.warning(
            "Enter both business niche and location."
        )

    else:

        apify_token = get_apify_token()

        if not apify_token:

            st.error(
                "Apify token not found. Add APIFY_API_TOKEN "
                "to Streamlit Cloud Secrets."
            )

        else:

            st.info(
                "Connecting to Apify. Please wait..."
            )

            actor_url = (
                "https://api.apify.com/v2/acts/"
                "compass~crawler-google-places/"
                "run-sync-get-dataset-items"
            )

            actor_input = {
                "searchStringsArray": [niche.strip()],
                "locationQuery": location.strip(),
                "maxCrawledPlacesPerSearch": int(max_leads),
                "language": "en",
                "maxReviews": 0,
                "maxImages": 0
            }

            try:

                with st.spinner(
                    "Searching Google Maps businesses..."
                ):

                    apify_response = requests.post(
                        actor_url,
                        headers={
                            "Authorization": f"Bearer {apify_token}"
                        },
                        json=actor_input,
                        timeout=300
                    )

                if not apify_response.ok:

                    st.error(
                        f"Apify API error "
                        f"({apify_response.status_code}): "
                        f"{apify_response.text[:1000]}"
                    )

                else:

                    results = apify_response.json()

                    if not isinstance(results, list):

                        st.error(
                            "Unexpected Apify response. "
                            "Please check the Apify Actor output."
                        )

                    else:

                        normalized = []

                        for item in results:

                            lead = normalize_lead(
                                item,
                                niche.strip(),
                                location.strip()
                            )

                            if lead:

                                if (
                                    website_required
                                    and not lead["website"]
                                ):
                                    continue

                                normalized.append(lead)

                        if not normalized:

                            st.warning(
                                "No matching businesses found. "
                                "Try another niche or location."
                            )

                        else:

                            with st.spinner(
                                "Saving leads to Supabase..."
                            ):

                                saved_count = save_new_leads(
                                    normalized
                                )

                            if selected_task:
                                try:
                                    previous_output = selected_task.get("output_payload") or {}
                                    if isinstance(previous_output, str):
                                        try:
                                            previous_output = json.loads(previous_output)
                                        except Exception:
                                            previous_output = {}

                                    task_output = dict(previous_output)
                                    task_output.update({
                                        "lead_generation": {
                                            "niche": niche.strip(),
                                            "location": location.strip(),
                                            "businesses_found": len(normalized),
                                            "new_leads_saved": saved_count,
                                            "generated_at": datetime.now(timezone.utc).isoformat(),
                                            "leads": normalized
                                        }
                                    })

                                    update_assigned_task(
                                        selected_task["task_id"],
                                        {
                                            "status": "In Progress",
                                            "output_summary": (
                                                f"Found {len(normalized)} businesses; "
                                                f"saved {saved_count} new leads."
                                            ),
                                            "output_payload": task_output
                                        }
                                    )
                                except Exception as task_error:
                                    st.warning(
                                        "Leads were saved, but task output could not "
                                        f"be updated: {task_error}"
                                    )

                            st.success(
                                f"Collection complete! "
                                f"{len(normalized)} businesses found. "
                                f"{saved_count} new leads saved."
                            )

                            if saved_count < len(normalized):

                                st.info(
                                    f"{len(normalized) - saved_count} "
                                    "duplicate leads were skipped."
                                )

                            st.rerun()

            except requests.exceptions.Timeout:

                st.error(
                    "Apify request timed out. Try again with "
                    "a smaller lead limit."
                )

            except requests.exceptions.RequestException as e:

                st.error(
                    f"Apify connection error: {e}"
                )

            except Exception as e:

                st.error(
                    f"Lead collection failed: {e}"
                )


st.divider()


# ==========================================
# LEAD HISTORY
# ==========================================

st.subheader("📋 Lead History")

leads = load_leads()

if leads:

    df = pd.DataFrame(leads)

    display_columns = [
        column
        for column in [
            "company_name",
            "website",
            "email",
            "niche",
            "city",
            "status",
            "created_at"
        ]
        if column in df.columns
    ]

    st.dataframe(
        df[display_columns],
        use_container_width=True,
        hide_index=True
    )

    csv_data = df[display_columns].to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        "⬇️ Download Leads CSV",
        data=csv_data,
        file_name="seoforge_leads.csv",
        mime="text/csv"
    )

else:

    st.info("No leads saved yet.")
