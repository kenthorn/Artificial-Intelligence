# creature.py

# This module defines the Creature class and its associated features, including motors, evolution modes, and
# robot designs. It allows for the creation of complex, evolving creatures with customizable behaviors. 
# ⬇ used to generate and manage dna-based structures for evolving creatures
import genome 

# ⬇ helps build xml robot descriptions (urdf format) programmatically
from xml.dom.minidom import getDOMImplementation

# ⬇ lets us define clean enums for different motor types (like pulse vs sine)
from enum import Enum
import numpy as np

# define different motor types a creature can use
class MotorType(Enum):
    PULSE = 1
    SINE = 2
    TRIANGLE = 3
    SAWTOOTH = 4
    RANDOM = 5
    SMOOTH_PULSE = 6
    COORDINATED = 7
    ADAPTIVE = 8

# handles how a motor behaves depending on its type and frequency
class Motor:
    def __init__(self, control_waveform, control_amp, control_freq, motor_id=0):
        # Blended motor type system - no hard cutoffs
        self.motor_id = motor_id
        
        # Calculate blend weights for all motor types based on control_waveform
        self.motor_blend_weights = self._calculate_blend_weights(control_waveform)
        
        # Dynamic parameter initialization
        self.base_amp = max(0.1, min(3.0, control_amp))
        self.current_amp = self.base_amp
        self.amp_adaptation_rate = control_waveform * 0.05  # How quickly amp adapts
        
        self.base_freq = max(0.01, min(2.0, control_freq))
        self.current_freq = self.base_freq
        self.freq_adaptation_rate = control_amp * 0.03  # How quickly freq adapts
        
        # Phase and offset
        self.phase = np.random.uniform(0, 2 * np.pi)  # Random initial phase
        self.offset = (control_waveform * 0.6) - 0.3  # -0.3 to +0.3 offset
        self.dynamic_offset = self.offset  # Offset that can change over time
        
        # Advanced state variables
        self.last_output = 0
        self.output_history = []
        self.accumulated_output = 0  # Momentum/fatigue accumulator
        self.fatigue_level = 0.0  # 0 = fresh, 1 = exhausted
        self.energy_level = 1.0  # Current energy level
        self.activation_threshold = 0.1  # Minimum activation needed
        
        # Non-linear response characteristics
        self.sensitivity = 1.0 + (control_freq * 0.5)  # Response sensitivity
        self.saturation_point = 2.0 + (control_amp * 1.0)  # Where output saturates
        self.damping_factor = 0.9 + (control_waveform * 0.1)  # Dynamic damping
        
        # Adaptive learning parameters
        self.learning_rate = 0.01 * control_waveform
        self.performance_memory = []  # Track recent performance
        self.adaptation_bias = 0.0  # Learned bias towards certain outputs
        
        # Coordination and sensory
        self.coordination_factor = control_waveform * 0.5
        self.other_motors = []
        self.coordination_weights = []
        self.sensory_input = 0.0  # External sensory feedback
        
        # Random state for consistent randomness
        self.random_state = np.random.RandomState(int(control_waveform * 1000 + motor_id))
        
    def _calculate_blend_weights(self, control_waveform):
        """Calculate smooth blending weights for all motor types"""
        # Use overlapping gaussian-like functions for smooth transitions
        weights = {}
        
        # Center points for each motor type (0 to 1 range)
        centers = {
            MotorType.PULSE: 0.0,
            MotorType.SINE: 0.2,
            MotorType.TRIANGLE: 0.35,
            MotorType.SAWTOOTH: 0.5,
            MotorType.RANDOM: 0.65,
            MotorType.SMOOTH_PULSE: 0.8,
            MotorType.COORDINATED: 0.9,
            MotorType.ADAPTIVE: 1.0
        }
        
        # Calculate weights using overlapping regions
        sigma = 0.2  # Controls overlap between types
        total_weight = 0
        
        for motor_type, center in centers.items():
            # Gaussian-like weight calculation
            distance = abs(control_waveform - center)
            weight = np.exp(-(distance ** 2) / (2 * sigma ** 2))
            weights[motor_type] = weight
            total_weight += weight
        
        # Normalize weights to sum to 1
        for motor_type in weights:
            weights[motor_type] /= total_weight
            
        return weights
    # gets the base output for a specific motor type
    def _get_base_output_for_type(self, motor_type):
        """Get base output for a specific motor type"""
        if motor_type == MotorType.PULSE:
            return 1 if self.phase < np.pi else -1
        elif motor_type == MotorType.SINE:
            return np.sin(self.phase)
        elif motor_type == MotorType.TRIANGLE:
            if self.phase < np.pi:
                return (2 * self.phase / np.pi) - 1
            else:
                return 3 - (2 * self.phase / np.pi)
        elif motor_type == MotorType.SAWTOOTH:
            return (self.phase / np.pi) - 1
        elif motor_type == MotorType.RANDOM:
            noise = self.random_state.uniform(-0.5, 0.5)
            return noise * 0.4 + self.last_output * 0.6
        elif motor_type == MotorType.SMOOTH_PULSE:
            return np.tanh(4 * np.sin(self.phase + self.dynamic_offset))
        elif motor_type == MotorType.COORDINATED:
            base_output = np.sin(self.phase)
            coordination_influence = self.get_coordination_influence()
            return base_output + coordination_influence
        elif motor_type == MotorType.ADAPTIVE:
            # Adaptive output based on recent performance
            adaptive_factor = self.adaptation_bias
            return np.sin(self.phase + adaptive_factor)
        else:
            return 0
    
    def update_dynamic_parameters(self):
        """Update amplitude, frequency, and other parameters based on state"""
        # Fatigue affects amplitude (tired motors produce less force)
        fatigue_factor = 1.0 - (self.fatigue_level * 0.7)  # Max 70% reduction
        
        # Energy affects both amplitude and frequency
        energy_factor = self.energy_level ** 0.5  # Square root for gentler effect
        
        # Adaptive amplitude based on recent performance
        if len(self.performance_memory) > 5:
            recent_performance = np.mean(self.performance_memory[-5:])
            performance_factor = 1.0 + (recent_performance * self.amp_adaptation_rate)
        else:
            performance_factor = 1.0
        
        # Update current amplitude
        self.current_amp = self.base_amp * fatigue_factor * energy_factor * performance_factor
        self.current_amp = np.clip(self.current_amp, 0.05, 5.0)
        
        # Adaptive frequency (faster when energetic, slower when tired)
        freq_energy_factor = 0.5 + (self.energy_level * 0.8)  # 0.5x to 1.3x base freq
        freq_fatigue_factor = 1.0 - (self.fatigue_level * 0.3)  # Max 30% slowdown
        
        self.current_freq = self.base_freq * freq_energy_factor * freq_fatigue_factor
        self.current_freq = np.clip(self.current_freq, 0.005, 3.0)
        
        # Dynamic offset based on accumulated output (creates drift)
        offset_drift = self.accumulated_output * 0.001
        self.dynamic_offset = self.offset + np.clip(offset_drift, -0.2, 0.2)
    # updates the internal state of the motor based on output
    def update_internal_state(self, output_magnitude):
        """Update fatigue, energy, and other internal states"""
        # Accumulate output for momentum/fatigue calculation
        self.accumulated_output = (self.accumulated_output * 0.99) + output_magnitude
        
        # Fatigue increases with usage, decreases with rest
        fatigue_increase = abs(output_magnitude) * 0.008
        fatigue_recovery = 0.003
        self.fatigue_level = np.clip(
            self.fatigue_level + fatigue_increase - fatigue_recovery,
            0.0, 1.0
        )
        
        # Energy system (different from fatigue - represents available power)
        energy_cost = abs(output_magnitude) * 0.01
        energy_recovery = 0.005 * (1.0 - self.fatigue_level)  # Recover slower when tired
        self.energy_level = np.clip(
            self.energy_level - energy_cost + energy_recovery,
            0.1, 1.0
        )
        
        # Update performance memory for learning
        performance_metric = abs(output_magnitude) * (1.0 - self.fatigue_level)
        self.performance_memory.append(performance_metric)
        if len(self.performance_memory) > 20:
            self.performance_memory.pop(0)
        
        # Adaptive learning - adjust bias based on successful outputs
        if len(self.output_history) > 10:
            recent_variance = np.var(self.output_history[-10:])
            if recent_variance > 0.5:  # High variance might indicate good exploration
                self.adaptation_bias += self.learning_rate * 0.1
            else:  # Low variance might indicate local minimum
                self.adaptation_bias -= self.learning_rate * 0.05
            
            self.adaptation_bias = np.clip(self.adaptation_bias, -0.5, 0.5)
    # applies non-linear transformations to the raw output
    def apply_nonlinear_transforms(self, raw_output):
        """Apply non-linear transformations to the raw output"""
        # Apply sensitivity scaling
        scaled_output = raw_output * self.sensitivity
        
        # Activation threshold - motor must overcome minimum activation
        if abs(scaled_output) < self.activation_threshold:
            scaled_output *= 0.1  # Severely reduce sub-threshold outputs
        
        # Saturation with smooth transition using tanh
        saturated_output = self.saturation_point * np.tanh(scaled_output / self.saturation_point)
        
        # Apply accumulated momentum/fatigue effect
        momentum_factor = np.tanh(self.accumulated_output * 0.1)  # -1 to 1
        momentum_influenced = saturated_output + (momentum_factor * 0.2)
        
        # Dynamic damping based on current state
        current_damping = self.damping_factor * (1.0 - self.fatigue_level * 0.3)
        final_output = momentum_influenced * current_damping
        
        return final_output
    # sets up coordination with other motors
    def set_coordination(self, other_motors):
        """Set up coordination with other motors"""
        self.other_motors = other_motors
        self.coordination_weights = [
            self.random_state.uniform(-0.5, 0.5) 
            for _ in other_motors
        ]
    # gets the influence from other coordinated motors
    def get_coordination_influence(self):
        """Calculate influence from other coordinated motors"""
        if not self.other_motors or self.coordination_factor < 0.1:
            return 0
        
        influence = 0
        for i, motor in enumerate(self.other_motors):
            if motor != self and len(motor.output_history) > 0:
                weight = self.coordination_weights[i]
                recent_output = motor.output_history[-1] if motor.output_history else 0
                influence += weight * recent_output * self.coordination_factor
        
        return np.clip(influence, -1.0, 1.0)
    # sets external sensory input that can influence motor behavior
    def set_sensory_input(self, sensory_value):
        """Set external sensory input that can influence motor behavior"""
        self.sensory_input = np.clip(sensory_value, -2.0, 2.0)
        
        # Add sensory adaptation - motors can learn from sensory patterns
        if hasattr(self, 'sensory_history'):
            self.sensory_history.append(self.sensory_input)
            if len(self.sensory_history) > 10:
                self.sensory_history.pop(0)
        else:
            self.sensory_history = [self.sensory_input]
    # gets how the motor adapts to sensory input patterns
    def get_sensory_adaptation(self):
        """Calculate how the motor adapts to sensory input patterns"""
        if not hasattr(self, 'sensory_history') or len(self.sensory_history) < 3:
            return 0
        
        # Look for patterns in sensory input
        recent_sensory = self.sensory_history[-3:]
        
        # Detect increasing sensory strength (approaching target)
        if recent_sensory[-1] > recent_sensory[-2] > recent_sensory[-3]:
            return 0.2  # Boost output when approaching target
        
        # Detect decreasing sensory strength (moving away from target)
        elif recent_sensory[-1] < recent_sensory[-2] < recent_sensory[-3]:
            return -0.1  # Reduce output when moving away
        
        # Detect high consistent sensory input (at target)
        elif all(s > 0.8 for s in recent_sensory):
            return 0.5  # Strong boost when consistently at target
        
        return 0
    # gets how responsive this motor should be to sensory input
    def get_sensory_responsiveness(self):
        """Calculate how responsive this motor should be to sensory input"""
        # Different motor types have different sensory responsiveness
        responsiveness = 0
        for motor_type, weight in self.motor_blend_weights.items():
            if motor_type == MotorType.ADAPTIVE:
                responsiveness += weight * 1.5  # Adaptive motors are most responsive
            elif motor_type == MotorType.COORDINATED:
                responsiveness += weight * 1.2  # Coordinated motors respond well
            elif motor_type == MotorType.SMOOTH_PULSE:
                responsiveness += weight * 0.8  # Smooth motors moderate response
            else:
                responsiveness += weight * 0.5  # Other motors less responsive
        
        return np.clip(responsiveness, 0.1, 2.0)
    
    def get_output(self):
        # Update phase with current (possibly adapted) frequency
        self.phase = (self.phase + self.current_freq) % (np.pi * 2)
        
        # Update dynamic parameters before calculating output
        self.update_dynamic_parameters()
        
        # Calculate blended output from all motor types
        blended_output = 0
        for motor_type, weight in self.motor_blend_weights.items():
            if weight > 0.01:  # Only calculate for significant weights
                type_output = self._get_base_output_for_type(motor_type)
                blended_output += type_output * weight
        
        # Apply current amplitude and dynamic offset
        scaled_output = blended_output * self.current_amp + self.dynamic_offset
        
        # Enhanced sensory influence with adaptation and responsiveness
        sensory_responsiveness = self.get_sensory_responsiveness()
        sensory_adaptation = self.get_sensory_adaptation()
        
        # Calculate enhanced sensory influence
        base_sensory_influence = self.sensory_input * 0.15 * sensory_responsiveness
        adaptive_sensory_influence = sensory_adaptation * self.current_amp
        total_sensory_influence = base_sensory_influence + adaptive_sensory_influence
        
        sensory_influenced = scaled_output + total_sensory_influence
        
        # Apply non-linear transformations
        final_output = self.apply_nonlinear_transforms(sensory_influenced)
        
        # Update internal state based on output
        self.update_internal_state(abs(final_output))
        
        # Update history
        self.last_output = final_output
        self.output_history.append(final_output)
        if len(self.output_history) > 25:  # Keep more history for learning
            self.output_history.pop(0)
        
        # Final clipping for simulation stability
        return np.clip(final_output, -8.0, 8.0)
    
    def get_motor_state_info(self):
        """Return detailed information about motor's current state"""
        return {
            'motor_id': self.motor_id,
            'blend_weights': {mtype.name: weight for mtype, weight in self.motor_blend_weights.items() if weight > 0.01},
            'current_amp': self.current_amp,
            'current_freq': self.current_freq,
            'fatigue_level': self.fatigue_level,
            'energy_level': self.energy_level,
            'adaptation_bias': self.adaptation_bias,
            'accumulated_output': self.accumulated_output
        }
