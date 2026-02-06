import streamlit as st
import pandas as pd
from datetime import date, datetime
from supabase import create_client, Client
import os

# Page config - must be first
st.set_page_config(
    page_title="JobTracker",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for modern design
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    
    .stApp {
        font-family: 'Inter', sans-serif;
        background: #f8fafc;
    }
    
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    .main .block-container {
        padding: 2rem 3rem;
        max-width: 1400px;
    }
    
    .main-header {
        font-size: 2rem;
        font-weight: 700;
        color: #1e293b;
        margin-bottom: 0.25rem;
    }
    
    .sub-header {
        font-size: 1rem;
        color: #64748b;
        margin-bottom: 1.5rem;
    }
    
    .stat-card {
        background: white;
        border-radius: 16px;
        padding: 1.25rem 1.5rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        border-left: 4px solid;
    }
    
    .stat-card.total { border-left-color: #6366f1; }
    .stat-card.applied { border-left-color: #3b82f6; }
    .stat-card.interview { border-left-color: #f59e0b; }
    .stat-card.offer { border-left-color: #10b981; }
    
    .stat-number {
        font-size: 2rem;
        font-weight: 700;
        color: #1e293b;
    }
    
    .stat-label {
        font-size: 0.875rem;
        color: #64748b;
        margin-top: 0.25rem;
    }
    
    .job-card {
        background: white;
        border-radius: 12px;
        padding: 1rem;
        margin-bottom: 0.75rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
        border: 1px solid #e2e8f0;
        transition: all 0.2s;
    }
    
    .job-card:hover {
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        transform: translateY(-1px);
    }
    
    .company-name {
        font-size: 0.95rem;
        font-weight: 600;
        color: #1e293b;
    }
    
    .role-name {
        font-size: 0.85rem;
        color: #64748b;
        margin: 0.25rem 0;
    }
    
    .date-text {
        font-size: 0.75rem;
        color: #94a3b8;
    }
    
    .status-badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 50px;
        font-size: 0.7rem;
        font-weight: 600;
        text-transform: uppercase;
    }
    
    .badge-applied { background: #dbeafe; color: #1d4ed8; }
    .badge-interviewing { background: #fef3c7; color: #b45309; }
    .badge-offer { background: #d1fae5; color: #047857; }
    .badge-rejected { background: #fee2e2; color: #b91c1c; }
    .badge-withdrawn { background: #f1f5f9; color: #475569; }
    
    .kanban-column {
        background: #f1f5f9;
        border-radius: 12px;
        padding: 0.75rem;
        min-height: 450px;
    }
    
    .kanban-header {
        font-size: 0.8rem;
        font-weight: 600;
        color: #475569;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        padding: 0.5rem;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    
    .count-pill {
        background: #cbd5e1;
        color: #475569;
        padding: 0.125rem 0.5rem;
        border-radius: 50px;
        font-size: 0.7rem;
    }
    
    .add-form {
        background: white;
        border-radius: 16px;
        padding: 1.5rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        margin-bottom: 1.5rem;
    }
    
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea {
        border-radius: 8px !important;
        border: 1.5px solid #e2e8f0 !important;
        font-size: 0.9rem !important;
    }
    
    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: #6366f1 !important;
        box-shadow: 0 0 0 3px rgba(99,102,241,0.1) !important;
    }
    
    .stButton > button {
        border-radius: 8px;
        font-weight: 600;
        font-size: 0.875rem;
        padding: 0.5rem 1rem;
    }
    
    .stButton > button[kind="primary"] {
        background: #6366f1;
        color: white;
        border: none;
    }
    
    .stButton > button[kind="primary"]:hover {
        background: #4f46e5;
    }
    
    div[data-testid="stExpander"] {
        background: white;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
    }
    
    .empty-state {
        text-align: center;
        padding: 3rem;
        color: #94a3b8;
    }
    
    .user-menu {
        display: flex;
        align-items: center;
        gap: 1rem;
        justify-content: flex-end;
    }
    
    .user-email {
        color: #64748b;
        font-size: 0.875rem;
    }
</style>
""", unsafe_allow_html=True)

# Supabase setup
SUPABASE_URL = st.secrets.get("SUPABASE_URL", os.environ.get("SUPABASE_URL", ""))
SUPABASE_KEY = st.secrets.get("SUPABASE_KEY", os.environ.get("SUPABASE_KEY", ""))

if not SUPABASE_URL or not SUPABASE_KEY:
    st.error("⚠️ Please configure Supabase credentials")
    st.stop()

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# Config
STATUS_CONFIG = {
    "Applied": {"icon": "📤", "badge": "badge-applied"},
    "Interviewing": {"icon": "💬", "badge": "badge-interviewing"},
    "Offer": {"icon": "🎉", "badge": "badge-offer"},
    "Rejected": {"icon": "❌", "badge": "badge-rejected"},
    "Withdrawn": {"icon": "↩️", "badge": "badge-withdrawn"}
}
STATUS_OPTIONS = list(STATUS_CONFIG.keys())

if "user" not in st.session_state:
    st.session_state.user = None

# Database functions
def add_application(user_id, company, role, status, date_applied, notes):
    supabase.table("applications").insert({
        "user_id": user_id, "company": company, "role": role,
        "status": status, "date_applied": date_applied.isoformat(), "notes": notes
    }).execute()

def get_user_applications(user_id):
    response = supabase.table("applications").select("*").eq("user_id", user_id).execute()
    return pd.DataFrame(response.data) if response.data else pd.DataFrame()

def update_status(app_id, new_status):
    supabase.table("applications").update({
        "status": new_status, "updated_at": datetime.now().isoformat()
    }).eq("id", app_id).execute()

def delete_app(app_id):
    supabase.table("applications").delete().eq("id", app_id).execute()

# Auth functions
def sign_up(email, password):
    try:
        res = supabase.auth.sign_up({"email": email, "password": password})
        return (res.user, None) if res.user else (None, "Sign up failed.")
    except Exception as e:
        return None, str(e)

def sign_in(email, password):
    try:
        res = supabase.auth.sign_in_with_password({"email": email, "password": password})
        return (res.user, None) if res.user else (None, "Invalid credentials.")
    except Exception as e:
        return None, str(e)

def sign_out():
    supabase.auth.sign_out()
    st.session_state.user = None

# Auth Page
def show_auth():
    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        st.markdown("<div style='text-align:center; margin-top:5rem;'>", unsafe_allow_html=True)
        st.markdown("<h1>💼 JobTracker</h1>", unsafe_allow_html=True)
        st.markdown("<p style='color:#64748b;'>Track your job applications effortlessly</p>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        
        tab1, tab2 = st.tabs(["Sign In", "Sign Up"])
        
        with tab1:
            with st.form("signin"):
                email = st.text_input("Email", placeholder="you@example.com")
                password = st.text_input("Password", type="password")
                if st.form_submit_button("Sign In", use_container_width=True, type="primary"):
                    if email and password:
                        user, err = sign_in(email, password)
                        if user:
                            st.session_state.user = user
                            st.rerun()
                        else:
                            st.error(err)
                    else:
                        st.error("Fill in all fields.")
        
        with tab2:
            with st.form("signup"):
                email = st.text_input("Email", placeholder="you@example.com", key="su_email")
                password = st.text_input("Password", type="password", key="su_pass")
                password2 = st.text_input("Confirm Password", type="password", key="su_pass2")
                if st.form_submit_button("Create Account", use_container_width=True, type="primary"):
                    if email and password and password2:
                        if password != password2:
                            st.error("Passwords don't match.")
                        elif len(password) < 6:
                            st.error("Min 6 characters.")
                        else:
                            user, err = sign_up(email, password)
                            if user:
                                st.success("✅ Account created! Sign in now.")
                            else:
                                st.error(err)
                    else:
                        st.error("Fill in all fields.")

# Main App
def show_app():
    user = st.session_state.user
    df = get_user_applications(user.id)
    
    # Header
    c1, c2 = st.columns([3, 1])
    with c1:
        st.markdown("<h1 class='main-header'>📊 Dashboard</h1>", unsafe_allow_html=True)
        st.markdown("<p class='sub-header'>Track and manage your job applications</p>", unsafe_allow_html=True)
    with c2:
        st.markdown(f"<p class='user-email' style='text-align:right;margin-top:1rem;'>{user.email}</p>", unsafe_allow_html=True)
        if st.button("Sign Out", key="signout"):
            sign_out()
            st.rerun()
    
    # Stats
    total = len(df)
    applied = len(df[df['status'] == 'Applied']) if not df.empty else 0
    interview = len(df[df['status'] == 'Interviewing']) if not df.empty else 0
    offers = len(df[df['status'] == 'Offer']) if not df.empty else 0
    
    cols = st.columns(4)
    stats = [
        ("total", total, "Total", "#6366f1"),
        ("applied", applied, "Applied", "#3b82f6"),
        ("interview", interview, "Interviewing", "#f59e0b"),
        ("offer", offers, "Offers", "#10b981")
    ]
    
    for i, (cls, num, label, color) in enumerate(stats):
        with cols[i]:
            st.markdown(f"""
                <div class="stat-card {cls}">
                    <div class="stat-number">{num}</div>
                    <div class="stat-label">{label}</div>
                </div>
            """, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Add Application
    with st.expander("➕ Add New Application"):
        c1, c2 = st.columns(2)
        with c1:
            company = st.text_input("Company", placeholder="Google, Meta, etc.")
            status = st.selectbox("Status", STATUS_OPTIONS)
            date_applied = st.date_input("Date Applied", value=date.today())
        with c2:
            role = st.text_input("Role", placeholder="Software Engineer")
            notes = st.text_area("Notes (optional)", height=118)
        
        if st.button("Add Application", type="primary", use_container_width=True):
            if company and role:
                add_application(user.id, company, role, status, date_applied, notes)
                st.success(f"Added {role} at {company}!")
                st.rerun()
            else:
                st.error("Company and Role required.")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Kanban Board
    if df.empty:
        st.markdown("""
            <div class="empty-state">
                <h2>📋</h2>
                <h3>No applications yet</h3>
                <p>Add your first application above!</p>
            </div>
        """, unsafe_allow_html=True)
    else:
        kanban_cols = st.columns(5)
        
        for i, status in enumerate(STATUS_OPTIONS):
            with kanban_cols[i]:
                status_df = df[df['status'] == status]
                config = STATUS_CONFIG[status]
                
                st.markdown(f"""
                    <div class="kanban-header">
                        {config['icon']} {status}
                        <span class="count-pill">{len(status_df)}</span>
                    </div>
                """, unsafe_allow_html=True)
                
                st.markdown('<div class="kanban-column">', unsafe_allow_html=True)
                
                if status_df.empty:
                    st.markdown("<p style='color:#94a3b8;font-size:0.8rem;text-align:center;padding:1rem;'>No items</p>", unsafe_allow_html=True)
                else:
                    for _, row in status_df.iterrows():
                        st.markdown(f"""
                            <div class="job-card">
                                <div class="company-name">{row['company']}</div>
                                <div class="role-name">{row['role']}</div>
                                <div class="date-text">📅 {row['date_applied']}</div>
                            </div>
                        """, unsafe_allow_html=True)
                        
                        c1, c2 = st.columns([3, 1])
                        with c1:
                            new_st = st.selectbox(
                                "Move", STATUS_OPTIONS,
                                index=STATUS_OPTIONS.index(row['status']),
                                key=f"s_{row['id']}", label_visibility="collapsed"
                            )
                            if new_st != row['status']:
                                update_status(row['id'], new_st)
                                st.rerun()
                        with c2:
                            if st.button("🗑️", key=f"d_{row['id']}"):
                                delete_app(row['id'])
                                st.rerun()
                
                st.markdown('</div>', unsafe_allow_html=True)

# Run
if st.session_state.user is None:
    show_auth()
else:
    show_app()
