## test_population.py

# This file contains unit tests for the Population class and its methods.
# It uses the unittest framework to ensure that the Population class behaves as expected.           

import unittest
import population 
import numpy as np
# This test suite runs a basic genetic algorithm simulation
class TestPop(unittest.TestCase):
    ## check for a parent id in the range 0-2
    def testSelPar(self):
        fits = [2.5, 1.2, 3.4]
        fitmap = population.Population.get_fitness_map(fits)
        pid = population.Population.select_parent(fitmap)
        self.assertLess(pid, 3)

    ## parent id should be 1 as the first fitness is zero
    ## second is 1000 and third is 0.1 , so second should 
    ## almost always be selected
    def testSelPar2(self):
        fits = [0, 1000, 0.1]
        fitmap = population.Population.get_fitness_map(fits)
        pid = population.Population.select_parent(fitmap)
        self.assertEqual(pid, 1)    
#    ## check that the population is initialized with the correct number of creatures
unittest.main()