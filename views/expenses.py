import hmac, os
import pandas as pd
import streamlit as st
from sqlalchemy import select
import db

st.title("Saved expenses")
password = os.getenv("ADMIN_PASSWORD")
if not password:
    st.error("Set ADMIN_PASSWORD in .env to open this page.")
    st.stop()
typed = st.text_input("Office password", type="password")
if not hmac.compare_digest(typed.encode(), password.encode()):
    if typed:
        st.error("Wrong password.")
    st.stop()

with db.session() as s:
    expenses = s.scalars(select(db.Expense).order_by(db.Expense.id.desc())).all()
    pending = s.scalars(select(db.Submission).where(db.Submission.status.in_(db.OPEN))).all()

if pending:
    st.warning(f"{len(pending)} message(s) still need attention. Check before paying.")
    for p in pending:
        with st.expander(f"#{p.id} {p.technician}, {p.created_at:%Y-%m-%d}, {p.status}"):
            st.text(p.text or "(photo only)")
            for a in p.attachments:
                st.image(a.data, width=250)

if not expenses:
    st.info("No saved expenses yet.")
    st.stop()

table = pd.DataFrame([{
    "id": e.id, "month": f"{e.submission.created_at:%Y-%m}",
    "date_utc": f"{e.submission.created_at:%Y-%m-%d}",
    "technician": e.submission.technician, "amount": e.amount_cents / 100,
    "currency": e.currency, "category": e.category, "description": e.description,
    "message_id": e.submission_id} for e in expenses])

month = st.selectbox("Month", sorted(table["month"].unique(), reverse=True))
view = table[table["month"] == month]
st.dataframe(view, hide_index=True)
st.subheader("Totals")
st.dataframe(view.groupby(["technician", "currency"], as_index=False)["amount"].sum(), hide_index=True)

# Stop spreadsheet programs from running text cells as formulas.
safe = view.map(lambda v: "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v)
st.download_button("Download CSV", safe.to_csv(index=False).encode("utf-8-sig"),
                   f"expenses-{month}.csv", "text/csv")

with st.expander("See the original message and receipt"):
    chosen = st.selectbox("Message ID", view["message_id"].unique())
    source = next(e.submission for e in expenses if e.submission_id == chosen)
    with db.session() as s:
        source = s.get(db.Submission, source.id)
    st.text(source.text or "(photo only)")
    for a in source.attachments:
        st.image(a.data, width=350)
