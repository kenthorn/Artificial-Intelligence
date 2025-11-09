# # test_creature.py

# This file contains unit tests for the Creature class and its methods.
# It uses the unittest framework to ensure that the Creature class behaves as expected.
# The tests cover the existence of the Creature class, its methods for getting flat and expanded links,
# XML serialization, loading from XML, and the Motor class functionality.
# It also tests the distance travelled by the creature during updates.
# The tests are designed to be run in a controlled environment using the PyBullet physics engine.
# It assumes that the creature module and its dependencies are correctly implemented.
# The tests can be run using a test runner or directly from the command line.
## Import necessary modules
import unittest
import creature
import pybullet as p
# # Connect to PyBullet in DIRECT mode for testing
class TestCreature(unittest.TestCase):
    def testCreatExists(self):
        self.assertIsNotNone(creature.Creature)

    def testCreatureGetFlatLinks(self):
        c = creature.Creature(gene_count=4)
        links = c.get_flat_links()
        self.assertEqual(len(links), 4)

    def testExpLinks(self):
        c = creature.Creature(gene_count=25)
        links = c.get_flat_links()
        exp_links = c.get_expanded_links()
        self.assertGreaterEqual(len(exp_links), len(links))

    def testToXMLNotNone(self):
        c = creature.Creature(gene_count=2)
        xml_str = c.to_xml()
        self.assertIsNotNone(xml_str)

    def testLoadXML(self):
        c = creature.Creature(gene_count=20)
        xml_str = c.to_xml()
        with open('test.urdf', 'w') as f:
            f.write(xml_str)
        p.connect(p.DIRECT)
        cid = p.loadURDF('test.urdf')
        self.assertIsNotNone(cid)

      
    def testMotor(self):
        m = creature.Motor(0.1, 0.5, 0.5)
        self.assertIsNotNone(m)

    def testMotorVal(self):
        m = creature.Motor(0.1, 0.5, 0.5)
        self.assertEqual(m.get_output(), 1)

    def testMotorVal2(self):
        m = creature.Motor(0.6, 0.5, 0.5)
        m.get_output()
        m.get_output()     
        self.assertGreater(m.get_output(), 0)
    
    def testDist(self):
        c = creature.Creature(3)
        c.update_position((0, 0, 0))
        d1 = c.get_distance_travelled()
        c.update_position((1, 1, 1))
        d2 = c.get_distance_travelled()
        self.assertGreater(d2, d1)
        

unittest.main()