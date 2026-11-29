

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


