# AIR DOCUMENTATION
# This describes all the facilities particular to logical programming
# Includes: Gexes, Prolog, etc.

GEXES
# Gex is the umbrella term for pattern-matching objects. These include:
# Regex: regular expressions (string matching)
# Logex: logical expressions (logical tree matching)
# Agex: array expressions (array/tensor matching)
# Tuplex: tuple expressions (similar to array)
# Digex: dict expressions (dict/json matching)
# Typex: type expressions (sum and product types)

EQUALITY
# Double equality (==) checks whether a pattern matches or not
# To check equality of objects, use 'is' instead

MATCHES
# To retrieve all matches...
# Note: In many cases, a simplified version of the concept is shown
# But would not otherwise be executable in Python
# It is intended as a mental model for understanding the concept

  ///////////////
 //// REGEX ////
///////////////
# Regex parsing is borrowed from the re library in python
FORMATTING
# Strings coexist with regex as if regex is a string pattern
# If logexes were possible on literals, the following would hold:
r'this' | r'that' <=> r'this|that'
# Strings are assumed to be regex if they begin with vertical bar '|'
# The opening '|' is removed prior to parsing
# Converting a list or strings into options in a regex is equally simple:
strs = __([str1, str2, str3])
'|'.join(strs) <=> ''.join('|' + strs)

CONCATENATION [AS CONJUNCTION]
# The leading bar lends a convenient property to regexes:
# Concatenating them performs an 'or' operation
r'|this' + r'|that' == r'|this|that' <=> r'this|that'
# Since the leading bar is removed before parsing
# The bar of the 2nd acts as an or between the regexes

object = vl('this|that') 
object == 'this'
>>> True

# Regex strings start and end with '/'

mapping = vl({
  '/[A-E].*/': 1,
  '/[F-L].*/': 2,
  '/[M-R].*/': 3,
  '/[S-Z].*/': 4
})

{(_, 1): ...}

!!UNIQUE DIALECT [FOR & ^ ~]
# TODO: explore how a regex dialect using logex concepts can be built
r'(?=match_1)(?=match_2)(?=match_3)' <=>  r'match_1&match_2&match3'

PATTERN MATCHING
# When part of a volve object, regexes auto-match to all possible options
map = {r'/no|none|zero|0/': 0, r'/a|the|one|1/': 1, _: -1}
lst = __(['one', 'none', 'a', '0', 'whatever'])
lst[map]
>>> [1, 0, 1, 0, -1]


  ///////////////
 //// LOGEX ////
///////////////
# Logex (logical expressions) are recursive logical trees (akin to regex)
# They utilize Python's bitwise logical operators: & | ^ ~
# Objects can be grouped into a logical tree before being evaluated
(w < z) & (x < z) & (y < z) === (w & x & y) < z 
[w + z, x + z, y + z] === [w, x, y] + z 
# This cuts down on the needless repetition of variables (like z above)

COLLAPSE
# Logexes stay in their logical tree shape unless observed by a comparator
# Compators will generally be (< > <= >= == !=) but may be 'if' or 'bool()'
# Treating logex operations as native (not possible in Python):
X = (6 | (~2 & 0))   # Logex stored into X
X / 2 == 0
(6 | (~2 & 0)) / 2 == 0   # Set up equation
(3 | (~1 & 0)) == 0       # Perform arithmetic (order of ops)
(False | (~False & True)) # Compare elementwise
(False | (True & True))   # Flip negation
(False | True)            # AND
True                      # OR


X = ((_==6) | ((_!=2) & (_==0)))

X = (_<6) | (_>10)
3 == X   # True
8 == X   # False

X == (A | B | C) === X in [A, B, C]

# This can be done elementwise on arrays
[X, X/2, X+100, X-6, ~X] == 0
>>> [True, True, False, True, False]

X - 6 == 0
(6 | (~2 & 0)) - 6 == 0
(0 | (~-4 & -6)) == 0
(0==0 | (~-4==0 & -6==0))
(True | (~False & False))
(True | (True & False))
(True | False)
True

(False | (True & False)) === False | False


# MAPS???
X([_, _/2, _+100, _-6]) <=> [X, X/2, X+100, X-6]

CROSS-LOGEX COMPARISON
# Logexes can also be compared to one another
# The more stringent of the 2 logexes determines the outcome
(1 | 2) == (1 & 2)                    # Original comparison
(1 == (1 & 2)) | (2 == (1 & 2))       # Pervade & expand logex
((1==1) & (1==2)) | ((2==1) & (2==2)) # Pervade 2nd time
(True & False) | (False & True)       # Evaluate comparators
False | False                         # AND
False                                 # OR

# More complex one with logical not and xor
((100 | ~30) & 5) == (30 ^ 5)
((False ^ False) | ~(True ^ False)) & (False ^ True)
(False | ~True) & (True)
(False | False) & (True)
False & True
False

LOGEX ARITHMETIC
# Logexes can perform arithmetic on one another too
# This explodes all the possibilities that logex can endure
(1 | 2) + (0 | 2)
(1 + (0 | 2)) | (2 + (0 | 2))    # Expand logex
(1+0 | 1+2) | (2+0 | 2+2)        # Expand again
(1 | 3) | (2 | 4)                # Add
(1 | 3 | 2 | 4)                  # Simplify

Conf1 = (1000<_<5000)
Conf2 = (4000<_<7000)
(1000<_<5000) + (4000<_<7000) === (5000<_<12000)

8000 == Conf1 + Conf2   # True
(5000<8000<12000)       # True



# Logex simplification should be incorporated into the parsing
# To prevent needless nesting of logical trees where inapplicable
# TODO: consider other types of logical simplification

