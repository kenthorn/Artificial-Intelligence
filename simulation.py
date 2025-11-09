# simulation.py



# import pybullet for physics simulation and robot control
import pybullet as p

# import multiprocessing to optionally run multiple simulations in parallel
from multiprocessing import Pool

# import math functions for calculating values like exponential curves
import math

# import random to help generate varied terrain features and orientations
import random

# Import terrain configuration
try:
    from terrain_config import get_active_terrain, TERRAIN_DESCRIPTIONS
    DEFAULT_TERRAIN = get_active_terrain()
except ImportError:
   
    DEFAULT_TERRAIN = 'gaussian_pyramid'

# Available terrain types
TERRAIN_TYPES = {
    'gaussian_pyramid': 'gaussian_pyramid.urdf',
    'mountain': 'mountain.urdf',
    'mountain_with_cubes': 'mountain_with_cubes.urdf',
    'rolling_hills': 'rolling_hills.urdf',
    'canyon': 'canyon.urdf',
    'flat': 'flat.urdf',
    'ridged': 'ridged.urdf'
}

# Default terrain (can be changed here to experiment with different landscapes)
DEFAULT_TERRAIN = 'gaussian_pyramid'


# This class is responsible for creating the mountain terrain and surrounding arena
class Mountain:
    def __init__(self):
        # no setup needed at initialization
        pass

    # a Gaussian function used to calculate the height of the terrain at any (x, y) point
    def gaussian(self, x, y, sigma, height):
        return height * math.exp(-((x**2 + y**2) / (2 * sigma**2)))

    # generates a rough mountain-like surface made of box-shaped rocks
    def make_mountain(self, num_rocks=100, max_size=0.25, arena_size=10, mountain_height=5):
        sigma = arena_size / 4
        for _ in range(num_rocks):
            x = random.uniform(-arena_size / 2, arena_size / 2)
            y = random.uniform(-arena_size / 2, arena_size / 2)
            z = self.gaussian(x, y, sigma, mountain_height)

            # reduce rock size near the top for smoother peaks
            size_factor = 1 - (z / mountain_height)
            size = random.uniform(0.1, max_size) * size_factor

            # apply a random 3D rotation to each rock for realism
            orientation = p.getQuaternionFromEuler([random.uniform(0, 3.14),
                                                    random.uniform(0, 3.14),
                                                    random.uniform(0, 3.14)])
            
            # generate random color for each rock
            rock_color = [random.uniform(0.3, 1.0), random.uniform(0.3, 1.0), random.uniform(0.3, 1.0), 1.0]
            rock_shape = p.createCollisionShape(p.GEOM_BOX, halfExtents=[size, size, size])
            rock_visual = p.createVisualShape(p.GEOM_BOX, halfExtents=[size, size, size],
                                              rgbaColor=rock_color)
            p.createMultiBody(baseMass=0, baseCollisionShapeIndex=rock_shape,
                              baseVisualShapeIndex=rock_visual,
                              basePosition=[x, y, z], baseOrientation=orientation)

    # creates the arena floor and walls to contain the simulation environment
    def make_arena(self, arena_size=10, wall_height=1):
        wall_thickness = 0.5

        # build the flat floor with random color
        random_color = [random.uniform(0.2, 1.0), random.uniform(0.2, 1.0), random.uniform(0.2, 1.0), 1.0]
        floor_collision_shape = p.createCollisionShape(p.GEOM_BOX, halfExtents=[arena_size/2, arena_size/2, wall_thickness])
        floor_visual_shape = p.createVisualShape(p.GEOM_BOX, halfExtents=[arena_size/2, arena_size/2, wall_thickness], rgbaColor=random_color)
        p.createMultiBody(baseMass=0, baseCollisionShapeIndex=floor_collision_shape, baseVisualShapeIndex=floor_visual_shape, basePosition=[0, 0, -wall_thickness])

        # create front and back arena walls to prevent escape
        wall_collision_shape = p.createCollisionShape(p.GEOM_BOX, halfExtents=[arena_size/2, wall_thickness/2, wall_height/2])
        wall_visual_shape = p.createVisualShape(p.GEOM_BOX, halfExtents=[arena_size/2, wall_thickness/2, wall_height/2], rgbaColor=[0.7, 0.7, 0.7, 1])
        p.createMultiBody(baseMass=0, baseCollisionShapeIndex=wall_collision_shape, baseVisualShapeIndex=wall_visual_shape, basePosition=[0, arena_size/2, wall_height/2])
        p.createMultiBody(baseMass=0, baseCollisionShapeIndex=wall_collision_shape, baseVisualShapeIndex=wall_visual_shape, basePosition=[0, -arena_size/2, wall_height/2])

        # create side walls for full enclosure
        wall_collision_shape = p.createCollisionShape(p.GEOM_BOX, halfExtents=[0.5/2, arena_size/2, wall_height/2])
        wall_visual_shape = p.createVisualShape(p.GEOM_BOX, halfExtents=[0.5/2, arena_size/2, wall_height/2], rgbaColor=[0.7, 0.7, 0.7, 1])
        p.createMultiBody(baseMass=0, baseCollisionShapeIndex=wall_collision_shape, baseVisualShapeIndex=wall_visual_shape, basePosition=[arena_size/2, 0, wall_height/2])
        p.createMultiBody(baseMass=0, baseCollisionShapeIndex=wall_collision_shape, baseVisualShapeIndex=wall_visual_shape, basePosition=[-arena_size/2, 0, wall_height/2])

