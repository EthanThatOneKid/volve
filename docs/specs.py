# Volve Library Spec

*Pointers
# === triple equality (2 outputs are computationally identical)
# <=> spaceship (conceptual equivalence)
# >>> triple caret (ouput value from execution)
# !! design work (design & research needed)
# ~~ Matches to (in gexes)

# GOALS of the Volve library
#(1) Harness the 4 Elemental Query approaches (& their inspirations)
AIR: Logical (Prolog/Datalog/Egison/Logex/Agex)
FIRE: Graph (Cypher)
EARTH: Tree (JMESPath)
WATER: Relational (Sql/Pandas/Polars/Spark/PyTorch)
All 4 elements interplay seamlessly, are used interchangeably

#(2) Parallelize everything
All volve objects simulate arrays

#(3) Conditional branching
Jsons/Dicts encapsulate control flow logic
Conditionals can be entirely captured by data structures
Pipeable blocks (plocks) are 

#(4) Concision
Blocks of code 

GLOSSARY
# Plock: pipeable block of code
# Arg: anonymous argument
# Nom: underscore/nominal
# Lo: underscore (lowbar)
# Plug: |=
# Not: logical negation (tilde ~)
# Junction: logical conjunctive operator & | ^ 
# Gex: unbrella term for all pattern-matching objects
# Regex: regular expression on strings 
# Logex: logical expression trees using & | ^ ~
# Agex: array pattern matching (regex-like for structures)
# Digex: dict pattern matching (regex-like for mapping)
# U: special instance of None (Unknown)
# Witness: an existential quantifier (tracked variable indicated by `o`)
# Pod: isolated anonymous filters (_>0), (~off(_) & (hue(_) << colors)), ...
# Range: concise syntax recreating a range (o[:100:5] === range(0, 100, 5))

# Wump: combined table context/workspace (often wrapped in a logex)
# Swoop: (?) labeled section or concept
# Tree: conditional flow logic in dict form {[]}
# Shrub: multiple trees in an array [{}]
# Grove: collection of trees
# Trove?? 
# Volve: a volve object (for collections and gexes)

VERBS
# Jux: juxtapose/join operation
# Collapse: when a logex is observed as a single value
# Bind: unification of variable value
# Window: moving range of values
# Pervade: when an arithmetic operation is applied elementwise in a logex

CONVENTIONS
# name_: trailing underscores intended for patterns (named noms) [avoid confusion with _private]

////////////////////////////////

PODS

TREES [& SHRUBS]
# These stipulate control flow logic thru dicts
# Can interact with Volve objects without encapsulation (as a volve object)
# To apply the transformation, use the tree as an index
days = __([2,5,0]) # Upload list into volve array (?)
days[{0: "Sun", 1: "Mon", 2: "Tues", 3: "Wed", 4: "Thurs", 5: "Fri", 6: "Sat"}]
>>> ["Tues", "Fri", "Sun"]

# Trees can use pods to indicate logical states, which match instead of simple equality
ages = __([7,13,25,45,68])
ages == {(_<18): "child", (18<=_<65): "adult", (_>65): "senior"}
>>> ["child", "child", "adult", "adult", "senior"]

# As keys, spots are used for defaults/catchalls since they automatically match
# This is useful as an else statement of sorts


# Trees can have nested structures representing their states
# Trees inherently are if-elif-else structures with only 1 value extracted
{(_['age']>=18): {_['license']: "can drive", _: "needs license"}, _: "too young"}

# If-If-Else Conditionals
# When conjuctive ifs are required, use lists of trees called shrubs
_ticket_type = {(_<18): "child", (18<=_<65): "adult", (_>65): "senior"}
_driveable = {(_['age']>=18): {_['license']: "can drive", _: "needs license"}, _: "too young"}
# Imagine person has a license and is age 30
person[[_ticket_type, _driveable]]
>>> ["adult", "can drive"]

# You can combine these into a workflow of different options
ticket = {(_<18): "child", (18<=_<65): "adult", (_>65): "senior"}
prices = {"child": 10, "adult": 20, "senior": 15} # correspondent discounts by age
ages 
ages[ticket][prices]

OPERATORS
PLUG OPERATOR
# The plug operator is typed with the pipe (|) and equal (=)
# Meant to mimic []= (if such an operator existed)
# It is shorthand for "reassign by index"
X |= index  <=>  X = X[index]

TRUTHY OPERATOR
# Converts the values of a volve object into their truthy equivalents
# Only valid if used consecutively in the same statement
~~X 
~~11   ==>  True
~~''   ==>  False
# Does it elementwise for lists, tree,s 

RECURSIVE FUNCTIONS
# Fibonacci (in native Python)
def F(n): 
    if n = 0: 
        return 0
    elif n = 1:
        return 1
    else:
        return F(n-1) + F(n-2)
# In Volve (assuming a-z single variables are instantiated as args)
F = _(_n)
F(n) |= {0: 0, 1: 1, _: F(n-1) + F(n-2)}

F = _()
F(_) |= {0:0, 1:1, _: F(_-1) + F(_-2)}

def F(n):
    n = (_)
    return n == {0: 0, 1: 1, _: F(n-1) + F(n-2)}

# Volve codegolf
F=_();F(_)|={0:0,1:1,_:F(_-1)+F(_-2)}

# Python codegolf
def F(n):a,b=0,1;exec('a,b=b,a+b;'*n);return a


PARALLELIZED IFS
{_[1, 2, 3]: }

PARALLELIZED FUNCTION CALLS
# Functions may be called multiple times using lists of tuples
[f(0,0),f(1,1)] === f[(0,0),(1,1)]
    
# Likewise, lists of functions calling the same variable 
[f(0,0),g(0,0),h(0,0)] === _[f,g,h](0,0)

DICTS AS KEYS




# EXECUTABLE JSONS
# Dicts will be written in such a way that they can be used as executable control flows
{A: B, _: C}


///////////
--- AIR ---
///////////

LOGEX


PROLOG 
WITNESS === EXISTENTIALLY QUANTIFIED VARIABLES
# Prolog Example
grandmother_of(X, Z) :-
    parent(X, Y),  % X is a parent of Y (the middle generation)
    parent(Y, Z),  % Y is a parent of Z
    female(X).     % X is female

# The Y is the witness variable, meant to provide a value which makes the equality possible
# 

# Volve Syntax
def grandmother(X, Z, Y=_):
    return parent(X, Y) & parent(Y, Z) & female(X)



NONES AS UNKNOWN (TERNARY LOGIC)
