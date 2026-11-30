#%%
# Create a lambda object called with underscore _
# Used for creating small anonymous functions
# And shortening pandas code in self-referential situations
# EXAMPLES
# df[df['sex'] == 'M' & df['age'] > 30] becomes
# df[_['sex'] == 'M' & _['age'] > 30]
# Let's imagine we have a JSON object resembling
# the ones in test/data/trees.py (runnable demos are in examples/nest.py)
#%%
# TODO: Make _ be a universal lambda instance
# lambda x: x + 2 <=> _ + 2 <=> {_: _+2}
class Indexer:
    # Turns indices into a tuple (if not already)
    # X[0] => X[(0,)]
    def __getitem__(self, path):
        if not isinstance(path, tuple):
            path = (path,)
        return IndexPath(path)
class IndexPath:
    def __init__(self, path, condition=None):
        self.path = path
        self.condition = condition
    def __eq__(self, other):
        # Return a new IndexPath with a condition
        return IndexPath(self.path, condition=lambda x: x == other)
    
    def __ne__(self, other):
        return IndexPath(self.path, condition=lambda x: x != other)
    
    def __lt__(self, other):
        return IndexPath(self.path, condition=lambda x: x < other)
    
    def __contains__(self, item):
        return IndexPath(self.path, condition=lambda x: item in x)
_ = Indexer()
_['event', 0, 'script', 'id']  # Returns an IndexPath Object
_['request', 'auth', 'basic', :, 'value']  # Supports Slices
#%%
class MultiDimensional:
    def __init__(self, data):
        self.data = data
    def __getitem__(self, indices):
        if not isinstance(indices, tuple):
            indices = (indices,)
        return self._recursive_getitem(self.data, indices)
    def _recursive_getitem(self, data, indices):
        if not indices:
            return data
        head, *tail = indices
        # Handle Slicing
        if isinstance(head, slice):
            return [self._recursive_getitem(item, tuple(tail)) for item in data[head]]
        
        # Handle list of keys/indices (parallel indexing)
        elif isinstance(head, list):
            results = []
            for h in head:
                # Tuple Deep Indexing Path
                if isinstance(h, tuple):
                    try:
                        results.append(self._recursive_getitem(data, h + tuple(tail)))
                    except Exception:
                        results.append(None)
                        
                # Indexer Deep Indexing Path
                elif isinstance(h, IndexPath):
                    try:
                        sub_result = self._recursive_getitem(data, h.path)
                        results.append(self._recursive_getitem(sub_result, tuple(tail)))
                    except Exception:
                        results.append(None)
                # Regular Parallel Indexing Path
                else:
                    try:
                        if isinstance(data, dict) and h in data:
                            results.append(self._recursive_getitem(data[h], tuple(tail)))
                        elif isinstance(data, list) and isinstance(h, int) and h < len(data):
                            results.append(self._recursive_getitem(data[h], tuple(tail)))
                        else:
                            results.append(None)
                    except Exception:
                        results.append(None)
            return results
        
        elif isinstance(head, IndexPath):
            try:
                sub_result = self._recursive_getitem(data, head.path)
                return self._recursive_getitem(sub_result, tuple(tail))
            except Exception:
                return None
        # Handle single index
        else:
            try:
                if isinstance(data, dict):
                    return self._recursive_getitem(data.get(head, None), tuple(tail))
                elif isinstance(data, list):
                    return self._recursive_getitem(data[head], tuple(tail))
                else:
                    return None
            except Exception:
                return None
    def _evaluate_index(self, data, head, tail):
        try:
            if isinstance(head, IndexPath):
                # Evaluate the path 1st
                sub_data = self._recursive_getitem(data, head.path)
                if head.condition:
                    if isinstance(sub_data, list):
                        if not any(head.condition(item) for item in sub_data):
                            return []  # Instead of None
                    elif not head.condition(sub_data):
                        return None
                return self._recursive_getitem(data, tuple(tail))
            elif isinstance(data, dict):
                return self._recursive_getitem(data.get(head, None), tuple(tail))
            elif isinstance(data, list):
                return self._recursive_getitem(data[head], tuple(tail))
            else:
                return None
        except Exception:
            return None
