# # test_simulation.py

# This file contains unit tests for the Simulation class and its methods.
# It uses the unittest framework to ensure that the Simulation class behaves as expected.
# The tests cover the existence of the Simulation class, its physics client ID,
# running a creature simulation, checking the position of the creature after running,
# and evaluating a population of creatures.
# The tests are designed to be run in a controlled environment using the PyBullet physics engine.   
import unittest
import simulation
import creature
import population
# This test suite runs a basic simulation of creatures in a population  
class TestSim(unittest.TestCase):
    def testSimExists(self):
        sim = simulation.Simulation()
        self.assertIsNotNone(sim)

    def testSimId(self):
        sim = simulation.Simulation()
        self.assertIsNotNone(sim.physicsClientId)

    def testRun(self):
        sim = simulation.Simulation()
        self.assertIsNotNone(sim.run_creature)

    def testPos(self):
        sim = simulation.Simulation()
        cr = creature.Creature(gene_count = 3)
        sim.run_creature(cr)
        self.assertNotEqual(cr.start_position, cr.last_position)
    
    def testPop(self):
        pop = population.Population(pop_size=5, gene_count=3)
        sim = simulation.Simulation()
        for cr in pop.creatures:
            sim.run_creature(cr)
        dists = [cr.get_distance_travelled() for cr in pop.creatures]
        print(dists)
        self.assertIsNotNone(dists)

## uncomment this to test the 
## multi-threaded sim
#    def testProc(self):
#        pop = population.Population(pop_size=20, gene_count=3)
#        tsim = simulation.ThreadedSim(pool_size=8)
#        tsim.eval_population(pop, 2400)
#        dists = [cr.get_distance_travelled() for cr in pop.creatures]
#        print(dists)
#        self.assertIsNotNone(dists)
# 
    def testProcNoThread(self):
        pop = population.Population(pop_size=20, gene_count=3)
        sim = simulation.Simulation()
        sim.eval_population(pop, 2400)
        dists = [cr.get_distance_travelled() for cr in pop.creatures]
        print(dists)
        self.assertIsNotNone(dists)
# # Run the tests
unittest.main()
