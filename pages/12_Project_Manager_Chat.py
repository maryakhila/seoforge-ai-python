
import streamlit as st
from services.supabase_service import get_supabase_client
from services.gemini_service import generate_text


st.set_page_config(
    page_title="Project Manager Chat | SEOForge AI",
    page_icon="💬",
    layout="wide"
)

st.title("💬 Project Manager Chat")
st.caption("Chat directly with AGT-02 — AI Project Manager")

supabase = get_supabase_client()

if supabase is None:
    st.error("Supabase connection failed. Please check your settings.")
    st.stop()


def get_chat_history():
    try:
        result = (
            supabase.table("manager_chat_messages")
            .select("*")
            .order("created_at", desc=False)
            .execute()
        )
        return result.data or []
    except Exception as e:
        st.error(f"Could not load chat history: {e}")
        return []


def save_message(sender, message):
    result = (
        supabase.table("manager_chat_messages")
        .insert({
            "sender": sender,
            "message": message
        })
        .execute()
    )
    return result.data


def create_manager_reply(history, admin_message):
    conversation = ""

    for item in history[-15:]:
        role = (
            "Admin"
            if item["sender"] == "admin"
            else "Project Manager"
        )
        conversation += f"{role}: {item['message']}\n"

    prompt = f"""
You are AGT-02, the AI Project Manager of SEOForge AI.

Your responsibilities:
1. Prepare SEO project workplans.
2. Draft client proposals.
3. Plan and coordinate tasks for AGT-01.
4. Coordinate AGT-03 to AGT-08.
5. Monitor project progress using available information.
6. Report project status to the Admin.
7. Recommend next actions.

Agent team:
AGT-01: Lead Generator Agent
AGT-02: Project Manager Agent (You)
AGT-03: Agency Web Developer Agent
AGT-04: SEO Specialist / Coordinator Agent
AGT-05: Technical SEO Agent
AGT-06: SEO Content Strategist & Writer Agent
AGT-07: Link Building & Digital PR Agent
AGT-08: AI Search (AEO/GEO) & Local SEO Agent

Important rules:
- Speak professionally and clearly.
- You are an AI Project Manager, not a human.
- Do not claim that a task was executed, a proposal was sent,
  or an external integration was used unless it actually happened.
- You can prepare plans and recommendations.
- If an action is not connected or implemented, explain that honestly.
- Keep responses practical and concise.

Previous conversation:
{conversation}

Admin's latest message:
{admin_message}

Reply as AGT-02 Project Manager:
"""

    response = generate_text(prompt)

    if isinstance(response, str):
        return response.strip()

    return str(response).strip()


# DISPLAY CHAT HISTORY

history = get_chat_history()

for item in history:
    role = (
        "user"
        if item["sender"] == "admin"
        else "assistant"
    )

    with st.chat_message(role):
        if role == "assistant":
            st.caption("AGT-02 · Project Manager")
        else:
            st.caption("Admin")

        st.write(item["message"])


# CHAT INPUT

admin_message = st.chat_input(
    "Message AGT-02 Project Manager..."
)

if admin_message:
    try:
        # Save Admin message
        save_message("admin", admin_message)

        with st.spinner("AGT-02 is thinking..."):
            updated_history = get_chat_history()

            reply = create_manager_reply(
                updated_history,
                admin_message
            )

            if not reply:
                raise ValueError("Project Manager returned an empty response.")

            # Save Project Manager reply
            save_message("project_manager", reply)

        st.rerun()

    except Exception as e:
        st.error(f"Message failed: {e}")
