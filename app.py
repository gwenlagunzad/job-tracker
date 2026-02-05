import streamlit as st
import sqlite3
import pandas as pd
from datetime import date, datetime

# Database setup
DB_PATH = "job_applications.db"

def get_connection():
    """Create a database connection."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    return conn

def init_db():
    """Initialize the database with the applications table."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            status TEXT NOT NULL,
            date_applied DATE NOT NULL,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def add_application(company: str, role: str, status: str, date_applied: date, notes: str):
    """Add a new job application."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO applications (company, role, status, date_applied, notes)
        VALUES (?, ?, ?, ?, ?)
    """, (company, role, status, date_applied.isoformat(), notes))
    conn.commit()
    conn.close()

def get_all_applications():
    """Retrieve all applications."""
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM applications", conn)
    conn.close()
    return df

def update_application_status(app_id: int, new_status: str):
    """Update the status of an application."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE applications 
        SET status = ?, updated_at = ?
        WHERE id = ?
    """, (new_status, datetime.now().isoformat(), app_id))
    conn.commit()
    conn.close()

def delete_application(app_id: int):
    """Delete an application."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM applications WHERE id = ?", (app_id,))
    conn.commit()
    conn.close()

# Status options
STATUS_OPTIONS = ["Applied", "Interviewing", "Offer", "Rejected", "Withdrawn"]
STATUS_COLORS = {
    "Applied": "🔵",
    "Interviewing": "🟡",
    "Offer": "🟢",
    "Rejected": "🔴",
    "Withdrawn": "⚪"
}

# Initialize database
init_db()

# Page config
st.set_page_config(
    page_title="Job Application Tracker",
    page_icon="💼",
    layout="wide"
)

st.title("💼 Job Application Tracker")
st.markdown("---")

# Sidebar for adding new applications
with st.sidebar:
    st.header("➕ Add New Application")
    
    with st.form("add_application_form", clear_on_submit=True):
        company = st.text_input("Company Name*", placeholder="e.g., Google")
        role = st.text_input("Role/Position*", placeholder="e.g., Software Engineer")
        status = st.selectbox("Status", STATUS_OPTIONS)
        date_applied = st.date_input("Date Applied", value=date.today())
        notes = st.text_area("Notes", placeholder="Interview contacts, job link, etc.")
        
        submitted = st.form_submit_button("Add Application", use_container_width=True)
        
        if submitted:
            if company and role:
                add_application(company, role, status, date_applied, notes)
                st.success(f"✅ Added application for {role} at {company}!")
                st.rerun()
            else:
                st.error("Please fill in Company and Role fields.")

# Main content area
col1, col2 = st.columns([3, 1])

with col2:
    st.subheader("🔍 Filters")
    
    # Status filter
    status_filter = st.multiselect(
        "Filter by Status",
        options=STATUS_OPTIONS,
        default=[]
    )
    
    # Sort options
    sort_by = st.selectbox(
        "Sort by",
        options=["Date Applied (Newest)", "Date Applied (Oldest)", "Status", "Company"]
    )

with col1:
    st.subheader("📋 Your Applications")
    
    # Get applications
    df = get_all_applications()
    
    if df.empty:
        st.info("No applications yet. Add your first application using the sidebar!")
    else:
        # Apply status filter
        if status_filter:
            df = df[df["status"].isin(status_filter)]
        
        # Apply sorting
        if sort_by == "Date Applied (Newest)":
            df = df.sort_values("date_applied", ascending=False)
        elif sort_by == "Date Applied (Oldest)":
            df = df.sort_values("date_applied", ascending=True)
        elif sort_by == "Status":
            df = df.sort_values("status")
        elif sort_by == "Company":
            df = df.sort_values("company")
        
        # Display stats
        st.markdown("### 📊 Statistics")
        stat_cols = st.columns(len(STATUS_OPTIONS))
        for i, status in enumerate(STATUS_OPTIONS):
            count = len(df[df["status"] == status])
            stat_cols[i].metric(f"{STATUS_COLORS[status]} {status}", count)
        
        st.markdown("---")
        
        # Display applications as cards
        if df.empty:
            st.warning("No applications match the selected filters.")
        else:
            for _, row in df.iterrows():
                with st.container():
                    col_info, col_status, col_actions = st.columns([3, 1, 1])
                    
                    with col_info:
                        st.markdown(f"### {STATUS_COLORS.get(row['status'], '⚪')} {row['company']}")
                        st.markdown(f"**Role:** {row['role']}")
                        st.markdown(f"**Applied:** {row['date_applied']}")
                        if row['notes']:
                            with st.expander("📝 Notes"):
                                st.write(row['notes'])
                    
                    with col_status:
                        new_status = st.selectbox(
                            "Status",
                            options=STATUS_OPTIONS,
                            index=STATUS_OPTIONS.index(row['status']),
                            key=f"status_{row['id']}"
                        )
                        if new_status != row['status']:
                            if st.button("Update", key=f"update_{row['id']}"):
                                update_application_status(row['id'], new_status)
                                st.success("Status updated!")
                                st.rerun()
                    
                    with col_actions:
                        if st.button("🗑️ Delete", key=f"delete_{row['id']}"):
                            delete_application(row['id'])
                            st.rerun()
                    
                    st.markdown("---")

# Footer
st.sidebar.markdown("---")
st.sidebar.markdown("### 📈 Quick Stats")
all_apps = get_all_applications()
if not all_apps.empty:
    st.sidebar.metric("Total Applications", len(all_apps))
    active = len(all_apps[all_apps["status"].isin(["Applied", "Interviewing"])])
    st.sidebar.metric("Active Applications", active)
