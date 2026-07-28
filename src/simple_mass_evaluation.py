import os
import time
import sys
from multiprocessing import Pool
from beluga_planner.exceptions import *
from beluga_planner.problem import Problem
from beluga_planner.planner import Planner

multicore = True

def solve(args):
    p = args[0]
    nb_trials = args[1]
    optimise = args[2]
    solution_file_name = args[3]
    
    print(f"{p:<50}", end="")
    prob= Problem(problem_dir+p)
    planner = Planner(prob)
    try:        
        solution = planner.series_of_random_walks(nb_trials,optimise)
        if solution is not None:
            ((plan,runtime,score),trial,rest) = solution
            print(f"{'plan length ' + str(len(plan)):<25}",end="")
            print(f"{'iteration ' + str(trial):<20}",end="")
            print(f"{'score ' + str(round(score,3)):<20}",end="")
            print(f"{'run-time ' +str(round(runtime,3)):<20}")
            solution_file = open(solution_file_name, 'w')
            print(str(score),str(trial),str(runtime),file = solution_file)
            planner.print_plan(plan,file = solution_file,json=False)
            solution_file.close()
        return (p,score)
    except OutofTime:
        print("out of time")
    except NoPlanFound:        
        print("no plan found")
    except Error:
        print("error")
    return None


problem_dir = '../Problems/'
if multicore:
    solution_main_dir = '../Solutions/Simple/Multicore/'
else:
    solution_main_dir = '../Solutions/Simple/Singlecore/'


for optimise in [False,True]:
    for nb_trials in [1,3,10,100,300,800]:
        solution_dir = solution_main_dir+'Solutions_'+str(nb_trials)+"t_1s_"+str(optimise)+"o/"
        if not os.path.exists(solution_dir):
            os.mkdir(solution_dir)

        solved = []
        sum_score = 0
        start_time = time.time()

        out = sys.stdout
        with open(solution_dir+"log.txt","a") as output:
            sys.stdout = output

            arguments = [(p,nb_trials,optimise,solution_dir+p[:-5]) for p in sorted(os.listdir(problem_dir))]
            if multicore:
                with Pool() as pool:
                    results = pool.imap_unordered(solve,arguments)
                    for solution in results:
                        if solution is not None:
                            (p,score) = solution
                            sum_score += score
                            solved.append(p)
                        
            else:
                for args in arguments:
                    (p,solution ) = solve(args)
                    if solution is not None:
                        (p,score) = solution
                        sum_score += score
                        solved.append(p)            

            print("solved: "+str(len(solved))+"  "+str(solved))
            print("\n")
            print("total score: "+str(sum_score))
            print("total run time: "+str(time.time()-start_time))

        sys.stdout = out
