import streamlit as st
import json
from genetic_algorithm import GeneticAlgorithm
from database import Database
import time

st.title("⚙️ Configure & Generate Timetable")
st.markdown("### Select batches and configure constraints for timetable generation")

# Get database from session state
db = st.session_state.db

# ================================
# PERSISTENCE: Load from database on startup
# ================================
def load_persisted_data():
    """Load previously generated timetable from database"""
    if 'data_loaded_from_db' not in st.session_state:
        try:
            saved_timetable = db.get_generated_timetable()
            if saved_timetable and len(saved_timetable) > 0:
                st.session_state.generated_timetable = saved_timetable
                st.session_state.fitness_score = saved_timetable[0].get('fitness_score', 0) if saved_timetable else 0
                
                # Extract unique batch IDs
                batch_ids = list(set(s['batch_id'] for s in saved_timetable))
                st.session_state.selected_batches = batch_ids
                
                st.info("📁 Loaded previously generated timetable from database")
        except Exception as e:
            pass  # No saved data or error loading
        
        st.session_state.data_loaded_from_db = True

load_persisted_data()

# ================================
# Helper function for progress updates
# ================================
def update_progress(progress_bar, status_text, metrics_container, generation, max_gen, best_fitness, avg_fitness, history):
    """Update progress during generation"""
    progress = 20 + int((generation / max_gen) * 75)
    progress_bar.progress(min(progress, 100))
    status_text.text(f"Generation {generation}/{max_gen} - Best Fitness: {best_fitness:.2f}")
    
    # Update metrics every 10 generations
    if generation % 10 == 0:
        with metrics_container:
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Current Generation", generation)
            with col2:
                st.metric("Best Fitness", f"{best_fitness:.2f}")
            with col3:
                st.metric("Avg Fitness", f"{avg_fitness:.2f}")

# Section 1: Batch Selection
st.header("1️⃣ Select Batches")
st.markdown("Choose which batches to generate timetables for")

# Get all batches grouped by department
batches = db.get_all('batches')
programs = db.get_all('programs')
departments = db.get_all('departments')

if not batches:
    st.warning("⚠️ No batches available. Please add batches in the Data Input page.")
    st.stop()

# Initialize selected_batches in session state if not exists
if 'selected_batches' not in st.session_state:
    st.session_state.selected_batches = []

# Create department-wise grouping
dept_batch_map = {}
for batch in batches:
    program = db.get_by_id('programs', batch['program_id'])
    if program:
        dept = db.get_by_id('departments', program['department_id'])
        if dept:
            dept_name = dept['name']
            if dept_name not in dept_batch_map:
                dept_batch_map[dept_name] = []
            dept_batch_map[dept_name].append(batch)

# Display batches by department
selected_batches = []

col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Available Batches")
    
    for dept_name, dept_batches in dept_batch_map.items():
        with st.expander(f"📚 {dept_name} ({len(dept_batches)} batches)", expanded=True):
            select_all = st.checkbox(f"Select All {dept_name} Batches", key=f"select_all_{dept_name}")
            
            for batch in dept_batches:
                default_checked = select_all or batch['id'] in st.session_state.selected_batches
                if st.checkbox(
                    f"{batch['batch_code']} - {batch['batch_name']} (Year {batch['year']}, Sem {batch['semester']})",
                    value=default_checked,
                    key=f"batch_{batch['id']}"
                ):
                    if batch['id'] not in selected_batches:
                        selected_batches.append(batch['id'])

with col2:
    st.subheader("Summary")
    st.metric("Total Batches", len(batches))
    st.metric("Selected Batches", len(selected_batches))
    
    if selected_batches:
        total_slots = len(selected_batches) * 6  # Assuming 6 periods per day
        colleges = db.get_all('college')
        if colleges:
            working_days = json.loads(colleges[0]['working_days'])
            total_slots *= len(working_days)
        
        st.metric("Approx. Total Slots", total_slots)

# Update session state
st.session_state.selected_batches = selected_batches

if not selected_batches:
    st.info("ℹ️ Please select at least one batch to continue.")
    st.stop()

st.markdown("---")

# Section 2: Constraint Configuration
st.header("2️⃣ Configure Constraints")
st.markdown("Enable/disable constraints and adjust their weights for the genetic algorithm")

# Get constraints from database
constraints = db.get_constraints()

