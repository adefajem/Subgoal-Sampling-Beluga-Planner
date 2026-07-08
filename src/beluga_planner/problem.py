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


#class Line: