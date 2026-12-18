import streamlit as st
from datetime import date, datetime, timezone

from services.supabase_service import get_supabase_client


st.title("💳 Billing & Revenue")
st.caption("Manage client invoices, payments and agency revenue.")

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection not configured.")
    st.stop()


# LOAD DATA

def fetch_billing_records():
    result = (
        supabase.table("billing_records")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )
    return result.data or []


def fetch_clients():
    result = (
        supabase.table("clients")
        .select("id, company_name")
        .order("company_name")
        .execute()
    )
    return result.data or []


def effective_status(record):
    status = record.get("status") or "Pending"
    due_date = record.get("due_date")

    if status == "Pending" and due_date:
        try:
            if date.fromisoformat(str(due_date)[:10]) < date.today():
                return "Overdue"
        except ValueError:
            pass

    return status


try:
    records = fetch_billing_records()
    clients = fetch_clients()
except Exception as e:
    st.error(f"Could not load billing data: {e}")
    st.stop()


# REVENUE OVERVIEW

st.subheader("📊 Revenue Overview")

paid_records = [
    r for r in records
    if r.get("status") == "Paid"
]

pending_records = [
    r for r in records
    if effective_status(r) == "Pending"
]

overdue_records = [
    r for r in records
    if effective_status(r) == "Overdue"
]

total_revenue = sum(float(r.get("amount") or 0) for r in paid_records)
pending_amount = sum(float(r.get("amount") or 0) for r in pending_records)
overdue_amount = sum(float(r.get("amount") or 0) for r in overdue_records)

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Invoices", len(records))
c2.metric("Revenue Received", f"€{total_revenue:,.2f}")
c3.metric("Pending Payments", f"€{pending_amount:,.2f}")
c4.metric("Overdue Payments", f"€{overdue_amount:,.2f}")

st.caption(
    "Revenue is calculated from invoices marked Paid. "
    "Amounts are displayed in EUR; use EUR when adding invoices."
)

st.divider()


# ADD NEW INVOICE

st.subheader("➕ Create Invoice Record")

client_options = [
    f"{c['company_name']} ({c['id']})"
    for c in clients
]

with st.expander("Add a New Invoice"):

    with st.form("add_invoice_form"):

        if client_options:
            selected_client = st.selectbox(
                "Select Client",
                client_options
            )
            selected_client_data = clients[client_options.index(selected_client)]
            client_name = selected_client_data["company_name"]
            client_id = str(selected_client_data["id"])
        else:
            st.warning("No clients found. Add a client first.")
            client_name = ""
            client_id = None

        invoice_number = st.text_input(
            "Invoice Number",
            placeholder="INV-2026-001"
        )

        description = st.text_input(
            "Invoice Description",
            placeholder="Monthly SEO service"
        )

        amount = st.number_input(
            "Amount (EUR)",
            min_value=0.0,
            step=50.0,
            format="%.2f"
        )

        due_date = st.date_input(
            "Payment Due Date",
            value=date.today()
        )

        submitted = st.form_submit_button(
            "Save Invoice",
            use_container_width=True
        )

        if submitted:

            if not client_name:
                st.error("Please add a client before creating an invoice.")

            elif not invoice_number.strip():
                st.error("Please enter an invoice number.")

            elif amount <= 0:
                st.error("Invoice amount must be greater than zero.")

            else:
                try:
                    supabase.table("billing_records").insert({
                        "client_id": client_id,
                        "client_name": client_name,
                        "invoice_number": invoice_number.strip(),
                        "description": description.strip(),
                        "amount": amount,
                        "currency": "EUR",
                        "status": "Pending",
                        "due_date": due_date.isoformat()
                    }).execute()

                    st.success("Invoice record created successfully!")
                    st.rerun()

                except Exception as e:
                    st.error(f"Could not create invoice: {e}")


st.divider()


# INVOICE LIST

st.subheader("🧾 Invoice Management")

search = st.text_input(
    "Search by client or invoice number",
    placeholder="Search..."
)

status_filter = st.selectbox(
    "Filter by Payment Status",
    ["All Statuses", "Paid", "Pending", "Overdue", "Cancelled"]
)

filtered_records = []

for record in records:

    client = record.get("client_name") or ""
    invoice = record.get("invoice_number") or ""
    status = effective_status(record)

    if search.lower() not in (client + " " + invoice).lower():
        continue

    if status_filter != "All Statuses" and status != status_filter:
        continue

    filtered_records.append(record)


st.write(f"Showing {len(filtered_records)} invoice records")


if not filtered_records:
    st.info("No invoice records found.")

for record in filtered_records:

    record_id = record.get("id")
    invoice_number = record.get("invoice_number") or "No invoice number"
    client_name = record.get("client_name") or "Unknown Client"
    amount = float(record.get("amount") or 0)
    status = effective_status(record)

    with st.container(border=True):

        col1, col2 = st.columns([3, 1])

        with col1:
            st.subheader(invoice_number)
            st.write(f"**Client:** {client_name}")
            st.write(f"**Amount:** €{amount:,.2f}")

        with col2:
            if status == "Paid":
                st.success("Paid")
            elif status == "Overdue":
                st.error("Overdue")
            elif status == "Cancelled":
                st.warning("Cancelled")
            else:
                st.info("Pending")

        with st.expander("View Invoice Details"):

            st.write("**Description:**", record.get("description") or "—")
            st.write("**Client ID:**", record.get("client_id") or "—")
            st.write("**Currency:**", record.get("currency") or "EUR")
            st.write("**Due Date:**", record.get("due_date") or "—")
            st.write("**Created:**", record.get("created_at") or "—")
            st.write("**Paid At:**", record.get("paid_at") or "—")

            st.divider()

            st.write("**Update Payment Status**")

            current_status = record.get("status") or "Pending"

            new_status = st.selectbox(
                "Payment Status",
                ["Pending", "Paid", "Overdue", "Cancelled"],
                index=["Pending", "Paid", "Overdue", "Cancelled"].index(
                    current_status
                ) if current_status in [
                    "Pending", "Paid", "Overdue", "Cancelled"
                ] else 0,
                key=f"billing_status_{record_id}"
            )

            if st.button(
                "Save Status",
                key=f"save_billing_{record_id}"
            ):

                update_data = {"status": new_status}

                if new_status == "Paid":
                    update_data["paid_at"] = datetime.now(
                        timezone.utc
                    ).isoformat()
                else:
                    update_data["paid_at"] = None

                try:
                    (
                        supabase.table("billing_records")
                        .update(update_data)
                        .eq("id", record_id)
                        .execute()
                    )

                    st.success("Payment status updated!")
                    st.rerun()

                except Exception as e:
                    st.error(f"Could not update payment status: {e}")


st.divider()

if st.button("🔄 Refresh Billing"):
    st.rerun()


st.caption(
    "SEOForge AI | Admin Billing & Revenue Management"
)
