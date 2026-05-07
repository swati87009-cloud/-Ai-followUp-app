import streamlit as st
import pandas as pd
import os
import requests
from datetime import datetime
import uuid

st.set_page_config(page_title="AI Follow-up Assistant", layout="centered")

# API KEY (SAFE)
API_KEY = os.getenv("API_KEY") or st.secrets["API_KEY"]

# SESSION INIT
if "user" not in st.session_state:
    st.session_state.user = None
if "user_id" not in st.session_state:
    st.session_state.user_id = None
if "msg" not in st.session_state:
    st.session_state.msg = ""

# LOGIN
if st.session_state.user is None:
    st.title("🔐 Login")

    name = st.text_input("Enter your name")
    user_id = st.text_input("Create / Enter User ID")

    st.info("Use same Name + User ID to access your data later")

    if st.button("Start"):
        if name and user_id:
            st.session_state.user = name
            st.session_state.user_id = user_id
            st.rerun()
        else:
            st.warning("Fill both fields")

    st.stop()

# UNIQUE FILE PER USER
FILE = f"{st.session_state.user}_{st.session_state.user_id}_clients.csv"

# LOAD DATA
if os.path.exists(FILE):
    df = pd.read_csv(FILE)
    if "last_message_date" in df.columns:
        df["last_message_date"] = pd.to_datetime(df["last_message_date"]).dt.date
else:
    df = pd.DataFrame(columns=["id","name","last_message","last_message_date","status"])

# SIDEBAR
st.sidebar.title(f"👤 {st.session_state.user}")

if st.sidebar.button("Logout"):
    st.session_state.clear()
    st.rerun()

page = st.sidebar.radio("Navigate", ["Dashboard","Add Client","Clients"])

# SUCCESS MESSAGE
if st.session_state.msg:
    st.success(st.session_state.msg)
    st.session_state.msg = ""

# AI FUNCTION
def generate_replies(message, name):
    url = "https://api.groq.com/openai/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    prompt = f"""
Client: {name}
Message: {message}

Give 3 short replies:
1. Friendly
2. Value-based
3. Closing
"""

    data = {
        "model": "llama-3.1-8b-instant",
        "messages": [{"role": "user", "content": prompt}]
    }

    response = requests.post(url, headers=headers, json=data)
    result = response.json()

    return result["choices"][0]["message"]["content"]

# DASHBOARD
if page == "Dashboard":
    st.title("📊 Dashboard")

    total = len(df)
    active = len(df[df["status"] == "Not Replied"])
    replied = len(df[df["status"] == "Replied"])
    closed = len(df[df["status"] == "Closed"])

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total", total)
    col2.metric("Active", active)
    col3.metric("Replied", replied)
    col4.metric("Closed", closed)

    st.subheader("Clients Overview")
    for _, row in df.iterrows():
        st.write(f"{row['name']} - {row['status']} | 📅 {row['last_message_date']}")

# ADD CLIENT
elif page == "Add Client":
    st.title("➕ Add Client")

    with st.form("form"):
        name = st.text_input("Client Name")
        message = st.text_area("Last Message")
        date = st.date_input("Date")

        submit = st.form_submit_button("Save")

        if submit:
            if name and message:
                new = pd.DataFrame([{
                    "id": str(uuid.uuid4()),
                    "name": name,
                    "last_message": message,
                    "last_message_date": date,
                    "status": "Not Replied"
                }])

                df = pd.concat([df, new], ignore_index=True)
                df.to_csv(FILE, index=False)

                st.success("✅ Client Added")
            else:
                st.error("Fill all fields")

# CLIENTS
elif page == "Clients":
    st.title("📋 Clients")

    for _, row in df.iterrows():
        st.subheader(row["name"])

        if st.button("Generate Reply", key=f"gen_{row['id']}"):
            reply = generate_replies(row["last_message"], row["name"])
            st.code(reply)

        col1, col2, col3 = st.columns(3)

        if col1.button("Replied", key=f"rep_{row['id']}"):
            df.loc[df["id"] == row["id"], "status"] = "Replied"
            df.to_csv(FILE, index=False)
            st.session_state.msg = "Marked Replied"
            st.rerun()

        if col2.button("Closed", key=f"close_{row['id']}"):
            df.loc[df["id"] == row["id"], "status"] = "Closed"
            df.to_csv(FILE, index=False)
            st.session_state.msg = "Closed"
            st.rerun()

        if col3.button("Delete", key=f"del_{row['id']}"):
            df = df[df["id"] != row["id"]]
            df.to_csv(FILE, index=False)
            st.session_state.msg = "Deleted"
            st.rerun()

        st.divider()