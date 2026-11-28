# This adapts from old documenation on Noda
# And reapplies the same concepts to modern Volve
#! This is a continuation of a previous document Volve [A]
#! Which went up to [H]

# Optional Variables/Indexing
# This borrows from JSON ?. syntax
world['beings', {'humans'}, _['sex'] == 'F', 'name']
# Indexes all beings, gets humans, acquires all females' names
# The 'humans' field being a set singleton is an optional index
# If the world table doesn't include 'humans' under 'beings'
# Then the total result is None. No error
# It WOULD error if it lacked 'beings'
# It WOULD error if it lacked 'sex' and 'name' if it has 'humans'
!'beings' => ERROR 
!'humans' => None 
!'sex' => ERROR 
!'name' => ERROR 

# Filtering on optional element?
# EX: if they have an email field, it should not be my company
# If they don't have the email field, still include them
world['beings', {'humans'}, '@company.com' |= _[{'email'}], 'name']

# What if we want to filter merely whether they have an email field?
# Unsure, we have a few options...
# Option 1: like conditionals, if non-boolean convert to bool(_[field])
# Problem is, this checks whether the email field is falsy, not existent
# "", None, 0 will return falsy but the field must already exist
world['beings', {'humans'}, _['email'], 'name']
# So this obviously requires us to wrap in set syntax
world['beings', {'humans'}, _[{'email'}], 'name']
# Returns None is 'email' exists
# Which gets interpreted as falsy (?)
# But this doesn't help with this situation
{'email': None} vs. {}
# In practice these are used the same way, but in theory I'm not so sure
# The meaning derives from what the original would:
_['email']    # filters that 'email' value is True (or truthy?)
_[{'email'}]  # filters that 'email' value is True is it exists, otherwise None
# In which case, then does None pass or fail the filter????
# I reckon it'd get excluded from the filter
# The extra {} is more a signal that the field is optional to begin with
# So that dicts without the field will be excluded, and must be addressed

# This analysis sidesteps the bigger question, which is:
# Non comparative _[] syntax is not coerced into boolean
# We generally use this for deep nested indexing
# So the comparison would need to be explicit
# Checking whether a key exists in a layer is actually quite easy:
'email' in _
'email' |= _ 

# Indexing would then look like so:
world['beings', {'humans'}, 'email' |= _, 'name']

# Wondering if the interpretation of optionality should be emptiness not None
# Having a direct analog to indexing with {} could be nice
# For {'humans'} we're essentially filtering to 'humans' in _
# And then transforming the result in the case that it's not into None
world['beings', ('humans' |= _), 'humans']
# On the output level, the difference is like so:
[A, None, C, None, E]   # Nones if it can't index
[A, C, E]               # Omits Nones but also doesn't error
# Pragmatically, it seems obvious that the 2nd option is superior
# The only cases I can see the Nones option being better is by index position
#? So perhaps for boolean masks there is another mechanism
#? And the Nones turn into False instead

# Let's compare 2 databases and what latlong coords they have for each city
# Uhoh! I appears some of these cities are missing from one or the other database
db1[city_names, {'coords'}] == db2[city_names, {'coords'}]

[(1,1), (2,2), (3,3), None, (5,5), None, (7,7)]
[None, (2,2), (0,0), (4,4), (5,5), None, (7,7)]
[False, True, False, False, True, True, True]

# Tho this isn't just incompleteness on the coords but the cities
# Which is how it'd more likely play out -- a city not being added yet
# So we want to check for that, and possibly ignore coords
# Depending on our architecture, we can confidently say coords WILL exist
# So long as there is a city entry to go with it...
db1[{city_names}, 'coords'] == db2[{city_names}, 'coords']

# More broadly -- do we have the info on all the cities in our databases?
db1[{city_names}] == db2[{city_names}]

# This is easily the most concise way to check this info!
#? TODO Python equivalent of this would be quite verbose:
#(1) Check which city names are in each version
#(2) Intersect the city names (only get shared ones)
#(3) Compare intersected city names for similarity
#(4) For loop on city_names where both are not in it
#(5) All else is False

# In Volve, we can even filter out the case where both are None and match
# Since we want that to also be raised as a fixable problem
(db1[{city_names}] == db2[{city_names}]) & 
(db1[{city_names}], db2[{city_names}]) != (None, None)

# This is conceptually correct, but syntactically infeasible in Python
# We are comparing 2 tuples (no Volve objects)
# Doesn't matter if the tuples contain a volve object, it's not the same
#? Unless... how does tuple/list comparison work??
#? I reckon it does it elementwise, in which case we're rescued
# Would the following work:
(_==0, _>0) == (0, 1)
# It really depends on internal Python implementation of the == operator
# Whether it overrides with the class version of the operator
#! THIS WOULD BE HUGE IF CONFIRMED

# This above example makes a very compelling argument for keeping the Nones
# Since they're so essential for doing boolean masking and comparisons

# Now, how would we use this just to retrieve all the city_names where this is true
# I have an idea, but we'd need to vet it for accuracy and scalability
city_names[(db1[{_}] == db2[{_}]) & ([db1[{_}], db2[{_}]] != [None, None])]
# Or equivalently
city_names[(db1[{_}] == db2[{_}]) & ~((db1[{_}] == None) & (db2[{_}] == None))]
city_names[(db1[{_}] == db2[{_}]) & ((db1[{_}] != None) | (db2[{_}] != None))]
# Reformatted
mismatches = city_names[
    (db1[{_}] != db2[{_}]) | 
    ([db1[{_}], db2[{_}]] == [None, None])
]