# Define different robot base configurations
class RobotDesign(Enum):
    SPIDER = 1      # Central body with multiple legs
    SNAKE = 2       # Linear chain of segments
    QUADRUPED = 3   # Four-legged walker
    BIPED = 4       # Two-legged walker
    CUSTOM = 5      # Fully evolvable design

class EvolutionMode(Enum):
    FULL_EVOLUTION = 1          # Everything evolves
    MOTORS_ONLY = 2             # Fixed structure, evolve motors
    STRUCTURE_ONLY = 3          # Fixed motors, evolve structure
    PARTIAL_STRUCTURE = 4       # Some parts fixed, some evolve
    HYBRID = 5                  # Mix of different evolution strategies

class ShapeParameters:
    """Defines evolvable shape characteristics"""
    def __init__(self, genome_dict):
        # Basic shape properties
        self.body_scale = max(0.5, min(2.0, genome_dict.get('body_scale', 1.0)))
        self.limb_scale = max(0.3, min(3.0, genome_dict.get('limb_scale', 1.0)))
        self.segment_count = max(2, min(8, int(genome_dict.get('segment_count', 4))))
        
        # Connection properties
        self.joint_stiffness = max(0.1, min(10.0, genome_dict.get('joint_stiffness', 1.0)))
        self.joint_damping = max(0.01, min(1.0, genome_dict.get('joint_damping', 0.1)))
        self.connection_angle = genome_dict.get('connection_angle', 0.0) * np.pi  # 0 to π
        
        # Material properties
        self.density = max(0.5, min(5.0, genome_dict.get('density', 1.0)))
        self.friction = max(0.1, min(2.0, genome_dict.get('friction', 0.8)))
        
        # Symmetry and structure
        self.symmetry_factor = genome_dict.get('symmetry_factor', 0.5)  # 0=asymmetric, 1=symmetric
        self.branching_factor = max(1, min(4, int(genome_dict.get('branching_factor', 2))))

