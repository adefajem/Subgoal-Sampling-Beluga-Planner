import os
import time
from beluga_planner.exceptions import *
from beluga_planner.problem import Problem
from beluga_planner.planner import Planner

    
# Change this to solve more problems. 300 is a good value.
# The default in config.py is 800, which is close to the 900 allocated in the competition.
# Note each iteration is currently capped at 1 sec of CPU time.
nb_trials = 3

# Change this to return the first plan found and stop the trials there (optimise = False)
# The default in config.py is to optimise the quality of the plan over all trials (optimise = True).
optimise = False

problem_dir = '../Problems/'
solution_dir = '../Solutions/'

solved = []
timeout = []
unsolved = []
error = []
sum_score = 0
start_time = time.time()

for p in sorted(os.listdir(problem_dir)):
    print(f"{p:<50}", end="")
    prob= Problem(problem_dir+p)
    planner = Planner(prob)
    try:        
        ((plan,runtime,score),trial,_) = planner.series_of_random_walks(nb_trials,optimise)
        print(f"{'plan length ' + str(len(plan)):<25}",end="")
        print(f"{'iteration ' + str(trial):<20}",end="")
        print(f"{'score ' + str(round(score,3)):<20}",end="")
        print(f"{'run-time ' +str(round(runtime,3)):<20}")
        sum_score += score
        solved.append(p)
        solution_file = open(solution_dir+p[:-5]+"_soln.txt", 'w')
        print(str(score),str(trial),str(runtime),file = solution_file)
        planner.print_plan(plan,file = solution_file,json=False)
        solution_file.close()
    except OutofTime:
        print("out of time")
        timeout.append(p)
    except NoPlanFound:        
        print("no plan found")
        unsolved.append(p)
    except ZeroDivisionError:
        error.append(p)
    except Error:
        print("error")
        error.append(p)
print("solved: "+str(len(solved))+"  "+str(solved))
print("\n")
print("timeout: "+str(len(timeout))+"  "+str(timeout))
print("\n")
print("unsolved: "+ str(len(unsolved))+"  "+str(unsolved))
print("error: "+ str(len(error))+"  "+str(error))
print("total score: "+str(sum_score))
print("average score: "+str(sum_score/(len(solved))))
print("total run time: "+str(time.time()-start_time))
    

# timeouts so far (22)
#timeout_problems = ['problem_261_s304_j19_r2_oc63_f14.json', 'problem_103_s145_j266_r20_oc21_f173.json', 'problem_154_s196_j270_r20_oc80_f154.json', 'problem_79_s121_j97_r6_oc80_f34.json', 'problem_126_s168_j123_r12_oc21_f63.json', 'problem_193_s236_j183_r17_oc20_f88.json', 'problem_94_s136_j218_r20_oc51_f129.json', 'problem_131_s173_j50_r6_oc52_f33.json', 'problem_134_s176_j247_r18_oc21_f94.json', 'problem_114_s156_j796_r20_oc51_f175.json', 'problem_226_s269_j212_r20_oc52_f120.json', 'problem_61_s103_j89_r13_oc22_f65.json', 'problem_172_s215_j336_r20_oc20_f141.json', 'problem_47_s89_j131_r12_oc80_f60.json', 'problem_177_s220_j31_r2_oc22_f14.json', 'problem_122_s164_j165_r16_oc52_f82.json', 'problem_77_s119_j160_r10_oc28_f50.json', 'problem_88_s130_j397_r20_oc23_f161.json', 'problem_171_s214_j426_r20_oc80_f189.json', 'problem_170_s213_j332_r20_oc22_f162.json', 'problem_11_s53_j174_r19_oc51_f96.json', 'problem_46_s88_j23_r2_oc59_f9.json']

# special case to check out (1)
# special_case = ['problem_152_s194_j27_r4_oc82_f21.json']
            
         
# Definitely not solvable (1)
# definitely_unsolvable_problems = ['problem_44_s86_j16_r2_oc50_f5.json']