# In theory this should totally work, since we have the Volve array city_names
# And the _ grabs each city name and checks the conditions for truth
#? But the problem is that the _ is usually used locally
# Here the _ invades the db1 and db2, which is cool, but I'm not sure if it works
# We must devise some additional syntax and edge cases to address this
#? This veers very closely to the LEFT/RIGHT JOIN SYNTAX question
#? Are arrays of sets the same as a set of arrays for indexing?
[{A},{B}] ?= {[A,B]}
#! I'd argue yes, that's how we're intending to use it
# Each element is deemed optional if put into a set

# Tuple/Set Structure Idea (ANDs and ORs)
# Simplified to just A and B placeholders for visualization
(A == B) & ((A != None) | (B != None))
# Consider (,) for AND, {} for OR
(A == B, {A != None, B != None})
# How would we rephrase the leap year example?
{400, (~100, 4)}
{_ % 400, (_~ % 100, _ % 4)} == 0      # Impossible in Python
__({_ % 400, (_~ % 100, _ % 4)}) == 0  # Hackneyed Solution
# The problem with this approach is these are not logexes
# They are data structures which would need converting into logexes
# In a large way, that renders them more cumbersome to work with
# And indistinguishable from commonplace non-logex usage of sets/tuples

# LOGEX Interactions with non-gexes
([0,1,2] & [3,4,5]) | 9
#? Acts elementwise like other array-oriented objects?
# Option 1: Logexes store arrays as singleton objects
# Logexes would be a special class of operators (like jux)
([0,1] & [3,4]) | 9  # no transformation

# Option 2: Logexes pervade into arrays
# This mirrors arithmetic usage of arrays
([0,1] & [3,4]) | 9 ==> [(0&3)|9, (1&4)|9]

# Overall, Option 2 is likely more sensible, as it is consistent
# With established rules governing arrays and arithmetic
# Plus, tuples explicitly do not pervade in the same way
# Cementing an important distinction between tuples and arrays
# If you REALLY want an array usage, just store it in a tuple

#----------------
# [H] Ideas
# Assign p to tracked variable 'o'
twins = [p:=o,p+2]
primes = __[2,3,5,7,11,13,17,19,23,31,37,41,43,...]
primes(twins) # [[3,5],[11,13],[17,19],[41,43],...]

#? Does this order make sense, or is twins(primes) better??
#? Or neither, should it be an operator? Like the map >>
primes >> twins   # primes 'apply' twins

config[r'/cluster_\d+/', 'fields', check(_), 'name']
common_fields = config['common', 'fields', :]

# LEN function is array based, and goes top axis first (like lists)
X = [[0,1,2],[1,3,8],[5,0,4],[1,1,-2]]
sum(X)/len(X)
([0,1,2] + [1,3,8] + [5,0,4] + [1,1,-2]) / 4
[7,5,12] / 4 == [1.75,1.25,3.00]

#! You can specify axis by using the 2nd argument:
len(X, 0) == 4
len(X, 1) == [3,3,3,3]
#! You can even do this for every valid axis or just the last one
len(X, _) == [4, [3,3,3,3]]
len(X, -1) == [3,3,3,3]
# This is very similar to shape, but for asymmetrical objects
# Here's a neat theorem from this:
len(X, n) === len(len(X, n+1))

# Define little interactions before you use them and modify the axes
average = sum(_)/len(_)
average(X, axis=1)

#! Combinations using volves inherit their properties and vars

# How would accumulation/scans work in this process?
X[:_] -> cumulative slices
[1,2,3,4,5][_:] => [[],[1],[1,2],[1,2,3],[1,2,3,4],[1,2,3,4,5]]
[1,2,3,4,5][:_] => [[1,2,3,4,5],[2,3,4,5],[3,4,5],[4,5],[5],[]]

# TBD as to whether `[]` should be included
# For strings, having the empty string makes sense to me
[1,2,3,4,5][_:3] => [[],[1],[1,2],[1,2,3]]

# Great for running totals:
[1,2,3,4,5][_:3][sum] => [0,1,3,6]

# The iconic codegolf, how do we translate it?
max([+]str[_ ==: '(', ')': +-1])
# Codegolf version in Volve syntax
max(sum(s[_=={'(':1,')':-1}][_:],1))
# Shortened codegolf with accumulation syntax
max(s[_=={'(':1,')':-1}][sum(_):])

#= THE DILEMMA
# Dicts in indexing are currently warring over 3 interpretations
# FILTERS
# This is used simply to filter based on equality
X[{'name': 'John Smith'}] === X[_['name'] == 'John Smith']
# It can also be used for membership of a list of options
X[{'name': names}] === X[_['name'] in names] === X[_['name'] |= names]
# Technically I can also do this with pods in places, or matching sequences
X[{'age': (_>=18), 'name': r"/[A-E][A-Z]+/"}] ===
X[(_['age'] >= 18) & (_['name'] == r"/[A-E][A-Z]+/")]
# What's nice about this is both the simplicity and scabalility
# I can cleanly load up a dict with the matching qualities separately
# Plus the normal underscore syntax can be cumbersome
# With the compulsory parens, '==' and '&' everywhere makes it hard to read
# 95% of these filters are in the '==' or 'in' cases which don't even need pods
# And pods are so easy to spin up anyway that this is a complete nonissue

# MAPS
# The 2nd obvious usage for dicts in lists would be maps
# If X matches condition 1, return answer 1
X[{1: 1, _%2==0: _/2, _%2!=0: 3*_+1}]  # The collatz conjecture, 1 value at a time
s[{r'/[\t\w\n]+/': " "}]   # Replace excess whitespace with single space




