"""
Created January 2025

@author: thiebaux
"""
import copy
import json
import math
from .exceptions import Error, Inapplicable
from .config import config

class JigType:
    def __init__(self, name: str, size_empty: int, size_loaded: int, jigs: list[str]):
        """Create JigType 
        __init__: str x int x int x list[str]-> JigType
        parameters:
        - name: a string giving the name of the jig type
        - size_empty: an int giving the size of the jig when empty
        - size_loaded: an int giving the size of the jig when loaded
        - jigs: list[str] listing the names of all the jigs with that type
        result:
        - a JigType recording
          * the type name
          * the size of the jig when emptied and loaded     
        """
        self.name = name
        self.size_empty = size_empty
        self.size_loaded = size_loaded
        self.jigs = jigs

    def __str__(self):
        """String representation of JigType
        __str__: -> str
        result:
        - a string listing the features of the JigType
        """
        return('name: ' + self.name + ', size_empty: '+ str(self.size_empty) + \
               ', size_loaded: ' + str(self.size_loaded) + ', jigs: ' + str(self.jigs))


class Jig:
    def __init__(self, name: str, type: str, loc: str, empty: bool):
        """Create Jig
        __init__: str x JigType x str x bool -> Jig
        parameters:
        - name: a string giving the name of the Jig
        - type: a string giving the name of its type
        - loc: a string giving the name of its location (initially a rack or a beluga)
        - empty: a boolean which is true iff the jig is currently empty
        result:
        - a Jig recording
          * the jig name
          * the name of its type
          * the name of its location
          * whether it is empty
          * whether the jig is unscheduled, i.e whether it is a non-empty jig not
            scheduled to be delivered to a production line during the course of the problem
        """
        self.name = name
        self.type = type
        self.loc = loc
        self.empty = empty
        # unscheduled is initially false. This can be used in free rack optimisation.
        self.unscheduled = False

    def __str__(self):
        """Return a string representation of Jig
        __str__: -> str
        result:
        - a string listing the features of the Jig
        """
        return('name: ' + self.name + ', type: ' + str(self.type) + ', loc: ' + str(self.loc) + \
               ', empty: '+ str(self.empty)+ ', unscheduled: '+str(self.unscheduled))
    
    def actual_size(self, problem): 
        """ Return the size currently occupied by the Jig
        actual_size: Problem -> int
        parameters:
        - problem: problem the jig is part of, as it has a record of the jig types
        result:
        - int representing the jig size, calculated from its type and empty/loaded status
        """
        t = problem.jigtypes[self.type]
        if self.empty:
            return(t.size_empty)
        else:
            return(t.size_loaded)


class Rack:
    def __init__(self, name: str, size: int, jigs: list[str]):
        """Create Rack
        __init__: str x int x list[str] -> Rack
        parameters:
        - name: a string giving the name of the Rack
        - size: an int giving the size = capacity of the Rack when empty
        - jigs: a list giving the sequences of jigs on the rack, starting on the Beluga side
        result:
        - a Rack recording
          * the rack name
          * its size
          * the sequence of jig names on the rack
          * the badness of the rack, which is an integer reflecting how much the order of the 
            jigs conflict with the current goals to be achieved ===> NOT CURRENTLY USED
          * the list of names of unscheduled jigs (see above)
        """
        self.name = name
        self.size = size
        self.jigs = jigs
        self.badness = None
        self.unscheduled_jigs = []
    
    def __str__(self):
        """Return a string representation of Rack
        __str__: -> str
        result:
        - a string listing the features of the Rack
        """
        return('name: ' + self.name + ', size: '+ str(self.size) + ', jigs: ' + str(self.jigs) + \
               ', badness: ' + str(self.badness) + ', unscheduled jigs' + str(self.unscheduled_jigs))
    
    def free_space(self, problem):
        """Return the free space currently available on a Rack
        free_space:  Problem -> int
        parameters:
        - problem: Problem the rack is part of -- needed to determine free space on rack
        result:
        - an int representing the space not occupied by jigs
        """
        return(self.size - sum(map(lambda j: problem.jigs[j].actual_size(problem),self.jigs)))

    def jig_at_side(self, side: str):
        """Return the name of the jig at the top of the rack at the given side, if any, or None
        jig_at_side: side -> str
        parameters:
        - side: side ('factory' / 'beluga') of interest
        result:
        - an str representing the name of the jig and None if the rack is empty.
        - raises an Error exception if the side is not 'factory' or 'beluga'
        """
        if len(self.jigs) == 0:
            return(None)
        if side == 'beluga':
            return(self.jigs[0])
        elif side == 'factory':
            return(self.jigs[len(self.jigs)-1])
        else: raise Error()

    def remove_at_side(self, side: str, jig_name: str):
        """Remove from the named jig from the rack if it is at the given side of the rack
        remove_at_side: str x str -> NoneType
        parameters:
        - side: side ('factory' / 'beluga') of interest
        - jig_name: name of the jig to remove
        changes:
        - removes the jig from the rack if it is at the given side
        - raises Error if the jig is not at the given side
        """
        if self.jig_at_side(side) == jig_name:
            self.jigs.remove(jig_name)
        else: raise Error()

    def add_at_side(self, side, jig_name):
        """Add the jig at the end of the given side of the rack
        add_at_side: str x str -> NoneType
        parameters:
        - side: side ('factory' / 'beluga') of interest
        - jig_name: name of the jig to add
        changes:
        - adds the jig from the rack if it is at the given side
        - raises an Error exception if the side is not 'factory' or 'beluga'
        """
        if side == 'beluga':
            self.jigs.insert(0,jig_name)
        elif side == 'factory':
            self.jigs.append(jig_name)
        else: raise Error()