# Consider creating variable width repeated underscores (of _{3,} length)
# Which create try-except blocks or something like that
# The sketches below are kept as comments: they used to run on import, and some never
# could (see examples/nest.py for the ones that run)
        
# E = MultiDimensional(events)
# E['item', :, 'method']
# E['item', :, 'method', :, 'request', 'auth', _['value'] == 50]
#%%
# G = MultiDimensional(grades)
# scores = G[:, 'score']
      
#%%
# X = MultiDimensional([
#     [[1, 2, 3], [4, 5, 6], [7, 8, 9]],
#     [[10, 11, 12], [13, 14, 15], [16, 17, 18]],
#     [[19, 20, 21], [22, 23, 24], [25, 26, 27]] 
# ])
# print(X[:, :, 2])
# J = MultiDimensional(space_services)
# J['item',0:,'item',0,'request','method']
# J['item',0:,'item',0,'request','method']
# J['item',0:,'item',0,'request'] 
# J['item',2:]
# J['item',0,'item',0:,['name',('event',0,'script','id'),('request','auth','basic',[0,1],'value')]]
#%%
#J['item',0,'item',:,['name',_['event',0,'script','id'],_['request','auth','basic',:,'value']]]
# id = _['event',0,'script','id']
# creds = _['request','auth','basic',:,'value']
# J['item',:,'item',:,_['name',id,creds]]
# J['item',:,'item',:,['name',]]
#%%
# TODO: Indexers should be able to store indexers inside (recursively)
# Now I want to retrieve the same data, but transform it into a different structure
# I want to create a mapping of event IDs to their corresponding credentials
# event_creds_map = {id: creds}
# I want to create a list of dictionaries, each containing the name, event ID, and credentials
# event_creds_list = [{'name': _['name'], 'event_id': id, 'credentials': creds}]
# What should a dict be used for in indexing?
#%%
# Ponder What Else We Could be Using the _ for
# Filtering:  J[_['col'] > 5]
# Maps:       J[_['col'] * 2]
# Conditions: J[{_['col'] < 0: -_['col']}]
# Reductions: (_+_)
# _(str) creates a regex matching object
# Custom Filtering logic, per dimension
# J['item', :, _['name'] == 'Authorization']
# Alternative
# J['item', :, {'score': _<5}]
# This is inferior because we can't join with ORs
# _: as general (else clause)
# If no else clause, return data as is
# PROBLEM: We need to verify on an index
# AND index further in the same line
# J[
#     'item', 
#         :, 
#             {_['name'] == 'Authorization': 
#                     _['item',
#                         :,
#                             [
#                                 'name',_['event',0,'script','id'],_['request','auth','basic',:,'value']
#                 ]
#             ]
#         }
# ]
#%%
# id = _['event',0,'script','id']
# creds = _['request','auth','basic',:,'value']
# J['item', :, {_['name'] == 'Authorization': _['item',:,['name',id,creds]]}]
#%%
# J = MultiDimensional(space_services)
# J['item',0:,'item',0,'request','method']
# J['item',0:,'item',0,'request','method']
# J['item',0:,'item',0,'request'] 
# J['item',2:]
# J['item',0,'item',0:,['name',('event',0,'script','id'),('request','auth','basic',[0,1],'value')]]
# J[('item',0)] == J['item',0]
#%%
# Store the coordinates as _['item',0,'item',0:,['name',('event',0,'script','id'),'request']]
# J['item',0,'item',:,['name',_['event',0,'script','id'],_['request','auth','basic',:,'value']]]
# id = _['event',0,'script','id']
# creds = _['request','auth','basic',:,'value']
# J['item',0,'item',:,['name',id,creds]]
