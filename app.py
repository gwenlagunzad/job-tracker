import streamlit as st
import pandas as pd
from datetime import date, datetime
from supabase import create_client, Client
import os

# Page config - must be first
st.set_page_config(
    page_title="Job Application Tracker",
    page_icon="💼",
    layout="wide"
)

# Supabase setup
SUPABASE_URL = st.secrets.get("SUPABASE_URL", os.environ.get("SUPABASE_URL", ""))
SUPABASE_KEY = st.secrets.get("SUPABASE_KEY", os.environ.get("SUPABASE_KEY", ""))

if not SUPABASE_URL or not SUPABASE_KEY:
    st.error("⚠️ Please configure Supabase credentials in .streamlit/secrets.toml")
    st.code('''# .streamlit/secrets.toml
SUPABASE_URL = "your-project-url"
SUPABASE_KEY = "your-anon-key"''', language="toml")
    st.stop()

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# Status options
STATUS_OPTIONS = ["Applied", "Interviewing", "Offer", "Rejected", "Withdrawn"]
STATUS_COLORS = {
    "Applied": "🔵",
    "Interviewing": "🟡",
    "Offer": "🟢",
    "Rejected": "🔴",
    "Withdrawn": "⚪"
}

# Initialize session state
if "user" not in st.session_state:
    st.session_state.user = None

# Database functions
def add_application(user_id: str, company: str, role: str, status: str, date_applied: date, notes: str):
    """Add a new job application."""
    supabase.table("applications").insert({
        "user_id": user_id,
        "company": company,
        "role": role,
        "status": status,
        "date_applied": date_applied.isoformat(),
        "notes": notes
    }).execute()

def get_user_applications(user_id: str):
    """Retrieve all applications for a user."""
    response = supabase.table("applications").select("*").eq("user_id", user_id).execute()
    return pd.DataFrame(response.data) if response.data else pd.DataFrame()

def update_application_status(app_id: int, new_status: str):
    """Update the status of an application."""
    supabase.table("applications").update({
        "status": new_status,
        "updated_at": datetime.now().isoformat()
    }).eq("id", app_id).execute()

def delete_application(app_id: int):
    """Delete an application."""
    supabase.table("applications").delete().eq("id", app_id).execute()

# Authentication functions
def sign_up(email: str, password: str):
    """Sign up a new user."""
    try:
        response = supabase.auth.sign_up({"email": email, "password": password})
        if response.user:
            return response.user, None
        return None, "Sign up failed. Please try again."
    except Exception as e:
        return None, str(e)

def sign_in(email: str, password: str):
    """Sign in an existing user."""
    try:
        response = supabase.auth.sign_in_with_password({"email": email, "password": password})
        if response.user:
            return response.user, None
        return None, "Invalid credentials."
    except Exception as e:
        return None, str(e)

def sign_out():
    """Sign out the current user."""
    supabase.auth.sign_out()
    st.session_state.user = None

# Authentication UI
def show_auth_page():
    """Display the authentication page."""
    st.title("💼 Job Application Tracker")
    st.markdown("Track your job applications in one place.")
    st.markdown("---")
    
    tab1, tab2 = st.tabs(["🔑 Sign In", "📝 Sign Up"])
    
    with tab1:
        with st.form("signin_form"):
            email = st.text_input("Email", key="signin_email")
            password = st.text_input("Password", type="password", key="signin_password")
            submitted = st.form_submit_button("Sign In", use_container_width=True)
            
            if submitted:
                if email and password:
                    user, error = sign_in(email, password)
                    if user:
                        st.session_state.user = user
                        st.rerun()
                    else:
                        st.error(f"❌ {error}")
                else:
                    st.error("Please fill in all fields.")
    
    with tab2:
        with st.form("signup_form"):
            email = st.text_input("Email", key="signup_email")
            password = st.text_input("Password", type="password", key="signup_password")
            password2 = st.text_input("Confirm Password", type="password", key="signup_password2")
            submitted = st.form_submit_button("Sign Up", use_container_width=True)
            
            if submitted:
                if email and password and password2:
                    if password != password2:
                        st.error("Passwords do not match.")
                    elif len(password) < 6:
                        st.error("Password must be at least 6 characters.")
                    else:
                        user, error = sign_up(email, password)
                        if user:
                            st.success("✅ Account created! Please sign in.")
                        else:
                            st.error(f"❌ {error}")
                else:
                    st.error("Please fill in all fields.")

# Main app UI
def show_main_app():
    """Display the main application."""
    user = st.session_state.user
    
    # Header with logout
    col_title, col_user = st.columns([3, 1])
    with col_title:
        st.title("💼 Job Application Tracker")
    with col_user:
        st.markdown(f"**{user.email}**")
        if st.button("🚪 Sign Out"):
            sign_out()
            st.rerun()
    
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
                    add_application(user.id, company, role, status, date_applied, notes)
                    st.success(f"✅ Added application for {role} at {company}!")
                    st.rerun()
                else:
                    st.error("Please fill in Company and Role fields.")
    
    # Main content area
    col1, col2 = st.columns([3, 1])
    
    with col2:
        st.subheader("🔍 Filters")
        
        status_filter = st.multiselect(
            "Filter by Status",
            options=STATUS_OPTIONS,
            default=[]
        )
        
        sort_by = st.selectbox(
            "Sort by",
            options=["Date Applied (Newest)", "Date Applied (Oldest)", "Status", "Company"]
        )
    
    with col1:
        st.subheader("📋 Your Applications")
        
        df = get_user_applications(user.id)
        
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
    
    # Sidebar stats
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📈 Quick Stats")
    all_apps = get_user_applications(user.id)
    if not all_apps.empty:
        st.sidebar.metric("Total Applications", len(all_apps))
        active = len(all_apps[all_apps["status"].isin(["Applied", "Interviewing"])])
        st.sidebar.metric("Active Applications", active)

# Main app logic
if st.session_state.user is None:
    show_auth_page()
else:
    show_main_app()
