from decimal import Decimal
import pandas as pd
import streamlit as st
import db
import logs
from extractor import CATEGORIES, process

MAX_BYTES = 5 * 1024 * 1024

def analyse(sub_id):
    with st.status("Reading your expense...", expanded=True) as box:
        with logs.capture(box.text) as lines:
            process(sub_id)
    st.session_state.last_log = "\n".join(lines)
    st.rerun()

def set_status(sub_id, status):
    with db.session() as s, s.begin():
        s.get(db.Submission, sub_id).status = status

def save(sub_id, revision, table):
    rows = table.to_dict("records")
    if not rows:
        return st.error("Nothing to save. Add a row first.")
    for r in rows:
        if pd.isna(r["amount"]) or r["amount"] <= 0 or pd.isna(r["category"]) or pd.isna(r["currency"]):
            return st.error("Every row needs an amount above 0, a currency and a category.")
    with db.session() as s, s.begin():
        sub = s.get(db.Submission, sub_id)
        if sub.status != "review" or sub.revision != revision:
            return st.error("This changed in another tab. Refresh the page.")
        for r in rows:
            sub.expenses.append(db.Expense(
                amount_cents=int(round(Decimal(str(r["amount"])) * 100)),
                currency=r["currency"].strip().upper(), category=r["category"],
                description="" if pd.isna(r["description"]) else r["description"]))
        sub.status = "saved"
    st.rerun()

st.title("Report an expense")
name = st.sidebar.text_input("Your name or employee ID").strip().lower()
if not name:
    st.info("Enter your name or ID in the sidebar to start.")
    st.stop()

if warning := st.session_state.pop("warning", None):
    st.error(warning)

for sub in db.recent(name):
    with st.chat_message("user"):
        st.text(sub.text or "(photo)")
        for a in sub.attachments:
            st.image(a.data, width=220)
    with st.chat_message("assistant"):
        if sub.status == "saved":
            st.success("Saved: " + ", ".join(
                f"{e.amount_cents / 100:.2f} {e.currency} ({e.category})" for e in sub.expenses))
        elif sub.status == "cancelled":
            st.caption("Cancelled. Nothing was saved.")
        elif sub.status in ("failed", "received"):
            st.error("NOT saved as an expense. I could not read it. "
                     "Your message and photos are kept; press Try again.")
            if sub.error:
                st.caption(sub.error)
            if st.button("Try again", key=f"retry{sub.id}"):
                analyse(sub.id)
        else:
            st.warning("Not saved yet. Check the numbers, then press Confirm.")
            if sub.draft["question"]:
                st.text(sub.draft["question"])
            frame = pd.DataFrame(sub.draft["items"],
                                 columns=["amount", "currency", "category", "description"])
            frame["amount"] = frame["amount"].astype(float)
            table = st.data_editor(
                frame, num_rows="dynamic", key=f"edit{sub.id}_{sub.revision}",
                column_config={
                    "amount": st.column_config.NumberColumn(min_value=0.01, format="%.2f"),
                    "currency": st.column_config.TextColumn(default="EGP"),
                    "category": st.column_config.SelectboxColumn(options=CATEGORIES)})
            if st.button("Confirm and save", key=f"ok{sub.id}", type="primary"):
                save(sub.id, sub.revision, table)
        if sub.status in db.OPEN and st.button("Cancel", key=f"no{sub.id}"):
            set_status(sub.id, "cancelled")
            st.rerun()

if last_log := st.session_state.get("last_log"):
    with st.expander("Log of the last request"):
        st.code(last_log, language=None)

message = st.chat_input("e.g. دفعت 120 بنزين", accept_file="multiple",
                        file_type=["jpg", "jpeg", "png", "webp"])
if message:
    good = [(f.type, f.getvalue()) for f in message.files if f.size <= MAX_BYTES]
    if len(good) < len(message.files):
        st.session_state.warning = "A photo over 5 MB was NOT attached. Send a smaller one."
    if message.text.strip() or good:
        try:
            sub_id = db.add_message(name, message.text.strip(), good)
        except Exception:
            st.error("Your message was NOT received. Please send it again:")
            st.code(message.text or "(photo)")
            st.stop()
        analyse(sub_id)
    st.rerun()