# This class provides environmental sensing capabilities for creatures in the simulation.
class EnvironmentalSensor:
    """
    Environmental sensor system that provides creatures with information about their surroundings.
    This enables sensory-based motor control and environmental awareness.
    """
    
    def __init__(self, arena_size=20, mountain_height=5):
        self.arena_size = arena_size
        self.mountain_height = mountain_height
        self.sigma = arena_size / 4  # Same as mountain generation
        # Initialize the mountain terrain
    def gaussian_height(self, x, y):
        """Calculate the theoretical height at any (x, y) position using Gaussian function"""
        return self.mountain_height * math.exp(-((x**2 + y**2) / (2 * self.sigma**2)))
    # This function calculates the height of the terrain at a given (x, y) position.
    def get_elevation_gradient(self, position, sample_distance=0.5):
        """
        Calculate the gradient (direction of steepest ascent) at a given position.
        Returns a normalized vector pointing toward higher ground.
        """
        x, y, z = position
        
        # Sample heights in cardinal directions
        height_north = self.gaussian_height(x, y + sample_distance)
        height_south = self.gaussian_height(x, y - sample_distance)
        height_east = self.gaussian_height(x + sample_distance, y)
        height_west = self.gaussian_height(x - sample_distance, y)
        
        # Calculate gradient components
        gradient_x = (height_east - height_west) / (2 * sample_distance)
        gradient_y = (height_north - height_south) / (2 * sample_distance)
        
        # Normalize gradient
        gradient_magnitude = math.sqrt(gradient_x**2 + gradient_y**2)
        if gradient_magnitude > 0:
            gradient_x /= gradient_magnitude
            gradient_y /= gradient_magnitude
        
        return gradient_x, gradient_y, gradient_magnitude
    # This function calculates the distance from a given position to the mountain peak (0, 0).
    def get_distance_to_peak(self, position):
        """Calculate distance to the mountain peak (center at 0,0)"""
        x, y, z = position
        return math.sqrt(x**2 + y**2)
    # This function returns a normalized direction vector pointing toward the peak of the mountain.
    def get_peak_direction(self, position):
        """Get normalized direction vector pointing toward the peak"""
        x, y, z = position
        distance = self.get_distance_to_peak(position)
        if distance > 0:
            return -x / distance, -y / distance  # Negative because peak is at origin
        return 0, 0
    # This function calculates the local terrain steepness (slope magnitude) at a given position.
    def get_terrain_steepness(self, position, sample_distance=0.2):
        """Calculate local terrain steepness (slope magnitude)"""
        _, _, gradient_magnitude = self.get_elevation_gradient(position, sample_distance)
        return gradient_magnitude
    # This function calculates the creature's height relative to the theoretical terrain height at its position.
    def get_relative_height(self, position):
        """Get creature's height relative to the theoretical terrain height"""
        x, y, z = position
        terrain_height = self.gaussian_height(x, y)
        return z - terrain_height
    # This function checks if the creature is facing uphill based on its orientation and terrain gradient.
    def is_facing_uphill(self, position, orientation_vector):
        """
        Check if the creature is facing uphill based on its orientation and terrain gradient.
        Returns a value between -1 (facing downhill) and 1 (facing uphill).
        """
        gradient_x, gradient_y, _ = self.get_elevation_gradient(position)
        
        # Calculate dot product between orientation and gradient
        if len(orientation_vector) >= 2:
            dot_product = (orientation_vector[0] * gradient_x + 
                          orientation_vector[1] * gradient_y)
            return max(-1, min(1, dot_product))  # Clamp to [-1, 1]
        return 0
    # This function provides different types of environmental stimuli based on the creature's position.
    def get_environmental_stimulus(self, position, stimulus_type="altitude_based"):
        """
        Get environmental stimulus value that can trigger specific motor behaviors.
        Different stimulus types provide different environmental cues.
        """
        x, y, z = position
        
        if stimulus_type == "altitude_based":
            # Stimulus based on height - stronger at higher altitudes
            current_height = self.gaussian_height(x, y)
            max_possible_height = self.mountain_height
            return current_height / max_possible_height
            
        elif stimulus_type == "peak_proximity":
            # Stimulus based on proximity to peak - stronger when closer
            distance = self.get_distance_to_peak(position)
            max_distance = self.arena_size / 2
            return max(0, 1 - (distance / max_distance))
            
        elif stimulus_type == "gradient_strength":
            # Stimulus based on terrain steepness
            steepness = self.get_terrain_steepness(position)
            max_steepness = 2.0  # Estimated maximum steepness
            return min(1, steepness / max_steepness)
            
        elif stimulus_type == "summit_detector":
            # Strong stimulus only when very close to the summit
            distance = self.get_distance_to_peak(position)
            summit_radius = 1.0  # Within 1 unit of peak
            if distance < summit_radius:
                return (summit_radius - distance) / summit_radius
            return 0
            
        elif stimulus_type == "cliff_detector":
            # Detects steep drops or dangerous terrain
            gradient_magnitude = self.get_terrain_steepness(position, sample_distance=0.1)
            if gradient_magnitude > 1.5:  # Steep terrain threshold
                return min(1, gradient_magnitude / 3.0)
            return 0
            
        else:
            return 0

