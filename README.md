# Subgoal Sampling Beluga Planner

This is a simple planner for the Competition version of the Beluga use case.

It solves 90% of the Competition training problems within the 15 min timeframe -- most of them in a matter of milliseconds or seconds.

## How it Works

**Finding a plan.** The planner currently performs a series of random walks or trials, where each trial is a possible run of an ad-hoc non-deterministic "policy". This non-deterministic policy narrows down the set of actions that can be taken in each state to a small set of potentially useful actions. Some policy runs can have loops and each trial is therefore subject to a timeout. There is no guarantee that the small set of actions allowed by the policy is sufficient, i.e. no guarantee that a run reaching a goal exists. Hence, even when the number of trials tend to infinity, this approach is not guaranteed to find a solution, even if one exists, especially if the problem is constrained. 

**Optimising free racks.** The current approach runs a bin packing heuristic at the end of any trial leading to a plan. This heuristic produces a plan suffix that increases the number of empty racks. That suffix is kept iff it improves the plan score (i.e. if the increase of empty racks overweighs the plan length increase). The code has a few options (not used at present) to instead enforce a limit over used racks at any time (either applying that limits to all racks or to a subset of racks we identified), and which could lead to a more principled but expensive ways of optimising free racks.

**Optimising plan quality.** There is an option to return the first solution found, or to optimise plan quality by returning the best solution found over the trials. There are many opportunities to try to improve this, if one is prepared to forego scalability, for instance by using depth-bounded Monte Carlo tree search, or Beam search. Another option would be to translate the non-deterministic policy into axioms to guide a planner (as per the IJCAI submission of Dillon, Gustav and Rostislav), or into an HTN, and use off-the-shelf planners. This could be done in conjunction with a time window shifting approach to avoid the explosion due to number of flights (as per Rebecca's experiments on the previous version of Beluga).


## Content of the Repo
- **Python:** contains the code
  - **Python/beluga_planner:** contains the code for the planer
    - **Python/simple_beluga_planner/config.py:** contains the default parameters of the planner
    - **Python/simple_beluga_planner/problem.py:** classes to represent the problem
    - **Python/simple_beluga_planner/planner.py:** planner class
    - **Python/simple_beluga_planner/planner_wrapper.py:** class to wrap the planner as required by the Competition evaluator
  - **Python/competition_evaluation_beluga_planner:** script to run the planner and evaluate with the Competition evaluation software
  - **Python/competition_mass_evaluation_beluga_planner:** as previously, but runs several configuration using multiple cores
  - **Python/simple_beluga_evaluation.py:** script to run the planner and evaluate the results with our own much faster evaluation
  - **Python/simple_beluga_mass_evaluation.py:** as previously, but runs several configuration using multiple cores
  - **Python/statistics.py:** produces a csv file summarising the results
- **Problems:** contains the training problems of the competition
- **Solutions:** contains the plan solutions files (_soln.json or _soln.txt) and evaluation outcome files (_outcome.json)
  - **Solutions/Solutions/Solutions_800t_1s:** contains the solutions for a particular run with nb_trials = 800 and timeout = 1s, i.e. with 800 random trials of at most 1 sec each.


## How to Run it

The Python directory provides two scripts to run the planner on **the whole Competition training problem set**:

- **Python/simple_beluga_evaluation.** This should work as is. The two important parameters to fix are at the top of the file:
  - `nb_trials`: number of trials to perform
  - `optimise`: False means we return the first plan found, and True the best plan over all the trials
  - you may also need to change `problem_dir` and `solution_dir` if different from in this repositoty
  - other default parameters can be changed in the __config file__ Python/simple_beluga_planner/config.py

- **Python/competition_beluga_evaluation**, which uses the competition evaluation software. The important parameters to fix are:
  - the parameters above, as for the simple beluga evaluation
  - in Python/simple_beluga_planner/config.py: the `competition_toolkit_path` variable
  - in case you've used this script, the script Python/statistics.py can provide a summary of the results as a csv file

**To run the planner on a single problem instance**, then assuming appropriate definitions of problem_file_name and solution_file, try:
```python
from beluga_planner.problem import Problem
from beluga_planner.planner import Planner

prob= Problem(problem_file_name)
planner = Planner(prob)
((plan,runtime,score),_,_) = planner.series_of_random_walks()
planner.print_plan(plan,file = solution_file)
```
This will use the default parameters in Python/simple_beluga_planner/config.py. The signature of `series_of_random_walks` is:
```python
def series_of_random_walks(self,max_nb_trials: int = config.max_nb_trials,
                               optimise: bool = config.optimise,
                               timeout: int = config.timeout,
                               alpha: float = config.alpha,beta: float = config.beta):
        """Return a plan for the problem obtained by a series of random walks in the space of 
           actions defined above
        series_of_random_walks: int x bool x int x float x float -> Tuple[Tuple[List[str],float,float],int,Problem] 
        parameters:
        - max_nb_trials: maximum number of trials to perform
        - optimise: true if we're optimising the plan score over all the trials, and 
          false if we're returning the first plan found
        - timeout: timeout in sec for the random walk
        - alpha, beta: the alpha and beta coefficients for the problem score computation
        result:
        - a tuple consisting of:
        a) the result of the random walk that led to the best plan, i.e.
        * the (best) plan obtained by random walk + bin-packing suffix if beneficial
        * the time to compute it
        * the plan score
        b) the number of trials after which this plan was found
        c) the state at the end of the plan
        - raises OutOfTime if no valid plan is found and a timeout is reached in most trials
        - raises NoPlanFound if no valid plan is found and a deadend is reached in most trials
        - raises Error in case of internal error
        """        
```


