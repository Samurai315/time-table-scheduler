import sqlite3
import json

# ================================
# Database Connection
# ================================
db_path = "timetable.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("🔄 Starting data population...")

# ================================
# 1. COLLEGE INFORMATION
# ================================
print("📚 Inserting college information...")
cursor.execute("SELECT id FROM college WHERE name = 'MGM University'")
if not cursor.fetchone():
    cursor.execute("""
    INSERT INTO college (name, academic_year, max_periods_per_day, current_semester, 
                        working_days, time_slots, number_of_periods)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        'MGM University - SOET',
        '2025-2026',
        6,
        'odd',
        json.dumps(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]),
        json.dumps(["10:00-11:00", "11:00-12:00", "12:00-13:00", "14:00-15:00", "15:00-16:00", "16:00-17:00"]),
        6
    ))
    print("✅ College information added")
else:
    print("ℹ️ College information already exists")

# ================================
# 2. DEPARTMENT: CSE
# ================================
print("🏢 Inserting department...")
cursor.execute("SELECT id FROM departments WHERE code = 'CSE'")
result = cursor.fetchone()
if result:
    department_id = result[0]
    print("ℹ️ Department CSE already exists")
else:
    cursor.execute("""
    INSERT INTO departments (code, name, hod_name)
    VALUES ('CSE', 'Computer Science Engineering', 'Dr Parminder Kaur')
    """)
    department_id = cursor.lastrowid
    print("✅ Department CSE added")

# ================================
# 3. PROGRAM: CSE_ICBT
# ================================
print("🎓 Inserting program...")
program_code = 'CSE_ICBT'
cursor.execute("SELECT id FROM programs WHERE program_code = ?", (program_code,))
result = cursor.fetchone()
if result:
    program_id = result[0]
    print("ℹ️ Program CSE_ICBT already exists")
else:
    cursor.execute("""
    INSERT INTO programs (program_code, program_name, duration, department_id)
    VALUES ('CSE_ICBT', 'CSE (ICBT) - Information, Communication & Biomedical Technology', 4, ?)
    """, (department_id,))
    program_id = cursor.lastrowid
    print("✅ Program CSE_ICBT added")

# ================================
# 4. BATCHES (SE | TE | BE)
# ================================
print("👥 Inserting batches...")
batch_data = [
    ('SE_CSE_ICBT', 'SE CSE (ICBT)', 2, 3, 60),  # year, semester, students
    ('TE_CSE_ICBT', 'TE CSE (ICBT)', 3, 5, 60),
    ('BE_CSE_ICBT', 'BE CSE (ICBT)', 4, 7, 60)
]
batch_ids = {}
for code, name, year, semester, num_students in batch_data:
    cursor.execute("SELECT id FROM batches WHERE batch_code = ?", (code,))
    result = cursor.fetchone()
    if result:
        batch_ids[code] = result[0]
        print(f"ℹ️ Batch {code} already exists")
    else:
        cursor.execute("""
        INSERT INTO batches (batch_code, batch_name, program_id, year, section, number_of_students, semester)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (code, name, program_id, year, 'A', num_students, semester))
        batch_ids[code] = cursor.lastrowid
        print(f"✅ Batch {code} added")

# ================================
# 5. SUBJECTS (Theory and Lab)
# ================================
print("📖 Inserting subjects...")
subject_data = [
    # SE - Semester 3
    ('DATA_STRUCT', 'Data Structures', 'theory', 3, 2, 0),
    ('WEB_TECH_LAB', 'Web Technology Lab', 'practical', 2, 0, 4),
    
    # TE - Semester 5
    ('COMP_NET', 'Computer Network', 'theory', 3, 2, 0),
    ('COMP_NET_LAB', 'Computer Network Lab', 'practical', 1, 0, 2),
    ('SOFT_ENG', 'Software Engineering', 'theory', 3, 2, 0),
    ('SOFT_ENG_LAB', 'Software Engineering Lab', 'practical', 1, 0, 2),
    ('DBMS', 'Data Base Management System', 'theory', 3, 2, 0),
    ('DBMS_LAB', 'DBMS Lab', 'practical', 1, 0, 2),
    ('JAVA_PROG', 'Java Programming', 'theory', 3, 2, 0),
    ('JAVA_LAB', 'Java Programming Lab', 'practical', 1, 0, 2),
    ('ELECTIVE_I', 'Elective-I', 'theory', 3, 3, 0),
    
    # BE - Semester 7
    ('CYBER_FORENSICS', 'Cyber & Digital Forensics', 'theory', 4, 3, 0),
    ('CYBER_FORENSICS_LAB', 'Cyber & Digital Forensics Lab', 'practical', 1, 0, 2),
    ('MODERN_CRYPTO', 'Principles of Modern Cryptography', 'theory', 4, 3, 0),
    ('MODERN_CRYPTO_LAB', 'Modern Cryptography Lab', 'practical', 1, 0, 2),
    ('PRIVACY_IOT', 'Privacy & Security in IoT', 'theory', 4, 3, 0),
    ('PRIVACY_IOT_LAB', 'Privacy & Security in IoT Lab', 'practical', 1, 0, 2),
    ('BIG_DATA', 'Big Data', 'theory', 4, 3, 0),
    ('BIG_DATA_LAB', 'Big Data Lab', 'practical', 1, 0, 2)
]

