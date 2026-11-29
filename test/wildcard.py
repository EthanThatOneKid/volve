# Evolve: turn into a volve object
# Devolve: turn back into a regular object (using callable _())
# Involve: coerce a non-volve object in an expression
# Convolve: combine multiple volve objects

# # Comparison
# __[1, 2, 3] == [1, o, 3]      # [True, True, True]

# # AND EQUALS for total equality
# __[1, 2, 3] &= [1, o, 3]

# # Variable length
# volve([1, *o, 4]) == [1, 2, 3, 'str']  # [True, True, True, False]

# # Comparison operations with volve objects
# o == None  # False
# o == [0, None, 'str']  # [True, False, True]

# # Pattern matching FIND operation
# pattern = [_ < 0, _ > 0]
# data = o[-3, 7, 4, -1, 8, -2, -5, 10]

# data.find(pattern)
# # [[-3, 7], [-1, 8], [-5, 10]]

# #%%

# pattern = [(x := _), x, x]
# data = ["A", "A", "A", "B", "B", "C", "C", "C"]

# data.find(pattern)
# # [["A", "A", "A"], ["C", "C", "C"]]

#%%

# Volve(object)  
# volve(1) == volve(1)

#%%
# __getitem__(a, b, c) -> object[a, b, c]

# assert (volve([1,o,6]) == [1,2,6]) == [True, True, True]

# volve([1, 2, 3, *o, 6, 7]) == [1, 2, 0, 4, 5, 6, 7]

# Ohs should be greedy
 
# Variable length
# assert volve([1, *o, 4]) == [1, 2, 3, 'str']  # [True, True, True, False]

# (_!=None) === o

# Indexing using o
# X[o] == X[:]
# X[-o] == X[::-1]

# [1, *o, 3, *o, 5] == [1, 2, 3, 4, 5, 3, 4, 5]
# /1.*3.*5/ == /^12345345$/

# [1, *o, 3] == [*o, 3]

# Pod Unpacking for variable length patterns
# [1, *(_>0), 5]   # 0 or more
# [1, +(_>0), 5]   # 1 or more
# [1, {(_>0)}, 5]  # 0 or 1???

# LIST({[*(_>0)]: execute()})

#%%

if __name__ == "__main__":
    print(volve([1, *o, 4, *o, 7]) == [1, 2, 3, 4, 5, 6, 7])
    print(volve([1, *o, -10, 7, *o]) == [1, 2, 3, 4, 5, 6, 7])
    print(volve([0, *o, 4]) == [1, 2, 3, 4])
    # Case greedy gets wrong: greedy takes the first 2 and leaves 9 unmatched-able
    print(volve([*o, 2, *o, 3, 9, *o]) == [2, 5, 2, 3, 9])
    print(volve([*o, 4, *o]) == [1, None, 4, None])
    print(volve([o, o, o, o]) == [1, 2, 3, 4])


[1, *o, 2] == [*o, 3]  # [True, True, False]
[*o, 3] == [1, *o]     # [True, True] (optimal & minimally long)

# [False] | [True, True] | [True, True, True]

# A == B == C

# [*o, 3] == [1, *o] == [1, 2, 3]     # [True, True, True]

# ([False] | [True, True] | [True, True, True]) & ([True, True, True])
# [True, True, True]


#%%

import numpy as np

a = np.array([10, 20, 30, 40])
b = np.array([10, 99, 30, 40])
c = np.array([10, 20, 30, 88])
d = np.array([10, 20, 30, 40])

# 1. Recommended: Bitwise & with parentheses
result = (a == b) & (b == c) & (c == d)
print(result)
# Output: [ True False  True False]

# 2. Alternative for many arrays: Stack and check along axis 0
stacked_result = np.all(np.array([a, b, c, d]) == a, axis=0)
print(stacked_result)
# Output: [ True False  True False]

#%%

(1, 2) in (1, 2)