class Trailer:
    def __init__(self,name: str,side: str,content: str):
        """Create Trailer
        __init__: str x str x str -> Trailer
        parameters:
        - name: a string giving the name of the trailer
        - side: the side ('beluga' or 'factor') at which it is located
        - content: the name of the jig on the trailer, or None if empty
        result:
        - a Trailer recording
          * the trailer name
          * the side it operates at
          * its content (jig name or None)
        """
        self.name = name
        self.side = side
        self.content = content
        
    def __str__(self):
        """Return a string representation of Trailer
        __str__: -> str
        result:
        - a string listing the features of the Trailer
        """
        return('name: '+ self.name + ', side: '+ self.side + ', content: '+ str(self.content))
    

class Hangar:    
    def __init__(self,name: str,content: str):
        """Create Hangar
        __init__: str x str -> Hangar
        parameters:
        - name: a string giving the name of the hangar
        - content: the name of the jig on in the hangar, or None if empty
        result:
        - a Hangar recording
          * the hangar name
          * its content (jig name or None)
        """
        self.name = name
        self.content = content
            
    def __str__(self):
        """Return a string representation of Hangar
        __str__: -> str
        result:
        - a string listing the features of the Hangar
        """
        return('name: ' + self.name + ', content: ' + str(self.content))


class Line:
    def __init__(self, name: str, schedule: list[str], delivered: list[str]):
        """Create Production Line
        __init__: str x list[str] x list[str] -> Line
        parameters:
        - name: a string giving the name of the line
        - schedule: the sequence of names of jigs to be delivered to the production line
        - delivered: the sequence of names of jigs already delivered (a prefic of schedule)
        result:
        - a Line recording
          * the line name
          * the sequence of scheduled / deliverd jig names
        """
        self.name = name
        self.schedule = schedule
        self.delivered = delivered

    def __str__(self):
        """Return a string representation of Production Line
        __str__: -> str
        result:
        - a string listing the features of the Line
        """
        return('name: ' + self.name + ', schedule: '+ str(self.schedule) +
               ', delivered: ' + str(self.delivered))

    def next_undelivered_jig(self):
        """Return the name of the jig to be delivered next if any, and none otherwise.
        next_undelivered_jig:  -> str
        result:
        - an str representing the name of the jig and None if all jigs have been delivered
        """
        l = len(self.delivered)
        if len(self.schedule) <= l:
            return None
        else:
            return(self.schedule[l])
        
    def deliver_next_jig(self):
        """Deliver the next jig to be delivered, if any
        deliver_next_jig: -> NoneType
        changes:
        - puts the next undelivered_jig, if any, at the end of the delivered list
        """
        j = self.next_undelivered_jig()
        if j is not None:
            self.delivered.append(j)


class Flight:
    def __init__(self, name: str, incoming: list[str], outgoing: list[str], processing: bool):
        """Create Flight
        __init__: str x list[str] x list[str] x bool -> Flight
        parameters:
        - name: a string giving the name of the flight
        - incoming: sequence of names of incoming jigs to be unloaded
        - outgoing: sequence of names of outgoing jig types to be loaded 
        - processing: true iff the flght is currently being processed.
        result:
        - a Flight recording
          * the flight name
          * the sequences of incoming jig names / outgoing jig type names / jig or jig type names currently on board
          * the processing status
        """
        self.name = name
        self.incoming = incoming
        self.outgoing = outgoing
        self.nb_in = 0        # nb of incoming jigs unloaded
        self.nb_out = 0       # nb of outgoing jigs loaded
        self.processing = processing

    def __str__(self):
        """Return a string representation of a Flight
        __str__: -> str
        result:
        - a string listing the features of the Line
        """
        return('name: ' + self.name + ', incoming: '+ str(self.incoming) + \
               ', outgoing: ' + str(self.outgoing) + ', nb_in: ' + str(self.nb_in) + \
               ', nb_out: '+ str(self.nb_out) +', processing: ' + str(self.processing))

    def next_unloading_operation(self):
        """Return the next unloading operation to occur on the flight if any, or None otherwise. 
           An unloading operation is the name of the next jig to be unloaded.
        next_unloading_operation:   -> str
        result:
        - an str representing the next unloading operation 
        - raises an Error exception if the flight is not the processed one 
        """
        if not self.processing:
            raise Error()
        if self.nb_in < len(self.incoming):
            return (self.incoming[self.nb_in])
        else:
            return None
        
    def next_loading_operation(self):
        """Return the next loading operation to occur on the flight if any, or None otherwise. 
           A loading operation is the name of the type of the next jig type to be loaded
        next_loading_operation:  -> str
        result:
        - an str representing the next loading operation 
        - raises an Error exception if the flight is not the processed one 
        """
        if not self.processing:
            raise Error()
        if self.nb_out < len(self.outgoing):
            return (self.outgoing[self.nb_out])
        else:
            return None
        