if constraints:
    st.markdown("### Hard Constraints (Must be satisfied)")
    hard_constraints = [c for c in constraints if c['constraint_type'] == 'hard']
    
    for constraint in hard_constraints:
        col1, col2, col3 = st.columns([3, 1, 1])
        
        with col1:
            st.markdown(f"**{constraint['constraint_name'].replace('_', ' ').title()}**")
            st.caption(constraint['description'])
        
        with col2:
            enabled = st.checkbox(
                "Enable",
                value=bool(constraint['is_enabled']),
                key=f"enable_{constraint['id']}"
            )
        
        with col3:
            weight = st.number_input(
                "Weight",
                min_value=0.0,
                max_value=20.0,
                value=float(constraint['weight']),
                step=0.5,
                key=f"weight_{constraint['id']}"
            )
        
        # Update constraint in database if changed
        if enabled != bool(constraint['is_enabled']) or weight != constraint['weight']:
            db.update_constraint(constraint['constraint_name'], enabled, weight)
    
    st.markdown("---")
    st.markdown("### Soft Constraints (Optimized)")
    soft_constraints = [c for c in constraints if c['constraint_type'] == 'soft']
    
    for constraint in soft_constraints:
        col1, col2, col3 = st.columns([3, 1, 1])
        
        with col1:
            st.markdown(f"**{constraint['constraint_name'].replace('_', ' ').title()}**")
            st.caption(constraint['description'])
        
        with col2:
            enabled = st.checkbox(
                "Enable",
                value=bool(constraint['is_enabled']),
                key=f"enable_{constraint['id']}"
            )
        
        with col3:
            weight = st.number_input(
                "Weight",
                min_value=0.0,
                max_value=10.0,
                value=float(constraint['weight']),
                step=0.5,
                key=f"weight_{constraint['id']}"
            )
        
        # Update constraint in database if changed
        if enabled != bool(constraint['is_enabled']) or weight != constraint['weight']:
            db.update_constraint(constraint['constraint_name'], enabled, weight)

st.markdown("---")

# Section 3: Fixed Slots Option
st.header("3️⃣ Fixed Slots Configuration")

use_fixed_slots = st.checkbox(
    "Use Fixed/Static Slots",
    value=True,
    help="If enabled, manually defined fixed slots will be honored during generation"
)

if use_fixed_slots:
    fixed_slots = db.get_all('fixed_slots')
    selected_batch_fixed_slots = [fs for fs in fixed_slots if fs['batch_id'] in selected_batches]
    
    if selected_batch_fixed_slots:
        st.success(f"✅ {len(selected_batch_fixed_slots)} fixed slots will be honored for selected batches")
        
        with st.expander("View Fixed Slots"):
            for slot in selected_batch_fixed_slots:
                batch = db.get_by_id('batches', slot['batch_id'])
                subject = db.get_by_id('subjects', slot['subject_id'])
                faculty = db.get_by_id('faculty', slot['faculty_id'])
                
                st.write(f"**{batch['batch_code']}** | {slot['day']} {slot['time_slot']} | {subject['subject_code']} - {faculty['faculty_name']}")
    else:
        st.info("ℹ️ No fixed slots defined for selected batches")
else:
    st.warning("⚠️ Fixed slots will be ignored during generation")

st.markdown("---")

# Section 4: Genetic Algorithm Parameters
st.header("4️⃣ Genetic Algorithm Parameters")
st.markdown("Configure the genetic algorithm settings")

# Initialize with saved values or defaults
if 'generation_config' not in st.session_state:
    st.session_state.generation_config = {
        'population_size': 100,
        'max_generations': 100,
        'crossover_rate': 0.8,
        'mutation_rate': 0.01,
        'elite_size': 5,
        'tournament_size': 5
    }

col1, col2, col3 = st.columns(3)

with col1:
    population_size = st.number_input(
        "Population Size",
        min_value=10,
        max_value=500,
        value=st.session_state.generation_config.get('population_size', 100),
        step=10,
        help="Number of individuals in each generation. Larger populations explore more solutions but take longer."
    )
    
    max_generations = st.number_input(
        "Max Generations",
        min_value=10,
        max_value=1000,
        value=st.session_state.generation_config.get('max_generations', 100),
        step=10,
        help="Maximum number of generations to evolve. More generations may find better solutions."
    )

with col2:
    crossover_rate = st.slider(
        "Crossover Rate",
        min_value=0.0,
        max_value=1.0,
        value=st.session_state.generation_config.get('crossover_rate', 0.8),
        step=0.05,
        help="Probability of crossover between parents. Typically 0.6-0.9."
    )
    
    mutation_rate = st.slider(
        "Mutation Rate",
        min_value=0.0,
        max_value=0.5,
        value=st.session_state.generation_config.get('mutation_rate', 0.01),
        step=0.01,
        help="Probability of random mutation. Keep low (0.01-0.05) to maintain good solutions."
    )

