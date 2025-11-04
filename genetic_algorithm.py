import random
import json
import copy
from typing import List, Dict, Tuple, Callable, Optional
from database import Database

class GeneticAlgorithm:
    """
    Genetic Algorithm for Timetable Generation
    Uses tournament selection, uniform crossover, and swap mutation
    """
    
    def __init__(self, db: Database, selected_batches: List[int], use_fixed_slots: bool = True,
                 population_size: int = 100, max_generations: int = 100,
                 crossover_rate: float = 0.8, mutation_rate: float = 0.01,
                 elite_size: int = 5, tournament_size: int = 5):
        """Initialize the genetic algorithm"""
        self.db = db
        self.selected_batches = selected_batches
        self.use_fixed_slots = use_fixed_slots
        self.population_size = population_size
        self.max_generations = max_generations
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate
        self.elite_size = elite_size
        self.tournament_size = tournament_size
        
        # Load data
        self._load_data()
        self._load_constraints()
        
    def _load_data(self):
        """Load all necessary data from database"""
        # Get college info
        colleges = self.db.get_all('college')
        if not colleges:
            raise ValueError("No college information found. Please add college info first.")
        
        self.college_info = colleges[0]
        self.working_days = json.loads(self.college_info['working_days'])
        self.time_slots = json.loads(self.college_info['time_slots'])
        
        # Get batches
        all_batches = self.db.get_all('batches')
        self.batches = {b['id']: b for b in all_batches if b['id'] in self.selected_batches}
        
        if not self.batches:
            raise ValueError(f"No batches found for selected batch IDs: {self.selected_batches}")
        
        # Get subject allocations for selected batches
        all_allocations = self.db.get_all('subject_allocation')
        self.allocations = [a for a in all_allocations if a['batch_id'] in self.selected_batches]
        
        if not self.allocations:
            raise ValueError(f"No subject allocations found for selected batches. Please add subject allocations in the Data Input page.")
        
        # Get subjects, faculty, rooms, labs
        self.subjects = {s['id']: s for s in self.db.get_all('subjects')}
        self.faculty = {f['id']: f for f in self.db.get_all('faculty')}
        self.classrooms = self.db.get_all('classrooms')
        self.labs = self.db.get_all('computer_labs')
        
        if not self.classrooms:
            raise ValueError("No classrooms found. Please add classrooms in the Data Input page.")
        
        # Get fixed slots if enabled
        if self.use_fixed_slots:
            all_fixed = self.db.get_all('fixed_slots')
            self.fixed_slots = [fs for fs in all_fixed if fs['batch_id'] in self.selected_batches]
        else:
            self.fixed_slots = []
        
        # Create slot requirements for each allocation
        self.slot_requirements = []
        for alloc in self.allocations:
            if alloc['subject_id'] not in self.subjects:
                continue  # Skip if subject doesn't exist
                
            if alloc['batch_id'] not in self.batches:
                continue  # Skip if batch doesn't exist
                
            subject = self.subjects[alloc['subject_id']]
            batch = self.batches[alloc['batch_id']]
            
            # Calculate required slots
            theory_slots = subject.get('theory_hours', 0)
            lab_slots = subject.get('lab_hours', 0)
            
            # Add theory slots
            for _ in range(theory_slots):
                self.slot_requirements.append({
                    'batch_id': alloc['batch_id'],
                    'subject_id': alloc['subject_id'],
                    'faculty_id': alloc['faculty_id'],
                    'type': 'theory',
                    'consecutive': False
                })
            
            # Add lab slots (should be consecutive)
            if lab_slots > 0:
                self.slot_requirements.append({
                    'batch_id': alloc['batch_id'],
                    'subject_id': alloc['subject_id'],
                    'faculty_id': alloc['faculty_id'],
                    'type': 'practical',
                    'consecutive': True,
                    'duration': lab_slots
                })
        
        if not self.slot_requirements:
            raise ValueError("No slot requirements generated. Check that subjects have theory_hours or lab_hours set.")

    
    def _load_constraints(self):
        """Load constraint configurations"""
        constraints = self.db.get_constraints()
        self.constraints = {c['constraint_name']: c for c in constraints if c['is_enabled']}
    
    def _create_random_timetable(self) -> List[Dict]:
        """Create a random timetable chromosome"""
        timetable = []
        
        # Add fixed slots first
        for fixed in self.fixed_slots:
            timetable.append({
                'batch_id': fixed['batch_id'],
                'day': fixed['day'],
                'time_slot': fixed['time_slot'],
                'subject_id': fixed['subject_id'],
                'faculty_id': fixed['faculty_id'],
                'room_id': fixed['room_id'],
                'room_type': fixed['room_type'],
                'is_fixed': True
            })
        
        # Assign random slots for each requirement
        for req in self.slot_requirements:
            if req['type'] == 'theory':
                # Single slot assignment
                day = random.choice(self.working_days)
                time_slot = random.choice(self.time_slots)
                room = random.choice(self.classrooms)
                
                timetable.append({
                    'batch_id': req['batch_id'],
                    'day': day,
                    'time_slot': time_slot,
                    'subject_id': req['subject_id'],
                    'faculty_id': req['faculty_id'],
                    'room_id': room['id'],
                    'room_type': 'classroom',
                    'is_fixed': False
                })
            
            elif req['type'] == 'practical' and req['consecutive']:
                # Consecutive slot assignment
                day = random.choice(self.working_days)
                start_idx = random.randint(0, max(0, len(self.time_slots) - req['duration']))
                
                # Try to use a lab, fall back to classroom if no labs available
                if self.labs:
                    lab = random.choice(self.labs)
                    room_id = lab['id']
                    room_type = 'lab'
                else:
                    room = random.choice(self.classrooms)
                    room_id = room['id']
                    room_type = 'classroom'
                
                for i in range(req['duration']):
                    if start_idx + i < len(self.time_slots):
                        timetable.append({
                            'batch_id': req['batch_id'],
                            'day': day,
                            'time_slot': self.time_slots[start_idx + i],
                            'subject_id': req['subject_id'],
                            'faculty_id': req['faculty_id'],
                            'room_id': room_id,
                            'room_type': room_type,
                            'is_fixed': False
                        })
        
        return timetable


    
    def _initialize_population(self) -> List[List[Dict]]:
        """Initialize the population with random timetables"""
        population = []
        for _ in range(self.population_size):
            timetable = self._create_random_timetable()
            population.append(timetable)
        return population
    
    def _calculate_fitness(self, timetable: List[Dict]) -> float:
        """Calculate fitness score for a timetable (higher is better)"""
        penalty = 0.0
        
        # Hard Constraints (high penalties)
        
        # 1. No faculty conflict - faculty cannot teach multiple classes at same time
        if 'no_faculty_conflict' in self.constraints:
            weight = self.constraints['no_faculty_conflict']['weight']
            for day in self.working_days:
                for time_slot in self.time_slots:
                    faculty_slots = [s for s in timetable if s['day'] == day and s['time_slot'] == time_slot]
                    faculty_count = {}
                    for slot in faculty_slots:
                        fid = slot['faculty_id']
                        faculty_count[fid] = faculty_count.get(fid, 0) + 1
                    
                    for fid, count in faculty_count.items():
                        if count > 1:
                            penalty += weight * (count - 1)
        
        # 2. No batch conflict - batch cannot attend multiple classes at same time
        if 'no_batch_conflict' in self.constraints:
            weight = self.constraints['no_batch_conflict']['weight']
            for day in self.working_days:
                for time_slot in self.time_slots:
                    batch_slots = [s for s in timetable if s['day'] == day and s['time_slot'] == time_slot]
                    batch_count = {}
                    for slot in batch_slots:
                        bid = slot['batch_id']
                        batch_count[bid] = batch_count.get(bid, 0) + 1
                    
                    for bid, count in batch_count.items():
                        if count > 1:
                            penalty += weight * (count - 1)
        
        # 3. No room conflict - room cannot be used by multiple classes at same time
        if 'no_room_conflict' in self.constraints:
            weight = self.constraints['no_room_conflict']['weight']
            for day in self.working_days:
                for time_slot in self.time_slots:
                    room_slots = [s for s in timetable if s['day'] == day and s['time_slot'] == time_slot]
                    room_count = {}
                    for slot in room_slots:
                        rid = slot['room_id']
                        room_count[rid] = room_count.get(rid, 0) + 1
                    
                    for rid, count in room_count.items():
                        if count > 1:
                            penalty += weight * (count - 1)
        
        # 4. Room capacity check
        if 'room_capacity' in self.constraints:
            weight = self.constraints['room_capacity']['weight']
            for slot in timetable:
                batch = self.batches[slot['batch_id']]
                if slot['room_type'] == 'classroom':
                    room = next((r for r in self.classrooms if r['id'] == slot['room_id']), None)
                    if room and room['capacity'] < batch['number_of_students']:
                        penalty += weight
                elif slot['room_type'] == 'lab':
                    lab = next((l for l in self.labs if l['id'] == slot['room_id']), None)
                    if lab and lab['computer_capacity'] < batch['number_of_students']:
                        penalty += weight
        
        # Soft Constraints (lower penalties)
        
        # 5. Minimize faculty gaps - prefer consecutive classes
        if 'minimize_faculty_gaps' in self.constraints:
            weight = self.constraints['minimize_faculty_gaps']['weight']
            for faculty_id in set(s['faculty_id'] for s in timetable):
                for day in self.working_days:
                    faculty_day_slots = sorted([s for s in timetable if s['faculty_id'] == faculty_id and s['day'] == day],
                                             key=lambda x: self.time_slots.index(x['time_slot']))
                    if len(faculty_day_slots) > 1:
                        for i in range(len(faculty_day_slots) - 1):
                            idx1 = self.time_slots.index(faculty_day_slots[i]['time_slot'])
                            idx2 = self.time_slots.index(faculty_day_slots[i + 1]['time_slot'])
                            gap = idx2 - idx1 - 1
                            penalty += weight * gap * 0.5
        
        # 6. Minimize batch gaps
        if 'minimize_batch_gaps' in self.constraints:
            weight = self.constraints['minimize_batch_gaps']['weight']
            for batch_id in self.selected_batches:
                for day in self.working_days:
                    batch_day_slots = sorted([s for s in timetable if s['batch_id'] == batch_id and s['day'] == day],
                                           key=lambda x: self.time_slots.index(x['time_slot']))
                    if len(batch_day_slots) > 1:
                        for i in range(len(batch_day_slots) - 1):
                            idx1 = self.time_slots.index(batch_day_slots[i]['time_slot'])
                            idx2 = self.time_slots.index(batch_day_slots[i + 1]['time_slot'])
                            gap = idx2 - idx1 - 1
                            penalty += weight * gap * 0.5
        
        # 7. Balanced faculty load across days
        if 'balanced_faculty_load' in self.constraints:
            weight = self.constraints['balanced_faculty_load']['weight']
            for faculty_id in set(s['faculty_id'] for s in timetable):
                daily_loads = []
                for day in self.working_days:
                    load = len([s for s in timetable if s['faculty_id'] == faculty_id and s['day'] == day])
                    daily_loads.append(load)
                if daily_loads:
                    avg_load = sum(daily_loads) / len(daily_loads)
                    variance = sum((load - avg_load) ** 2 for load in daily_loads) / len(daily_loads)
                    penalty += weight * variance * 0.3
        
        # Convert penalty to fitness (higher fitness is better)
        # Use inverse relationship: fitness = 1 / (1 + penalty)
        fitness = 1000.0 / (1.0 + penalty)
        
        return fitness
    
    def _tournament_selection(self, population: List[List[Dict]], fitnesses: List[float]) -> List[Dict]:
        """Tournament selection - select best individual from random tournament"""
        tournament_indices = random.sample(range(len(population)), self.tournament_size)
        tournament_fitnesses = [fitnesses[i] for i in tournament_indices]
        winner_idx = tournament_indices[tournament_fitnesses.index(max(tournament_fitnesses))]
        return copy.deepcopy(population[winner_idx])
    
    def _crossover(self, parent1: List[Dict], parent2: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
        """Uniform crossover - each gene has 50% chance to come from either parent"""
        if random.random() > self.crossover_rate:
            return copy.deepcopy(parent1), copy.deepcopy(parent2)
        
        child1, child2 = [], []
        
        # Separate fixed and non-fixed slots
        fixed_slots = [s for s in parent1 if s.get('is_fixed', False)]
        parent1_nonfixed = [s for s in parent1 if not s.get('is_fixed', False)]
        parent2_nonfixed = [s for s in parent2 if not s.get('is_fixed', False)]
        
        # Keep fixed slots in both children
        child1.extend(copy.deepcopy(fixed_slots))
        child2.extend(copy.deepcopy(fixed_slots))
        
        # Uniform crossover on non-fixed slots
        min_len = min(len(parent1_nonfixed), len(parent2_nonfixed))
        for i in range(min_len):
            if random.random() < 0.5:
                child1.append(copy.deepcopy(parent1_nonfixed[i]))
                child2.append(copy.deepcopy(parent2_nonfixed[i]))
            else:
                child1.append(copy.deepcopy(parent2_nonfixed[i]))
                child2.append(copy.deepcopy(parent1_nonfixed[i]))
        
        # Add remaining slots
        child1.extend(copy.deepcopy(parent1_nonfixed[min_len:]))
        child2.extend(copy.deepcopy(parent2_nonfixed[min_len:]))
        
        return child1, child2
    
    def _mutate(self, timetable: List[Dict]) -> List[Dict]:
        """Swap mutation - randomly swap time slots of non-fixed classes"""
        mutated = copy.deepcopy(timetable)
        non_fixed_indices = [i for i, s in enumerate(mutated) if not s.get('is_fixed', False)]
        
        if len(non_fixed_indices) < 2:
            return mutated
        
        # Apply mutation based on mutation rate
        for _ in range(int(len(non_fixed_indices) * self.mutation_rate) + 1):
            if random.random() < self.mutation_rate:
                # Swap day and time slot between two random slots
                idx1, idx2 = random.sample(non_fixed_indices, 2)
                
                # Swap day and time_slot
                mutated[idx1]['day'], mutated[idx2]['day'] = mutated[idx2]['day'], mutated[idx1]['day']
                mutated[idx1]['time_slot'], mutated[idx2]['time_slot'] = mutated[idx2]['time_slot'], mutated[idx1]['time_slot']
        
        return mutated
    
    def run(self, progress_callback: Optional[Callable] = None) -> Tuple[List[Dict], List[Dict]]:
        """Run the genetic algorithm"""
        # Initialize population
        population = self._initialize_population()
        fitness_history = []
        
        best_overall_fitness = 0
        best_overall_timetable = None
        
        for generation in range(self.max_generations):
            # Calculate fitness for all individuals
            fitnesses = [self._calculate_fitness(individual) for individual in population]
            
            # Track best and average fitness
            best_fitness = max(fitnesses)
            avg_fitness = sum(fitnesses) / len(fitnesses)
            best_idx = fitnesses.index(best_fitness)
            
            fitness_history.append({
                'generation': generation,
                'best': best_fitness,
                'average': avg_fitness
            })
            
            # Update overall best
            if best_fitness > best_overall_fitness:
                best_overall_fitness = best_fitness
                best_overall_timetable = copy.deepcopy(population[best_idx])
            
            # Progress callback
            if progress_callback:
                progress_callback(generation + 1, best_fitness, avg_fitness)
            
            # Check for early termination (perfect solution)
            if best_fitness >= 999.0:
                break
            
            # Create next generation
            new_population = []
            
            # Elitism - keep best individuals
            elite_indices = sorted(range(len(fitnesses)), key=lambda i: fitnesses[i], reverse=True)[:self.elite_size]
            for idx in elite_indices:
                new_population.append(copy.deepcopy(population[idx]))
            
            # Generate rest of population through selection, crossover, and mutation
            while len(new_population) < self.population_size:
                parent1 = self._tournament_selection(population, fitnesses)
                parent2 = self._tournament_selection(population, fitnesses)
                
                child1, child2 = self._crossover(parent1, parent2)
                
                child1 = self._mutate(child1)
                child2 = self._mutate(child2)
                
                new_population.append(child1)
                if len(new_population) < self.population_size:
                    new_population.append(child2)
            
            population = new_population
        
        return best_overall_timetable, fitness_history