# 
# Manages the simulation for one creature, including loading, positioning, and stepping
class Simulation: 
    def __init__(self, sim_id=0, terrain_type=DEFAULT_TERRAIN):
        # open a new GUI window and store the simulation ID
        self.physicsClientId = p.connect(p.GUI)
        self.sim_id = sim_id
        self.terrain_type = terrain_type
        
        # Validate terrain type
        if terrain_type not in TERRAIN_TYPES:
            self.terrain_type = DEFAULT_TERRAIN
            
        # Initialize environmental sensor for sensory-based motor control
        self.environmental_sensor = EnvironmentalSensor(arena_size=20, mountain_height=5)

    # simulate the creature in the environment for a set number of physics steps
    def run_creature(self, cr, iterations=2400):
        try:
            pid = self.physicsClientId
            p.resetSimulation(physicsClientId=pid)
            p.setPhysicsEngineParameter(enableFileCaching=0, physicsClientId=pid)
            p.setGravity(0, 0, -10, physicsClientId=pid)

            # build arena and mountain
            mountain = Mountain()
            arena_size = 20
            mountain.make_arena(arena_size=arena_size)

            # Load selected terrain
            p.setAdditionalSearchPath('shapes/')
            terrain_urdf = TERRAIN_TYPES[self.terrain_type]
            terrain_position = (0, 0, -1)
            terrain_orientation = p.getQuaternionFromEuler((0, 0, 0))
            p.loadURDF(terrain_urdf, terrain_position, terrain_orientation, useFixedBase=1)
            
    
            # write creature to URDF and load
            xml_file = 'temp' + str(self.sim_id) + '.urdf'
            xml_str = cr.to_xml()
            with open(xml_file, 'w') as f:
                f.write(xml_str)
            cid = p.loadURDF(xml_file, physicsClientId=pid)

            p.resetBasePositionAndOrientation(cid, [0, 5.5, 1], [0, 0, 0, 1], physicsClientId=pid)

            # simulate
            for step in range(iterations):
                p.stepSimulation(physicsClientId=pid)
                if step % 24 == 0:
                    self.update_motors(cid=cid, cr=cr)

                pos, orn = p.getBasePositionAndOrientation(cid, physicsClientId=pid)
                cr.update_position(pos)

        except Exception as e:
            print(f"Error in run_creature: {e}")
       


    # updates all joint motors for the creature using its motor control settings
    def update_motors(self, cid, cr):
        # Get current creature position for environmental sensing
        pos, orn = p.getBasePositionAndOrientation(cid, physicsClientId=self.physicsClientId)
        
        # Update creature's environmental sensory input
        self.update_creature_sensors(cr, pos, orn)
        
        for jid in range(p.getNumJoints(cid, physicsClientId=self.physicsClientId)):
            m = cr.get_motors()[jid]
            p.setJointMotorControl2(cid, jid, controlMode=p.VELOCITY_CONTROL,
                                    targetVelocity=m.get_output(), force=5,
                                    physicsClientId=self.physicsClientId)
    # This function updates the creature's sensory inputs based on its position and orientation.
    # It calculates various environmental factors like terrain gradient, distance to peak, and steepness.
    # These inputs are then used to adjust the motor controls for better navigation and behavior.
    # This enables sensory-based motor control and environmental awareness.
    # It allows the creature to adapt its movements based on the terrain and its orientation.
    # It provides a more realistic simulation of how creatures might navigate complex environments.
    # It enhances the creature's ability to respond to environmental cues, improving its survival and performance
    # in the simulation.
    def update_creature_sensors(self, cr, position, orientation):
        """
        Update creature's sensory inputs based on environmental conditions.
        This enables sensory-based motor control and environmental awareness.
        """
        # Calculate orientation vector from quaternion
        import pybullet as p
        orientation_matrix = p.getMatrixFromQuaternion(orientation)
        forward_vector = [orientation_matrix[0], orientation_matrix[3]]  # x and y components
        
        # Get environmental information
        gradient_x, gradient_y, gradient_magnitude = self.environmental_sensor.get_elevation_gradient(position)
        distance_to_peak = self.environmental_sensor.get_distance_to_peak(position)
        peak_direction = self.environmental_sensor.get_peak_direction(position)
        terrain_steepness = self.environmental_sensor.get_terrain_steepness(position)
        relative_height = self.environmental_sensor.get_relative_height(position)
        is_facing_uphill = self.environmental_sensor.is_facing_uphill(position, forward_vector)
        
        # Get different types of environmental stimuli
        altitude_stimulus = self.environmental_sensor.get_environmental_stimulus(position, "altitude_based")
        peak_proximity_stimulus = self.environmental_sensor.get_environmental_stimulus(position, "peak_proximity")
        gradient_stimulus = self.environmental_sensor.get_environmental_stimulus(position, "gradient_strength")
        summit_stimulus = self.environmental_sensor.get_environmental_stimulus(position, "summit_detector")
        cliff_stimulus = self.environmental_sensor.get_environmental_stimulus(position, "cliff_detector")
        
        # Apply sensory inputs to each motor based on different strategies
        motors = cr.get_motors()
        for i, motor in enumerate(motors):
            # Different motors respond to different environmental cues
            if i % 5 == 0:  # Every 5th motor responds to altitude
                # Motors activate more when at higher altitudes
                sensory_input = altitude_stimulus * 2.0 - 1.0  # Scale to [-1, 1]
                motor.set_sensory_input(sensory_input)
                
            elif i % 5 == 1:  # Peak-seeking motors
                # Motors activate when facing toward the peak
                is_facing_peak = (forward_vector[0] * peak_direction[0] + 
                                forward_vector[1] * peak_direction[1])
                sensory_input = is_facing_peak * peak_proximity_stimulus
                motor.set_sensory_input(sensory_input)
                
            elif i % 5 == 2:  # Gradient-responsive motors
                # Motors respond to terrain steepness
                if is_facing_uphill > 0.5:  # Only when facing uphill
                    sensory_input = gradient_stimulus * 1.5
                else:
                    sensory_input = -gradient_stimulus * 0.5  # Reduced activity when facing downhill
                motor.set_sensory_input(sensory_input)
                
            elif i % 5 == 3:  # Summit detection motors
                # Motors activate strongly only near the summit
                if summit_stimulus > 0.7:  # High threshold for summit detection
                    sensory_input = summit_stimulus * 3.0  # Strong activation
                else:
                    sensory_input = 0  # No activation away from summit
                motor.set_sensory_input(sensory_input)
                
            else:  # Cliff avoidance motors (i % 5 == 4)
                # Motors respond to dangerous terrain
                if cliff_stimulus > 0.3:
                    # Reverse or reduce activity near cliffs
                    sensory_input = -cliff_stimulus * 2.0
                else:
                    sensory_input = 0
                motor.set_sensory_input(sensory_input)

    # simulates each creature in the population one by one
    def eval_population(self, pop, iterations):
        for cr in pop.creatures:
            self.run_creature(cr, iterations)


