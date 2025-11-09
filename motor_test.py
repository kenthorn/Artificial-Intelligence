# # motor_test.py

# This script tests different motor configurations in a simulated environment using PyBullet.
# It generates creatures with varying numbers of genes, simulates their movement, and analyzes motor performance.
# It also compares the performance of different motor types and provides detailed output for analysis.
## Import necessary modules

import genome
import creature
import pybullet as p
import time 
import random
import numpy as np

## ... usual starter code to create a sim and floor
p.connect(p.GUI)
p.setPhysicsEngineParameter(enableFileCaching=0)
p.configureDebugVisualizer(p.COV_ENABLE_GUI, 0)
plane_shape = p.createCollisionShape(p.GEOM_PLANE)
floor = p.createMultiBody(plane_shape, plane_shape)
p.setGravity(0, 0, -10)

# Enhanced creature generation with motor analysis
def test_creature_motors(gene_count=3, total_time=5):
    print(f"\n=== Testing Creature with {gene_count} genes ===")
    
    # generate a random creature
    cr = creature.Creature(gene_count=gene_count)
    
    # Analyze motor types before simulation
    motors = cr.get_motors()
    print(f"Number of motors: {len(motors)}")
    for i, motor in enumerate(motors):
        print(f"Motor {i}: Type={motor.motor_type.name}, Amp={motor.amp:.3f}, Freq={motor.freq:.3f}")
    
    # save it to XML
    with open('test.urdf', 'w') as f:
        f.write(cr.to_xml())
    
    # load it into the sim
    rob1 = p.loadURDF('test.urdf')
    start_pos, orn = p.getBasePositionAndOrientation(rob1)
    
    # Data collection for analysis
    motor_outputs = [[] for _ in motors]
    positions = []
    velocities = []
    joint_states = []
    
    # iterate 
    elapsed_time = 0
    wait_time = 1.0 / 240 # seconds
    step = 0
    dist_moved = 0
    
    while elapsed_time < total_time:
        p.stepSimulation()
        step += 1
        
        # Motor control every 2 steps (120Hz motor updates)
        if step % 2 == 0:
            for jid in range(p.getNumJoints(rob1)):
                mode = p.VELOCITY_CONTROL
                vel = motors[jid].get_output()
                motor_outputs[jid].append(vel)
                
                # Enhanced motor control with position and torque limits
                p.setJointMotorControl2(rob1, 
                            jid,  
                            controlMode=mode, 
                            targetVelocity=vel,
                            force=50,  # Limit motor force
                            positionGain=0.1,
                            velocityGain=1.0)
        
        # Data collection every 24 steps (10Hz)
        if step % 24 == 0:
            new_pos, orn = p.getBasePositionAndOrientation(rob1)
            positions.append(new_pos)
            
            # Calculate velocity
            if len(positions) > 1:
                dt = wait_time * 24
                vel = np.linalg.norm(np.array(new_pos) - np.array(positions[-2])) / dt
                velocities.append(vel)
            
            # Joint state information
            joint_info = []
            for jid in range(p.getNumJoints(rob1)):
                joint_state = p.getJointState(rob1, jid)
                joint_info.append({
                    'position': joint_state[0],
                    'velocity': joint_state[1],
                    'torque': joint_state[3]
                })
            joint_states.append(joint_info)
            
            dist_moved = np.linalg.norm(np.asarray(start_pos) - np.asarray(new_pos))
            
            # Progress indicator
            if step % 240 == 0:
                print(f"Time: {elapsed_time:.1f}s, Distance: {dist_moved:.3f}, Height: {new_pos[2]:.3f}")
        
        time.sleep(wait_time)
        elapsed_time += wait_time
    
    print(f"TOTAL DISTANCE MOVED: {dist_moved:.4f}")
    print(f"FINAL HEIGHT: {positions[-1][2]:.4f}")
    print(f"MAX VELOCITY: {max(velocities) if velocities else 0:.4f}")
    
    # Motor performance analysis
    print("\n=== Motor Performance Analysis ===")
    for i, outputs in enumerate(motor_outputs):
        if outputs:
            print(f"Motor {i} ({motors[i].motor_type.name}):")
            print(f"  Avg Output: {np.mean(outputs):.3f}")
            print(f"  Output Range: {np.min(outputs):.3f} to {np.max(outputs):.3f}")
            print(f"  Output Std: {np.std(outputs):.3f}")
            print(f"  Final Energy: {motors[i].energy_level:.3f}")
    
    return {
        'distance': dist_moved,
        'final_height': positions[-1][2],
        'motor_outputs': motor_outputs,
        'positions': positions,
        'velocities': velocities,
        'motors': motors
    }
# Import necessary modules
# Test different motor configurations
def compare_motor_types():
    print("=== COMPARING DIFFERENT MOTOR CONFIGURATIONS ===")
    
    results = []
    gene_counts = [2, 3, 5, 8]
    
    for gene_count in gene_counts:
        print(f"\nTesting with {gene_count} genes...")
        result = test_creature_motors(gene_count, total_time=8)
        results.append({
            'gene_count': gene_count,
            'performance': result
        })
        
        # Reset simulation
        p.removeBody(1)  # Remove previous creature
        time.sleep(0.5)
    
    # Performance comparison
    print("\n=== PERFORMANCE COMPARISON ===")
    print("Genes | Distance | Height | Motor Types")
    print("-" * 45)
    
    for result in results:
        gc = result['gene_count']
        perf = result['performance']
        motor_types = [m.motor_type.name for m in perf['motors']]
        type_summary = ", ".join(set(motor_types))
        
        print(f"{gc:5d} | {perf['distance']:8.3f} | {perf['final_height']:6.3f} | {type_summary}")
# 
# Run the comparison
if __name__ == "__main__":
    compare_motor_types()
    
    print("\n=== INDIVIDUAL MOTOR TYPE TESTING ===")
    # Test a single creature in detail
    detailed_result = test_creature_motors(gene_count=4, total_time=10)

