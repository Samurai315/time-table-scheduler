import streamlit as st
from database import Database

# Page configuration
st.set_page_config(
    page_title="Timetable Generator",
    page_icon="📅",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize database connection in session state
if 'db' not in st.session_state:
    st.session_state.db = Database()
    st.session_state.db.connect()
    st.session_state.db.create_tables()
    st.session_state.db.initialize_default_constraints()

# Initialize other session state variables
if 'current_page' not in st.session_state:
    st.session_state.current_page = "Data Input"

if 'generated_timetable' not in st.session_state:
    st.session_state.generated_timetable = None

if 'fitness_score' not in st.session_state:
    st.session_state.fitness_score = 0.0

if 'selected_batches' not in st.session_state:
    st.session_state.selected_batches = []

if 'generation_config' not in st.session_state:
    st.session_state.generation_config = {}

# Define pages
data_input_page = st.Page("page_data_input.py", title="Data Input", icon="📝")
configure_generate_page = st.Page("page_configure_generate.py", title="Configure & Generate", icon="⚙️")
view_export_page = st.Page("page_view_export.py", title="View & Export", icon="📊")

# Navigation
pg = st.navigation([data_input_page, configure_generate_page, view_export_page])

# Sidebar information
with st.sidebar:
    st.title("📅 Timetable Generator")
    st.markdown("---")
    st.markdown("### About")
    st.info("""
    **Genetic Algorithm-based Timetable Generator**
    
    This system generates optimal timetables using genetic algorithms that:
    - Respect all hard constraints (no conflicts)
    - Optimize soft constraints (load balancing, gap minimization)
    - Support fixed/static slot definitions
    - Generate parallel timetables for multiple batches
    """)
    
    # Database statistics
    st.markdown("---")
    st.markdown("### Database Stats")
    
    try:
        db = st.session_state.db
        stats = {
            "Departments": len(db.get_all('departments')),
            "Faculty": len(db.get_all('faculty')),
            "Programs": len(db.get_all('programs')),
            "Batches": len(db.get_all('batches')),
            "Subjects": len(db.get_all('subjects')),
            "Classrooms": len(db.get_all('classrooms')),
            "Labs": len(db.get_all('computer_labs')),
        }
        
        for key, value in stats.items():
            st.metric(key, value)
            
    except Exception as e:
        st.error(f"Error loading stats: {e}")
    
    st.markdown("---")
    st.markdown("### Quick Actions")
    
    if st.button("🔄 Refresh Database", use_container_width=True):
        st.rerun()
    
    if st.button("🗑️ Clear Generated Timetable", use_container_width=True):
        try:
            st.session_state.db.clear_generated_timetable()
            st.session_state.generated_timetable = None
            st.session_state.fitness_score = 0.0
            st.success("Timetable cleared successfully!")
            st.rerun()
        except Exception as e:
            st.error(f"Error: {e}")

# Run the selected page
pg.run()

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: gray; padding: 10px;'>
        <small>Timetable Generator v1.0 | Powered by Genetic Algorithms & Streamlit</small>
    </div>
    """,
    unsafe_allow_html=True
)