# Supports running multiple simulations at once using multiple CPU cores
class ThreadedSim():
    def __init__(self, pool_size, terrain_type=DEFAULT_TERRAIN):
        # create multiple Simulation instances, one for each thread
        self.sims = [Simulation(i, terrain_type) for i in range(pool_size)]
        self.terrain_type = terrain_type

    # helper to run a creature in one thread
    @staticmethod
    def static_run_creature(sim, cr, iterations):
        sim.run_creature(cr, iterations)
        return cr

    # split the population into chunks and evaluate them in parallel using multiprocessing
    def eval_population(self, pop, iterations):
        pool_args = []
        start_ind = 0
        pool_size = len(self.sims)
        while start_ind < len(pop.creatures):
            this_pool_args = []
            for i in range(start_ind, start_ind + pool_size):
                if i == len(pop.creatures):
                    break
                sim_ind = i % pool_size
                this_pool_args.append([self.sims[sim_ind], pop.creatures[i], iterations])
            pool_args.append(this_pool_args)
            start_ind += pool_size

        # run each chunk in a multiprocessing pool to improve speed
        new_creatures = []
        for pool_argset in pool_args:
            with Pool(pool_size) as p:
                creatures = p.starmap(ThreadedSim.static_run_creature, pool_argset)
                new_creatures.extend(creatures)
        pop.creatures = new_creatures

# This function lists all available terrain types and their URDF files.
def list_available_terrains():
    """List all available terrain types"""
  
    for i, (terrain_name, urdf_file) in enumerate(TERRAIN_TYPES.items(), 1):
        marker = "✅" if terrain_name == DEFAULT_TERRAIN else "  "
    
    
#       print(f"{marker} {i}. {terrain_name}: {urdf_file} - {TERRAIN_DESCRIPTIONS.get(terrain_name, 'No description available')}")
def create_simulation_with_terrain(terrain_type, sim_id=0):
    """Create a simulation with a specific terrain type"""
    if terrain_type not in TERRAIN_TYPES:
  
        list_available_terrains()
        return None
    
   
    return Simulation(sim_id, terrain_type)

# This function creates a threaded simulation with a specific terrain type.
def create_threaded_sim_with_terrain(pool_size, terrain_type):
    """Create a threaded simulation with a specific terrain type"""
    if terrain_type not in TERRAIN_TYPES:
   
        list_available_terrains()
        return None
    
  
    return ThreadedSim(pool_size, terrain_type)


# Example usage and terrain showcase
if __name__ == "__main__":
    pass  # Replace with actual usage or test code as needed
