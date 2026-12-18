
import streamlit as st
from datetime import date

from services.supabase_service import get_supabase_client
from services.orchestrator import create_work_plan


st.set_page_config(
    page_title="Project Manager - Work Plans",
    page_icon="📋",
    layout="wide"
)


st.title("📋 Project Manager Work Plans")

st.caption(
    "Generate and monitor AI Employee work plans."
)


# DATABASE CONNECTION

supabase = get_supabase_client()


if supabase is None:

    st.error("Supabase connection is not configured.")
    st.stop()


# LOAD CLIENTS

def get_clients():

    try:
        result = (
            supabase.table("clients")
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )

        return result.data or []

    except Exception as e:

        st.error(f"Could not load clients: {e}")
        return []


clients = get_clients()


# TABS

tab1, tab2 = st.tabs([
    "Generate Work Plan",
    "Saved Work Plans"
])


# GENERATE WORK PLAN

with tab1:

    st.subheader("Create New Work Plan")

    if not clients:

        st.warning(
            "No clients found. Add a client from the Admin dashboard first."
        )

    else:

        client_options = {
            f"{c.get('company_name', 'Unnamed Client')} ({c.get('id')})": c
            for c in clients
        }

        selected_client_name = st.selectbox(
            "Select Client",
            list(client_options.keys())
        )

        selected_client = client_options[selected_client_name]

        website = st.text_input(
            "Client Website",
            value=selected_client.get("website") or ""
        )

        objective = st.text_area(
            "Project Objective",
            placeholder="Example: Improve organic traffic and increase keyword rankings."
        )

        deadline = st.date_input(
            "Project Deadline",
            value=date.today()
        )

        generate_button = st.button(
            "Generate Work Plan",
            type="primary",
            use_container_width=True
        )

        if generate_button:

            if not website or not objective:

                st.error(
                    "Please enter the website and project objective."
                )

            else:

                with st.spinner(
                    "Gemini is preparing the work plan..."
                ):

                    try:

                        plan = create_work_plan(
                            client=selected_client.get("company_name"),
                            website=website,
                            objective=objective,
                            deadline=str(deadline)
                        )

                        if plan:

                            st.session_state["generated_work_plan"] = plan
                            st.session_state["work_plan_client_id"] = str(
                                selected_client.get("id")
                            )

                            st.success(
                                "Work plan generated and submitted for monitoring!"
                            )

                        else:

                            st.error(
                                "Work plan generation failed."
                            )

                    except Exception as e:

                        st.error(
                            f"Work plan generation error: {e}"
                        )


    # DISPLAY GENERATED PLAN

    if "generated_work_plan" in st.session_state:

        st.divider()

        st.subheader("Generated Work Plan")

        plan = st.session_state["generated_work_plan"]

        if isinstance(plan, dict):

            tasks = plan.get("tasks", [])

            if tasks:

                for index, task in enumerate(tasks, start=1):

                    with st.expander(
                        f"Task {index}: {task.get('title', 'Untitled')}",
                        expanded=False
                    ):

                        st.write(
                            "**Agent:**",
                            task.get("agent_id", "Not assigned")
                        )

                        st.write(
                            "**Description:**",
                            task.get("description", "")
                        )

                        st.write(
                            "**Priority:**",
                            task.get("priority", "Normal")
                        )

                        st.write(
                            "**Status:**",
                            task.get("status", "Planned")
                        )

            else:

                st.json(plan)

        elif isinstance(plan, list):

            for index, task in enumerate(plan, start=1):

                st.write(f"Task {index}")

                st.json(task)

        else:

            st.write(plan)

        st.info(
            "Tasks are stored as planned work. "
            "Automatic AI Employee execution is not yet implemented."
        )


# SAVED WORK PLANS

with tab2:

    st.subheader("Saved Work Plans")

    try:

        result = (
            supabase.table("agent_tasks")
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )

        saved_tasks = result.data or []

        if saved_tasks:

            st.write(
                f"Total tasks: {len(saved_tasks)}"
            )

            for task in saved_tasks:

                with st.expander(
                    f"{task.get('agent_id', 'Agent')} — "
                    f"{task.get('title', 'Untitled Task')}"
                ):

                    st.write(
                        "**Task ID:**",
                        task.get("task_id")
                    )

                    st.write(
                        "**Status:**",
                        task.get("status", "Unknown")
                    )

                    st.write(
                        "**Priority:**",
                        task.get("priority", "Normal")
                    )

                    st.write(
                        "**Description:**",
                        task.get("description") or "No description"
                    )

                    st.write(
                        "**Output:**",
                        task.get("output_summary") or "Not completed yet"
                    )

        else:

            st.info("No saved work plans available.")

    except Exception as e:

        st.error(
            f"Could not load saved work plans: {e}"
        )

