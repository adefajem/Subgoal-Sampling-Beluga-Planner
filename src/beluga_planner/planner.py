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
    def __init__(self,problem: Problem):
        """Create a Beluga Planner
        __init__: Problem x bool -> Planner
        parameters:
        - problem: Problem to solve
        """
        self.problem = problem
        
    def next_undelivered_jigs(self):
        """Return the list the jigs that are next in line to be deliverd
        next_undelivered_jigs:  -> list[Jig]
        result:
        - a Jig list representing the jigs that are next to be delivered on the various lines
        """
        next = []
        for line in self.problem.lines.values():
            jig_name = line.next_undelivered_jig()
            if jig_name is not None:
                next.append((line,self.problem.jigs[jig_name]))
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
                    else :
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
                                        # if so, we try freeing the hagar by moving its jig to the free trailer
                                        result.append(Action("get_from_hangar", [jig_in_hangar,occupied_hangar,free_trailer]))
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
        # for any jig next to be delivered, located at the top (factory side) of a rack
        for (line,jig) in self.next_undelivered_jigs():
            if jig.loc in self.problem.racks.keys():
                rack = self.problem.racks[jig.loc]
                if rack.jig_at_side('factory') == jig.name:
                    # if there is a free trailer, we select an arbitrary one
                    empty_trailers = [trailer for trailer in self.problem.trailers.values() \
                                      if trailer.side == 'factory' and trailer.content is None]
                    if empty_trailers:
                        empty_trailer = empty_trailers[0]
                        # if a hangar is free, pickup the jig from the rack with the trailer
                        ####### Added these two lines and the else
                        free_hangars = [hangar for hangar in self.problem.hangars.values() \
                                        if hangar.content is None]
                        if free_hangars:
                            result.append(Action("pick_up_rack",[jig,empty_trailer,rack,'factory']))
                        else:
                            # otherwise free an occupied hangar whose content could be moved
                            # to a rack, using the empty trailer. Note: I am not checking that
                            # this rack is different from the rack the jig is currently on.
                            # Should I? 
                            for occupied_hangar in [hangar for hangar in self.problem.hangars.values() \
                                                    if hangar.content is not None]:
                                jig_in_hangar = self.problem.jigs[occupied_hangar.content]
                                for some_rack in self.problem.racks.values(): 
                                    if some_rack.free_space(self.problem) >= jig_in_hangar.actual_size(self.problem):
                                        result.append(Action("get_from_hangar", [jig_in_hangar,occupied_hangar,empty_trailer]))
                                        break # there just needs to be one
                    else:
                        # otherwise, if there are no free trailers, free one by moving its content to a
                        # rack that is different from the one the jig is on and which has sufficient
                        # capacity, if this does not violate free rack limits
                        for occupied_trailer in [trailer for trailer in self.problem.trailers.values() \
                                                 if trailer.side == 'factory' and trailer.content is not None]:
                            jig_to_move = self.problem.jigs[occupied_trailer.content]
                            for other_rack in [orack for orack in self.problem.racks.values() if orack != rack]:
                                if other_rack.free_space(self.problem) >= jig_to_move.actual_size(self.problem) \
                                   and self.problem.within_unscheduled_racks_limit(jig_to_move,other_rack):
                                    result.append(Action("put_down_rack",[jig_to_move,occupied_trailer,other_rack,'factory']))
        return(result)
    
    def applicable_actions_clear_jig_in_rack(self):  
        """Return the list of Actions with the potential to progress one of the next jigs to 
           be delivered from the middle of a rack by clearing the jigs that are in front of it
        applicable_actions_clear_jig_in_rack:  -> list[Action]
        result:
        - the list include any appliable action capable of progressing jig that is next to be
          delivered but is currently at the middle of a rack, by moving the jig at the fatcory
          extremity of this rack to a free trailer if there is a hangar. Similarly to the 
          previous function, if there is no free hangar, the list includes actions to clear 
          one of them with the free trailer, or finally if there is no free trailer, it 
          includes actions to clear one of the trailers by moving their content to a different
          rack (with sufficient capacity) than the original jig to deliver was on.          
        """
        if self.problem.printing: print("applicable_actions_clear_jig_in_rack")
        result = []
        # for any jig next to be delivered on a line, currently located on a rack, locate the
        # jig at the factory extremity (i.e. top) of a rack, if different.
        for (line,jig) in self.next_undelivered_jigs():
            if jig.loc in self.problem.racks.keys():
                rack = self.problem.racks[jig.loc]
                jig_top = rack.jig_at_side('factory')
                if jig_top is not None and jig_top != jig.name:
                    jig_at_top_of_rack = self.problem.jigs[jig_top]
                    # if there is a free trailer, we select an arbitrary one
                    empty_trailers = [trailer for trailer in self.problem.trailers.values() \
                                      if trailer.side == 'factory' and trailer.content is None]
                    if empty_trailers:
                        empty_trailer = empty_trailers[0]
                        # TODO: unclear why we're checking hangars here.
                        # - We won't be able to deliver a loaded extremity jig, even if it's needed
                        #   by another line as we would have picked this up by an earlier function
                        # - and we won't be able to deliver an empty jig.  
                        # if a hangar is free, pick up the rack's top jig with the free trailer
                        free_hangars = [hangar for hangar in self.problem.hangars.values() \
                                        if hangar.content is None]
                        if free_hangars:
                            result.append(Action("pick_up_rack",[jig_at_top_of_rack,empty_trailer,rack,'factory']))                        
                        else:
                            # otherwise free an occupied hangar whose content could be moved to
                            # a rack, using the empty trailer. Note: I am not checking that this
                            # rack is different from the rack the jig is currently on. Should I? 
                            for occupied_hangar in [hangar for hangar in self.problem.hangars.values() \
                                                    if hangar.content is not None]:
                                jig_in_hangar = self.problem.jigs[occupied_hangar.content]
                                for some_rack in self.problem.racks.values():
                                    if some_rack.free_space(self.problem) >= jig_in_hangar.actual_size(self.problem):
                                        result.append(Action("get_from_hangar", [jig_in_hangar,occupied_hangar,empty_trailer]))
                                        break # there just needs to be one
                    else:
                        # otherwise, if there are no free trailers, free one by moving its
                        # content to a rack that is different from the one the jig is on and
                        # which has sufficient capacity, if this does not violate free rack limits
                        for occupied_trailer in [trailer for trailer in self.problem.trailers.values() \
                                                 if trailer.side == 'factory' and trailer.content is not None]:
                            jig_to_move = self.problem.jigs[occupied_trailer.content]
                            for other_rack in [orack for orack in self.problem.racks.values() if orack != rack]:
                                if other_rack.free_space(self.problem) >= jig_to_move.actual_size(self.problem) \
                                   and self.problem.within_unscheduled_racks_limit(jig_to_move,other_rack):
                                    result.append(Action("put_down_rack",[jig_to_move,occupied_trailer,other_rack,'factory']))
        return(result)
    
    def applicable_actions_move_jig_from_beluga_trailer_to_rack(self):
        """Return the list of Actions with the potential to progress one of the next jigs to 
           be delivered from a beluga trailer to one of the racks
        applicable_actions_move_jig_from_beluga_to_trailer:  -> list[Action]
        result:
        - the list include any appliable action capable moving a jig to a rack with sufficient 
          capacity and not lading to free rack limit violation.
        """
        if self.problem.printing: print("applicable_actions_move_jig_from_beluga_trailer_to_rack")
        result = []
        # for any jig next to be delivered on a line, currently located on beluga trailer
        for (line,jig) in self.next_undelivered_jigs():
            if jig.loc in self.problem.trailers.keys():
                trailer = self.problem.trailers[jig.loc]                
                if trailer.side == 'beluga':
                    # it can be moved to any rack that has sufficient space,
                    # provided this does not violate the free racks limit
                    for rack in self.problem.racks.values():
                        if rack.free_space(self.problem) >= jig.actual_size(self.problem) \
                           and self.problem.within_unscheduled_racks_limit(jig,rack):
                            result.append(Action("put_down_rack",[jig,trailer,rack,'beluga']))
        return(result)

    def applicable_actions_move_jig_from_beluga_to_trailer(self):
        """Return the list of Actions with the potential to progress one of the next jigs to 
           be delivered from the currently processed beluga to a trailer
        applicable_actions_move_jig_from_beluga_to_trailer:  -> list[Action]
        result:
        - the list include any appliable action capable of progressing jig that is next to be 
          delivered but is currently on the beluga by moving the next jig to be unloaded from 
          the beluga to a free trailer, provided there is sufficient space on a rack to place 
          that jig on. Or if there is such rack, it includes actions enabling to switch a jig 
          from a rack to another to make space. Finally if there is no free trailer, it 
          includes actions to clear one of the trailers by moving their content to a rack with 
          sufficient capacity. 
        """
        if self.problem.printing: print("applicable_actions_move_jig_from_beluga_to_trailer")
        result = []
        # for any jig next to be delivered, currently located on the beluga being processed
        for (line,jig) in self.next_undelivered_jigs():
            if jig.loc in self.problem.flights.keys():
                flight = self.problem.flights[jig.loc]
                if flight.processing:
                    # compute the next non-empty jig to unload from that flight.
                    # We know there are some because "jig" is one of them
                    next_jig_on_flight = self.problem.jigs[flight.next_unloading_operation()]
                    # if there are empty trailers, we select an arbitrary one
                    empty_trailers = [trailer for trailer in self.problem.trailers.values() \
                                      if trailer.side == 'beluga' and trailer.content is None]
                    if empty_trailers:
                        empty_trailer = empty_trailers[0]
                        # If there is a rack with sufficient space
                        # (this is important as we can't reload the jig onto the beluga)
                        rack_with_space = [rack for rack in self.problem.racks.values() \
                                           if rack.free_space(self.problem) >= next_jig_on_flight.actual_size(self.problem)]
                        if rack_with_space:
                            # we can unload the next jig from that flight
                            result.append(Action("unload_beluga",[next_jig_on_flight,flight,empty_trailer]))
                        else:
                            # otherwise we need to make sufficient space on a rack to
                            # unload it by switching a jig from that rack to another.
                            # Let the rack from which we unload be rack1
                            for rack1 in self.problem.racks.values():
                                if rack1.jig_at_side('beluga') is not None:
                                    # the jig on the beluga sextremity of that rack is jig1
                                    jig1 = self.problem.jigs[rack1.jig_at_side('beluga')]
                                    # if there is another rack with sufficient space for jig1
                                    if [rack for rack in self.problem.racks.values() \
                                        if rack.name != rack1.name \
                                        and rack.free_space(self.problem) >= jig1.actual_size(self.problem)]:
                                        # then we can try moving jig1 to it
                                        result.append(Action("pick_up_rack",[jig1,empty_trailer,rack1,'beluga']))
                    # Note: there is no guarantee that the space freed by jig1 is large
                    # enough to get the next beluga jig off. We may need to move multiple
                    # jigs out of a single rack. If so, this will happen at the next
                    # iteration. This is where there is most potential to get into loops.
                    # It would be good to choose the jigs to move and racks to move them
                    # to wisely, but this is non-trivial
                    else:
                        # else, if there are no free trailers, free one by moving its
                        # content to a rack with sufficient capacity, if this does not
                        # violate free rack limits
                        for occupied_trailer in [otrailer for otrailer in self.problem.trailers.values() \
                                                 if otrailer.side == 'beluga' \
                                                 and otrailer.content is not None]:
                            jig_to_move = self.problem.jigs[occupied_trailer.content]
                            for rack in self.problem.racks.values():
                                if rack.free_space(self.problem) >= jig_to_move.actual_size(self.problem) \
                                   and self.problem.within_unscheduled_racks_limit(jig_to_move,rack):
                                    result.append(Action("put_down_rack",[jig_to_move,occupied_trailer,rack,'beluga']))
        return(result)

    def applicable_actions_switch_to_next_beluga(self):
        """Return the list containing the switch_to_next_beluga action iff the current Beluga 
           has finished processing and it is not the last flight. Return [] otherwise.
        applicable_actions_switch_to_next_beluga:  -> list[Action]
        result:
        - the list include 0 or 1 action. If in the current state we've finished loading / 
          unloading the beluga, then we can switch to processing the next Beluga (if any). 
          If not then we will need further actions to unload/load the Beluga. This is the 
          purpose of the following functions.
        """
        if self.problem.printing: print("applicable_actions_switch_to_next_beluga")
        result = []
        if self.problem.current_flight().next_unloading_operation() is None and \
           self.problem.current_flight().next_loading_operation() is None:
            if self.problem.last_flight():
                for line in self.problem.lines.values():
                    if line.schedule != line.delivered:
                        return(result)
            result.append(Action("switch_to_next_beluga",[]))
        return(result)

    def applicable_actions_unload_next_jig_from_beluga(self):
        """Return the list of Actions with the potential to progress the unloading of the 
           next jig from the currently processed beluga onto a trailer
        applicable_actions_unload_next_jig_from_beluga:  -> list[Action]
        result:
        - the list include any appliable action capable of progressing the jig that needs to 
          be unloaded next to a free trailer, provided there is sufficient space on a rack 
          to place that jig on. Or if there is such rack, it includes actions enabling to 
          switch a jig from a rack to another to make space. Finally if there is no free 
          trailer, it includes actions to clear one of the trailers by moving their content to
          a rack with sufficient capacity. 
        """
        if self.problem.printing: print("applicable_actions_unload_next_jig_from_beluga")
        result = []
        # if there is a next unloading operation for the current flight
        next_op = self.problem.current_flight().next_unloading_operation()
        if next_op is not None:
            next_jig_on_flight = self.problem.jigs[next_op]
            # from then on, it's exactly like in the function above. -- factorisation?
            # if there are empty trailers, we select an arbitrary one
            empty_trailers = [trailer for trailer in self.problem.trailers.values() \
                              if trailer.side == 'beluga' and trailer.content is None]
            if empty_trailers:
                empty_trailer = empty_trailers[0]                    
                # If there is a rack with sufficient space (this is important as we
                # cannot reload the jig onto the beluga)
                rack_with_space = [rack for rack in self.problem.racks.values() \
                                   if rack.free_space(self.problem) >= next_jig_on_flight.actual_size(self.problem)]
                if rack_with_space:
                    # we can unload the next jig from that flight
                    result.append(Action("unload_beluga",[next_jig_on_flight,self.problem.current_flight(),empty_trailer]))
                else: # we need to switch between racks
                    for rack1 in self.problem.racks.values():
                        if rack1.jig_at_side('beluga') is not None:
                            jig1 = self.problem.jigs[rack1.jig_at_side('beluga')]                                   
                            if [rack for rack in self.problem.racks.values() \
                                if rack.name != rack1.name \
                                and rack.free_space(self.problem) >= jig1.actual_size(self.problem)]:
                                result.append(Action("pick_up_rack",[jig1,empty_trailer,rack1,'beluga']))
            else:
                # otherwise, if there are no free trailers, free one by moving its
                # content to a rack that has sufficient capacity, if this does not
                # violate free rack limits
                for occupied_trailer in [otrailer for otrailer in self.problem.trailers.values() \
                                         if otrailer.side == 'beluga' and otrailer.content is not None]:
                    jig_to_move = self.problem.jigs[occupied_trailer.content]
                    for rack in self.problem.racks.values():
                        if rack.free_space(self.problem) >= jig_to_move.actual_size(self.problem) \
                           and self.problem.within_unscheduled_racks_limit(jig_to_move,rack):
                            result.append(Action("put_down_rack",[jig_to_move,occupied_trailer,rack,'beluga']))
        return(result)
                                
    def applicable_actions_load_next_empty_jig_on_beluga(self):
        """Return the list of Actions with the potential to progress the next jig type to be 
           loaded on the beluga by loading an empty jig of that time from a trailer.
        applicable_actions_load_next_empty_jig_on_beluga: -> list[Action]
        result:
        - the list include any appliable action capable of progressing the jig that needs to 
          be unloaded next to a free trailer, provided there is sufficient space on a rack to 
          place that jig on. Or if there is such rack, it includes actions enabling to switch 
          a jig from a rack to another to make space. Finally if there is no free trailer, it 
          includes actions to clear one of the trailers by moving their content to a rack with 
          sufficient capacity. 
        """
        if self.problem.printing: print("applicable_actions_load_next_empty_jig_on_beluga")
        result = []
        # if there is a next loading operation for the current flight
        next_op = self.problem.current_flight().next_loading_operation()
        if next_op is not None:
            # and if one of the beluga trailers carries a jig of that type
            non_empty_trailers_on_beluga_side = [trailer for trailer in self.problem.trailers.values() \
                                                 if trailer.side == 'beluga' and trailer.content is not None]
            trailers_with_type = [trailer for trailer in non_empty_trailers_on_beluga_side \
                                  if trailer.content is not None \
                                  and self.problem.jigs[trailer.content].type == next_op \
                                  and self.problem.jigs[trailer.content].empty]
            # then select an arbitrary one of these trailers
            if trailers_with_type:
                trailer_with_type = trailers_with_type[0]
                jig_with_type = self.problem.jigs[trailer_with_type.content]
                # and load its jig onto the beluga
                result.append(Action("load_beluga",[jig_with_type,self.problem.current_flight(),trailer_with_type]))
        return(result)
    
    def applicable_actions_get_next_empty_jig_from_rack_top(self):        
        """Return the list of Actions with the potential to progress the next jig type to be 
           loaded on the beluga with jigs of that type located at the top of a rack
        applicable_actions_get_next_empty_jig_from_rack_top: -> list[Action]
        result:
        - the list include any appliable action capable of progressing the jig that needs to 
          be unloaded next by moving a jig of the appropriate type located at the top of a 
          rack to a free trailer. Or if there is no free trailer, it includes actions to clear 
          one of the trailers by moving their content to a rack with sufficient capacity, 
          provided this does not violate free rack limits.
        """
        if self.problem.printing: print("applicable_actions_get_next_empty_jig_from_rack_top")
        result = []
        # if there is a next loading operation for the current flight
        next_op = self.problem.current_flight().next_loading_operation()
        if next_op is not None:
            # then look for empty jigs of that type at the top of a rack on the beluga side
            for rack_with_type in self.problem.racks.values():
                if rack_with_type.jig_at_side('beluga') is not None:
                    jig_with_type = self.problem.jigs[rack_with_type.jig_at_side('beluga')]
                    if jig_with_type.type == next_op and jig_with_type.empty:
                        # if there are empty beluga trailer, select an arbitrary one
                        empty_trailers = [trailer for trailer in self.problem.trailers.values() \
                                          if trailer.side == 'beluga' and trailer.content is None]
                        if empty_trailers:
                            empty_trailer = empty_trailers[0]
                            # and pick up the empty jig from the rack with the trailer
                            result.append(Action("pick_up_rack",[jig_with_type,empty_trailer,rack_with_type,'beluga']))
                        else:
                            # else, free a trailer by moving its content to another rack with
                            # enough capacity, provided this doesn't violate free rack limits
                            for occupied_trailer in [otrailer for otrailer in self.problem.trailers.values() \
                                                     if otrailer.side == 'beluga' and otrailer.content is not None]:
                                jig_to_move = self.problem.jigs[occupied_trailer.content]
                                for other_rack in [orack for orack in self.problem.racks.values() \
                                                   if orack != rack_with_type]:
                                    if other_rack.free_space(self.problem) >= jig_to_move.actual_size(self.problem) \
                                       and self.problem.within_unscheduled_racks_limit(jig_to_move,other_rack):
                                        result.append(Action("put_down_rack",[jig_to_move,occupied_trailer,other_rack,'beluga']))
        return(result)
    
    def applicable_actions_clear_next_empty_jig(self):
        """Return the list of Actions with the potential to progress the next jig type to be 
           loaded on the beluga with jigs of that type located somewhere on a rack
        applicable_actions_clear_next_empty_jig: -> list[Action]
        result:

        - the list include any appliable action capable of progressing the jig that needs to be
          unloaded next by clearing the jigs above a empty jib of an appropriate type located
          anywhere on a rack. it includes actions to move the top jig to be cleared on that rack 
          to a free beluga trailer. Or if there is no free trailer, it includes actions to clear 
          one of the trailers by moving their content to a rack with sufficient capacity, 
          provided this does not violate free rack limits.
        """
        if self.problem.printing: print("applicable_actions_clear_next_empty_jig")
        result = []
        # if there is a next loading operation for the current flight
        next_op = self.problem.current_flight().next_loading_operation() 
        if next_op is not None:
            # then look at the empty jigs of that type located somewhere on a rack
            racks_with_type = [rack for rack in self.problem.racks.values() \
                               if next_op in map(lambda j: self.problem.jigs[j].type,rack.jigs)]
            # and try to clear them by moving the jig on top of that rack on the beluga side
            for rack_with_type in racks_with_type:
                jig_at_top = self.problem.jigs[rack_with_type.jig_at_side('beluga')]
                # if there are some empty trailers, select an arbitrary one
                empty_trailers = [trailer for trailer in self.problem.trailers.values() \
                                  if trailer.side == 'beluga' and trailer.content is None]
                if empty_trailers:
                    empty_trailer = empty_trailers[0]
                    # and move the top jig onto the trailer
                    result.append(Action("pick_up_rack",[jig_at_top,empty_trailer,rack_with_type,'beluga']))
                else:
                    # otherwise, free a trailer by moving its content to another rack with
                    # sufficient capacity, provided this doesn't violate free rack limits
                    for occupied_trailer in [otrailer for otrailer in self.problem.trailers.values() \
                                             if otrailer.side == 'beluga' and otrailer.content is not None]:
                        jig_to_move = self.problem.jigs[occupied_trailer.content]
                        for other_rack in [orack for orack in self.problem.racks.values() \
                                           if orack != rack_with_type]:
                            if other_rack.free_space(self.problem) >= jig_to_move.actual_size(self.problem) \
                               and self.problem.within_unscheduled_racks_limit(jig_to_move,other_rack):
                                result.append(Action("put_down_rack",[jig_to_move,occupied_trailer,other_rack,'beluga']))
        return(result)
        
    def applicable_actions_move_next_empty_jig_from_factory_trailer(self):
        """Return the list of Actions with the potential to progress the next jig type to be 
           loaded on the beluga with jigs of that type located on a factory trailer
        applicable_actions_move_next_empty_jig_from_factory_trailer: -> list[Action]
        result:
        - the list include any appliable action capable of progressing the jig that needs to 
          be unloaded next by moving a jig of the appropriate type located on a factory trailer.
          it includes all actions consisting in moving such a jig on a rack with sufficient 
          capacity, provided this does not violate free rack limits.
        """
        if self.problem.printing: print("applicable_actions_move_next_empty_jig_from_factory_trailer")
        result = []
        # if there is a next loading operation for the current flight
        next_op = self.problem.current_flight().next_loading_operation()
        if next_op is not None:
            # and if one of the factory trailers carries a jig of that type
            non_empty_trailers_on_factory_side = [trailer for trailer in self.problem.trailers.values() \
                                                  if trailer.side == 'factory' and trailer.content is not None]
            trailers_with_type = [trailer for trailer in non_empty_trailers_on_factory_side
                                  if trailer.content is not None \
                                  and self.problem.jigs[trailer.content].type == next_op \
                                  and self.problem.jigs[trailer.content].empty]
            if trailers_with_type:
                trailer_with_type = trailers_with_type[0]
                jig_with_type = self.problem.jigs[trailer_with_type.content]
                # move it to a rack with sufficient space, provided this doesn't lead to
                # violating free rack limits
                for rack in self.problem.racks.values():
                    if rack.free_space(self.problem) >= jig_with_type.actual_size(self.problem) \
                       and self.problem.within_unscheduled_racks_limit(jig_with_type,rack):
                        result.append(Action("put_down_rack",[jig_with_type,trailer_with_type,rack,'factory']))
        return(result)

    def applicable_actions_move_next_empty_jig_from_hangar(self):
        """Return the list of Actions with the potential to progress the next jig type to be 
           loaded on the beluga with jigs of that type located on a hangar
        applicable_actions_move_next_empty_jig_from_hangar: -> list[Action]
        result:
        - the list include any appliable action capable of progressing the jig that needs to 
          be unloaded next by moving a jig of the appropriate type located on a hangar.
          it includes all actions consisting in moving such a jig on a a free trailer provided 
          there is one and a rack with sufficient capacity to host the jib. Or if there is
          no free trailer, it includes actions to free one by moving their content to a rack 
          with sufficient capacity, provided this does not violate free rack limits.
        """
        if self.problem.printing: print("applicable_actions_move_next_empty_jig_from_hangar")
        result = []
        # if there is a next loading operation for the current flight
        next_op = self.problem.current_flight().next_loading_operation()
        if next_op is not None:
            # and if one of the hangars carries a jig of that type
            non_empty_hangars = [hangar for hangar in self.problem.hangars.values() \
                                 if hangar.content is not None]
            hangars_with_type = [hangar for hangar in non_empty_hangars \
                                 if self.problem.jigs[hangar.content].type == next_op \
                                 and self.problem.jigs[hangar.content].empty]
            if hangars_with_type:
                hangar_with_type = hangars_with_type[0]
                jig_with_type = self.problem.jigs[hangar_with_type.content]
                empty_trailers = [trailer for trailer in self.problem.trailers.values() \
                                  if trailer.side == 'factory' \
                                  and trailer.content is None]
                # then if there is an empty trailer
                if empty_trailers:
                    empty_trailer = empty_trailers[0]
                    # and a rack with sufficient space to host the jig
                    # I have added these two lines to make sure we can put the jig on a rack
                    rack_with_space = [rack for rack in self.problem.racks.values() \
                                       if rack.free_space(self.problem) >= jig_with_type.actual_size(self.problem)]
                    if rack_with_space:
                        # then get the jig from the hangar onto an arbitrary free trailer
                        result.append(Action("get_from_hangar",[jig_with_type,hangar_with_type,empty_trailer]))
                    else: 
                        # otherwise if there is no rack with free space, we need to switch jigs
                        # between racks to make space
                        for rack1 in self.problem.racks.values():
                            if rack1.jig_at_side('factory') is not None:
                                jig1 = self.problem.jigs[rack1.jig_at_side('factory')]   
                                if [rack for rack in self.problem.racks.values() \
                                    if rack.name != rack1.name \
                                    and rack.free_space(self.problem) >= jig1.actual_size(self.problem)]:
                                    result.append(Action("pick_up_rack",[jig1,empty_trailer,rack1,'factory']))
                else:
                    # and if there is no free trailer, we need to free one by moving its content
                    # to a rack with sufficient capacity, without violating free rack limits
                    for occupied_trailer in [otrailer for otrailer in self.problem.trailers.values() \
                                             if otrailer.side == 'factory' \
                                             and otrailer.content is not None]:
                        jig_to_move = self.problem.jigs[occupied_trailer.content]
                        for rack in self.problem.racks.values():
                            if rack.free_space(self.problem) >= jig_to_move.actual_size(self.problem) \
                               and self.problem.within_unscheduled_racks_limit(jig_to_move,rack):
                                result.append(Action("put_down_rack",[jig_to_move,occupied_trailer,rack,'factory']))
        return(result)

    def applicable_actions(self):
        """Return the set of Actions that could be applied next
        applicable_actions:  -> set[Action]
        result:
        - applies the previous functions in order and return the first non-empty result
        """
        result = self.applicable_actions_move_to_hangar()
        if result:
            return(set(result))
        result = self.applicable_actions_clear_factory_trailer_to_deliver_jig()
        if result:
            return(set(result))
        result = self.applicable_actions_deliver_jig_at_top_of_rack()
        if result:
            return(set(result))
        result = self.applicable_actions_clear_jig_in_rack()
        if result:
            return(set(result))
        result = self.applicable_actions_move_jig_from_beluga_trailer_to_rack()
        if result:
            return(set(result))
        result = self.applicable_actions_move_jig_from_beluga_to_trailer()
        if result:
            return(set(result))
        result = self.applicable_actions_switch_to_next_beluga()
        if result:
            return(set(result))
        result = self.applicable_actions_load_next_empty_jig_on_beluga()
        if result:
            return(set(result))
        result = self.applicable_actions_get_next_empty_jig_from_rack_top()
        if result:
            return(set(result))
        result = self.applicable_actions_clear_next_empty_jig()
        if result:
            return(set(result))
        result = self.applicable_actions_move_next_empty_jig_from_factory_trailer()
        if result:
            return(set(result))
        result = self.applicable_actions_move_next_empty_jig_from_hangar()
        if result:
            return(set(result))
        result = self.applicable_actions_unload_next_jig_from_beluga()
        if result:
            return(set(result))
        return(set())

    def is_goal(self):
        """Return true iff the problem state is a goal state
        applicable_actions:  -> bool
        result:
        - a boolean saying whether the current state is a goal
        """
        # all flights must have been processed
        if self.problem.current_flight() is not None:
            return False
        # and all deliveries must have been made
        for line in self.problem.lines.values():
            if line.delivered != line.schedule:
                return False
        return True

    ##========================================================================================
    # These two functions are not used. They were meant to compute a probability distribution
    # on the next action refecting the inverse of the badness of the resulting state, so that
    # sampling can take these probabilities into account. In the current implementation,
    # actions are sampled uniformely from those returned by the "applicable action" function
    ##========================================================================================
    
    def action_probability(self,action):
        """Return the inverse of the badness of the successor state if the action is a put 
        down or pick up acion
        applicable_actions: str x tuple[str] -> float
        parameters
        - action: a string + string list representing an action
        result:
        - a float which is 1/badness(s') where s = result(action,s) if action is pickup or putdown 
          and 1.0 otherwise
        """
        if action.name == "put_down_rack":
            return(1/self.average_badness_after_adding(*action.args))
        elif action.name == "pick_up_rack":
            return(1/self.average_badness_after_removing(*action.args))
        else:
            return(1.0)

    def probability_distribution(self,actions):
        """Return a probability distribution over actions applied in a state, which inversely 
           proportional to the badness of the successor state
        applicable_actions: list[str x tuple[str]] -> list[str x float] 
        result:
        - returns the probability distribution based on the action probability function
        """
        distribution = list(map(lambda x: self.action_probability(x),actions))
        total = sum(distribution)
        result = list(map(lambda x: x/total,distribution))
        return(result)

    ##========================================================================================
    # End of non-used part
    ##========================================================================================
    

    def bin_packing(self):
        """Return and executes a plan suffix rearranging the jigs on the racks to minimise 
           the number of free racks.
        bin_packing:  -> list[str]
        result:
        - the plan only uses pickup and putdown actions. It applies the heuristic of picking 
          up the largest jig from one of the extremities of a rack and putting it on a new 
          non-empty rack where this results in the smallest amount of free space. 
        changes:
        - executes the plan, hence changese the positions of the jigs on the racks.
        # Note: this is only used at the end of the global plan, and is kept only if this 
        improves the score.
        """
        result = []
        # directory mapping each side to one free trailer located at that side, if any.
        free_trailer = dict()
        for side in ['beluga','factory']:
            for trailer in self.problem.trailers.values():
                if trailer.content == None and trailer.side == side:
                    free_trailer[side] = trailer
                    break                
        improvement_is_possible = True
        # until we reach a fixpoint
        while improvement_is_possible:
            # recompute the jigs at extremities of racks at which there is a free trailer
            extremity_jigs = []
            for rack in self.problem.racks.values():
                for side in free_trailer.keys():
                    j = rack.jig_at_side(side)
                    if j is not None and self.problem.jigs[j] not in extremity_jigs:
                        extremity_jigs.append(self.problem.jigs[j])
            if not extremity_jigs:
                break
            # sort them by increasing order of size
            extremity_jigs.sort(key=lambda x: x.actual_size(self.problem))
            # check whether we can improve the situation
            improvement_is_possible = False
            while extremity_jigs and not improvement_is_possible:
                if self.problem.printing: print(str(list(map(lambda x: x.name,extremity_jigs))))
                # pickup the next largest jig
                jig = extremity_jigs.pop()                
                origin_rack = self.problem.racks[jig.loc]
                best_capacity = origin_rack.free_space(self.problem)
                best_rack = origin_rack
                if origin_rack.jig_at_side('beluga') == jig.name \
                   and 'beluga' in free_trailer.keys():
                    best_side = 'beluga'
                elif origin_rack.jig_at_side('factory') == jig.name \
                     and 'factory' in free_trailer.keys():
                    best_side = 'factory'
                else:
                    raise Error()
                if self.problem.printing: print("looking at jig: "+jig.name+" currently on rack "+origin_rack.name+" with spare capacity "+str(best_capacity))
                # select the (different and non-empty) rack that results in the smallest
                # possible spare capacity, if any
                for rack in self.problem.racks.values():
                    if rack != origin_rack and rack.jigs:
                        spare_capacity = rack.free_space(self.problem) - jig.actual_size(self.problem)
                        if spare_capacity >=0 and spare_capacity < best_capacity:
                            best_capacity= spare_capacity
                            best_rack = rack
                            improvement_is_possible = True
                            if self.problem.printing: print("improvement_possible:  move "+jig.name+" from "+origin_rack.name+" to "+best_rack.name+ " with spare capacity "+str(spare_capacity))
            # if there is such a rack, make the move
            if improvement_is_possible:
                if self.problem.printing: print("I am moving "+jig.name+" from "+origin_rack.name+" to "+best_rack.name)
                pickup = Action("pick_up_rack",[jig,free_trailer[best_side],origin_rack,best_side])
                putdown = Action("put_down_rack",[jig,free_trailer[best_side],best_rack,best_side])
                result.append(pickup)
                result.append(putdown)
                pickup.execute(self.problem)
                putdown.execute(self.problem)
            else:
                if self.problem.printing: print("no improvement is possible")
        # return the plan suffix
        return(result)

    def random_walk(self,seed: int = config.seed,timeout: int = config.timeout,
                    alpha: float = config.alpha, beta: float = config.beta):
        """Return a plan obtained by random walk in the space of actions defined above
        random_walk: int x int x real x real -> list[str x float] 
        parameters:
        - seed: seed for randomly selecting the action from the list of applicable ones
        - timeout: timeout in sec for the random walk
        - alpha, beta: the alpha and beta coefficients for the problem score computation
        result:
        - a tuple consisting of:
        * the plan obtained by random walk + bin-packing suffix if beneficial
        * the time to compute it
        * the plan score
        - raises OutOfTime if no valid plan could be found by the deadline
        - raises NoPlanFound if a deadend is reached
        - raises Error in case of internal error
        """        
        random.seed = seed
        # numpy.random.seed = seed
        plan = []
        if self.problem.printing: print(self)
        start_time = time.time()
        # until a plan is found or an exception is reached
        while True:
            # if the goal is reached a plan has been found
            if self.is_goal():
                if self.problem.printing: print("plan found")
                # remove the last switch_beluga_flight action
                plan.pop()
                # compute the plan prefix using bin packing and include it in the result
                # iff it increases the plan score
                score_before = self.problem.score(plan,alpha,beta)
                full_plan = plan+self.bin_packing()                
                score_after = self.problem.score(full_plan,alpha,beta)
                delta_score = score_after - score_before
                if delta_score > 0:
                    return(full_plan,time.time()-start_time,score_after)
                else:
                    return(plan,time.time()-start_time,score_before)
            else:
                # otherwise if time is up, raise an OutOfTime exception
                if time.time() - start_time > timeout:
                    raise OutofTime()
                # otherwise compute the list of possible next actions
                actions = list(self.applicable_actions())
                # and append a randomly selected one to the plan and execute it
                if actions:
                    selected_action = random.choice(tuple(actions))
                    # selected_action = actions[numpy.random.choice(len(actions), p=numpy.array(self.probability_distribution(actions)))]
                    plan.append(selected_action)
                    selected_action.execute(self.problem)
                # if no action is applicable, a deadend is reached and NoPlanFound is raised
                else:
                    if self.problem.printing: print(self)
                    raise NoPlanFound()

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
        seed = -1
        # initialises the number of trials in which either type of exception is reached
        nb_no_plan_found = 0
        nb_out_of_time = 0
        # initialises the result
        best_plan = None
        best_score = -math.inf
        start_time = time.time()
        best_prob = None
        best_i = None
        # perform the trials
        for i in range(1,max_nb_trials+1):        
            seed +=1
            # if time.time() - start_time > 850:
            #    break
            try:                
                # run a random walk on a copy of the problem
                newprob = copy.deepcopy(self)
                (rplan,rtime,rscore) = newprob.random_walk(seed,timeout,alpha,beta)
                # update the best result if needed
                plan = rplan
                score = rscore
                if score > best_score:
                    best_plan = plan
                    best_score = score
                    best_prob = newprob
                    best_i = i
                # if we're not optimising and a plan has been found then return the result
                if not optimise:
                    return(((best_plan,time.time()-start_time,best_score),best_i,newprob))
            # if applicable increment the counters of the two types of failures
            except NoPlanFound:
                 nb_no_plan_found +=1
                 continue
            except OutofTime:
                 nb_out_of_time +=1
                 continue
        # otherwise continue to improve the plan and return the best one at the end
        if best_score > -math.inf:
            return((best_plan,time.time()-start_time, best_score),best_i,best_prob)
        # or if no plan was ever found return the applicable failure type
        elif nb_out_of_time > nb_no_plan_found:
            raise OutofTime()
        else:
            raise NoPlanFound()

    
    def print_plan(self,plan,file,json = config.json):
        if json:
            print(JS.dumps(list(map(lambda a: a.action2dict(), plan))),file=file)
        else:
            print("\n".join(map(lambda a: str(a),plan)),file=file)
