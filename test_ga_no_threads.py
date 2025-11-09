# # test_ga_no_threads.py

# handles testing routines for automated validation
import unittest

# used for directory creation and file path handling
import os
import csv  # ⬅️ added for CSV summary export

# import custom modules used to simulate evolution and behavior
import population    # responsible for managing groups of creatures and fitness selection
import simulation    # executes the physical simulation of each creature
import genome        # provides tools for crossover, mutation, and genome encoding
import creature      # defines the creature structure, including joints and DNA
import numpy as np   # enables numerical analysis like averaging fitness scores


# this test case simulates a basic genetic algorithm evolution cycle
class TestGA(unittest.TestCase):
    def testBasicGA(self):
        # experiment parameters that define how evolution runs
        run_id = 1                    
        population_size = 10      
        initial_genome_size = 3
         # use different mutation rates for more varied evolution

        point_mutation_rate = 0.25

        shrink_mutation_rate = 0.25

        grow_mutation_rate = 0.25      
        num_generations = 100       

        # prepare a unique directory to save elite genomes from each generation
        base_dir = "elite_genomes"
        while os.path.exists(f"{base_dir}_run_{run_id}"):
            run_id += 1
        output_dir = f"{base_dir}_run_{run_id}"
        os.makedirs(output_dir)
        print(f"Saving elite genomes to: {output_dir}")

        # ⬇️ create directory and file for saving summary CSV
        csv_dir = "runsummary"
        os.makedirs(csv_dir, exist_ok=True)
        csv_path = os.path.join(csv_dir, f"generation_stats_run_{run_id}.csv")
        with open(csv_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Generation", "Fittest", "Mean Fitness", "Mean Links", "Max Links"])

        # create initial population and start the physics simulation engine
        pop = population.Population(pop_size=population_size, gene_count=initial_genome_size)
        sim = simulation.Simulation()

        # storage for logging generation-wise statistics
        all_avg_fitness = []
        all_best_fitness = []

        # evolutionary loop that runs across multiple generations
        for generation in range(num_generations):
            # simulate each creature’s movement in the physics world
            for cr in pop.creatures:
                sim.run_creature(cr, 2400)  # simulate for approx. 10 seconds

            # evaluate performance by retrieving fitness scores and complexity
            fits = [cr.get_distance_travelled() for cr in pop.creatures]
            links = [len(cr.get_expanded_links()) for cr in pop.creatures]

            # display basic statistics about this generation's results
            print(generation,
                  "fittest:", np.round(np.max(fits), 3),
                  "mean:", np.round(np.mean(fits), 3),
                  "mean links", np.round(np.mean(links)),
                  "max links", np.round(np.max(links)))

            # ⬇️ also log this generation's stats to CSV
            with open(csv_path, "a", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([
                    generation,
                    np.round(np.max(fits), 3),
                    np.round(np.mean(fits), 3),
                    int(np.round(np.mean(links))),
                    int(np.round(np.max(links)))
                ])

            # store generation performance for post-run summary
            all_avg_fitness.append(np.mean(fits))
            all_best_fitness.append(np.max(fits))

            # prepare to create the next generation based on current fitness
            fit_map = population.Population.get_fitness_map(fits)
            new_creatures = []

            for _ in range(len(pop.creatures)):
                # select two parents using fitness-based selection
                p1_ind = population.Population.select_parent(fit_map)
                p2_ind = population.Population.select_parent(fit_map)
                p1 = pop.creatures[p1_ind]
                p2 = pop.creatures[p2_ind]

                # apply genetic operations: crossover and multiple types of mutation
                dna = genome.Genome.crossover(p1.dna, p2.dna)
                dna = genome.Genome.point_mutate(dna, rate=point_mutation_rate, amount=0.25)

                dna = genome.Genome.shrink_mutate(dna, rate=shrink_mutation_rate)

                dna = genome.Genome.grow_mutate(dna, rate=grow_mutation_rate)

                # create a new creature using the modified DNA
                cr = creature.Creature(1)
                cr.update_dna(dna)
                new_creatures.append(cr)

            # apply elitism: copy the best-performing creature to the new generation
            max_fit = np.max(fits)
            for cr in pop.creatures:
                if cr.get_distance_travelled() == max_fit:
                    elite = creature.Creature(1)
                    elite.update_dna(cr.dna)
                    new_creatures[0] = elite

                    # save the elite genome for analysis and reuse
                    filename = f"elite_{generation}.csv"
                    filepath = os.path.join(output_dir, filename)
                    genome.Genome.to_csv(cr.dna, filepath)
                    break

            # replace old population with the new generation
            pop.creatures = new_creatures

        # print a final summary of the experiment and fitness results
        print(f"\nRun ID {run_id} complete")
        print("=== Experiment Configuration Summary ===")
        print(f"Population Size        : {population_size}")
        print(f"Initial Genome Size    : {initial_genome_size}")
        print(f"Mutation Rates         : point={point_mutation_rate}, shrink={shrink_mutation_rate}, grow={grow_mutation_rate}")
        print(f"Number of Generations  : {num_generations}")
        print("=== Fitness Results ===")
        print("Average Fitness over all generations:", np.round(np.mean(all_avg_fitness), 3))
        print("Best Fitness achieved:", np.round(np.max(all_best_fitness), 3))
        print("Average of Best Fitness Scores:", np.round(np.mean(all_best_fitness), 3))

        # ⬇️ append final summary to CSV
        with open(csv_path, "a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([])
            writer.writerow(["=== Summary ==="])
            writer.writerow(["Run ID", run_id])
            writer.writerow(["Population Size", population_size])
            writer.writerow(["Initial Genome Size", initial_genome_size])
            writer.writerow(["Mutation Rates", f"point={point_mutation_rate}, shrink={shrink_mutation_rate}, grow={grow_mutation_rate}"])
            writer.writerow(["Number of Generations", num_generations])
            writer.writerow(["Average Fitness", np.round(np.mean(all_avg_fitness), 3)])
            writer.writerow(["Best Fitness", np.round(np.max(all_best_fitness), 3)])
            writer.writerow(["Average of Best Fitness Scores", np.round(np.mean(all_best_fitness), 3)])

        # simple test to confirm that evolution made progress over time
        self.assertNotEqual(all_best_fitness[0], all_best_fitness[-1])


# entry point to run the test if this script is executed directly
unittest.main()
