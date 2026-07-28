"""
Created January 2025

@author: thiebaux
"""

import os
import sys
from beluga_planner.planner_wrapper import PlannerWrapper
from multiprocessing import Pool

# This solves all problems in the problem directory with
# different nb of trials and optimise flag, and write their
# solution file, evaluation file in the solution directory,
# as well as a log file.


def solve(args):
    wrapper = args[0]
    problem = args[1]
    nb_trials = args[2]
    optimise = args[3]
    try: 
        solution = wrapper.plan(problem,nb_trials,optimise)
        return solution
    except: print("error in evaluation of problem "+problem)
    return None

multicore = True

problem_dir = '../Problems/'

if multicore:
    solution_main_dir = '../Solutions/Competition/Multicore/'
else:
    solution_main_dir = '../Solutions/Competition/Singlecore/'
    

for optimise in [False,True]:
    for nb_trials in [1,3,10,100,300,800]:
        
        solution_dir = solution_main_dir+'Solutions_'+str(nb_trials)+"t_1s_"+str(optimise)+"o/"
        if not os.path.exists(solution_dir):
            os.mkdir(solution_dir)

        out = sys.stdout
        with open(solution_dir+"log.txt","a") as output:
            sys.stdout = output

            wrapper=PlannerWrapper(problem_dir,solution_dir)
            problemnames = list(map(lambda x: x[:-5],[p for p in sorted(os.listdir(problem_dir))]))
            arguments = [(wrapper,p,nb_trials,optimise) for p in problemnames]
            if multicore:
                with Pool() as pool:
                    results = pool.imap_unordered(solve,arguments)
                    for r in results:
                        ()
            else:
                for args in arguments:
                    solve(args)
                    
        sys.stdout = out

