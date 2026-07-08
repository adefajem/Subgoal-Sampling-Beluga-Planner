class Config:
    def __init__(self):
    
        # minimum number of racks that must stay free at all times (default 0)
        # this can be changed here for all problems, or at anytime for the current problem
        # with the function problem.set_min_free_racks(int)
        self.min_free_racks: int = 0
    
        # does min_free_racks only applies to unscheduled racks? (default False -- it applies to all racks)
        # unscheduled racks are racks that contain jigs that are not on the delivery schedule of any production lines
        # these jigs form a large fraction of the jigs that remain on the racks at the end of the plan
        self.min_applies_to_unscheduled_racks_only: bool = False
        
        # should debugging info be printed?
        self.printing: bool = False
        
        # parameters alpha and beta in the competition plan score
        self.alpha: float = 0.7
        self.beta: float = 0.0004
        
        # starting seed for the random walk planner. Seed gets incremented by 1 at each trial
        self.seed: int = 0
        
        # timeout (in sec) for each random walk. No point increasing beyond 2 for the competition 
        self.timeout: int = 2
        
        # maximum number of random walk trials performed
        # 800 with a timeout of 1sec, will use 13 min. Competition is 15 min.
        # good results are obtained with much less than this. 
        self.max_nb_trials: int = 800
        
        # should all max_nb_trials trials be run and the best plan selected?
        # default True: we will stop when the first plan is found.
        # if optimise = False, we stop the trials as soon as the first plan is found
        self.optimise: bool = True
        
        # should plans be printed in json  or plain text? 
        self.json: bool = True
        
        # path to the beluga toolkit -- only needed to use the competition evaluator
        self.competition_toolkit_path: str = '/home/Beluga-Competition/Beluga-AI-Challenge-Toolkit/'

config = Config()


# used in Problem
# min_free_racks: int = 0
# min_applies_to_unscheduled_racks_only: bool = False
# printing
# alpha, beta


# in Planner
# seed: int = 0
# timeout: int = 1
# alpha: float = 0.1
# beta: float = 0.1
# max_nb_trials: int =    [[[not a default]]]
# optimise: bool = False
# json: bool = True


# in PlannerWrapper:
# beluga_toolkit_path: str = '/home/sylvie/Research/Beluga-Competition/Beluga-AI-Challenge-Toolkit/')
# trials_limit
# optimise
# alpha, beta