# main class representing a creature and its features
class Creature:
    @staticmethod
    def generate_random_color():
        """Generate a random RGBA color tuple with good visibility"""
        import random
        
        # Generate vibrant colors by ensuring at least one component is high
        # and avoiding colors that are too dark or too light
        r = random.uniform(0.2, 1.0)
        g = random.uniform(0.2, 1.0) 
        b = random.uniform(0.2, 1.0)
        
        # Ensure the color is vibrant enough by boosting at least one component
        max_component = max(r, g, b)
        if max_component < 0.6:
            # Boost the highest component to make the color more vibrant
            if r == max_component:
                r = random.uniform(0.6, 1.0)
            elif g == max_component:
                g = random.uniform(0.6, 1.0)
            else:
                b = random.uniform(0.6, 1.0)
        
        return (r, g, b, 1.0)  # Full opacity
    
    def __init__(self, gene_count, robot_design=RobotDesign.CUSTOM, evolution_mode=EvolutionMode.FULL_EVOLUTION, fixed_parts=None, color=None):
        self.robot_design = robot_design
        self.evolution_mode = evolution_mode
        self.fixed_parts = fixed_parts or []  # List of part indices that don't evolve
        
        # Generate random color if none provided
        if color is None:
            color = self.generate_random_color()
        
        self.color = color  # RGBA color tuple (Red, Green, Blue, Alpha)
        
        self.spec = genome.Genome.get_gene_spec()
        
        # Add shape-specific genes if needed
        if self.evolution_mode in [EvolutionMode.FULL_EVOLUTION, EvolutionMode.STRUCTURE_ONLY, EvolutionMode.PARTIAL_STRUCTURE, EvolutionMode.HYBRID]:
            self.shape_genes = self._generate_shape_genes()
        else:
            self.shape_genes = None
            
        self.dna = genome.Genome.get_random_genome(len(self.spec), gene_count)
        self.flat_links = None
        self.exp_links = None
        self.motors = None
        self.start_position = None
        self.last_position = None
        self.shape_params = None
        # Create the fixed design if specified
    def _generate_shape_genes(self):
        """Generate additional genes for shape evolution"""
        shape_spec = {
            'body_scale': {'min': 0.5, 'max': 2.0},
            'limb_scale': {'min': 0.3, 'max': 3.0},
            'segment_count': {'min': 2, 'max': 8},
            'joint_stiffness': {'min': 0.1, 'max': 10.0},
            'joint_damping': {'min': 0.01, 'max': 1.0},
            'connection_angle': {'min': 0.0, 'max': 1.0},
            'density': {'min': 0.5, 'max': 5.0},
            'friction': {'min': 0.1, 'max': 2.0},
            'symmetry_factor': {'min': 0.0, 'max': 1.0},
            'branching_factor': {'min': 1, 'max': 4}
        }
        
        shape_genes = {}
        for param, bounds in shape_spec.items():
            shape_genes[param] = np.random.uniform(bounds['min'], bounds['max'])
            
        return shape_genes
    # gets the current shape parameters from the shape genes
    def get_shape_parameters(self):
        """Get current shape parameters from genes"""
        if self.shape_params is None and self.shape_genes:
            self.shape_params = ShapeParameters(self.shape_genes)
        return self.shape_params
    # creates a fixed design based on the robot_design type
    def _create_fixed_design(self):
        """Create a fixed robot design based on robot_design type"""
        if self.robot_design == RobotDesign.SPIDER:
            return self._create_spider_design()
        elif self.robot_design == RobotDesign.SNAKE:
            return self._create_snake_design()
        elif self.robot_design == RobotDesign.QUADRUPED:
            return self._create_quadruped_design()
        elif self.robot_design == RobotDesign.BIPED:
            return self._create_biped_design()
        else:
            return None  # Use normal genome-based generation
    # creates a spider-like design with central body and multiple legs
    def _create_spider_design(self):
        """Create a spider-like design with central body and multiple legs"""
        shape_params = self.get_shape_parameters()
        if shape_params:
            leg_count = shape_params.segment_count
            body_scale = shape_params.body_scale
            limb_scale = shape_params.limb_scale
        else:
            leg_count = 6
            body_scale = 1.0
            limb_scale = 1.0
            
        # Create central body
        links = []
        # Implementation would create specific link structures
        # This is a simplified version - you'd need to create actual Link objects
        return links
    # creates a snake-like linear design
    def _create_snake_design(self):
        """Create a snake-like linear design"""
        shape_params = self.get_shape_parameters()
        if shape_params:
            segment_count = shape_params.segment_count
            body_scale = shape_params.body_scale
        else:
            segment_count = 8
            body_scale = 1.0
            
        # Create linear chain of segments
        links = []
        # Implementation would create chain of connected segments
        return links
    # creates a four-legged walker design
    def _create_quadruped_design(self):
        """Create a four-legged walker design"""
        shape_params = self.get_shape_parameters()
        # Create body + 4 legs structure
        links = []
        return links
    # creates a two-legged walker design
    def _create_biped_design(self):
        """Create a two-legged walker design"""
        shape_params = self.get_shape_parameters()
        # Create torso + 2 legs structure
        links = []
        return links
    # applies shape modifications to the links based on shape parameters
    def _apply_shape_modifications(self, links):
        """Apply shape parameters to modify link properties"""
        if not self.shape_params:
            return links
            
        modified_links = []
        for i, link in enumerate(links):
            # Skip modification if this part is fixed
            if i in self.fixed_parts:
                modified_links.append(link)
                continue
                
            # Create modified copy of link
            modified_link = self._modify_link_properties(link, self.shape_params)
            modified_links.append(modified_link)
            
        return modified_links
    # modifies individual link properties based on shape parameters
    def _modify_link_properties(self, link, shape_params):
        """Modify individual link properties based on shape parameters"""
        # This would modify the actual link dimensions, joint properties, etc.
        # Implementation depends on your Link class structure
        
        # Example modifications:
        if hasattr(link, 'link_length'):
            link.link_length *= shape_params.limb_scale
        if hasattr(link, 'link_radius'):
            link.link_radius *= shape_params.body_scale
        if hasattr(link, 'joint_axis_xyz'):
            # Modify joint angles based on connection_angle
            angle_mod = shape_params.connection_angle * 0.1
            if len(link.joint_axis_xyz) >= 3:
                link.joint_axis_xyz[2] += angle_mod
                
        return link
    # Apply color to all links based on creature's color
    def _apply_color_to_links(self, links):
        """Apply creature color to all links"""
        for link in links:
            if hasattr(link, 'color'):
                link.color = self.color
        return links
    # gets the flat link structure based on the creature's DNA and evolution mode
    def get_flat_links(self):
        if self.flat_links is None:
            # Check if we should use a fixed design
            if self.evolution_mode == EvolutionMode.MOTORS_ONLY:
                self.flat_links = self._create_fixed_design()
            
            if self.flat_links is None:  # Use genome-based generation
                gdicts = genome.Genome.get_genome_dicts(self.dna, self.spec)
                self.flat_links = genome.Genome.genome_to_links(gdicts, self.color)
            
            # Apply shape modifications if evolving structure
            if self.evolution_mode in [EvolutionMode.FULL_EVOLUTION, EvolutionMode.STRUCTURE_ONLY, EvolutionMode.PARTIAL_STRUCTURE, EvolutionMode.HYBRID]:
                self.flat_links = self._apply_shape_modifications(self.flat_links)
                
            # Apply color to links
            self.flat_links = self._apply_color_to_links(self.flat_links)
                
        return self.flat_links
  # expands the link structure recursively to generate full body
    def get_expanded_links(self):
        self.get_flat_links()
        if self.exp_links is not None:
            return self.exp_links
        
        exp_links = [self.flat_links[0]]
        genome.Genome.expandLinks(self.flat_links[0],
                                  self.flat_links[0].name,
                                  self.flat_links,
                                  exp_links)
        self.exp_links = exp_links
        return self.exp_links
  # converts the creature’s full body plan into URDF (XML format)
    def to_xml(self):
        self.get_expanded_links()
        domimpl = getDOMImplementation()
        adom = domimpl.createDocument(None, "start", None)
        robot_tag = adom.createElement("robot")
        for link in self.exp_links:
            robot_tag.appendChild(link.to_link_element(adom))
        first = True
        for link in self.exp_links:
            if first:
                first = False
                continue
            robot_tag.appendChild(link.to_joint_element(adom))
        robot_tag.setAttribute("name", "pepe")
        return '<?xml version="1.0"?>' + robot_tag.toprettyxml()
  # generates motor objects for each joint
    def get_motors(self):
        self.get_expanded_links()
        if self.motors is None:
            motors = []
            
            for i in range(1, len(self.exp_links)):
                l = self.exp_links[i]
                
                # Check evolution mode for motor parameters
                if self.evolution_mode == EvolutionMode.STRUCTURE_ONLY:
                    # Use fixed motor parameters
                    control_waveform = 0.5  # Default sine wave
                    control_amp = 1.0
                    control_freq = 0.5
                elif self.evolution_mode == EvolutionMode.PARTIAL_STRUCTURE and i in self.fixed_parts:
                    # Fixed motor for this part
                    control_waveform = 0.3
                    control_amp = 0.8
                    control_freq = 0.4
                else:
                    # Use evolved parameters
                    control_waveform = l.control_waveform
                    control_amp = l.control_amp
                    control_freq = l.control_freq
                
                m = Motor(control_waveform, control_amp, control_freq, motor_id=i-1)
                motors.append(m)
            
            # Set up motor coordination
            for motor in motors:
                motor.set_coordination(motors)
            
            self.motors = motors 
        return self.motors
    # gets the distance travelled by the creature
    def get_design_info(self):
        """Return information about the creature's design and evolution settings"""
        return {
            'robot_design': self.robot_design.name,
            'evolution_mode': self.evolution_mode.name,
            'fixed_parts': self.fixed_parts,
            'has_shape_genes': self.shape_genes is not None,
            'shape_parameters': self.shape_params.__dict__ if self.shape_params else None,
            'color': self.color
        }
    # gets the distance travelled by the creature
    def mutate_selective(self, mutation_rate=0.1):
        """Mutate only the parts that are allowed to evolve"""
        if self.evolution_mode == EvolutionMode.MOTORS_ONLY:
            # Only mutate motor-related genes
            self._mutate_motor_genes(mutation_rate)
        elif self.evolution_mode == EvolutionMode.STRUCTURE_ONLY:
            # Only mutate structure-related genes
            self._mutate_structure_genes(mutation_rate)
        elif self.evolution_mode == EvolutionMode.PARTIAL_STRUCTURE:
            # Mutate only non-fixed parts
            self._mutate_partial_genes(mutation_rate)
        else:
            # Full mutation
            self._mutate_all_genes(mutation_rate)
    # Mutate genes based on evolution mode
    def _mutate_motor_genes(self, rate):
        """Mutate only motor control parameters"""
        for i, gene in enumerate(self.dna):
            if self._is_motor_gene(i):
                if np.random.random() < rate:
                    self.dna[i] = np.random.uniform(0, 1)
    # Mutate only structural parameters
    def _mutate_structure_genes(self, rate):
        """Mutate only structural parameters"""
        if self.shape_genes:
            for param in self.shape_genes:
                if np.random.random() < rate:
                    # Get bounds for this parameter
                    if param == 'body_scale':
                        self.shape_genes[param] = np.random.uniform(0.5, 2.0)
                    elif param == 'limb_scale':
                        self.shape_genes[param] = np.random.uniform(0.3, 3.0)
                    # Add more parameter-specific mutations...
    # Mutate only non-fixed parts of the genome
    def _mutate_partial_genes(self, rate):
        """Mutate only genes for non-fixed parts"""
        for i, gene in enumerate(self.dna):
            part_index = self._get_part_index_for_gene(i)
            if part_index not in self.fixed_parts:
                if np.random.random() < rate:
                    self.dna[i] = np.random.uniform(0, 1)
    
    def _mutate_all_genes(self, rate):
        """Standard full mutation"""
        for i in range(len(self.dna)):
            if np.random.random() < rate:
                self.dna[i] = np.random.uniform(0, 1)
                
        # Also mutate shape genes if they exist
        if self.shape_genes:
            self._mutate_structure_genes(rate)
    # Check if a gene controls motor parameters
    def _is_motor_gene(self, gene_index):
        """Check if a gene controls motor parameters"""
        # This depends on your genome structure
        # You'd need to identify which genes control motors vs structure
        gene_per_link = len(self.spec)
        gene_in_link = gene_index % gene_per_link
        # Assuming genes 3, 4, 5 are motor-related (control_waveform, control_amp, control_freq)
        return gene_in_link in [3, 4, 5]
    # Get the index of the body part controlled by a gene
    def _get_part_index_for_gene(self, gene_index):
        """Get which body part a gene controls"""
        gene_per_link = len(self.spec)
        return gene_index // gene_per_link
    
    # Enhanced fitness function that considers design constraints
    def get_design_fitness(self):
        """Fitness function that accounts for design efficiency and constraints"""
        base_fitness = self.get_distance_travelled()
        
        # Add design-specific bonuses/penalties
        design_bonus = 0
        
        if self.shape_params:
            # Reward efficient designs
            if self.robot_design == RobotDesign.SPIDER:
                # Spiders benefit from coordinated leg movement
                motor_coordination = self._calculate_motor_coordination()
                design_bonus += motor_coordination * 5.0
            elif self.robot_design == RobotDesign.SNAKE:
                # Snakes benefit from wave-like motion
                wave_efficiency = self._calculate_wave_efficiency()
                design_bonus += wave_efficiency * 3.0
            elif self.robot_design in [RobotDesign.QUADRUPED, RobotDesign.BIPED]:
                # Walkers benefit from balance and gait
                balance_score = self._calculate_balance_score()
                design_bonus += balance_score * 4.0
        
        return base_fitness + design_bonus
    # Calculate motor coordination, wave efficiency, and balance for fitness
    def _calculate_motor_coordination(self):
        """Calculate how well motors are coordinated"""
        if not self.motors or len(self.motors) < 2:
            return 0
        
        # Measure phase relationships between motors
        phases = [motor.phase for motor in self.motors]
        coordination_score = 0
        
        for i in range(len(phases)):
            for j in range(i+1, len(phases)):
                phase_diff = abs(phases[i] - phases[j])
                # Reward synchronized or alternating patterns
                if phase_diff < 0.2 or abs(phase_diff - np.pi) < 0.2:
                    coordination_score += 1
                    
        return coordination_score / (len(phases) * (len(phases) - 1) / 2)
    
    def _calculate_wave_efficiency(self):
        """Calculate wave-like motion efficiency for snake-like creatures"""
        if not self.motors:
            return 0
            
        # Check for wave propagation through the body
        motor_outputs = [motor.last_output for motor in self.motors]
        if len(motor_outputs) < 3:
            return 0
            
        # Look for smooth transitions between adjacent segments
        wave_score = 0
        for i in range(len(motor_outputs) - 1):
            output_diff = abs(motor_outputs[i] - motor_outputs[i+1])
            if output_diff < 1.0:  # Smooth transition
                wave_score += 1
                
        return wave_score / (len(motor_outputs) - 1)
    
    def _calculate_balance_score(self):
        """Calculate balance for walking creatures"""
        if self.start_position is None or self.last_position is None:
            return 0
            
        # Simple balance metric based on lateral stability
        lateral_drift = abs(self.last_position[1] - self.start_position[1])
        balance_score = max(0, 2.0 - lateral_drift)  # Better balance = less lateral drift
        
        return balance_score

   # logs the creature's movement start and end positions
    def update_position(self, pos):
        if self.start_position is None:
            self.start_position = pos
        else:
            self.last_position = pos
    # complex fitness scoring with diverse and balanced rewards
    def get_distance_travelled(self):
        """
        Optimized fitness function for gradual improvement and avoiding local optima:
        - More generous base scoring for any movement
        - Smoother scaling curves to encourage incremental progress
        - Multiple reward pathways to prevent stagnation
        - Enhanced diversity bonuses
        - Reduced penalty harshness to maintain population variety
        """
        if self.start_position is None or self.last_position is None:
            return 0.1  # Small baseline to avoid zero fitness

        # Position vectors for detailed analysis
        start_pos = np.array(self.start_position)
        end_pos = np.array(self.last_position)
        displacement = end_pos - start_pos
        
        # Core movement components
        vertical_displacement = displacement[2]  # z-axis (height)
        horizontal_displacement = np.linalg.norm(displacement[:2])  # x-y plane
        total_3d_distance = np.linalg.norm(displacement)
        
        # Directional analysis
        forward_movement = displacement[0]  # x-axis forward progress
        lateral_movement = abs(displacement[1])  # y-axis lateral movement
        
        # === BASE ACTIVITY REWARD ===
        # Reward any movement to prevent stagnation
        base_activity = min(total_3d_distance * 2.0, 5.0)  # Cap at 5 points
        
        # === VERTICAL PROGRESS EVALUATION (More Generous) ===
        vertical_score = 0
        if vertical_displacement > 0:
            # Smoother, more generous progression
            if vertical_displacement <= 0.5:
                vertical_score = vertical_displacement * 6.0  # More generous for tiny movements
            elif vertical_displacement <= 1.0:
                vertical_score = 3.0 + (vertical_displacement - 0.5) * 8.0  # Reward small climbs better
            elif vertical_displacement <= 2.0:
                vertical_score = 7.0 + (vertical_displacement - 1.0) ** 1.3 * 6.0  # Gentler exponential
            elif vertical_displacement <= 4.0:
                vertical_score = 13.0 + (vertical_displacement - 2.0) ** 1.6 * 8.0  # Moderate scaling
            else:
                # High achievement rewards
                vertical_score = 29.0 + (vertical_displacement - 4.0) ** 2.0 * 12.0
        else:
            # Less harsh penalty for minor drops
            if vertical_displacement >= -0.3:
                vertical_score = 1.0  # Small consolation for minor drops
            else:
                vertical_score = max(-abs(vertical_displacement) * 2.0, -10.0)  # Capped penalty
        
        # === HEIGHT MILESTONE BONUSES (MORE FREQUENT) ===
        milestone_bonus = 0
        current_height = end_pos[2]
        # More frequent, smaller milestones to encourage progress
        if current_height >= 0.1:
            milestone_bonus += 2.0   # Very early milestone
        if current_height >= 0.3:
            milestone_bonus += 3.0   # Tiny progress reward
        if current_height >= 0.5:
            milestone_bonus += 5.0   # Small achievement
        if current_height >= 0.8:
            milestone_bonus += 7.0   # Building momentum
        if current_height >= 1.0:
            milestone_bonus += 10.0  # First major milestone
        if current_height >= 1.5:
            milestone_bonus += 15.0  # Solid progress
        if current_height >= 2.0:
            milestone_bonus += 25.0  # Good achievement
        if current_height >= 3.0:
            milestone_bonus += 40.0  # Excellent performance
        if current_height >= 4.0:
            milestone_bonus += 60.0  # Outstanding
        if current_height >= 5.0:
            milestone_bonus += 100.0 # Elite level
        if current_height >= 7.0:
            milestone_bonus += 150.0 # Master level
        if current_height >= 10.0:
            milestone_bonus += 250.0 # Legendary level
        
        # === HORIZONTAL MOVEMENT EVALUATION (MORE REWARDING) ===
        horizontal_score = 0
        if horizontal_displacement > 0:
            # More generous horizontal rewards
            forward_bias = max(forward_movement, 0) * 2.5  # Increased forward reward
            exploration_bonus = horizontal_displacement * 1.5  # Increased exploration reward
            horizontal_score = forward_bias + exploration_bonus
            
            # Bonus for any horizontal movement (prevents stagnation)
            if horizontal_displacement > 0.1:
                horizontal_score += 3.0
        
        # === EFFICIENCY AND OPTIMIZATION (LESS STRICT) ===
        efficiency_score = 0
        if horizontal_displacement > 0.05:  # Lower threshold
            # Reward efficient climbers but be more forgiving
            climb_efficiency = vertical_displacement / horizontal_displacement
            efficiency_score = max(climb_efficiency, 0) * 1.5  # Reduced multiplier
            
            # Wider sweet spot for balanced movement
            if 0.2 <= climb_efficiency <= 5.0:  # Much wider range
                efficiency_score += 4.0
            
            # Bonus for any positive efficiency
            if climb_efficiency > 0:
                efficiency_score += 2.0
        
        # === MOVEMENT QUALITY ASSESSMENT (MORE FORGIVING) ===
        movement_quality = 0
        
        # Reward any upward component
        if vertical_displacement > 0 and total_3d_distance > 0:
            upward_ratio = vertical_displacement / total_3d_distance
            movement_quality += upward_ratio * 6.0  # 
        
        # Less harsh penalty for lateral movement
        if lateral_movement > horizontal_displacement * 0.8:  # More tolerant
            movement_quality -= lateral_movement * 0.3  # Reduced penalty
        
        # Bonus for any directional consistency
        if total_3d_distance > 0.2:
            movement_quality += 2.0
        
        # === STABILITY AND BALANCE (LESS HARSH) ===
        stability_score = 2.0  # Base stability bonus for everyone
        
        # Milder penalties for falling
        if vertical_displacement < -0.3:  # More tolerant threshold
            stability_penalty = abs(vertical_displacement) ** 1.2 * 1.5  # Reduced penalty
            stability_score -= min(stability_penalty, 8.0)  # Capped penalty
        
        # Extra bonus for maintaining height
        if vertical_displacement >= -0.1:  # Very forgiving
            stability_score += 1.5
        
        # === DIVERSITY AND EXPLORATION BONUSES ===
        diversity_bonus = 0
        
        # Reward creatures that try different strategies
        if horizontal_displacement > 0.5:
            diversity_bonus += 3.0
        if abs(forward_movement) > 0.3:
            diversity_bonus += 2.0
        if abs(lateral_movement) > 0.2:
            diversity_bonus += 1.5
        
        # === PROGRESSIVE SCALING (GENTLER) ===
        height_scaling_factor = 1.0
        if current_height > 1.0:
            height_scaling_factor = 1.0 + (current_height - 1.0) * 0.2  # Gentler scaling
        if current_height > 3.0:
            height_scaling_factor = 1.4 + (current_height - 3.0) * 0.3
        if current_height > 6.0:
            height_scaling_factor = 2.3 + (current_height - 6.0) * 0.4
        
        # === MOMENTUM AND ACCELERATION REWARDS (MORE ACCESSIBLE) ===
        momentum_bonus = 0
        if vertical_displacement > 0.3:  # Lower threshold
            momentum_bonus = min(vertical_displacement ** 1.1, 30.0)  # Gentler curve
        
        # === FINAL COMPOSITE SCORE (REBALANCED) ===
        # More balanced weighting to prevent over-emphasis on any component
        base_fitness = (
            base_activity * 0.12 +            
            vertical_score * 0.28 +           
            milestone_bonus * 0.18 +          
            horizontal_score * 0.16 +         
            efficiency_score * 0.08 +         
            movement_quality * 0.06 +        
            stability_score * 0.06 +         
            diversity_bonus * 0.04 +          
            momentum_bonus * 0.02            
        )
        
        # Apply gentler scaling
        scaled_fitness = base_fitness * height_scaling_factor
        
        # More accessible elite bonuses
        if current_height > 8.0:
            scaled_fitness *= 1.3  # Reduced bonus threshold and amount
        if current_height > 12.0:
            scaled_fitness *= 1.7  # More accessible legendary bonus
        
        # Ensure reasonable minimum fitness for any activity
        final_fitness = max(scaled_fitness, 0.5)
        
        return final_fitness
  # ⬇ basic fitness function: only counts how high the creature climbs
    def get_climb_score(self):
        """Alternative: vertical-only fitness (for direct climbing)."""
        if self.start_position is None or self.last_position is None:
            return 0
        return self.last_position[2] - self.start_position[2]
   # ⬇ update the creature’s dna and reset all cached properties for fresh evaluation
    def update_dna(self, dna):
        self.dna = dna
        self.flat_links = None
        self.exp_links = None
        self.motors = None
        self.start_position = None
        self.last_position = None
 # ⬇ smarter fitness method that rewards steady climbing, progress, and direction
    def get_advanced_fitness(self):
        """
        Advanced fitness function that considers movement trajectory and consistency.
        This can be used as an alternative or supplement to get_distance_travelled().
        """
        if self.start_position is None or self.last_position is None:
            return 0
        
        # Basic movement metrics
        vertical_progress = self.last_position[2] - self.start_position[2]
        horizontal_progress = np.linalg.norm(np.array(self.last_position[:2]) - np.array(self.start_position[:2]))
        
        # Progressive height reward (rewards consistent upward movement)
        height_reward = 0
        if vertical_progress > 0:
            # Quadratic reward for height - higher positions get exponentially better scores
            height_reward = vertical_progress ** 1.5
        
        # Forward momentum bonus
        forward_momentum = 0
        dx = self.last_position[0] - self.start_position[0]
        if dx > 0:  # reward forward movement in x-direction
            forward_momentum = dx * 0.5
        
        # Combination fitness with different emphasis
        combined_fitness = (height_reward * 0.6) + (horizontal_progress * 0.3) + (forward_momentum * 0.1)
        
        # Penalty for going backwards or falling
        if vertical_progress < -1.0:
            combined_fitness *= 0.1  # severe penalty for falling
        
        return max(combined_fitness, 0)
    
    def set_color(self, color):
        """Set the creature's color and invalidate cached links to force regeneration"""
        self.color = color
        # Invalidate cached links so they get regenerated with new color
        self.flat_links = None
        self.exp_links = None