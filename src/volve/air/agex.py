# AGEX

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

class Oh:
    def __init__(self):
        pass

    def __eq__(self, other):
        if other is not None:
            return True
        return False

    def __getitem__(self, items):
        return volve([*items])

    # Overload unpacking
    def __iter__(self):
        yield from [Ohs()]

    def __repr__(self):
        return "o"

class Ohs:
    pass

o = Oh()

#%%
# __getitem__(a, b, c) -> object[a, b, c]

from itertools import groupby

# TODO: write it symmetrically
class volve:
    def __init__(self, obj):
        self.obj = obj

    def __eq__(self, other):
        if isinstance(other, volve):
            return self.obj == other.obj

        elif isinstance(other, Oh):
            if self.obj is not None:
                return True
            else:
                return False

        # If any element in self.obj is an Ohs (*o)
        elif any(isinstance(ob, Ohs) for ob in self.obj):
            # [1, *o, 3] => [1], [3]
            # pieces = self.obj.split(*o)
            pieces = [list(group) for key, group in groupby(self.obj, lambda ob: isinstance(ob, Ohs)) if not key]

            # print(pieces)
            if isinstance(self.obj[0], Ohs):
                pieces.insert(0, [])

            if isinstance(self.obj[-1], Ohs):
                pieces.append([])

            # print(pieces)

            start = [p == item for p, item in zip(pieces[0], other)]
            end   = [p == item for p, item in zip(pieces[-1][::-1], other[::-1])][::-1]
            # print(start, end)
            # Fill the middle with True for the variable length part
            return start + [True] * (len(other) - len(start) - len(end)) + end
            
        # o[1, 2, 3] == [1, o, 3]      # [True, True, True]
        # Can be different length if *o is involved
        elif len(self.obj) != len(other):
            raise ValueError("Lists must have the same length")

        return [ob == item for ob, item in zip(self.obj, other)]

    def __repr__(self):
        return f"{self.obj!r}"

# assert (volve([1,o,6]) == [1,2,6]) == [True, True, True]

# volve([1, 2, 3, *o, 6, 7]) == [1, 2, 0, 4, 5, 6, 7]
volve([1, *o, -10, 7, *o]) == [1, 2, 3, 4, 5, 6, 7] # => [T, F, T...]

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
from itertools import groupby


class Oh:
    def __eq__(self, other):
        return other is not None

    def __getitem__(self, items):
        return volve([*items])

    def __iter__(self):
        yield Ohs()

    def __repr__(self):
        return "o"


class Ohs:
    pass


o = Oh()


class volve:
    def __init__(self, obj):
        self.obj = obj

    def __eq__(self, other):
        if isinstance(other, volve):
            return self.obj == other.obj

        elif isinstance(other, Oh):
            return self.obj is not None

        elif any(isinstance(ob, Ohs) for ob in self.obj):
            return self._match_wild(other)

        elif len(self.obj) != len(other):
            raise ValueError("Lists must have the same length")

        return [ob == item for ob, item in zip(self.obj, other)]

    def _match_wild(self, other):
        # [1, *o, 4, *o, 7] -> [[1], [4], [7]]
        pieces = [list(g) for is_ohs, g in groupby(self.obj, lambda ob: isinstance(ob, Ohs)) if not is_ohs]
        if isinstance(self.obj[0], Ohs):
            pieces.insert(0, [])
        if isinstance(self.obj[-1], Ohs):
            pieces.append([])

        head, *middle, tail = pieces
        n = len(other)
        needed = sum(map(len, pieces))
        if needed > n:
            raise ValueError(f"Pattern needs at least {needed} items, got {n}")

        lo, hi = len(head), n - len(tail)  # the region the middle pieces and *o's share
        k = len(middle)

        # wild[i] = number of positions in other[:i] that *o would match (non-None)
        # TODO: just have as a value
        wild = [0]
        for item in other:
            wild.append(wild[-1] + (o == item))

        def piece_score(i, s):
            return sum(bool(p == other[s + j]) for j, p in enumerate(middle[i]))

        # min space pieces i.. still need
        rest = [0] * (k + 1)
        for i in range(k - 1, -1, -1):
            rest[i] = rest[i + 1] + len(middle[i])

        # best[i][pos]: max Trues from placing middle[i:] somewhere in other[pos:hi]
        # choice[i][pos]: the start index chosen for middle[i]
        best = [[0] * (hi + 1) for _ in range(k + 1)]
        choice = [[None] * (hi + 1) for _ in range(k)]
        for pos in range(lo, hi + 1):
            best[k][pos] = wild[hi] - wild[pos]  # everything left goes to *o

        for i in range(k - 1, -1, -1):
            for pos in range(lo, hi - rest[i] + 1):
                top, top_s = -1, None
                for s in range(pos, hi - rest[i] + 1):
                    score = (wild[s] - wild[pos]) + piece_score(i, s) + best[i + 1][s + len(middle[i])]
                    if score > top:  # strict > keeps the leftmost placement on ties
                        top, top_s = score, s
                best[i][pos], choice[i][pos] = top, top_s

        # Rebuild the result from the chosen placements
        result = [o == item for item in other]  # default: covered by *o
        for j, p in enumerate(head):
            result[j] = p == other[j]
        for j, p in enumerate(tail):
            result[hi + j] = p == other[hi + j]
        pos = lo
        for i in range(k):
            s = choice[i][pos]
            for j, p in enumerate(middle[i]):
                result[s + j] = p == other[s + j]
            pos = s + len(middle[i])

        return result

    def __repr__(self):
        return f"{self.obj!r}"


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
