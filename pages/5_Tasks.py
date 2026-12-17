import streamlit as st
st.title("🗂️ Task & Deliverable Management")
if "tasks" not in st.session_state:
    st.session_state.tasks = []
task = st.text_input("New task")
owner = st.selectbox("Assign to", [
    "AGT-01 SEO Director", "AGT-02 Lead Generator", "AGT-03 SEO Strategist",
    "AGT-04 Analytics Specialist", "AGT-05 SEO Executive",
    "AGT-06 Technical SEO", "AGT-07 Content Writer", "AGT-08 Link Building"
])
if st.button("Add task"):
    if task.strip():
        st.session_state.tasks.append({"task": task.strip(), "owner": owner, "status": "Pending review"})
for item in st.session_state.tasks:
    st.write(f"**{item['task']}** — {item['owner']} · {item['status']}")
st.caption("This page currently uses session state for demonstration; persistent task storage needs Supabase setup.")