class Action:
    def __init__(self, action_name: str, action_args: list[object]):
        """Create Action
        __init__: str x list[object] -> Action
        parameters:
        - name: a string giving the name of the action schema
        - args: list of objects representing the action arguments
        result:
        - an Action recording
          * the action schema name
          * its arguments
        # Note that the object must have a "name" attribute unless it's a string
        """
        for a in action_args:
            assert(type(a) == str or hasattr(a,"name"))
        self.name = action_name
        self.args = action_args

    def execute(self,problem):
        """Execute action
        execute: -> NoneType
        parameters:
        - the problem (current state)
        changes:
        - execute the action by calling the appropriate problem function.
          this changes the problem state.
        
        """
        if problem.printing: print(str(self))
        getattr(problem,self.name)(*self.args)

    def __str__(self):
        """String representation of Action
        __str__: -> str
        result:
        - a string representing the action as a function
        """
        return(self.name + "("+ ",".join(map(lambda x: x if type(x) == str else x.name,self.args)) + ")")
    
    def action2dict(self):
        """Dictionary representation of Action for json formatting
        __str__: -> str
        result:
        - a dictionary representing the action, in competition format
        """
        dict = {}
        dict["name"] = self.name
        if self.name == "unload_beluga" or self.name == "load_beluga":
            jig = self.args[0]
            flight = self.args[1]
            trailer = self.args[2]
            dict["j"] = jig.name
            dict["b"] = flight.name
            dict["t"] = trailer.name
        elif self.name == "get_from_hangar":
            jig = self.args[0]
            hangar = self.args[1]
            trailer = self.args[2]
            dict ["j"] = jig.name
            dict["h"] = hangar.name
            dict["t"] = trailer.name
        elif self.name == "deliver_to_hangar":
            jig = self.args[0]
            hangar = self.args[1]
            trailer = self.args[2]
            line = self.args[3]
            dict ["j"] = jig.name
            dict["h"] = hangar.name
            dict["t"] = trailer.name            
            dict["pl"] = line.name
        elif self.name == "pick_up_rack" or self.name == "put_down_rack":
            jig = self.args[0]
            trailer = self.args[1]
            rack= self.args[2]
            side = self.args[3]
            dict["j"] = jig.name
            dict["t"] = trailer.name
            dict["r"] = rack.name
            if side == 'factory':
                dict["s"] = "fside"
            else:
                dict["s"] = "bside"
        return(dict)


class Problem:
    def __init__(self, filename: str,
                 min_free_racks: int = config.min_free_racks,
                 min_applies_to_unscheduled_racks_only: bool = config.min_applies_to_unscheduled_racks_only,
                 printing: bool = config.printing):
        """Create a Problem
        __init__: str -> Problem
        parameters:
        - name: a string giving the name of the file with the problem description
        - min_free_racks: min. nb. of [unscheduled] racks to keep free at all times
        - min_applies_to_unscheduled_racks_only: boolean indicating whether min_free_racks
          applies to all racks or only to unchedule racks.
        - printing: boolean stating whether debugging information should be printed
        # note: the current planner experiments do not use the last two parameters.
        result:
        - a Problem recording:
          * name: the name of the file containing the problem description
          * jigtypes,jigs,racks,trailers,hangars,lines,flights: dict. mapping names to objects
          * flight_order: sequence of flight names
          * current_flight: index of current flight in the sequence
          * max_unscheduled_racks: max. nb. of unscheduled racks allowed to be occupied
        # Notes about unscheduled racks and how they can be used.
        # An unscheduled jig is a non-empty jig that is on the racks but is not required by a 
        # production line. An unscheduled rack is a rack containing at least one unscheduled jig.
        # It turns out that unscheduled jigs constitute a large fraction of the jigs which will
        # remain on the racks at the end of the problem. Besides these, the pther jigs that will
        # stay will be empty jigs of a type that is not required by the outgoing flights. A way of
        # improving the number of free racks at the end of the plan is not to allow an unscheduled
        # jig to move to a non-scheduled rack if this makes the number of unscheduled racks exceed
        # a certain maximum given by max_unscheduled_racks. This is a complementary mechanism to
        # the bin-packing approach used in the planner. Further, one can limit the maximum number
        # of racks used at any time by pretending every jig is unscheduled.
        """
        
