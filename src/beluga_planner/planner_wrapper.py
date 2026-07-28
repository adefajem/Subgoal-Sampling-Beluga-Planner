"""
Created January 2025

@author: thiebaux
"""

import json
from .exceptions import *
from .problem import Problem
from .planner import Planner
from .config import config

import sys
sys.path.insert(0, config.competition_toolkit_path)
from evaluation.planner_examples import FixedPlanDeterministicPlanner
from evaluation.evaluators import DeterministicEvaluator
from beluga_lib.beluga_problem import BelugaProblem
from beluga_lib.beluga_problem import BelugaProblemDecoder


class PlannerWrapper:
    def __init__(self,problem_dir: str,solution_dir:str):
        """Create PlannerWrapper
        __init__: str x srt -> PlannerWrapper
        parameters:
        - problem_dir: name of the directory in which the JSON problems are located
        - solution_dir: name of the directory in which the JSON solutions need to be written
        result: 
        - creates a PlannerWrapper capable of solving a problem in the problem_dir,
          of writing a solution to the solution_dir and having it evaluated with
          the competition evaluator.
        """
        self.problem_dir = problem_dir
        self.solution_dir = solution_dir
        
    def plan(self,problem_name: str,
             max_nb_trials: int = config.max_nb_trials,
             optimise:bool = config.optimise,
             alpha: float = config.alpha, beta: float = config.beta):
        """Return plan for problem
        __init__: str x int x bool x float x float -> SingleSimulationOutcome
        parameters:
        - problem_name: name of the problem to be solved (filename without extension)
        - max_nb_trials: maximum number of trials to perform
        - optimise: true if we're optimising the plan score over all the trials, and 
          false if we're returning the first plan found
        - timeout: timeout in sec for the random walk
        - alpha, beta: the alpha and beta coefficients for the problem score computation
        result: 
        - return the outcome of the competition evaluator for the generated plan
        changes:
        - print the plan in problem_dir/problem_name_soln.JSON
        - print the result of the evaluation in problem_dir/problem_name_outcome.JSON
        """
        # create full problem and solution file name
        full_problem_filename = self.problem_dir+problem_name+".json"
        full_solution_filename = self.solution_dir+problem_name+"_soln.json"
        try:
            # call the planner and get the plan (or [] if no plan was found)
            planner = Planner(Problem(full_problem_filename))
            ((plan,runtime,score),trial,_) = planner.series_of_random_walks(max_nb_trials,optimise)
            print(f"{problem_name:<50}",end="")
            print(f"{'plan length ' + str(len(plan)):<25}",end="")
            print(f"{'iteration ' + str(trial):<20}",end="")
            print(f"{'score ' + str(round(score,3)):<20}",end="")
            print(f"{'run-time ' +str(round(runtime,3)):<20}")
        except OutofTime:
            print(f"{problem_name:<50}",end="")
            print("out of time")
            plan = []
        except NoPlanFound:
            print(f"{problem_name:<50}",end="")
            print("no plan found")
            plan = []
        except:
            print(f"{problem_name:<50}",end="")
            print("error")
            plan = []
        # write the plan into the solution file
        solution_file = open(full_solution_filename, 'w')
        planner.print_plan(plan,file = solution_file)
        solution_file.close()
        solution_file = open(full_solution_filename, 'r')

        # set up a competition "fixed plan planner" from the solution file
        fixed_plan_deterministic_planner = FixedPlanDeterministicPlanner(solution_file)
        
        # build a competition Beluga Problem from the problem file
        with open(full_problem_filename,'r') as problem_file:
            problem_text = " ".join(line.rstrip() for line in problem_file)
            problem_file.close()        
        beluga_problem =  BelugaProblemDecoder().decode(problem_text)

        # build a competition evaluator from the Beluga Problem, and  fixed plan planner
        evaluator = DeterministicEvaluator(beluga_problem,
                                           problem_name,
                                           self.solution_dir,
                                           fixed_plan_deterministic_planner,
                                           len(plan)+2,
                                           None,
                                           alpha,beta)
        # set it up and run it
        # this will return the outcome of the evaluator and create the outcome file
        evaluator.setup()        
        return(evaluator.evaluate())
        
        
        

        

            
