import json
import os
import math

# Create a csv file with the results in the Solution directory:
# - problem name
# - number of jigs
# - number of racks
# - number of flights
# - is the problem solved (True/False)
# - plan length
# - number of free racks
# - completition score
# - summary: number of problems solved,  and
# - average plan length per jig, percentage free racks, average competition score over the solved problems


solution_dir = "../Solutions/Solutions_800t_1s/"
statistics_filename = solution_dir+"statistics.csv"
statistics_file = open(statistics_filename,'w')
print("id,problem,nb_jigs,nb_racks,nb_flights,solved,steps,free_racks,score_alpha-0.7_beta-0.0004", file = statistics_file)

nb_solved = 0
av_steps = 0.0
perc_free_racks = 0.0
sum_score = 0.0
factor = 10000

optit_problem_id = -1
for p in sorted(os.listdir(solution_dir)):
    if p.endswith("outcome.json"):
        optit_problem_id +=1
        problem_name = p[:-13]
        full_solution_filename = solution_dir+problem_name+"_outcome.json"
        solution_file = open(full_solution_filename, 'r')
        data = json.load(solution_file)
        solution_file.close()
        for parameter in problem_name.split("_"):
            if parameter.startswith("j"):
                jigs = parameter[1:]
            elif parameter.startswith("r"):
                racks = parameter[1:]
            elif parameter.startswith("f"):
                flights = parameter[1:]
        goal_reached = data["goal_reached"]
        score = factor * data["score"]["value"]
        if data["goal_reached"]:            
            free_racks = data["free_racks"]
            final_step = data["final_step"]
        else:
            free_racks = 0
            final_step = 0
        print(str(optit_problem_id)+","+problem_name+","+str(jigs)+","+str(racks)+","+str(flights)+","+str(goal_reached)+","+str(final_step)+","+str(free_racks)+","+str(round(score,4)), file = statistics_file)
        solution_file.close()
        if data["goal_reached"]:
            nb_solved +=1
        av_steps += float(final_step)/float(jigs)
        perc_free_racks += float(free_racks)/float(racks)
        sum_score += score
av_steps /=nb_solved
perc_free_racks = perc_free_racks*100/nb_solved
print("summary,,,,,"+str(nb_solved)+","+str(round(av_steps,4))+","+str(round(perc_free_racks,2))+","+str(round(sum_score/optit_problem_id,4)),file = statistics_file)
statistics_file.close()
        
        

        

            