SIMPLIFICATION
# In the algo, we need to simplify logical expressions automatically
(1 & 0) | 1 === 0 | 1 === 1
(1 * 0) + 1 === 0 + 1 === 1

# DENEST: flatten logical operations wherever equivalent
(A | B) | (C | D) === (A | B | C | D)
# FACTOR: group repeated objects
(A & B) | (A & C) === (A & (B | C))
# UNIVERSALITY: convert universally true/false statements
(A | ~A) === True
(A & ~A) === False
# INTERACTION: collapse interaction with true/false in select scenarios
(A | True) === True
(A | False) === A
(A & True) === A
(A & False) === False
(A ^ True) === ~A
(A ^ False) === A
# DEMORGAN'S LAW: distribute not and flip operation
~(A & B) === (~A | ~B)
~(A | B) === (~A & ~B)
~(A ^ B) === (A == B)  # XNOR

# Miscellaneous examples:
(A | B) & (A | ~B)
A | (B & ~B) 
A | False


# DEDUPE: deduplicate repeat instances of same variable
# TODO: gather provably comprehensive list of logical simplification types
# TODO: consider whether this breaks under assumptions with NaNs or Unknowns
# TODO: evaluate whether == and != can be used as XNOR and XOR
~(A != B) === (A == B)
# If this usage is workable, then using ^ as XOR is unnecessary
# What alternative uses for ^ should be explored?
# IMPLY: A ^ B (could be A implies B)
# (IMPLY should already be captured by Prolog function creation)
# APPLY: used to apply patterns/maps (^= is apply assign)
# [0,2] ^ [_+1] === [1,3]
# (Currently exploring either `>>` for this for straight up X[map] or X(map))
# [0,2][(_+1)] === [1,3]
# The plug (|=) is the apply operator
# VOLVIFY: turns into a volve object
# _^'string' (now can be logexed, etc.)
# ZIP: zip() objects together
# REP: repeat a wildcard
# APPEND/MERGE (altho this is what I imagine >> is more for)
# IN: gets around limitations with the in operator

LOGEX LAMBDA & FUNCTIONS
# Leap Year calculation in native python
leap_year = lambda year: year % 400 == 0 or (year % 100 != 0 and year % 4 == 0)
# Using a logex (only works if `year` is a volve object)
leap_year = lambda year: (year % 400 | (~year % 100 & year % 4)) == 0
# Using _ for aliased 1-arg match
leap_year = ((_%400) | ((~_%100)&(_%4))) == 0
# Using year_ as nom (must be preassigned)
leap_year = ((year_ % 400) | ((~year_ % 100) & (year_ % 4))) == 0
# Inline function declaration version (year must be volve object/column)
def leap_year(year): return (year % 400 | (~year % 100 & year % 4)) == 0
# Indexing to apply mapping transformation
def leap_year(year): return year[_ % 400 | (~_ % 100 & _ % 4)] == 0


!!ENCAPSULATE LOGIC INTO DATASTRUCTURE [INSTEAD OF OPERATORS]
# Lists as |, tuples as & (mimics regex somewhat)
__[_%400, (~_%100, _%4)] == 0
# What are sets (xors?), how would negation be handled (seems impossible)
# Sets as |, tuples as &
{_%400, (~_%100, _%4)}
# Checking step
year[{_%400, (~_%100, _%4)}]

'/[ab][cd]|[fg][hi]/'
(A|B & C|D) | (F|G & H|I)

LOGEXES ALL THE WAY DOWN 
# Let's imagine we start with the inline functional version
# For the sake of usage, the year must be a volve object
def leap_year(year: Volve): return (year % 400 | (~year % 100 & year % 4)) == 0

leap_year(1900) === False
leap_year(1900 | 2000) === True

# The object can be wrapped into a gex and the functionality stay the same
leap_year(~v1) === ~leap_year(v1)
leap_year(v1 | v2) === leap_year(v1) | leap_year(v2)
leap_year((v1 & v2) ^ ~v3) === (leap_year(v1) & leap_year(v2)) ^ ~leap_year(v3)

  ///////////////
 //// AGEX /////
///////////////
# Agex (array expressions) are array matching objects
# These rely heavily upon the underscore (nom) as wildcard
# But can also be used for an existential quantifier, known as a 'witness'
WILDCARD [!!NEED TO VERIFY]
# In agex pattern matching, we use the underscore to match wilcards
# Like regex, these can match to anything and do not need to be consistent
[1, _, 3] ~~ [1, 2, 3] | [1, (0, 0), 3] | [1, "z", 3]
# These can be used on multidimensional arrays/tensor objects
[[_, 'X', _]	             [['O', 'X', 'O']
 [_, 'X', _]        ~~        ['O', 'X', 'X']
 [_, 'X', _]]                 ['X', 'X', 'O']]

O_OPTIONS in [O_ACROSS, O_DOWN, O_DIAG, O_DIAG.flip]

[[1, 2, 3],
 [4, 5, 6],
 [7, 8, 9]]

1 in array
[1,2,3] in array
[[1],[4],[7]] in array

__([_, 'X', _])(3) in board
[1, _[0]>5, 6] == [1, (10, 4), 6]

ARRAY ORIENTATION
# Agexes can match patterns along higher dimensions
[_, 'X', _] == 

REPETITION [!!SYNTAX MAY CONFLICT]
# Unfortunately, regex postfix operators *, +, and ? are not allowed in Python
# However, the more general repetition pattern is mimickable
# There are a few options for this to be feasible
_[0:]    # .* (0 or more times)
_[1:]    # .+ (1 or more times)
_[:1]    # .? (0 or 1 times)
# For the niche case of divisible repetition
_[::4]   # (multiple of 4 number of times)


PODS
# Pods are conditional checks on noms wrapped in parens
# These are meant to check whether a wildcard satisfies a condition
[(_<0), ]