subject_ids = {}
for code, name, sub_type, credits, theory, lab in subject_data:
    cursor.execute("SELECT id FROM subjects WHERE subject_code = ?", (code,))
    result = cursor.fetchone()
    if result:
        subject_ids[code] = result[0]
        print(f"ℹ️ Subject {code} already exists")
    else:
        cursor.execute("""
        INSERT INTO subjects (subject_code, subject_name, subject_type, credits, 
                            theory_hours, lab_hours, department_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (code, name, sub_type, credits, theory, lab, department_id))
        subject_ids[code] = cursor.lastrowid
        print(f"✅ Subject {code} added")

# ================================
# 6. FACULTY
# ================================
print("👨‍🏫 Inserting faculty...")
faculty_data = [
    ('F001', 'Dr Parminder Kaur', 'Professor', 'parminder.kaur@mgmu.ac.in'),
    ('F003', 'Ms. Bhagat C.B.', 'Assistant Professor', 'bhagat.cb@mgmu.ac.in'),
    ('F004', 'Ms. Deshmukh R.R.', 'Assistant Professor', 'deshmukh.rr@mgmu.ac.in'),
    ('F006', 'Ms. Maid M.K.', 'Assistant Professor', 'maid.mk@mgmu.ac.in'),
    ('F007', 'Ms. Kachare Ashwini', 'Assistant Professor', 'kachare.a@mgmu.ac.in'),
    ('F008', 'Ms. Vaidehi Mantri', 'Assistant Professor', 'vaidehi.m@mgmu.ac.in'),
    ('F009', 'Mr. Rohan Khaire', 'Assistant Professor', 'rohan.k@mgmu.ac.in')
]

faculty_ids = {}
for code, name, designation, email in faculty_data:
    cursor.execute("SELECT id FROM faculty WHERE faculty_code = ?", (code,))
    result = cursor.fetchone()
    if result:
        faculty_ids[code] = result[0]
        print(f"ℹ️ Faculty {code} already exists")
    else:
        cursor.execute("""
        INSERT INTO faculty (faculty_code, faculty_name, department_id, designation, email, phone)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (code, name, department_id, designation, email, '9876543210'))
        faculty_ids[code] = cursor.lastrowid
        print(f"✅ Faculty {code} added")

# ================================
# 7. CLASSROOMS
# ================================
print("🏫 Inserting classrooms...")
classrooms_data = [
    ("R301", "Room 301", 60, "3rd Floor", "Main Block", "Projector, Whiteboard, AC"),
    ("R401", "Room 401", 60, "4th Floor", "Main Block", "Projector, Whiteboard, AC"),
    ("R402", "Room 402", 120, "4th Floor", "Main Block", "Projector, Smart Board, AC"),
    ("R303", "Room 303", 60, "3rd Floor", "Main Block", "Projector, Whiteboard"),
    ("R304", "Room 304", 60, "3rd Floor", "Main Block", "Projector, Whiteboard"),
]

classroom_ids = {}
for code, name, capacity, floor, building, facilities in classrooms_data:
    cursor.execute("SELECT id FROM classrooms WHERE room_code = ?", (code,))
    result = cursor.fetchone()
    if result:
        classroom_ids[code] = result[0]
        print(f"ℹ️ Classroom {code} already exists")
    else:
        cursor.execute("""
        INSERT INTO classrooms (room_code, room_name, capacity, floor, building, facilities)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (code, name, capacity, floor, building, facilities))
        classroom_ids[code] = cursor.lastrowid
        print(f"✅ Classroom {code} added")

# ================================
# 8. COMPUTER LABS
# ================================
print("💻 Inserting computer labs...")
labs_data = [
    ("LAB-CS1", "Programming Lab 1", "Programming Lab", 35, "2nd Floor", "Lab Block"),
    ("LAB-CS2", "Programming Lab 2", "Programming Lab", 35, "2nd Floor", "Lab Block"),
    ("LAB-CS3", "Database Lab", "Database Lab", 25, "2nd Floor", "Lab Block"),
    ("LAB-CS4", "Networking Lab", "Networking Lab", 25, "3rd Floor", "Lab Block"),
    ("LAB-CS6", "AI/ML Lab", "AI/ML Lab", 20, "3rd Floor", "Lab Block"),
]

lab_ids = {}
for code, name, lab_type, capacity, floor, building in labs_data:
    cursor.execute("SELECT id FROM computer_labs WHERE lab_code = ?", (code,))
    result = cursor.fetchone()
    if result:
        lab_ids[code] = result[0]
        print(f"ℹ️ Lab {code} already exists")
    else:
        cursor.execute("""
        INSERT INTO computer_labs (lab_code, lab_name, lab_type, computer_capacity, floor, building)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (code, name, lab_type, capacity, floor, building))
        lab_ids[code] = cursor.lastrowid
        print(f"✅ Lab {code} added")

