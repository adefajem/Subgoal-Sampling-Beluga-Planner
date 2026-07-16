"""
Created January 2025

@author: thiebaux 
"""
import copy
import json as JS
import math
import time
import random

from .exceptions import *
from .problem import Problem, Action
from .config import config


class Planner:
    def __init__(self, problem: Problem):
        """Create a Beluga Planner
        __init__: Problem x bool -> Planner
        parameters:
        - problem: Problem to solve
        """
        self.problem = problem

    def next_undelivered_jigs(self):
        """Return the list the jigs that are next in line to be delivered
        next_undelivered_jigs: -> list[Jig]
        result:
        - a jig list representting the jigs that are next to be delivered to the various lines
        """
        next = []
        for line in self.problem.lines.values():
            jig_name = line.next_undelivered_jig()
            if jig_name is not None:
                next.append((line, self.problem.jigs[jig_name]))
        return(next)
    
    ##========================================================================================
    # Each of these functions returns a list of action names. An action name being in this 
    # list means that this action will help progressing a jig with certain properties towards
    # its goal of being delivered to the factory or will progress the current flight towards
    # its goal of being unloaded / loaded. These functions are then called in a natural order,
    # that aims at mininising the potential for creating more conflicts and competition for
    # resources, in particular more clutter on the racks.


    def applicable_actions_move_to_hangar(self):
        """Return the list of Actions with the potential to progress one of the next jigs to
           be delivered from a factory trailer to a hangar
        applicable_actions_move_to_hangar:  -> list[Action]
        result:
        - the list include any appliable action capable of of delivering a jig that is next to 
          be delivered and currently on a trailer to a free hangar, or if there is no free 
          hangar, it includes any applicable action capable of freeing a hangar by moving its 
          content to an arbitrary free trailer provided there is sufficient space on some rack
          to accommodate that content. 
        """
        if self.problem.printing: print("applicable_actions_move_to_hangar")
        result = []
        # for any jig that is next to be delivered on a line and located on a factory trailer
        for (line,jig) in self.next_undelivered_jigs():
            if jig.loc in self.problem.trailers.keys():
                trailer = self.problem.trailers[jig.loc]
                if trailer.side == 'factory':
                    # try to move it to a free hangar, if any
                    free_hangars = [hangar for hangar in self.problem.hangars.values() \
                                    if hangar.content is None]
                    if free_hangars:
                        free_hangar = free_hangars[0]
                        result.append(Action("deliver_to_hangar", [jig,free_hangar,trailer,line]))
                    # else, we need to free a hangar by moving its content to a free trailer
                    else:
                        # if there is a free trailer, we select an arbitrary one
                        free_trailers = [ftrailer for ftrailer in self.problem.trailers.values() \
                                         if ftrailer.side == 'factory' and ftrailer.content is None]
                        if free_trailers:
                            free_trailer = free_trailers[0]
                            # we look at each occupied hangar, and at the jig in that hangar
                            for occupied_hangar in [hangar for hangar in self.problem.hangars.values() \
                                                    if hangar.content is not None]:
                                jig_in_hangar = self.problem.jigs[occupied_hangar.content]
                                # and check there is a rack with sufficient space for that jig
                                for rack in self.problem.racks.values():
                                    if rack.free_space(self.problem) >= jig_in_hangar.actual_size(self.problem):
                                        # if so, we try freeing the hangar by moving its jig to the free trailer
                                        result.append(Action("get_from_hangar", [jig_in_hangar, occupied_hangar, free_trailer]))
                                        break # the availability of one rack is enough
        return(result)
        # Note: checking rack space availability is a look-ahead check
        # It is to avoid moving a jig to a trailer on which it will be stuck
        # because we can't move back an empty jig to the hangar, and the jig can't be moved to a rack.
        # In a problem with just one trailer, that would create an immediate deadlock.
        # On the other hand, this choice removes possible solutions where we could temporarily
        # store a large jig on a trailer. 
        
        # deliverable_to_hangar(jig,free_hangar,line) :- next_undelivered_jig(line,jigs), in(jig,trailer),=(trailer.side,factory),free(hangar)
        # deliver_to_hangar(jig,free_hangar,line) :- deliverable_to_hangar(jig,free_hangar,line)
        # no_jig_deliverable_to_hangar :- not deliverable_to_hangar(jig,free_hangar,line)

    def applicable_actions_clear_factory_trailer_to_deliver_jig(self):
        """Return the list of Actions with the potential to clear a factory trailer to enable
           one the actions in the previous function
        applicable_actions_clear_factory_trailer_to_deliver_jig:  -> list[Action]
        result:
        - in the previous function, we needed a trailer to either deliver the next jig, or
          clear a hangar; in case none is avaiable, this function lists any appliable action 
          capable of clearing another trailer, by putting down that trailer content to a rack 
          with sufficient capacity.
        """
        if self.problem.printing: print("applicable_actions_clear_factory_trailer_to_deliver_jig")
        result = []
        # for any jig that is next to be delivered on a line and located on a factory trailer
        for (line,jig) in self.next_undelivered_jigs():
            if jig.loc in self.problem.trailers.keys():
                trailer = self.problem.trailers[jig.loc]
                if trailer.side == 'factory':
                    # here there was something about all hangars being occupied, but we probably
                    # do not need that. Since this function is only called when the previous one
                    # returned the empty list. If the previous function fails because a) all
                    # hangars are occupied and b) there are free trailers to clear them but the
                    # content of the hangar is too big to be put on a rack, then the present
                    # function may free a trailer without this being strictly needed. However, 
                    # we will be able to reverse this move if needed in subsequent actions.
                    # So it only affectsplan length. The plan could maybe be post-processed to
                    # remove spurious moves.

                    # we try to free another trailer than the one it's on.
                    for other_trailer in [otrailer for otrailer in self.problem.trailers.values() \
                                          if otrailer.side == 'factory' and otrailer.content is not None \
                                          and otrailer.content != jig.name]:
                        jig_to_move = self.problem.jigs[other_trailer.content]
                        # we can move its content to any rack that that has sufficient space
                        for rack in self.problem.racks.values():
                            if rack.free_space(self.problem) >= jig_to_move.actual_size(self.problem) \
                               and self.problem.within_unscheduled_racks_limit(jig_to_move,rack):
                                result.append(Action("put_down_rack",[jig_to_move,other_trailer,rack,'factory']))
        return(result)
    
    def applicable_actions_deliver_jig_at_top_of_rack(self):
        """Return the list of Actions with the potential to progress one of the next jigs to 
           be delivered from the top of a rack to a trailer
        applicable_actions_deliver_jig_at_top_of_rack:  -> list[Action]
        result:
        - the list include any appliable action capable of moving a jig that is next to be 
          delivered but is currently at the factory extremity of a rack to a free trailer if 
          there is a hangar, or if there is no free hangar, it includes actions to clear one
          of them with the free trailer, or finally if there is no free trailer, it includes 
          actions to clear one of the trailers by moving their content to a different rack 
          (with sufficient capacity) than the original jig to deliver was on.          
        """
        if self.problem.printing: print("applicable_actions_deliver_jig_at_top_of_rack")
        result = []
        return(result)

