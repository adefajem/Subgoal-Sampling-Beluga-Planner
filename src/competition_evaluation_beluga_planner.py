"""
Created January 2025

@author: thiebaux
"""

import os
from beluga_planner.planner_wrapper import PlannerWrapper

# Change this to solve more problems. 300 is a good value.
# The default in config.py is 800, which is close to the 900 allocated in the competition.
# Note each iteration is currently capped at 1 sec of CPU time.
nb_trials = 3

# Change this to return the first plan found and stop the trials there (optimise = False)
# The default in config.py is to optimise the quality of the plan over all trials (optimise = True).
optimise = False

# This solves all problems in the problem directory and write their
# solution file and evaluation file in the solution directory

problem_dir = '../Problems/'
solution_dir = '../Solutions/'

wrapper=PlannerWrapper(problem_dir,solution_dir)
for p in sorted(os.listdir(problem_dir)):
    problem_name = p[:-5]
    wrapper.plan(problem_name,nb_trials,optimise)