# ================================
# 9. SUBJECT ALLOCATION
# ================================
print("📋 Inserting subject allocations...")

# SE Allocations (Semester 3)
allocations_se = [
    ('DATA_STRUCT', 'SE_CSE_ICBT', 'F001', 3),
    ('WEB_TECH_LAB', 'SE_CSE_ICBT', 'F004', 3),
]

# TE Allocations (Semester 5)
allocations_te = [
    ('COMP_NET', 'TE_CSE_ICBT', 'F008', 5),
    ('COMP_NET_LAB', 'TE_CSE_ICBT', 'F008', 5),
    ('SOFT_ENG', 'TE_CSE_ICBT', 'F003', 5),
    ('SOFT_ENG_LAB', 'TE_CSE_ICBT', 'F003', 5),
    ('DBMS', 'TE_CSE_ICBT', 'F009', 5),
    ('DBMS_LAB', 'TE_CSE_ICBT', 'F009', 5),
    ('JAVA_PROG', 'TE_CSE_ICBT', 'F004', 5),
    ('JAVA_LAB', 'TE_CSE_ICBT', 'F004', 5),
    ('ELECTIVE_I', 'TE_CSE_ICBT', 'F006', 5),
]

# BE Allocations (Semester 7)
allocations_be = [
    ('CYBER_FORENSICS', 'BE_CSE_ICBT', 'F008', 7),
    ('CYBER_FORENSICS_LAB', 'BE_CSE_ICBT', 'F008', 7),
    ('MODERN_CRYPTO', 'BE_CSE_ICBT', 'F006', 7),
    ('MODERN_CRYPTO_LAB', 'BE_CSE_ICBT', 'F006', 7),
    ('PRIVACY_IOT', 'BE_CSE_ICBT', 'F007', 7),
    ('PRIVACY_IOT_LAB', 'BE_CSE_ICBT', 'F007', 7),
    ('BIG_DATA', 'BE_CSE_ICBT', 'F003', 7),
    ('BIG_DATA_LAB', 'BE_CSE_ICBT', 'F003', 7),
]

all_allocations = allocations_se + allocations_te + allocations_be

for subject_code, batch_code, faculty_code, semester in all_allocations:
    s_id = subject_ids.get(subject_code)
    b_id = batch_ids.get(batch_code)
    f_id = faculty_ids.get(faculty_code)
    
    if s_id and b_id and f_id:
        cursor.execute("""
            SELECT id FROM subject_allocation 
            WHERE subject_id = ? AND batch_id = ? AND faculty_id = ? AND semester = ?
        """, (s_id, b_id, f_id, semester))
        
        if not cursor.fetchone():
            cursor.execute("""
            INSERT INTO subject_allocation (subject_id, batch_id, faculty_id, semester, academic_year)
            VALUES (?, ?, ?, ?, '2025-2026')
            """, (s_id, b_id, f_id, semester))
            print(f"✅ Allocated {subject_code} to {batch_code} with {faculty_code}")
        else:
            print(f"ℹ️ Allocation {subject_code} → {batch_code} already exists")
    else:
        print(f"⚠️ Could not allocate {subject_code} - missing IDs")

# ================================
# COMMIT AND CLOSE
# ================================
conn.commit()
conn.close()

print("\n" + "="*50)
print("✅ Data population completed successfully!")
print("="*50)
print("\n📊 Summary:")
print(f"   • Department: CSE")
print(f"   • Program: CSE (ICBT)")
print(f"   • Batches: SE, TE, BE")
print(f"   • Subjects: {len(subject_data)} subjects")
print(f"   • Faculty: {len(faculty_data)} members")
print(f"   • Classrooms: {len(classrooms_data)} rooms")
print(f"   • Labs: {len(labs_data)} labs")
print(f"   • Allocations: {len(all_allocations)} entries")
print("="*50)