with col3:
    elite_size = st.number_input(
        "Elite Size",
        min_value=1,
        max_value=50,
        value=st.session_state.generation_config.get('elite_size', 5),
        step=1,
        help="Number of best individuals to preserve in each generation (elitism)."
    )
    
    tournament_size = st.number_input(
        "Tournament Size",
        min_value=2,
        max_value=20,
        value=st.session_state.generation_config.get('tournament_size', 5),
        step=1,
        help="Number of individuals competing in tournament selection."
    )

# Store configuration in session state
st.session_state.generation_config = {
    'selected_batches': selected_batches,
    'use_fixed_slots': use_fixed_slots,
    'population_size': population_size,
    'max_generations': max_generations,
    'crossover_rate': crossover_rate,
    'mutation_rate': mutation_rate,
    'elite_size': elite_size,
    'tournament_size': tournament_size
}

st.markdown("---")

# Section 5: Generation
st.header("5️⃣ Generate Timetable")

col1, col2, col3 = st.columns([2, 1, 1])

with col1:
    st.markdown("**Ready to generate?**")
    st.caption("This process may take several minutes depending on the number of batches and complexity.")

with col2:
    if st.button("🚀 Generate Timetable", type="primary", use_container_width=True):
        st.session_state.start_generation = True

with col3:
    if st.button("🔄 Reset Configuration", use_container_width=True):
        st.session_state.generation_config = {
            'population_size': 100,
            'max_generations': 100,
            'crossover_rate': 0.8,
            'mutation_rate': 0.01,
            'elite_size': 5,
            'tournament_size': 5
        }
        st.session_state.selected_batches = []
        st.rerun()

# Generation process
if 'start_generation' in st.session_state and st.session_state.start_generation:
    st.markdown("---")
    st.subheader("🔄 Generation in Progress...")
    
    # Progress tracking
    progress_bar = st.progress(0)
    status_text = st.empty()
    metrics_container = st.container()
    
    try:
        # Initialize Genetic Algorithm
        status_text.text("Initializing genetic algorithm...")
        time.sleep(0.5)
        
        ga = GeneticAlgorithm(
            db=db,
            selected_batches=selected_batches,
            use_fixed_slots=use_fixed_slots,
            population_size=population_size,
            max_generations=max_generations,
            crossover_rate=crossover_rate,
            mutation_rate=mutation_rate,
            elite_size=elite_size,
            tournament_size=tournament_size
        )
        
        progress_bar.progress(10)
        status_text.text("Loading data and constraints...")
        time.sleep(0.5)
        
        # Generate timetable with progress updates
        progress_bar.progress(20)
        status_text.text("Generating initial population...")
        
        # Run the genetic algorithm
                # Run the genetic algorithm
        fitness_history = []  # Temporary storage for progress tracking
        best_timetable, fitness_history = ga.run(
            progress_callback=lambda gen, best_fit, avg_fit: update_progress(
                progress_bar, status_text, metrics_container, gen, max_generations, best_fit, avg_fit, fitness_history
            )
        )
        
        progress_bar.progress(100)
        status_text.text("✅ Generation complete!")
        
        # Save to database for persistence
        db.save_generated_timetable(best_timetable, fitness_history[-1]['best'])
        
        # Store in session state
        st.session_state.generated_timetable = best_timetable
        st.session_state.fitness_score = fitness_history[-1]['best']
        st.session_state.fitness_history = fitness_history
        
        # Display success
        st.success("🎉 Timetable generated and saved successfully!")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Final Fitness Score", f"{fitness_history[-1]['best']:.2f}")
        with col2:
            st.metric("Generations Completed", len(fitness_history))
        with col3:
            st.metric("Total Slots Generated", len(best_timetable))
        
        st.info("👉 Go to the 'View & Export' page to see your timetable!")
        st.info("💾 Your timetable has been saved and will persist across refreshes!")
        
        # Reset generation flag
        st.session_state.start_generation = False
        
    except Exception as e:
        st.error(f"❌ Error during generation: {str(e)}")
        st.exception(e)
        st.session_state.start_generation = False

# Display previous generation info if available
if st.session_state.generated_timetable is not None:
    st.markdown("---")
    st.subheader("📊 Previously Generated Timetable")
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Fitness Score", f"{st.session_state.fitness_score:.2f}")
    with col2:
        st.metric("Total Slots", len(st.session_state.generated_timetable))
    with col3:
        unique_batches = len(set(s['batch_id'] for s in st.session_state.generated_timetable))
        st.metric("Batches", unique_batches)
    with col4:
        if st.button("📊 View Timetable", use_container_width=True):
            st.switch_page("page_view_export.py")
