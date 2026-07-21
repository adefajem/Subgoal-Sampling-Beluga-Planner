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
    def __init__(self,name: str,size_empty: int,size_loaded: int,jigs: list[str]):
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
    def __init__(self,name: str,type: str,loc: str,empty: bool):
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

    def actual_size(self,problem): 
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
    def __init__(self,name: str,size: int,jigs: list[str]):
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

    def free_space(self,problem):
        """Return the free space currently available on a Rack
        free_space:  Problem -> int
        parameters:
        - problem: Problem the rack is part of -- needed to determine free space on rack
        result:
        - an int representing the space not occupied by jigs
        """
        return(self.size - sum(map(lambda j: problem.jigs[j].actual_size(problem),self.jigs)))

    def jig_at_side(self,side: str):
        """Return the name of jig at the top of the rack at the given side, if any, or None
        jig_at_side:  side -> str
        parameters:
        - side: side ('factory' / 'beluga') of interest 
        result:
        - an str representing the name of the jig and None of the rack is empty.
        - raises an Error exception if the side is not 'factory' or 'beluga'
        """
        if len(self.jigs) == 0:
            return(None)
        if side == 'beluga':
            return(self.jigs[0])
        elif side == 'factory':
            return(self.jigs[len(self.jigs)-1])
        else: raise Error()

    def remove_at_side(self,side: str,jig_name: str):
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

    def add_at_side(self,side,jig_name):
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
    def __init__(self,name: str,schedule: list[str],delivered: list[str]):
        """Create Production Line
        __init__: str x list[str] x list[str] -> Line
        parameters:
        - name: a string giving the name of the line
        - schedule: the sequence of names of jigs to be delivered to the production line
        - delivered: the sequence of names of jigs already delivered (a prefix of schedule)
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
    def __init__(self,name: str,incoming: list[str],outgoing: list[str],processing: bool):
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
    def __init__(self,action_name: str, action_args: list[object]):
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
        dict ["name"] = self.name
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
    def __init__(self,filename: str,
                 min_free_racks: int = config.min_free_racks,
                 min_applies_to_unscheduled_racks_only: bool = config.min_applies_to_unscheduled_racks_only,
                 printing: bool = config.printing):
        """Create a Problem
        __init__: str -> Problem
        parameters:
        - name: a string giving the name of the file with the problem description
        - min_free_racks: min. nb. of [unscheduled] racks to keep free at all times
        - min_applies_to_unschduled_racks_only: boolean indicating whether min_free 
          racks applies to all racks or only to unscheduled racks.
        - printing: boolean stating whether debugging information should be printed
        # note : the current planner experiments do not use the last two parameters.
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
        # remain on the racks at the end of the problem. Besides these, the other jigs that will 
        # stay will be empty jigs of a type that is not required by the outgoing flights. A way of 
        # improving the number of free racks at the end of the plan is not to allow an unscheduled 
        # jig to move to a non-scheduled rack if this makes the number of unscheduled racks exceed 
        # a certain maximum given by max_unscheduled_racks. This is a complementary mechanism to 
        # the bin-packing approach used in the planner. Further, one can limit the maximum number 
        # of racks used at any time by pretending every jig is unscheduled.
        """

        self.printing = printing
        
        # open the problem file and load the data
        self.name = filename
        file = open(filename, 'r')
        data = json.load(file)
        file.close()

        # build the jigtypes dictionnary
        self.jigtypes = {}
        for (t,tv) in data['jig_types'].items():
            # retrieve the jigs of that type
            jigs = []
            for (j,jv) in data['jigs'].items():
                if jv['type'] == tv['name']:
                    jigs.append(jv['name'])
            self.jigtypes[tv['name']] = JigType(tv['name'],tv['size_empty'], \
                                                tv['size_loaded'],set(jigs))

        # build the jigs dictionnary
        self.jigs = {}
        for (j,jv) in data['jigs'].items():
            # retrieve the jig current location -- either a rack or a flight
            loc = None
            for rv in data['racks']:
                if jv['name'] in rv['jigs']:
                    loc = rv['name']
                    break
            if loc is None:
                for fv in data['flights']:
                    if jv['name'] in fv['incoming']:
                        loc = fv['name']
                        break
            self.jigs[jv['name']] = Jig(jv['name'],jv['type'],loc,jv['empty'])

        # build the racks dictionnary
        self.racks = {}
        for r in data['racks']:
            self.racks[r['name']] = Rack(r['name'],r['size'],copy.deepcopy(r['jigs']))

        # build the trailers dictionnary
        self.trailers = {}
        for t in data['trailers_beluga']:
            self.trailers[t['name']] = Trailer(t['name'],'beluga',None)
        for t in data['trailers_factory']:
            self.trailers[t['name']] = Trailer(t['name'],'factory',None)

        # build the hangars dictionnary
        self.hangars = {}
        for h in data['hangars']:
            self.hangars[h] = Hangar(h,None)

        # build the lines dictionnary
        self.lines = {}
        for l in data['production_lines']:
            self.lines[l['name']] = Line(l['name'],l['schedule'],[])
            
        # build the flights dictionnary, and the flight order
        self.flights = {}
        self.flight_order = []
        self.current_flight_index = 0
        processing = True
        for f in data['flights']:
            self.flights[f['name']] = Flight(f['name'],f['incoming'],f['outgoing'],
                                             processing)
            self.flight_order.append(f['name'])
            processing = False

        # compute the last variables
        self.max_unscheduled_racks = len(self.racks) - min_free_racks
        if self.max_unscheduled_racks < 0:
            return(Error)
        self.print_indent = 0        

        # initialises the list of scheduled jigs on each rack
        scheduled_jigs = []
        for line in self.lines.values():
            scheduled_jigs = scheduled_jigs+line.schedule
        for jig in self.jigs.values():
            if min_applies_to_unscheduled_racks_only:
                if jig.name not in scheduled_jigs and not jig.empty:   
                    jig.unscheduled = True
            # otherwise all jigs are considered as unscheduled,
            # hence all racks count to determine the free racks limit.
            else:
                jig.unscheduled = True
                
        # initialises the badness and unscheduled jigs of the racks
        for rack in self.racks.values():
            rack.badness = self.initial_badness(rack)
            for j in rack.jigs:
                if self.jigs[j].unscheduled:
                    rack.unscheduled_jigs.append(j)
        
    def __str__(self):
        """Return a string representation of a problem for debugging purposes
        __str__: -> str
        result:
        - a string listing the features of the Problem
        """
        st = "============================ PROBLEM: "+ self.name +"\n"
        st+="max_finally occupied_racks: "+str(self.max_unscheduled_racks)+"\n"
        st+="nb_unscheduled_racks: "+str(self.nb_unscheduled_racks())+"\n"
        st+= "============================ JIG TYPES\n"
        for t in self.jigtypes.values():
            st+= str(t)+'\n'
        st+="============================ JIGS\n"
        for j in self.jigs.values():
            st+= str(j)+'\n'
        st+="============================ RACKS\n"
        for r in self.racks.values():
            st+= str(r)+'\n'
        st+="============================ TRAILERS\n"
        for t in self.trailers.values():
            st+= str(t)+'\n'
        st+="============================ HANGARS\n"
        for h in self.hangars.values():
            st+= str(h)+'\n'
        st+="============================ LINES\n"
        for l in self.lines.values():
            st+= str(l)+'\n'
        st+="============================ FLIGHTS\n"
        for f in self.flights.values():
            st+= str(f)+'\n'
        return(st)

    def current_flight(self):
        """Return the currently processed flight, in any, and None otherwise
        current_flight: -> Flight
        result:
        - a Flight that is currently processed, and None if all flights have been processed
        """
        if self.current_flight_index < len(self.flight_order):
            return(self.flights[self.flight_order[self.current_flight_index]])
        else:
            return(None)

    def last_flight(self):
        """Return True iff the currently processed flight is the last flight in the problem
        current_flight: -> bool
        result:
        - a bool saying whether the currently processed flight is the last one to process
        """
        return(self.current_flight_index == len(self.flight_order)-1)

    def set_min_free_racks(self,m: int):
        """Set the minimum number of (unscheduled) racks that must be free at anytime to m
        set_min_free_racks:  int -> NoneType
        parameters:
        - m: number of racks that need to be free at the end
        changes
        - change max_scheduled_racks in accordance to m
        - raises an Error exception if the max is negative or already exceeded
        """
        self.max_unscheduled_racks = len(self.racks) - m
        if self.max_unscheduled_racks < 0 or \
           self.nb_unscheduled_racks() > self.max_unscheduled_racks:
            raise Error()

    def nb_unscheduled_racks(self):
        """Return the current number of un scheduled racks
        nb_unscheduled_racks: -> int
        result:
        - int representing the current number of racks containing jigs marked as "unscheduled"
        """
        return(len([urack for urack in self.racks.values() if urack.unscheduled_jigs]))        

    def within_unscheduled_racks_limit(self,jig: Jig,rack: Rack):
        """Return true iff adding a jig to a rack would not violate the unscheduled rack limit
        within_unscheduled_racks_limit: Jig x Rack -> bool
        parameters:
        - jig: Jig that we're considering moving
        - rack: Rack we're considering adding the jig to
        result:
        - a boolean stating whether the addition would violate the limit
        """
        if not jig.unscheduled:
            return True
        elif rack.unscheduled_jigs:
            return True
        else:
            return(self.nb_unscheduled_racks()+1 <= self.max_unscheduled_racks)
           
    ##========================================================================================
    # This part of the code is buggy and is not used. It aims to estimate the badness of a 
    # configuration. It is buggy as the badness of a rack sometimes becomes negative
    ##========================================================================================

    # says whether in the goal, j1 comes before j2, after j2, or neither
    def relationship(self,j1: str,j2: str):
        """Says whether a jig comes before or after another in a line delivery order, or 
           whether they are not in the same production line schedule.
        relationship: str x str -> str
        parameters:
        - j1, j2: two jig names
        result:
        - 'before' if there is a line schedule in which j1 comes before j2
        - 'after' if there is a line schedule in which j1 comes after j2
        - None otherwise
        """
        for line in self.lines.values():
            if (j1 in line.schedule) and (j2 in line.schedule):
                if line.schedule.index(j1) < line.schedule.index(j2):
                    return('before')
                else:
                    return('after')
        return(None)
    
    def badness_of_adding(self,j1: str,rackjigs: list[str],side: str):
        """Return the badness of adding jig named j1 to rack containing rackjigs
        badness_of_adding: str x list[str] -> int
        parameters:
        - j1: name of jig we're considering to add to a rack
        - rackjigs: sequence of jig names already present on the rack
        - side: side at which the jig would be added
        result:
        - nb. jigs that would need to move out of the way for j1 to get to its next destination
        """
        if self.jigs[j1].empty:
            if side == 'beluga':
                # an empty jig added on the Beluga side could directly be loaded to a flight
                return(0)
            else:
                # all non-empty jigs would need to be delivered to the factory or move out of
                # the way before j1 can be be loaded onto a flight
                return(len([j2 for j2 in rackjigs if not self.jigs[j2].empty]))
        else:
            if side == 'beluga':
                return(len([j2 for j2 in rackjigs \
                            if (self.jigs[j2].empty or (self.relationship(j1,j2)=='before'))]))
            else:
                return(len([j2 for j2 in rackjigs if self.relationship(j2,j1) =='before']))

    def initial_badness(self,rack: Rack):
        reconstructed_rack = []
        badness = 1  # to avoid division by zero later on
        for j in rack.jigs:
            badness += self.badness_of_adding(j,reconstructed_rack,'factory')
            reconstructed_rack.append(j)
        return(badness)

    def average_badness(self):
        return(sum(map(lambda rack: rack.badness, self.racks.values()))/len(self.racks))

    def average_badness_after_adding(self,jig: Jig,rack: Rack,side: str):
        return(self.average_badness()+self.badness_of_adding(jig.name,rack.jigs,side)/len(self.racks))

    def average_badness_after_removing(self,jig: Jig,rack: Rack,side: str):
        return(self.average_badness()-self.badness_of_adding(jig.name,rack.jigs,side)/len(self.racks))

    ##========================================================================================
    # End of Badness part
    ##========================================================================================

    def print_step(self,step: str):
        """Print a plan step with the current indentation. 
        print_step: str -> NoneType
        parameters:
        - step: string describing the current plan step
        """
        space = " "*self.print_indent*4
        print(space+step)

    def load_beluga(self,jig: Jig,flight: Flight,trailer: Trailer):
        """Execute action of loading a jig on a trailer to a flight and return the action name
        load_beluga: Jig x Flight x Trailer -> NoneType
        parameters:
        - jig: jig to load
        - trailer: trailer the jig is currently on
        - flight: flight it needs to be loaded onto        
        changes:
        - change the location of the jig
        - raise inapplicable if the action if not applicable
        * trailer needs to contain the jig and need to be on the beluga side
        * jig type must be the next one needing loading and must be empty
        * flight needs to be the one processed
        """        
        if (jig.name in self.jigs.keys()) and \
           (flight.name in self.flights.keys()) and \
           (trailer.name in self.trailers.keys()) and \
           (trailer.side == 'beluga') and \
           (jig.loc == trailer.name) and \
           jig.empty and \
           (flight.next_loading_operation() == jig.type) and \
           (flight.processing == True):
                jig.loc = flight.name
                trailer.content = None
                flight.nb_out +=1
        else: raise Inapplicable()
    
    def unload_beluga(self,jig: Jig,flight: Flight,trailer: Trailer):
        """Execute action of unloading a jig from a flight to a trailer and return action name
        unload_beluga: Jig x Flight x Trailer -> NoneType
        parameters:
        - jig: jig to load
        - flight: flight it needs to be unloaded from
        - trailer: trailer the jig needs to be loaded onto
        changes:
        - change the location of the jig
        - raise inapplicable if the action if not applicable
        * trailer needs to be empty and on the beluga side
        * jig needs to be the next one to need unloading
        * flight needs to be the one processed
        """
        if (jig.name in self.jigs.keys()) and \
           (flight.name in self.flights.keys()) and \
           (trailer.name in self.trailers.keys()) and \
           (trailer.side == 'beluga') and \
           (jig.loc == flight.name) and \
           (trailer.content == None) and \
           (flight.next_unloading_operation() == jig.name) and \
           (flight.processing == True):
            jig.loc = trailer.name
            trailer.content = jig.name
            flight.nb_in +=1
        else: raise Inapplicable()

    def get_from_hangar(self,jig : Jig,hangar: Hangar,trailer: Trailer):
        """Execute the action of getting a jig from the hangar and return the action name
        get_from_hangar: Jig x Hangar x Trailer -> NoneType
        parameters:
        - jig: jig to get
        - hangar: hangar it needs to be retrieved from
        - trailer: trailer the jig needs to be loaded onto
        changes:
        - change the location of the jig
        - raise inapplicable if the action if not applicable
        * trailer needs to be empty and on the factory side
        * jig needs to be in the hangar
        """
        if (jig.name in self.jigs.keys()) and \
           (hangar.name in self.hangars.keys()) and \
           (trailer.name in self.trailers.keys()) and \
           (trailer.side == 'factory') and \
           (jig.loc == hangar.name) and \
           (trailer.content == None):
            jig.loc = trailer.name
            trailer.content = jig.name
            hangar.content = None
        else: raise Inapplicable()
            
    def deliver_to_hangar(self,jig: Jig,hangar: Hangar,trailer: Trailer,line: Line):
        """Execute action of delivering a jig to a hangar / line and return the action name
        deliver_to_hangar: Jig x Hangar x Trailer x Line-> NoneType
        parameters:
        - jig: jig to deliver
        - hangar: hangar it needs to be delivered to
        - trailer: trailer the jig is on
        - line: production line needing the jig
        changes:
        - change location and status (empty) of the jig, and list of deliveries to the line
        - raise inapplicable if the action if not applicable
        * trailer needs to be on the factory side
        * jig needs to be non empty and on the trailer 
        * the line must be needing this as the next jig
        * the hangar needs to be empty
        """
        if (jig.name in self.jigs.keys()) and \
           (hangar.name in self.hangars.keys()) and \
           (trailer.name in self.trailers.keys()) and \
           (trailer.side == 'factory') and \
           (line.name in self.lines.keys())  and \
           (jig.loc == trailer.name) and \
           (not jig.empty) and (hangar.content == None) and \
           (line.next_undelivered_jig() == jig.name):
            trailer.content = None
            jig.empty = True
            jig.loc = hangar.name
            hangar.content = jig.name
            line.delivered.append(jig.name)
        else: raise Inapplicable()
        
    def put_down_rack(self,jig: Jig,trailer: Trailer,rack: Rack,side: str):
        """Execute the action of putting down a jig on a rack and return the action name
        put_down_rack: Jig x Trailer x Rack x str-> NoneType
        parameters:
        - jig: jig to move        
        - trailer: trailer the jig is on
        - rack: rack on which to put the jig
        - side: side at which the trailer is
        changes:
        - change the location of the jig
        - raise inapplicable if the action if not applicable
        * trailer needs to be on the specified side
        * jig needs to be on the trailer 
        * the rack must have sufficient capacity
        * any free rack limit must be enforced
        """
        if (jig.name in self.jigs.keys()) and \
           (trailer.name in self.trailers.keys()) and \
           (trailer.side == side) and \
           (jig.loc == trailer.name) and \
           (jig.actual_size(self) <= rack.free_space(self)) and \
           self.within_unscheduled_racks_limit(jig,rack):                
            jig.loc = rack.name
            trailer.content = None
            rack.badness += self.badness_of_adding(jig.name,rack.jigs,side)
            rack.add_at_side(side,jig.name)
            if jig.unscheduled:
                rack.unscheduled_jigs.append(jig.name)
        else:
            raise Inapplicable()

    def pick_up_rack(self,jig: Jig,trailer: Trailer,rack: Rack,side: str):
        """Execute the action of picking a jig from a rack and return the action name
        pick_up_rack: Jig x Trailer x Rack x str-> NoneType
        parameters:
        - jig: jig to move        
        - trailer: trailer the jig must be loaded on
        - rack: rack on which the jig is
        - side: side at which the trailer is
        result:
        - a string containing the action name
        changes:
        - change the location of the jig
        - raise inapplicable if the action if not applicable
        * trailer must be empty and needs to be on the specified side
        * jig needs to be at this side's extremity of the rack
        """
        if (jig.name in self.jigs.keys()) and \
           (trailer.name in self.trailers.keys()) and \
           (trailer.side == side) and \
           (jig.loc == rack.name) and \
           (trailer.content == None) and \
           (rack.jig_at_side(side) == jig.name):
            jig.loc = trailer.name
            trailer.content = jig.name
            rack.remove_at_side(side,jig.name)
            rack.badness -= self.badness_of_adding(jig.name,rack.jigs,side)
            if jig.unscheduled:
                rack.unscheduled_jigs.remove(jig.name)
        else: raise Inapplicable()

    def switch_to_next_beluga(self):
        """Execute action of switching to a new flight and return action name or None if there
           is no next flight
        switch_to_next_flight-> NoneType
        changes:
        - updates current flight and mark the next flight, if any, as processed
        - raise inapplicable if the action if not applicable
        * the current flight must have been unloaded and loaded
        """
        current_flight = self.flights[self.flight_order[self.current_flight_index]]
        if current_flight.processing and current_flight.next_unloading_operation() is None and current_flight.next_loading_operation() is None:
            current_flight.processing = False
            self.current_flight_index +=1
        else:
            raise Inapplicable()
        if self.current_flight_index < len(self.flight_order):
            next_flight = self.flights[self.flight_order[self.current_flight_index]]
            next_flight.processing = True
    
    def score(self,plan: list[str],alpha: float = config.alpha, beta:float = config.beta):
        """Return the competition score of a valid plan
        score:  list[str] x Problem x float x float -> float
        result: 
        - e^(-alpha |plan|/|jigs|)*e^(-beta |racks|/(|free racks|+1))
        """
        nb_free_racks = len([rack for rack in self.racks.values() if not rack.jigs])
        return(math.exp(-alpha*(len(plan))/len(self.jigs)-beta*len(self.racks)/(nb_free_racks+1)))

