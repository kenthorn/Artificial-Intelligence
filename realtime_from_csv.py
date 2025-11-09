# # # realtime_from_csv.py

# # This script runs a real-time simulation of a creature using its genome data from a CSV file.
# # It connects to a PyBullet simulation, creates an arena and terrain, loads the creature's URDF,
# # and simulates its movement based on the DNA provided in the CSV file.
# # The script measures the distance moved by the creature over a specified time period.
# # It is designed to be run from the command line with the CSV filename as an argument
# # and can be used to test different terrains by specifying the terrain type.
# # The terrain can be configured via an external `terrain_config` module or defaults to a predefined terrain type.
# # The script also includes a `Mountain` class to create a mountain-like terrain with rocks and an arena.
# # The terrain is generated using a Gaussian function to create a realistic mountain surface.
# # The script uses the `genome` and `creature` modules
# # to handle the creature's DNA and behavior, and PyBullet for the simulation environment.
# ## Import necessary modules


import os 
import genome
import sys
import creature
import pybullet as p
import time 
import random
import numpy as np
import math

# Import terrain configuration
try:
    from terrain_config import get_active_terrain, TERRAIN_DESCRIPTIONS
    DEFAULT_TERRAIN = get_active_terrain()
except ImportError:

    DEFAULT_TERRAIN = 'gaussian_pyramid'
    TERRAIN_DESCRIPTIONS = {}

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
import math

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

## ... usual starter code to create a sim and floor
def main(csv_file, terrain_type=None):
    """
    Main function to run realtime creature simulation from CSV
    
    Args:
        csv_file: Path to the CSV file containing creature genome
        terrain_type: Optional terrain type to use (if None, uses config default)
    """
    assert os.path.exists(csv_file), "Tried to load " + csv_file + " but it does not exists"

    # Use specified terrain or fall back to default
    if terrain_type is None:
        # Check if terrain type is specified via environment variable (from UI)
        terrain_type = os.environ.get('TERRAIN_TYPE', DEFAULT_TERRAIN)
    
    # Validate terrain type
    if terrain_type not in TERRAIN_TYPES:
     
        terrain_type = DEFAULT_TERRAIN

    # Connect to PyBullet simulation
    p.connect(p.GUI)
    p.setPhysicsEngineParameter(enableFileCaching=0)
    p.configureDebugVisualizer(p.COV_ENABLE_GUI, 0)
    p.setGravity(0, 0, -10)

    # build a fresh arena and terrain for this run
    mountain = Mountain()
    arena_size = 20
    mountain.make_arena(arena_size=arena_size)

    # Load selected terrain
    p.setAdditionalSearchPath('shapes/')
    terrain_urdf = TERRAIN_TYPES[terrain_type]
    terrain_position = (0, 0, -1)
    terrain_orientation = p.getQuaternionFromEuler((0, 0, 0))
    p.loadURDF(terrain_urdf, terrain_position, terrain_orientation, useFixedBase=1)
    
 
    
#   p.setRealTimeSimulation(1)


    # generate a random creature
    cr = creature.Creature(gene_count=1)
    dna = genome.Genome.from_csv(csv_file)
    cr.update_dna(dna)
    # save it to XML
    with open('test.urdf', 'w') as f:
        f.write(cr.to_xml())
    # load it into the sim
    rob1 = p.loadURDF('test.urdf')
    # spawn
    p.resetBasePositionAndOrientation(rob1, [0, 5.5, 1], [0, 0, 0, 1])
    start_pos, orn = p.getBasePositionAndOrientation(rob1)

    # iterate 
    elapsed_time = 0
    wait_time = 1.0/240 # seconds
    total_time = 30 # seconds
    step = 0
    while True:
        p.stepSimulation()
        step += 1
        if step % 24 == 0:
            motors = cr.get_motors()
            assert len(motors) == p.getNumJoints(rob1), "Something went wrong"
            for jid in range(p.getNumJoints(rob1)):
                mode = p.VELOCITY_CONTROL
                vel = motors[jid].get_output()
                p.setJointMotorControl2(rob1, 
                            jid,  
                            controlMode=mode, 
                            targetVelocity=vel)
            new_pos, orn = p.getBasePositionAndOrientation(rob1)
            #print(new_pos)
            dist_moved = np.linalg.norm(np.asarray(start_pos) - np.asarray(new_pos))
            print(dist_moved)
        time.sleep(wait_time)
        elapsed_time += wait_time
        if elapsed_time > total_time:
            break

    print("TOTAL DISTANCE MOVED:", dist_moved)


# # Run the main function if this script is executed directly
if __name__ == "__main__":
    assert len(sys.argv) == 2, "Usage: python playback_test.py csv_filename"
    main(sys.argv[1])

