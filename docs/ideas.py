# pyright: ignore
# pylint: skip-file
# flake8: noqa
# ruff: noqa

Volve Library Ideation::

#%%

df_modified = df.with_columns(
    pl.when(pl.col("id") == 2)
    .then(pl.lit(99))
    .otherwise(pl.col("value"))
    .alias("value")
)
------------------------------|-

df_modified = df[
    + _['id'] == 2
    + 
]

df_modified = df[
    {_['value']: if _['id'] == 2 then 99 else _['value']}
]

# Top-level value reassignment
df_modified = df({_['value']: {_['id'] == 2: 99}})

# Bottom-level value reassignment
# I like this version the most, because we can handle else well
df_modified = df({_['id'] == 2: {_['value']: 99}})

df_modified = df({_['id'] == 2: {_['value']: 99}, _: {_['value']: _['value']}})


df({
    _['id'] == 2: _['value'] <<= 99, 
    _:            _['value'] <<= _['value'],
})

<<= replace
>>= extend
|=  apply  (or possibly @)

df |= ({
    _['id'] == 2: _['value'] <<= 99, 
    _:            _['value'] <<= _['value'],
})

# Possibly redefinition of pipe/OR
df|entries === df[entries]
df |= entries === df = df[entries]

<<= replace
>>= pipe/apply
@=  attach/append (or reassign @ location)

# Here the @ works like an 'if'
ids[col] = ids[-1 @ col == None]
ids >>= {
   _[col] == None: _[col] <<= -1,
   _:              _[col] <<= _[col],
}

# Reorder to account for col
ids >>= {
   _[col] <<= {
      _[col] == None: -1,
      _:              _[col],
   }
}

# Day dictionary example
days >>= {
   _['day_num'] == 0: _['day'] <<= 'Monday',
   _['day_num'] == 1: _['day'] <<= 'Tuesday',
   _['day_num'] == 2: _['day'] <<= 'Wednesday',
   _['day_num'] == 3: _['day'] <<= 'Thursday',
   _['day_num'] == 4: _['day'] <<= 'Friday',
   _['day_num'] == 5: _['day'] <<= 'Saturday',
   _['day_num'] == 6: _['day'] <<= 'Sunday',
}

days >>= {
   _['day_num'] == [0, 1, 2, 3, 4, 5, 6]: 
       _['day'] <<= ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
}

mapping = {
   0: 'Monday',
   1: 'Tuesday',
   2: 'Wednesday',
   3: 'Thursday',
   4: 'Friday',
   5: 'Saturday',
   6: 'Sunday',
}

days >>= (_['day'] <<= _['day_num'] == mapping)

all(_['day_num']) => 0 & 1 & 2 & 3 & 4 & 5 & 6

# Elementwise equality with a dictionary returns the value matching the key
[0, 2, 5, 3] == mapping
>>> ['Monday', 'Wednesday', 'Saturday', 'Sunday']

# But is this really the method we want to go with? We want to treat this more like a Boolean mask!
# But then this is the exact methodology we want to use!

# We could possibly utilize run this as a function (as a stand-in for equality/match)
days >>= (_['day'] <<= _['day_num'](mapping))

mapping = {
   None: -1,
   _:    _
}
ids >>= (
    _['ID'] <<= _['ID']({None: -1, _: _['ID']})
)

# Direct mapping dictionary?
ids['ID'] <<= _ == {None: -1}

# This seems to have the clearest intent
ids['ID'] <<= {_ == None: -1}

# Possibly functions are inplace?
ids['ID']({_ == None: -1})

ids['ID']({_ == None: _ <<= -1})

ids({_['ID'] == None: _['ID'] <<= -1})

# I like the idea of the function call because these can be variadic
# Which means we can stack/prestore operations in sequence!

ops = [
   {_['ID'] == None: _['ID'] <<= -1}, 
   {_['Notes'] == "": _['Notes'] <<= "N/A"}
]
ids(*ops)

# Since these fields modify the same fields they filter on
# We can simplify the assignment only specifying once
ops = [
   _['ID'] <<= {_ == None: -1},
   _['Notes'] <<= {_ == "": "N/A"},
]
ids(*ops)

# We can go further, as the matching mechanism has a shortcut
# Where underscore equality can omit the equals altogether
ops = [
   _['ID'] <<= {None: -1},
   _['Notes'] <<= {"": "N/A"},
]
ids(*ops)

# Sometimes I wonder: is <<= the best assignment operator here?
# We can also try |= or @=

ops = [_['ID'] |= {None: -1}, _['Notes'] |= {"": "N/A"}]
ids(*ops)  # Maybe functional unpacking is the wrong approach

ids[ops]

# Alternative syntax
ops = [_['ID'] |= {None: 0, not isinstance(_, int): -1}, _['Notes'] |= {"N/A": None, "NA": None, "None": None, "": None}]
ids |= ops

# Nested syntax???
ops = {'ID': {None: 0, not isinstance(_, int): -1}, 'Notes': {"N/A": None, "NA": None, "None": None, "": None}}

ops = {'ID': {None: 0, not isinstance(_, int): -1}, 'Notes': {"N/A": None, "NA": None, "None": None, "": None}}

# Switching Order of Assignment
none_notes = _['Notes'] |= {_['Notes'] in ["N/A", "NA", "None", ""]: None}

# Letting underscore stand-in for current level, otherwise specify
none_notes = _['Notes'] |= {_ in ["N/A", "NA", "None", ""]: None}
non_int_id = _['ID'] |= {~isinstance(_, int) | (_ < 0): None}

# Creating new field 'generation' and populating based on logic
# This is highly inefficient usage of code and not super portable
people |= {
   _['generation'] |= _['birthday'] < 1965: 'Boomer',
   _['generation'] |= _['birthday'] < 1981: 'Gen X',
   _['generation'] |= _['birthday'] < 1997: 'Millennial',
   _['generation'] |= _['birthday'] < 2013: 'Zoomer',
   _['generation'] |= _['birthday'] < 2025: 'Gen Alpha'
}

# Group all the dates/generations into 1 dict for faster filtering
people |= (
   _['generation'] |= _['birthday'] < {1965: 'Boomer', 1981: 'Gen X', 1997: 'Millennial', 2013: 'Zoomer', 2025: 'Gen Alpha'}
)

# Since it only references the 'generation' field once, no need to use underscore
# (needs to be clear in code that the underscore refers to the people df, not the subset)
people['generation'] |= _['birthday'] < {1965: 'Boomer', 1981: 'Gen X', 1997: 'Millennial', 2013: 'Zoomer', 2025: 'Gen Alpha'}

people |= {
   'generation': _['birthday'] < {1965: 'Boomer', 1981: 'Gen X', 1997: 'Millennial', 2013: 'Zoomer', 2025: 'Gen Alpha'},
   'address': ' '.join(_['street'],  _['city'], ',', _['state'], _['zip_code']),
   'age': dt.today().year - int(_['birthday'].split("-")[0]) + (dt.strptime(_['birthday'], "%Y-%m-%d").strftime("%m-%d") < dt.today().strftime("%m-%d")),
   'id': {~isinstance(_['id'], int) | (_['id'] <= 0): None},
   'notes': {_['notes'] in ["N/A", "NA", "None", ""]: None, _: _['notes'][:500]},
   'email': (_['first'] + "." + _['last'] + '@company.com').lower()
}



# Using people dictionary to calculate ages
people['age'] |= [
   today.year - int(_['birthday'].split("-")[0]) + (month_portion < current_day)
]

# Swoop

ids[_['ID'][{None: -1}], _['Notes'][{"": "N/A"}]] 

dates['day_num'] == [0, 5, 3, 2, 4, 6, 1]

mapping = {
   0: 'Monday',
   1: 'Tuesday',
   2: 'Wednesday',
   3: 'Thursday',
   4: 'Friday',
   5: 'Saturday',
   6: 'Sunday',
}

mapping[dates]
>>> ['Monday', 'Saturday', 'Thursday', 'Wednesday', 'Friday', 'Sunday', 'Tuesday']


days |= (_['day'] |= mapping[_['day_num']])

# Pseudo Operator Options
|-
++
-- 
** (actual operator)
-+
+-
~~ (unary)
<-
>- 


days @= [
   _['address'] |= ' '.join(_['street'],  _['city'], ',', _['state'], _['zip_code'])
   _/'address' |= ' '.join(_/'street',  _/'city', ',', _/'state', _/'zip_code')
   _|'address' |= ' '.join(_|'street',  _|'city', ',', _|'state', _|'zip_code')
]

def address_from_dict(d):
   ' '.join(d['street'],  d['city'], ',', d['state'], d['zip_code'])

people |= {
   'address': address_from_dict(_),
   
}

|= is different for _ objects vs for dataframes

people |= [
   _['address'] |= ' '.join(_['street'],  _['city'], ',', _['state'], _['zip_code'])
]

# The | is used as the pipe operator (like Linux)


   



# Now how would we automate this!?
def equal_with_nulls(df1, df2):
    return df1.select([
        ((df1[col].eq(df2[col])) | ((df1[col].is_null()) & (df2[col].is_null()))).alias(col)
        for col in df1.columns
    ])

def equal_with_nulls(df1, df2):
    return df1[
        (df1[col] == df2[col]) | ((df1[col] == None) & (df2[col] == None))
        for col in df1.columns
    ]

def equal_with_nulls(df1, df2):
    return df1[
        (df1[_] == df2[_]) | ((df1[_] == None) & (df2[_] == None))
    ]

_ is assumed to be `for col in df1.columns`
_ is often iterating over the first value, so it's actu ally rows, no?
so we may need separate syntax to indicate it's columns
so we can indicate this at the start of a slice!!

df1[_ in df1.columns: (df1[_] == df2[_]) | ((df1[_] == None) & (df2[_] == None))] 

# Example of a logex being put to work!
(df1[_] & df2[_]) == None
(df1 & df2)[_] == None

# In our example--
df1[_ in df1.columns: (df1[_] == df2[_]) | ((df1[_] & df2[_]) == None)] 

# Simplified logex example
df1[_ in df1.columns: (df1[_] == df2[_]) | ((df1 & df2)[_] == None)] 


## Special regex support using _/ prefix
regex = _/'[a-z0-9\.+-_]+@[a-z0-9-_]+\.[a-z]{2,}'

regex = _/

# Building regex in sequence based on underscore
_/'#' = _/'[0-9]'
parens = _/'`(###`) ###-####'
dashes = _/'###-###-####'
number = _/'#{10}'

def validate_phone(s: str):
   return s in [parens, dashes, number]


# ++ and -- pseudo operators can work on the objects themselves
# We can possibly use this to designate table relations?

-- one-to-one
-+ one-to-many
+- many-to-one
++ many-to-many

df1['Transaction_ID'] -+ df2['Transaction_ID']

# Vacuum operator using <- 
df['cell'] <- df['cell2']

# Use -- for SQL like comment injection (bad idea, strings cannot be negated)

# use |= for bind/unification operator
food['meal1', 'calories'] |= sum(menu['meal1', :, 'calories'])

# This formula binds the calories of 'meal1' to the sum of that meal's ingredients' calories in the menu
# If the menu changes for whatever reason, this would affect the food call here
# This is lazily evaluated, therefore only when it is called would it need to be calculated
# In this sense, the binding treats the `food` get_item more like a function call
# In pseudocode, it is as if we wrote the following:

def food(['meal1', 'calories']):
   return sum(menu['meal1', :, 'calories'])




# Alternative Mapping Syntax By Cheating Slices:
df[_: _+10]


################################################
Science-Based Emissions
Using 2019 As Our Baseline
2025 & 2035 (2 Goals)
3 Simple Sets & Functionality
Reduce Emissions by 50% by 2031
Reduce Scope 1 & 2 by 67% by 2035
Record and Upload (salesforce AEI)

AEI is only Calendar (not fiscal right now)
Custom Target Setting
Annual Emissions Inventory 2019
Add Dummy Data to the end of 2018
Take Calendar Year 2019 into fiscal year 2019
We are moving entirely to Fiscal Year
Doublecheck goals percentages makes sense


cutoff = _ < {XXXX: ''}
_['birthday'].year[cutoff]
_['birthday'](r'^(\d{4}).+')[cutoff]
_['birthday'](r'^(\d{4}).+') < cutoff_dates
_['birthday'](r'^(\d{4}).+') < cutoff_dates

SELECT orders.order_id, customers.customer_name
FROM orders
JOIN customers ON orders.customer_id = customers.customer_id
WHERE customers.city = 'New York';

(orders['order_id'], customers['customer_id']) |-

(  orders['customer_id'] -- customers['customer_id'] |
   customers['city'] == 'New York'
)

# This is valid, so |- can be a line-item unary operator
(+ 1 
|- 2)

# >- |- 
SELECT COUNT(CustomerID), Country
FROM Customers
GROUP BY Country
ORDER BY COUNT(CustomerID) DESC;

(  Customers
   >- _['Country']
   |- 

Customers
|- _['Country']
<< _['CustomerID']

LEFT JOIN  +-
RIGHT JOIN -+
INNER JOIN --
OUTER JOIN ++

|- GROUP BY
>> ORDER BY (ASC)
<< ORDER BY (DESC)


SELECT 
    c.customer_id,
    c.customer_name,
    o.order_date,
    SUM(oi.quantity * oi.unit_price) AS total_order_value,
    COUNT(DISTINCT oi.product_id) AS product_count
FROM customers AS c
INNER JOIN orders AS o
    ON c.customer_id = o.customer_id
LEFT OUTER JOIN order_items AS oi
    ON o.order_id = oi.order_id
WHERE 
    o.order_date >= '2024-01-01'
    AND c.status = 'Active'
    AND o.order_id IN (
        SELECT order_id
        FROM payments
        WHERE payment_status = 'Completed'
    )
GROUP BY 
    c.customer_id, c.customer_name, o.order_date
ORDER BY 
    total_order_value DESC,
    o.order_date ASC;


c = customer_id; o = orders

# Appropriate place for walrus operator here
(c := customers) -- (o := order) ++ (oi := order_items)

(c -- o ++ oi
 |= c['customer_id'] == o['customer_id']
 |= o['order_id'] == oi['order_id']
 |= 
)

c -- o ++ oi
_______________________________________
|= c['customer_id'] == o['customer_id']
|= o['order_id'] == oi['order_id']
|= 

(c := customers) -- (o := order) ++ (oi := order_items) |= (
    c['customer_id'] == o['customer_id'],
    o['order_id'] == oi['order_id'],
    o['order_date'] >= '2024-01-01',
    c['status'] == 'Active',
    o['order_id'] in payments[_['payment_status'] == 'Completed']['order_id']
)[
    c['customer_id'],
    c['customer_name'],
    o['order_date'],
    oi['total_order_value'] := sum(oi['quantity'] * oi['unit_price']),
    oi['product_count'] := len({*oi['product_id']})
]
|- c['customer_id'], c['customer_name'], o['order_date']
>> (-oi['total_order_value'], +o['order_date'])

# Ordering ASC (+) and DESC (-) with sign

# GROUP BY does not care about ordering
GROUP BY col1, col2 === GROUP BY col2, col1
# Therefore, it should use a set {} mechanism

table[{'customer_id', 'customer_name', 'order_date'}]
table({'customer_id', 'customer_name', 'order_date'})

# ORDER BY does care about ordering
# And it cares about ascending/descending
# Which is captured by +/- prefixes
# So it must be a list or tuple (preferably tuple)
# 

table[
   [select1, select2, select3, ...],
   {groupby1, groupby2, ...},
   (+orderby1, -orderby2)
]

# Possibly use commas instead of & operators?
merged = _(
   orders[_['order_date'] >= '2024-01-01', _['order_id'] in completed_orders],
   customers[_['status'] == 'Active'],
   _['customer_id']
)

merged = (
   orders[_['order_date'] >= '2024-01-01', _['order_id'] in completed_orders]
   ----------------------------------
   customers[_['status'] == 'Active']
)


merged = (
   orders[_['order_date'] >= '2024-01-01', _['order_id'] in completed_orders],
   customers[_['status'] == 'Active'],
   customers['customer_id'] == orders['customer_id']
)

# What is meant by a join
& inner join (has both)
| outer join (has either)

# JOINS
(customers['customer_id'] >> orders['customer_id'])
(customers['customer_id'] << orders['customer_id'])
(customers['customer_id'] == orders['customer_id'])
(customers['customer_id'] != orders['customer_id'])

(customers['customer_id'] -* orders['customer_id'])
(customers['customer_id'] *- orders['customer_id'])
(customers['customer_id'] -- orders['customer_id'])
(customers['customer_id'] ** orders['customer_id'])

(customers['customer_id'] <- orders['customer_id'])
(customers['customer_id'] << orders['customer_id'])
(customers['customer_id'] == orders['customer_id'])
(customers['customer_id'] != orders['customer_id'])

Maybe a prefix of unpacking * before equality means optionally null?

(customers['customer_id'] == orders['customer_id'])
(customers['customer_id'] == *orders['customer_id'])
(*customers['customer_id'] == orders['customer_id'])
(*customers['customer_id'] == *orders['customer_id'])

(customers['customer_id'] == orders['customer_id'])
(customers['customer_id'] == +orders['customer_id'])
(+customers['customer_id'] == orders['customer_id'])
(+customers['customer_id'] == +orders['customer_id'])

(customers['customer_id'] == orders['customer_id'])
(customers['customer_id'] == ~orders['customer_id'])
(~customers['customer_id'] == orders['customer_id'])
(~customers['customer_id'] == ~orders['customer_id'])

# Not all joins are equality, some are inequality!
# All we care about is the nullability really
SELECT c2.id, c2.city_name, c1.id, c1.city_name
FROM city c1
INNER JOIN city c2 ON c1.id <> c2.id

# Replicating the above

c1, c2 := city, city
c1[
   c1['id'] == c2['id']]

   c2['id'],
   c2['city_name'],
   c1['id', '

# Can we benefit from null value filtering 
customers['cost'] >= +orders['cost']





join = (c := customers) -- (o := order) ++ (oi := order_items)

join
    c['customer_id'] == o['customer_id'],
    o['order_id'] == oi['order_id'],
    o['order_date'] >= '2024-01-01',
    c['status'] == 'Active',
    o['order_id'] in payments[_['payment_status'] == 'Completed']['order_id']
)[
    c['customer_id'],
    c['customer_name'],
    o['order_date'],
    oi['total_order_value'] := sum(oi['quantity'] * oi['unit_price']),
    oi['product_count'] := len({*oi['product_id']})
]

|- could be the 'print' operator?

SELECT 
    c.customer_id,
    c.customer_name,
    o.order_date,
    SUM(oi.quantity * oi.unit_price) AS total_order_value,
    COUNT(DISTINCT oi.product_id) AS product_count
FROM customers AS c
INNER JOIN orders AS o
    ON c.customer_id = o.customer_id
LEFT OUTER JOIN order_items AS oi
    ON o.order_id = oi.order_id
WHERE 
    o.order_date >= '2024-01-01'
    AND c.status = 'Active'
    AND o.order_id IN (
        SELECT order_id
        FROM payments
        WHERE payment_status = 'Completed'
    )
GROUP BY 
    c.customer_id, c.customer_name, o.order_date
ORDER BY 
    total_order_value DESC,
    o.order_date ASC;


#%% TRIPLE UNDERSCORE FOR MULTILINE ACTIVATION

# Must be in this order!
table[filter][selection]

c, o, oi = customers, order, order_items

c << o << oi
c >> o >> oi

<- in
>- has

-- Creates DISTINCT?

# Load up tables into wump
_(c, o, oi)[
    c['customer_id'] == o['customer_id'],   # Join c&o 
    o['order_id'] == oi['order_id'],        # Join Condition
    o['order_date'] >= '2024-01-01',
    c['status'] == 'Active',
    o['order_id'] in payments[_['payment_status'] == 'Completed']['order_id']
    

# Maybe no load ups are necessary?
# Perhaps the comparison on the join itself it enough to reference


c = customers
o = orders
oi = order_items
_[
    c['customer_id'] == o['customer_id'],   # Join c&o 
    o['order_id'] == oi['order_id'],        # Join Condition
    o['order_date'] >= '2024-01-01',
    c['status'] == 'Active',
    o['order_id'] in payments[_['payment_status'] == 'Completed']['order_id'],
    {c['customer_id'], c['customer_name'], o['order_date']},
    (-_['total_order_value'], o['order_date']),
][
    c['customer_id'],
    c['customer_name'],
    o['order_date'],
    _['total_order_value'] := SUM(oi['quantity'] * oi['unit_price']),
    _['product_count'] := len(--oi['product_id'])
]

c >> o >> oi |= [
    c['customer_id'],
    c['customer_name'],
    o['order_date'],
    _['total_order_value'] := SUM(oi['quantity'] * oi['unit_price']),
    _['product_count'] := len(--oi['product_id']),
    #--------------------------------------------
    c['customer_id'] == o['customer_id'],   # Join c&o 
    o['order_id'] == oi['order_id'],        # Join Condition
    o['order_date'] >= '2024-01-01',
    c['status'] == 'Active',
    o['order_id'] in payments[_['payment_status'] == 'Completed']['order_id'],
    {c['customer_id'], c['customer_name'], o['order_date']},
    (-_['total_order_value'], o['order_date']),
]

c >> o >> oi |= [*selection, *filters, groupby, orderby]
c @ o @ oi

(c | o | oi)[
   [ c['customer_id'],
     c['customer_name'],
     o['order_date'],
     _['total_order_value'] := SUM(oi['quantity'] * oi['unit_price']),
     _['product_count'] := len(--oi['product_id'])
   ],
   [ c['customer_id'] == o['customer_id'],   # Join c&o 
     o['order_id'] == oi['order_id'],        # Join Condition
     o['order_date'] >= '2024-01-01',
     c['status'] == 'Active',
     o['order_id'] in payments[_['payment_status'] == 'Completed']['order_id'],
     {c['customer_id'], c['customer_name'], o['order_date']},
     (-_['total_order_value'], o['order_date'])
   ]
]

# Again, I still feel there is no need to specify the tables we draw from

c = customers
o = orders
oi = order_items
_[
    c['customer_id'] == o['customer_id'],   # Join c&o 
    o['order_id'] == oi['order_id'],        # Join Condition
    o['order_date'] >= '2024-01-01',
    c['status'] == 'Active',
    o['order_id'] in payments[_['payment_status'] == 'Completed']['order_id'],
    {c['customer_id'], c['customer_name'], o['order_date']},
    (-_['total_order_value'], o['order_date']),
    \
     c['customer_id'],
     c['customer_name'],
     o['order_date'],
     _['total_order_value'] := SUM(oi['quantity'] * oi['unit_price']),
     _['product_count'] := len(--oi['product_id'])
]

# This is valid Python, so I kinda like this syntax potentially
(1,
 \
 2)

# Let's rewrite this in the order SQL intended

_(
    c['customer_id'],
    c['customer_name'],
    o['order_date'],
    _['total_order_value'] := SUM(oi['quantity'] * oi['unit_price']),
    _['product_count'] := len(--oi['product_id']),
    \
     c['customer_id'] == o['customer_id'],   # Join c&o 
     o['order_id'] == oi['order_id'],        # Join Condition
     o['order_date'] >= '2024-01-01',
     c['status'] == 'Active',
     o['order_id'] in payments[_['payment_status'] == 'Completed']['order_id'],
     \
      {c['customer_id'], c['customer_name'], o['order_date']},
      (-_['total_order_value'], +o['order_date']),
)

customers[+_['customer_id']]	# Sort by customer_id ASC
customers[-_['customer_id']]	# Sort by customer_id ASC

customers[--_['customer_id']]	# Sort by customer_id ASC

# POSSIBLY DOUBLE OPERATORS FOR SORTING
-- DESCENDING
++ ASCENDING

customers(++_['customer_id'])
customers(--_['customer_id'])

++customers['customer_id']
--customers['customer_id']

_(
    c['customer_id'],
    c['customer_name'],
    o['order_date'],
    _['total_order_value'] := SUM(oi['quantity'] * oi['unit_price']),
    _['product_count'] := len(--oi['product_id']),
    \
     c['customer_id'] == o['customer_id'],   # Join c&o 
     o['order_id'] == oi['order_id'],        # Join Condition
     o['order_date'] >= '2024-01-01',
     c['status'] == 'Active',
     o['order_id'] in payments[_['payment_status'] == 'Completed']['order_id'],
     \
      {c['customer_id'], c['customer_name'], o['order_date']},
      -_['total_order_value'], 
      +o['order_date']
)

_(
    c.customer_id,
    c.customer_name,
    o.order_date,
    _.total_order_value := sum(oi.quantity * oi.unit_price),
    _.product_count := len(uniq(oi.product_id)),
    \
     c.customer_id == o.customer_id,   # Join c&o 
     o.order_id == oi.order_id,        # Join Condition
     o.order_date >= '2024-01-01',
     c.status == 'Active',
     o.order_id in payments[_.payment_status == 'Completed'].order_id,
     \
      {c.customer_id, c.customer_name, o.order_date},
      -_.total_order_value, 
      +o.order_date
)

_(
    c.customer_id,
    c.customer_name,
    o.order_date,
    _.total_order_value := sum(oi.quantity * oi.unit_price),
    _.product_count := len(uniq(oi.product_id)),
    \
     c.customer_id == o.customer_id,   # Join c&o 
     o.order_id == oi.order_id,        # Join Condition
     o.order_date >= '2024-01-01',
     c.status == 'Active',
     o.order_id in payments[_.payment_status == 'Completed'].order_id,
     \
      *c.customer_id, 
      *c.customer_name, 
      *o.order_date,
      -_.total_order_value, 
      +o.order_date
)

# The only way the * gets hacked properly is thru the following--
Unpacks a single object, which is different from the original object
Which has a flag to indicate the groupby nature of the result

# Possibly singular sets could also indicate the groupby condition!

c = customers
o = orders
oi = order_items
_(
    c.customer_id,
    c.customer_name,
    o.order_date,
    _.total_order_value := sum(oi.quantity * oi.unit_price),
    _.product_count := len(uniq(oi.product_id)),
    \
    c.customer_id == o.customer_id,   # Join c&o 
    o.order_id == oi.order_id,        # Join Condition
    o.order_date >= '2024-01-01',
    c.status == 'Active',
    o.order_id in payments[_.payment_status == 'Completed'].order_id,
    \
    {c.customer_id, 
     c.customer_name, 
     o.order_date},
    -_.total_order_value, 
    +o.order_date
)

customers[+_['id']]	 # Sort ID ASC
customers[-_['id']]	 # Sort ID DESC
customers[{_['id']}]	 # Sort ID DESC

# PANDAS
result = df.groupby('Product_Category')['Sales'].sum()
# VOLVE
result = df[{'Product_Category'}, 'Sales'](_+_)
result = df('Product_Category')['Sales'].sum()

# PANDAS AGGREGATE EXAMPLE
data[data['item'] == 'call'].groupby('month').agg(
   max_duration=pd.NamedAgg(column='duration', aggfunc=max),
   min_duration=pd.NamedAgg(column='duration', aggfunc=min),
   total_duration=pd.NamedAgg(column='duration', aggfunc=sum),
   num_days=pd.NamedAgg(column='date', aggfunc=lambda x: (max(x) - min(x)).days)
)

# REDUCED SYNTAX EQUIVALENT
data[
   _.item == 'call',
   {_.month},
   _.max_duration := _.duration.max(),
   _.min_duration := _.duration.min(),
   _.total_duration := _.duration.sum(),
   _.num_days := _.date[(_.max() - _.min()).days]
]

data[
   _.item == 'call',
   {_.month},
   _.max_duration := max(_.duration)
   _.min_duration := min(_.duration)
   _.total_duration := sum(_.duration)
   _.num_days := _.date[(max(_) - min(_)).days]
]

data[
   _['item'] == 'call',
   {_['month']},
   _['max_duration'] := max(_['duration'])
   _['min_duration'] := min(_['duration'])
   _['total_duration'] := sum(_['duration'])
   _['num_days'] := _['date'][(max(_) - min(_)).days]
]

filter = _.item = 'call'
groupby = {_.month}
aggregates = (
   _.max_duration := max(_.duration),
   _.min_duration := min(_.duration),
   _.total_duration := sum(_.duration),
   _.num_days := _.date[(max(_) - min(_)).days],
)

query = [filter, groupy, aggregates]

data[filter, groupby, *aggregates]
data[*query]


d = data
_[
   d.item == 'call',
   {d.month},
   d.max_duration := max(d.duration),
   d.min_duration := min(d.duration),
   d.total_duration := sum(d.duration),
   d.num_days := d.date[(max(_) - min(_)).days]
]

# Could you potentially store up the values?
d = data           # create copy of data called `d`
#--------
d.item == 'call'
*d.month
d.max_duration := max(d.duration)
d.min_duration := min(d.duration)
d.total_duration := sum(d.duration)
d.num_days := d.date[(max(_) - min(_)).days]
+d.num_days
__


# Could we also do that for this?
c = customers
o = orders
oi = order_items
#-----------------
c.customer_id
c.customer_name
o.order_date
_.total_order_value = sum(oi.quantity * oi.unit_price)
_.product_count = len(uniq(oi.product_id))
c.customer_id == o.customer_id   # Join c&o 
o.order_id == oi.order_id        # Join Condition
o.order_date >= '2024-01-01'
c.status == 'Active'
o.order_id << payments[_.payment_status == 'Completed'].order_id
c.customer_id()
c.customer_name()
o.order_date()
-_.total_order_value
+o.order_date

# Possibly usage of ~
~c.customer_id
~c.customer_name
~o.order_date

_.c.customer_id
_.c.customer_name
_.o.order_date

c._.customer_id
c._.customer_name
o._.order_date

###########################
# Now With Strings Instead
c = customers
o = orders
oi = order_items
#-----------------
c['customer_id']
c['customer_name']
o['order_date']
_['total_order_value'] = sum(oi['quantity'] * oi['unit_price'])
_['product_count'] = len(uniq(oi['product_id']))
c['customer_id'] == o['customer_id']   # Join c&o 
o['order_id'] == oi['order_id']        # Join Condition
o['order_date'] >= '2024-01-01'
c['status'] == 'Active'
o['order_id'] << payments[_['payment_status'] == 'Completed']['order_id']
c['customer_id']()
c['customer_name']() 
o['order_date']()
-_['total_order_value']
+o['order_date']

# POLARS EQUIVALENT (743 chars)
completed_orders = payments.filter(pl.col("payment_status") == "Completed").select("order_id")
orders_filtered = orders.filter(
    (pl.col("order_date") >= pl.lit("2024-01-01")) &
    (pl.col("order_id").is_in(completed_orders["order_id"]))
)
cust_orders = customers.filter(pl.col("status") == "Active").join(
    orders_filtered, on="customer_id", how="inner"
)
merged = cust_orders.join(order_items, on="order_id", how="left")
result = (
    merged.group_by(["customer_id", "customer_name", "order_date"])
    .agg([
        (pl.col("quantity") * pl.col("unit_price")).sum().alias("total_order_value"),
        pl.col("product_id").n_unique().alias("product_count")
    ])
    .sort(by=["total_order_value", "order_date"], descending=[True, False])
)
output = result

# PANDAS EQUIVALENT (813 chars)
completed_orders = payments.loc[payments['payment_status'] == 'Completed', 'order_id']
orders_filtered = orders[
    (orders['order_date'] >= '2024-01-01') &
    (orders['order_id'].isin(completed_orders))
]
cust_orders = pd.merge(
    customers[customers['status'] == 'Active'],
    orders_filtered,
    on='customer_id',
    how='inner'
)
merged = pd.merge(
    cust_orders,
    order_items,
    on='order_id',
    how='left'
)
result = (
    merged.groupby(['customer_id', 'customer_name', 'order_date'])
    .agg(
        total_order_value=pd.NamedAgg(column='quantity', aggfunc=lambda x: (x * merged.loc[x.index, 'unit_price']).sum()),
        product_count=pd.NamedAgg(column='product_id', aggfunc=lambda x: x.nunique())
    )
    .reset_index()
    .sort_values(['total_order_value', 'order_date'], ascending=[False, True])
)
result

# VOLVE SOLUTION (428)
c = customers
o = orders
oi = order_items
c.customer_id
c.customer_name
o.order_date
_.total_order_value = sum(oi.quantity * oi.unit_price)
_.product_count = len(uniq(oi.product_id))
c.customer_id == o.customer_id
o.order_id == oi.order_id
o.order_date >= '2024-01-01'
c.status == 'Active'
o.order_id << payments[_.payment_status == 'Completed'].order_id
c().customer_id
c().customer_name
o().order_date 
-(_.total_order_value)
+(o.order_date)
__


# And for this?
d = data
d.item == 'call'
d.month()
d.date
d.max_duration = d.duration.max()
d.min_duration = d.duration.min()
d.total_duration = d.duration.sum()
d.num_days = d.date[(_.max() - _.min()).days]
-d.total_duration
+d.date
print(d)

# Alternatively as strings:
d = data
d['item'] == 'call'
d['month']()
d['date']
d['max_duration'] = d['duration'].max()
d['min_duration'] = d['duration'].min()
d['total_duration'] = d['duration'] .sum()
d['num_days'] = d['date'][(_.max() - _.min()).days]
-d['total_duration']
+d['date']
print(d)

# And for this
j.role == 'Employee'
j.dept << ['IT', 'HR']
j.hire_date < '2025-01-01'
-j.salary
+j.id

# ALL COLUMNS FROM A TABLE
table_alias.*	(typical SQL syntax)
table_alias[:]	(this makes the most sense in Python)
table_alias._   (this is clean amongst method syntax)

SELECT table1.*, table2.column1, table2.column2
FROM table1
JOIN table2 ON table1.id = table2.id;

t1 = table1
t2 = table2
t1._
t2.col1
t2.col2
t1.id == +t2.id

# This means that theoretically:
t1._ === t1


# The selection hinges on the result NOT being boolean (or boolean masks)
# There should be a way to force booleans

~ FALSE
~~ TRUE
+ NULL
~+ NOT NULL


# [c + 3, (c := 5)] This is valid, it stores c as a reference


//////////////
FULL OUTER JOIN EXCLUSIVE

SELECT 
FROM A
FULL OUTER JOIN B
ON A.key = B.key
WHERE A.key is NULL OR B.key is NULL

# Perhaps the + is the shortcut for "is null" check!
# Which then makes ~+ the "is not null" as well (pseudo-operator)

+A['key'] == +B['key']	#Join condition (allows for nulls)
+A['key'] | +B['key']   #Filter for either A or B nulls

# Reorder arguments
(+A == +B)['key']	#Join condition (allows for nulls)
(+A | +B)['key']         #Filter for either A or B nulls

((+A == +B) & (+A | +B))['key'] 


###
array = _(*items)
dict = _({**json})

_/[1, 2, 3]	
_/{'a': 1}
_/r'(\d+)'

_[1, 2, 3]	
_@{'a': 1}
_@r'(\d+)'

# HOLD ON!
# Ordered dictionaries which abuse slices for key-value pairs?
_[1: 1, _ % 2 == 0: _/2, _: 3*_ + 1]
_({1: 1, _ % 2 == 0: _/2, _: 3*_ + 1})

# In general, this seems like a terrible idea
# We want to distinguish between the concepts of a dict and an array!

array |= {1: 1, _ % 2 == 0: _/2, _: 3*_ + 1}

x = _(x)  # Populates object with element x (isolate)
l = _()   # Empty object (not necessarily tuple)
while x>1:
   l <<= x
   x |= {_%2 == 0: _/2, _: 3*_+1}
l << 1

(l := [x]) <<= x

# Rove solution
x>1::x.={~_%2:_/2,_:3*_+1};l<<=x;;l

i=0;n=input()
while~-n:n=(n//2,n*3+1)[n%2];i+=1
i

n=input()
len(_[n::n:=(n//2,n*3+1)[n%2]])


# Codegolf Solution
x=_(x);l=_();while x:(

while array != [0] * len(array):
    

///////////////////////////
DICT ELEMENTWISE KEYS!

keys = _['a', 'b', 'c']
vals = _[1, 2, 3]

dct = _({keys: vals})

dct['a']
>>> 1
dct['b']
>>> 2
dct['c']
>>> 3

# Theoretically, but you have to load it into the object!
{_['a', 'b', 'c']: _[1, 2, 3]} == {'a': 1, 'b': 2, 'c': 3}
>>> True

# MATCH ALL PATTERN
_[1, 3] >= {1: 'a', 2: 'b', 3: 'c'}
>>> [['a'], ['a', 'b', 'c']]

# MATCH FIRST PATTERN
(_[1, 3] >= {1: 'a', 2: 'b', 3: 'c'})[:, 0] # Brute Force Method
>>> ['a', 'a']


people |= (
   _['generation'] |= _['birthday'] < {1965: 'Boomer', 1981: 'Gen X', 1997: 'Millennial', 2013: 'Zoomer', 2025: 'Gen Alpha'}
)

# PROBLEM: Does not grab 1st entry
# There needs to be a way to specify if-elif-else chains VS if-if-else chains
# Elif chains are THE MOST COMMON, so arguably they should be the default
# BUT I'm unsure, since 
birthdays = _[1944, 1974, 1983, 2001, 2017]
generations = {1965: 'Boomer', 1981: 'Gen X', 1997: 'Millennial', 2013: 'Zoomer', 2025: 'Gen Alpha'}
birthdays < generations
>>> _[['Boomer'], ['Boomer', 'Gen X'], ['Boomer', 'Gen X', 'Millennial'], ['Boomer', 'Gen X', 'Millennial', 'Zoomer']]

# GETS FIRST MATCH! (ELIF)
birthdays < generations

# GETS ALL (IF) {EACH}
birthdays[:] < generations

# BRUTE FORCE GRAB 1ST OF EACH
(birthdays < generations)[:, 0]

# SYNTACTIC CONVENIENCE
birthdays[:] <= generations 

# Returns NULL where match fails
+birthdays[:] <= generations


///////////////////////////////////////////////////////////
IDEA: USE THE UNPACK OPERATOR FOR ELEMENTWISE CONSIDERATION

_[1, 3] >= {0: '', 1: 'a', 2: 'b', 4: 'd'}
>>> ['a', 'd']

_[1, 3][:] >= {0: '', 1: 'a', 2: 'b', 4: 'd'}
>>> [['a', 'b', 'd'], ['d']]

_[1, 3][] >= {0: '', 1: 'a', 2: 'b', 4: 'd'}
>>> [['a', 'b', 'd'], ['d']]

@= match operator? Or just straight up ==

# PATTERN MATCHING (AGEX)
[_, _ in ['A', 'B'], re.match(]

df['


# PSUEDO-OPERATORS
~~ BOOL COERCION
++ NULL COERCION 
-- NUMBER COERCION


--_['123']

/////////////////////////////////
REVERSAL, TRANSPOSE, & EXTENSION

X = {'A': [1,2,3], 'B': [4,5,6], 'C': [7,8,9]}

# UPDATE/APPEND SYNTAX (<<)
X << {'D': [0,0,0]}
{'A': [1,2,3], 
 'B': [4,5,6], 
 'C': [7,8,9], 
 'D': [0,0,0]}

# 
X << {'A': [0], 'B': [0], 'C': [0]}
{'A': [1,2,3,0], 
 'B': [4,5,6,0], 
 'C': [7,8,9,0]}

X << {('A', 'B', 'C'): (0, 0, 0)}
X << [{'A': [0]}, {'B': [0]}, {'C': [0]}]
X << {_['A', 'B', 'C']: [[0, 0, 0],[0, 0, 0]]}
X << {columns: values}

X >> function


# PLUG OPERATOR (APPLIES INDEXING & REASSIGNS)

# APPLY EQUALS OPERATOR
DF = DF[filter][select]
DF @= _[filter][select] 
DF @= filter @ select
DF @ index === DF[index]

DF[{*groupby}]

DF |= filter |= groupby |= select



TIMESHEET TRACKER!!!!


Renuka
Chase
Windy
Keri
Andy (Optional)

12-1  Thursday
10-11 Friday

If necessary we can schedule for
10-11 Monday

SCHEDULE FOLLOOWUP MEETING WITH BENEVITY

Update SSR



//////////////
FUNCTIONAL MAPPING

_: # Represents the else clause!

collatz = {1: 1, (_%2 == 0): _/2, _: 3*_ + 1}

# Load Array
nums = __([5, 9, 22])
nums[collatz]
>>> [16, 19, 11]

X = X[map] === X |= map

>>= or |=

(1, 5) in [(_, 5), 'str'] === True
[1, 2, 3] <<= [4]
[1, 2, 3, 4]

# Define Functions
def halve(x): return x/2
def triple_plus_one(x): return 3*x + 1
def even(x): return x % 2 == 0
def odd(x): return x % 2 != 0

# Create Dict with Functions
collatz = {1: 1, even(_): halve(_), odd(_): triple_plus_one(_)}

# Alternatively, 



##################################################
DIRECT COMPARISONS TO JMESPATH

df['index'][0]['file'][0]

jsonpath = ['index', 0, 'file', 0]
df[*jsonpath]

json[['Ally','Brie','Carl'],[('contact','email'),'gender']]

{'Ally':
    'contact': {
        'email': '???@???',
        'phone': '####'
    }
    'gender': 'F'
}

SLICES & PROJECTIONS
https://jmespath.org/tutorial.html#list-and-slice-projections

people[*].first
people[:].first

ops.*.numArgs
ops._.numArgs
_['ops', :, 'numArgs']

[]  # flatten
[_] # flatten

reservations[].instances[].state
reservations[_].instances[_].state
_['reservations', _, 'instances', _, 'state']

_[*'reservations', *'instances', 'state']  # need to use magic for these

['reservations', *_, 'instances', *_, 'state']

reservations[*_].instances[*_].state   # this makes the most logical sense
reservations[_].instances[_].state     # whereas this just gets all of them (implicit mapping)
[_] is unnecessary, can simply be nothing (tho nestedness is unclear)

(_>0) filters
[_+1] maps

table[filter](transformation)

machines[?state=='running'].name
machines[_.state=='running'].name

people[*].first | [0]
(people[_].first)[0]        # Shortest way of doing this
(people..first)[0]          # If only this were possible
_['people', _, 'first'][0]  # Non-method approach

people[].[name, state.name]
people[_][_.name, _.state.name]

people[].{Name: name, State: state.name}

people[_]({_.Name: _.name, _.State: _.state.name})
people[_]({'Name': _.name, 'State': _.state.name})   # The 2nd one is more straightforward
_['people']({'Name': _.name, 'State': _.state.name}) # Equally valid metaview

people[*_]({'Name': _.name, 'State': _.state.name})  # If this is considered flattening (dubious)

length(people)
len(people)

max_by(people, &age).name
people[argmax(_.age)].name  #argmax syntax
_.people...

myarray[?contains(@, 'foo') == `true`]
myarray[_ >> 'foo']  # myarray contains/has (using >>)
myarray['foo' in _]
myarray[_.contains('foo')]  # method syntax here adulterates _ conventions
myarray[contains(_, 'foo')] # this is superior, but need not be required

# Reduction via _°_
math(_+_)
sum(math)
math(sum)
# Slides?
table.scores(_0+_1)  # No idea yet!

# Dictionaries mean 2 different things?
table({k: v})	# create new dict with k and v from table
table[{k: v}]   # if the value equals k, return v
table[_ == {k: v}]  # Same as previous
table[_ == {k: v, _: 0}]  # if value == k, return v, otherwise 0

// Sidenote (we can do sorts, but use () as these are transformations)
people.last(+_)   # Sort ASC by last name (only getting last names)
people.first(-_)  # Sort DESC by first name (only getting first names)

people(+_.last) 
people(-_.first)

#? How would we retrieve the entire JSON yet only sort part of it?
# The reassignment step (this doesn't call it inplace, however)
json.people = json.people(+_.last)

# Inplace call on sort (but doesn't reassign)
json(_.people := _.people(+_.last))

# We can also mimic this for reassignment (would this even work?)
json |= (_.people := _.people(+_.last))

#: Explore more ways to exploit Walrus := operator in Python
#: Must be done inside of brackets [] or parentheses ()
#: Freestanding walrus usage is permissible (as long as in parens)

d = data()		# Call data table and activate it
d.item == 'call'
d(_.month)
(d.date)
(d.max_duration := d.duration.max())
(d.min_duration := d.duration.min())
(d.total_duration := d.duration.sum())
(d.num_days := d.date[(_.max() - _.min()).days])
-d.total_duration
+d.date

d = data[_.item == 'call']()   # Filter & Activate Query Engine
# SELECT
d.date
d.max_duration = d.duration.max()
d.min_duration = d.duration.min()
d.total_duration = d.duration.sum()
d.num_days = d.date[(_.max() - _.min()).days]
# GROUP BY
d(_.month)
# ORDER BY
-d.total_duration; +d.date

# It's possible to keep track of it all internally
# When the assignment is simply made
# Making all this := unnecessary

# Possibly groupby is simply non-boolean (or non-bool mask)
# Entries into function call on table

d(_.month).duration.max()
d(_.month)[[_.duration.max(), _.duration.min(), _.duration.sum()]]  # Is the double necesary?
d(_.month)[_.duration[max(), min(), sum()]]                         # Fairly simple, some magic
d(_.month)[_.duration[max, min, sum]()]                             # Possibly, but dubious () usage

# PANDAS vs POLARS vs VOLVE
df[["Category", "Price"]]
df.select(["Category", "Price"])
df[[_.Category, _.Price]]

df[df["Quantity"] > 3]
df.filter(pl.col("Quantity") > 3)
df[_.Quantity > 3]

df.groupby("Category").agg({"Quantity": "sum"})
df.group_by("Category").agg([pl.col("Quantity").sum()])
df(_.Category).Quantity.sum()


######################
 SQL WINDOW FUNCTIONS
######################

SELECT duration_seconds,
       SUM(duration_seconds) OVER (ORDER BY start_time) AS running_total
FROM tutorial.dc_bikeshare_q1_2012

t = tutorial.dc_bikeshare_q1_2012()
t.duration_seconds
t.running_total = t.duration_seconds(+t.start_time).sum_over()

SELECT start_terminal,
       duration_seconds,
       SUM(duration_seconds) OVER
         (PARTITION BY start_terminal ORDER BY start_time)
         AS running_total
FROM   tutorial.dc_bikeshare_q1_2012
WHERE  start_time < '2012-01-08'

t = tutorial.dc_bikeshare_q1_2012()
t.start_terminal
t.duration_seconds
t.running_total = t.duration_seconds(+t.start_time).sum_over(t.start_terminal)
t.start_time < '2012-01-08'

# Although partition-by possibly should be the step variable in a slice?

t = tutorial.dc_bikeshare_q1_2012()
t.start_terminal
t.duration_seconds
t.running_total = t.duration_seconds(+t.start_time)[::t.start_terminal].sum()
t.start_time < '2012-01-08'

splits = [100,200,300]
[[0:]+:[100,200]]
[[0:splits]+:splits]
[[:splits]+:splits]
[[0:splits] : [0:splits] + splits]

# PARTITION BY is almost the same a GROUP BY
# So we should unify their syntax wheresoever possible

t(_.start_terminal)(+_.start_time).duration_seconds.sum()

t(groupby|partition)(orderby).attribute.formula()

t(_.start_terminal)(+_.start_time).duration_seconds.sum()
t(+_.start_terminal, +_.start_time)(_.start_terminal).duration_seconds.sum(_)

# I think ordering isn't transformation so much as indexing
# Since +_.field will simply return an array of indices in the proper order
# Which when indexed returns the full array in that order
#? How does this work for multi-sort?

t[(+_.start_terminal, +_.start_time)](_.start_terminal)[:_].duration_seconds.sum()

# How do we specify cumulative without it being a field in sum?
# Possible solution [:_]
# Which means the same as [0:_]
# Or 0 until current index
# So it creates a series of slices
[0:_] === [0:0, 0:1, 0:2, 0:3, 0:4, 0:5, ..., 0:len(_)]

# [:_] cumulative up to (_ loops thru every index) [[0], [0, 1], [0, 1, 2], ...]
# [_:] cumulative until end (_ also loops) [[0, ..., end], [1, ..., end], ..., [end]]
# This nests the entire table in a higher dimension
# Which then gets reduced by the summation

t[+_.start_time](_.start_terminal).duration_seconds[:_].sum()
TABLE  ORDER ASC     GROUP BY      SELECTION  PARTITION SUM

[[[0], [0, 1], [0, 1, 2], ...] === [0:[0:]] === [:[:]] === [:_[:]] === [:_]

t = tutorial.dc_bikeshare_q1_2012	# Assign t from other table
t					# Calls __repr__ to activate script
t.start_terminal			# SELECT
t.duration_seconds
t.running_total = (			# AS
   +t.start_time			# ORDER BY
   t(t.start_terminal)			# GROUP BY
   sum(t.duration_seconds[:_])		# SUM PARTITION
)
t.start_time < '2012-01-08'

# I'm frankly astonished, this is actually shorter than SQL
# And much easier to write and even read to a large extent!

# UNIFIED FUNCTION SYNTAX (from C) IS A STANDARD HERE!
t[+_.start_time](_.start_terminal)[[*_, _.duration_seconds[:_].sum()]]  # Not Ideal


# INDEXING everything EXCEPT
table[~_.field]
del table.field === table = table[~_.field] 

# UNIQUE/DISTINCT FUNCTION?
df.field_name[{}]     # This is more like empty mapping dict, returns nothing!
df.field_name[~_]     # Returns notted values
df.field_name[*_]     # Returns flattened field_name values
df.field_name[**_]    # Returns flattened field_name key-value pairs
df.field_name(*_)
# Option 1: Let _ refers to different values
df.field_name[_!=_]   # Checks each value against all others
df.field_name[_==_]   # Opposite: has duplicates
df.field_name[_>_][0] # Selects the maximum value
df.field_name[_0!=_1]
# Option 2: Let _ refer to the same value each time
df.field_name[_!=_.lower()] # Name has uppercase letters

df[{_.field_name}]

# WAIT I THINK I HAVE IT
# It's simply a groupby, but on _
df.field_name(_)
df(_.field_name).field_name  # technically this should work
df(_.field_name).field_name  # 

# CUMULATIVE REDUCTION
X = [1, 2, 3, 4, 5]
X[:_]
>>[[1],[1,2],[1,2,3],[1,2,3,4],[1,2,3,4,5]]
X[:_](*)     # Rove syntax
X[:_].prod() # Reduction function

X[:_](_*_) ?= X[:_](_**2)
X[:_](_0*=_1)

X[:_].sum()
sum(X[:_], 0)   # SUM AXIS 0
sum(X[:_]@0)    # AXIS OPERATOR (BAD IDEA)
sum(X[:_](0))   # AXIS PARAM (good)
X[:_](0)

# How to do cartesian sums/operations
def grid(g): return sum(2g-1, 0)(0) + sum(2g-1, 1)(0)
def grid(g): return sum(2g-1, 0)[:] + sum(2g-1, 1)[:]



# JMESPATH 
{
  "locations": [
    {"name": "Seattle", "state": "WA"},
    {"name": "New York", "state": "NY"},
    {"name": "Bellevue", "state": "WA"},
    {"name": "Olympia", "state": "WA"}
  ]
}

{"WashingtonCities": "Bellevue, Olympia, Seattle"}

locations[?state == 'WA'].name | sort(@) | {WashingtonCities: join(', ', @)}
(locations[_.state == 'WA'].name)[+_]({'WashingtonCities': ', '.join(_)})
_['locations', _['state'] == 'WA', 'name'][+_]({'WashingtonCities': ', '.join(_)})
_WA_city_search = {'WashingtonCities': ', '.join(_['locations', _['state'] == 'WA', 'name'][+_])}
json(_WA_city_search)

# Alternative with pandas indexing syntax:
table['locations', _['state'] == 'WA']['name'][+_]({'WashingtonCities': ', '.join(_)})

# Tuple-Maxing
table['locations', (_['state'] == 'WA', 'name', sort(_))]({'WashingtonCities': ', '.join(_)})

# 

X = X(Y) === X |= Y
X = X(Y,Z) === X |= (Y,Z)
X = X(*args) === X |= (*args)
X = X(**kwargs)

table |= map === table = table[map]
If anything, |= is a proxy for [=

long_table_name['min'] |= _['secs'] // 60
long_table_name['hrs'] |= _['secs'] // 3600
long_table_name['mls'] |= _['secs'] % 1

# Pipeable Blocks of Code (Plocks)
long_table_name |=
   _['min'] |= _['secs'] // 60
   _['hrs'] |= _['secs'] // 3600
   _['mls'] |= _['secs'] % 1

long_table_name |= (
   _['min'] |= _['secs'] // 60,
   _['hrs'] |= _['secs'] // 3600,
   _['mls'] |= _['secs'] % 1, 
)

plock = (
   _['min'] |= _['secs'] // 60,
   _['hrs'] |= _['secs'] // 3600,
   _['mls'] |= _['secs'] % 1, 
)

plock = _[['min', 'hrs', 'mls']] |= _['secs']([_//60, _//3600, _%1])

plock = (
   _.min |= _.secs // 60,
   _.hrs |= _.secs // 3600,
   _.mls |= _.secs % 1, 
)

# SETS {} for |
# TUPS () for &
year % (400 | !100 & 4) == 0
year % {400 (!100 4)} == 0
y[{_%400==0, (~_%100==0, _%4==0)}]
y[(_%400==0) | ((~_%100==0) & (_%4==0))]
y[((_%400) | ((~_%100)&(_%4)))==0]

year % (400 | (~100 & 4)) == 0   # Not possible right now
# Rove (18)
y%(400|(~100&4))<1
year % (400, 100, 4)(_0|(~_1&_2)) == 0

# Codegolf solution (27)
y[(_%400)|((~_%100)&(_%4))]<1

year[(_%400)|((~_%100)&(_%4))] == 0

# Actually, since % is higher precedence than &|^ we don't need parens
# Additionally, & has higher precedence than | (removing another parens)
# Shortened Codegolf solution (19)
y[_%400|~_%100&_%4]<1

def is_leap_year(y: int):
   return y[_ % 400 | ~_ % 100 & _ % 4] < 1

_leap = (_ % 400) | ((~_ % 100) & (_ % 4))
_leap(year) == 0
year(_leap) == 0
year[_leap] == 0

# WRONG (will not compile as expected)
' '.join(_['street'],  _['city'], ',', _['state'], _['zip_code']) 

# CORRECT (will compile as expected)
''.join(_[['street', 'city', 'state', 'zip_code']] + [' ', ', ', ' ', ''])


# PRECOMPILED PATTERN
import jmespath

data1 = {
    "foo": {
        "bar": "baz"
    }
}
data2 = {
    "foo": {
        "bar": "other"
    }
}

# Compile the expression once
compiled_path = jmespath.compile('foo.bar')

# Use the search method on the compiled object
result1 = compiled_path.search(data1)
result2 = compiled_path.search(data2)

compiled_path = _.foo.bar
compiled_path = _['foo', 'bar']

##########################
####### TERMINOLOGY ######
Volve (name of library)
Plock (pipeable blocks)
Un(s) (underscore(s))
Lo (lowbar/underscore)
Plug (|= operator)
Logex (Junction &|^~) [junks]
Agex (Array Pattern)  [pats]
Jux (Juxtapose >>)

<< Append/Update
>> Remove/Delete

#############################
# _() should be upload method
d = _(dict)

[(p:=_),p+1]
[_, _+1]

# DOES NOT COMPILE (no __rcontains__ method)
_['notes'] in ["N/A", "NA", "None", ""]

# OPTION 1:
# OR EQUALS (means the same as 'in')
_['notes'] |= ["N/A", "NA", "None", ""]
(_['notes'] == "N/A") | (_['notes'] == "NA") | (_['notes'] == "None") | (_['notes'] == "")
# AND EQUALS (where all conditions apply)
_['num'] &= [_%10==0, _>99]
(_['num'] & (_%10==0)) & (_['num'] & (_>99))

# The AND EQUALS feels a bit strange and doesn't need an operator
_['num'][(_%10==0) & (_>99)]

# USE () for &
# USE {} for |
_['num'][(_%10==0, _>99)] === _['num'][(_%10==0) & (_>99)]
_['num'][{_%10==0, _>99}] === _['num'][(_%10==0) | (_>99)]

# OPTION 2: Overload _() to create free tuples
_['notes'] in _("N/A", "NA", "None", "")

# OPTION 3: Define set equality to membership
_['notes'] == {"N/A", "NA", "None", ""}

# OPTION 4: Overload @ to mean membership
_['notes'] @ ("N/A", "NA", "None", "")

# OPTION 5: Overload << (for in) and >> (for contains)
_['notes'] << ("N/A", "NA", "None", "")


### VERDICT
# Option 2 seems to be the most viable and unsurprising approach
# Option 3 may be viable depending on how we interpret sets


##########################
#### PATTERN MATCHING ####

# Capture Group -> reuse in calculation
_[('start', 'end')] == (t := _, _ < t + dt(years=1))

t := _			# Assigns t to the 'start' value
_ < t + dt(years=1)     # checks whether the 'end' value < 'start' + 1 year

# Although this would be much easier to do inplace
_['end'] < _['start'] + dt(years=1)

# The above method is convenient if I'm considering storing it
_year_gap = (t := _, _ < t + dt(years=1))
table[_[('start', 'end')] == _year_gap]

# Or we can simply store the column inplace pattern
_year_gap = _['end'] < _['start'] + dt(years=1)
table[_year_gap]

# We can also use := to match on patterns first
# Filters on dates in 2025+, and no longer than 1 year gap
_[('start', 'end')] == (t := _ > dt('2024-12-31'), _ < t + dt(years=1))

# The 't :=' applies the filter, but assigns the value to t when called
# It does not assign 't' to the value of True or False, as it is not useful



# TIC TAC TOE PATTERN MATCH!
def tictactoe(board: _[3,3]):
   O = 'O'
   X = 'X'
   O_across = [O, O, O]
   X_across = [X, X, X]
   O_down = [[O],[O],[O]]
   X_down = [[X],[X],[X]]
   X_diag = [[X,_,_],[_,X,_],[_,_,X]]
   O_diag = [[O,_,_],[_,O,_],[_,_,O]]

   Os = O_across | O_down | O_diag | O_diag.flip
   Xs = X_across | X_down | X_diag | X_diag.flip

   if board in Os: return 'O'
   if board in Xs: return 'X'
   else:           return '-'

# Use sets {} or groups of ORs
# Main issue is left operand MUST be our dataset
# Whereas in the above code, it can merely be a list of lists

   Os = {O_across, O_down, O_diag, O_diag.flip}
   Xs = {X_across, X_down, X_diag, X_diag.flip}

   if board == Os: return 'O'
   if board == Xs: return 'X'
   else:           return '-'
   

# -- coerce to int
# ++ coerce to non-null?
# ~~ coerce to bool



#################################
########### DONATION ############
#################################

cols = {
    'sprk_foundation': ['Foundation_ID', 'Foundation_Name'],
    'sprk_donate_donation_report': ['DR_ID', 'DR_Code', 'DR_Date'],
    'sprk_users': ['User_Alias_ID', 'User_Employee_ID'],
    'sprk_donation_tag': ['Transaction_ID', 'Field_Name', 'Field_Value'],
    'sprk_foundation_cause': ['Benevity_Cause_ID', 'Cause_ID', 'Cause_Name', 'Cause_Country', 'Cause_Category', 'Cause_Subcategory'],
    'sprk_donate_payment': ['Payment_ID', 'Payment_Status', 'Payment_Status_Update_Date'],
}
tables['sprk_donate_giving_transaction']['Foundation_ID'] == tables['sprk_foundation'][cols['sprk_foundation']]['Foundation_ID']

# Can we match all tables at once with an inner join?
titles = [
   'sprk_donate_giving_transaction',
   'sprk_foundation',
   'sprk_donate_donation_report',
   'sprk_users',
   'sprk_donation_tag',
   'sprk_foundation_cause',
   'sprk_donate_payment'
]
joins = {
    'sprk_foundation': 'Foundation_ID',
    'sprk_donate_donation_report': 'DR_ID',
    'sprk_users': 'User_Alias_ID',
    'sprk_donation_tag': 'Transaction_ID',
    'sprk_foundation_cause': 'Benevity_Cause_ID',
    'sprk_donate_payment': 'Payment_ID',
}

# Literal 1:1 comparison
tables[['sprk_donate_giving_transaction']*6][joins.values()] == tables[titles][cols[titles]][joins[titles]]
# Non-nested broadcasting example
tables['sprk_donate_giving_transaction'][joins.values()] == tables[titles][cols[titles]][joins[titles]]

titles = [
   'sprk_donate_giving_transaction',
   'sprk_foundation',
   'sprk_donate_donation_report',
   'sprk_users',
   'sprk_donation_tag',
   'sprk_foundation_cause',
   'sprk_donate_payment'
]
cols = [
    ['Foundation_ID', 'Foundation_Name'],
    ['DR_ID', 'DR_Code', 'DR_Date'],
    ['User_Alias_ID', 'User_Employee_ID'],
    ['Transaction_ID', 'Field_Name', 'Field_Value'],
    ['Benevity_Cause_ID', 'Cause_ID', 'Cause_Name', 'Cause_Country', 'Cause_Category', 'Cause_Subcategory'],
    ['Payment_ID', 'Payment_Status', 'Payment_Status_Update_Date'],
]
joins = [
    'Foundation_ID',
    'DR_ID',
    'User_Alias_ID',
    'Transaction_ID',
    'Benevity_Cause_ID',
    'Payment_ID',
]

# Simple comparison/join
tables['sprk_donate_giving_transaction'][:][joins] == tables[titles][cols][joins]

# Single Indexing Approach (even cleaner to read)
tables['sprk_donate_giving_transaction', :, joins] == tables[titles, cols, joins]

# Doubts: I don't think the single indexing approach actually works here
# While the `titles` is indeed a higher layer (justifying the dimensional indexing)
# The `cols` and `joins` are on the same layer, so it breaks the logic altogether
# Instead, the join must be singularly exposed off the tables
tables['sprk_donate_giving_transaction', :][joins] == tables[titles, cols][joins]

# Variable storage & unpacking
main = _['sprk_donate_giving_transaction', :, joins]
others = _[titles, cols, joins]
tables[main] == tables[others]

# JOIN TYPES (which side does the -- go?)
tables[main] == --tables[others]

# ++ coerces into number
# ~~ coerces into boolean
# -- coerces nulls into _ (wildcard)??
# --1 == 10 === True?

# Will this retrieve the outcome of a join?
df = tables[main] == tables[others]
tables |= _[main] == _[others]

# Dot methods?
table |= method(*args) === table = table.method(*args)

# That may be too challenging to implement
table |= function(_, *args)

# KEYS vs VALUES?
dict[_:] === dict.keys()   # entries left of colon
dict[:_] === dict.values() # entries right of colon
dict[:,_:]                 # nested keys
dict[:,:_]                 # nested values

# ^^^ This is hard to visually distinguish IMO

# TABULAR INNER JOIN
customers = _({
   'customer_id': [1,2,3,4,5], 
   'first_name': ['John', 'Robert', 'David', 'John', 'Betty'],
})
orders = _({
   'order_id': [1,2,3,4,5],
   'amount': [200,500,300,800,150],
   'customer': [10,3,6,5,8],
})

# Elementwise usage
customers['customer_id'] == orders['customer']
>>> [F, F, F, F, F]

# INNER JOIN
customers('customer_id') == orders('customer')
>>> {
   'customer_id': [3,5],
   'first_name': ['David','Betty'],
   'amount': [500,800],
}

# CARTESIAN EQUALITY
customers['customer_id']() == orders['customer']()
[[F,F,F,F,F],[F,F,F,F,F],[F,T,F,F,F],[F,F,F,F,F],[F,F,F,T,F]]

cartesian = customers['customer_id']() == orders['customer']()
orders[cartesian]['amount']
>>> [500, 800]

# SPRK Tables example with () (great example of using lists)
tables['sprk_donate_giving_transaction', :](joins) == tables[titles, cols](joins)
tables |= _['sprk_donate_giving_transaction', :](joins) == _[titles, cols](joins)

# This indicates that the usage of lists computes the joins elementwise in an & sequence too?
#? Should the `joins` variable be a tuple instead? Or unpacked into the ()
#? But this wouldn't work elementwise alongside the `cols` variable which we desperately need!

#! Curiously, the () syntax mirrors the GROUP BY approach we've devised
# Let's reexplore the durations table
durations |= (
    _['item'] == 'call',
    _('month'),
    _['date'],
    _['max_duration'] := _['duration'].max(),
    _['min_duration'] := _['duration'].min(),
    _['total_duration'] := _['duration'].sum(),
    _['num_days'] := _['date'][(_.max() - _.min()).days],
    -_['total_duration'],
    +_['date'],
)
durations

# Problem: _('month') is being used, which conflicts with the read-in syntax from previously!


# SQL Query with both GROUP BY and JOIN
SELECT a.productid, SUM(amount) AS TotalAmount, b.name
FROM sales a
JOIN products b ON b.Id = a.productid
GROUP BY a.productid, b.name;

s = sales; p = products			# SOURCE TABLES
p('id') == s('product_id')		# INNER JOIN
s('product_id')				# GROUP BY (SALES)
p('name')				# GROUP BY (PRODUCT)
s['product']				# SELECT (SALES)
s['total_amount'] = sum(s['amount'])	# SELECT (agg field)
p['name']				# SELECT (PRODUCT)

s | p    # should print their join

totals = (s | p)(
   s['product'],
   s['total_amount'] = sum(s['amount']),
   p['name'],
   p('id') == s('product_id'),
   s('product_id'),
   p('name'),
)

# SETS are for cartesian? (still unclear how sets are to be used)
X[{0,1}] + Y[{0,1}] 
>>> {X[0]+Y[1], X[0]+Y[0], X[1]+Y[0], X[1]+Y[1]}


# SPRK Tables, but as a for loop (#? Fix later)
for join in joins:
   tables |= tables['sprk_donate_giving_transaction', :](join) == tables[titles, cols](join)

# Multiple Joins on
SELECT
    A.Col1,
    B.Col2
FROM
    A
INNER JOIN B ON A.ColX = B.ColY AND A.ColZ > B.ColW;

# Conversion to Volve
((A('ColX') == B('ColY')) & (A('ColZ') > B('ColW')))[['Col1','Col2']]

#? Does this actually work once `&` is brought in?

# Alternative usage for &= (means total equality)
X &= Y 

# Axis comparison
X(0) == Y(1)    # Axis 0 for X, Axis 1 for Y
X() == Y()	# Does Total Equality
X == Y          # Does elementwise (last axis)
X == Y === X(-1) == Y(-1)


######################
LIBRARY NAME IDEAS
Rove (like the language)
Volve (like evolve, a next step in Python evolution)
Underpy (taken)
Splace (like displace)

TIMEBOXING 
Timefly 
Timewide
Overworld
Timewheel



$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$

Rove_Library_Documentation::

#%%

df_modified = df.with_columns(
    pl.when(pl.col("id") == 2)
    .then(pl.lit(99))
    .otherwise(pl.col("value"))
    .alias("value")
)
-------------------------------

df_modified = df[
    + _['id'] == 2
    + 
]

df_modified = df[
    {_['value']: if _['id'] == 2 then 99 else _['value']}
]

# Top-level value reassignment
df_modified = df({_['value']: {_['id'] == 2: 99}})

# Bottom-level value reassignment
# I like this version the most, because we can handle else well
df_modified = df({_['id'] == 2: {_['value']: 99}})

df_modified = df({_['id'] == 2: {_['value']: 99}, _: {_['value']: _['value']}})


df({
    _['id'] == 2: _['value'] <<= 99, 
    _:            _['value'] <<= _['value'],
})

<<= replace
>>= extend
|=  apply  (or possibly @)

df |= ({
    _['id'] == 2: _['value'] <<= 99, 
    _:            _['value'] <<= _['value'],
})

# Possibly redefinition of pipe/OR
df|entries === df[entries]
df |= entries === df = df[entries]

<<= replace
>>= pipe/apply
@=  attach/append (or reassign @ location)

# Here the @ works like an 'if'
ids[col] = ids[-1 @ col == None]
ids >>= {
   _[col] == None: _[col] <<= -1,
   _:              _[col] <<= _[col],
}

# Reorder to account for col
ids >>= {
   _[col] <<= {
      _[col] == None: -1,
      _:              _[col],
   }
}

# Day dictionary example
days >>= {
   _['day_num'] == 0: _['day'] <<= 'Monday',
   _['day_num'] == 1: _['day'] <<= 'Tuesday',
   _['day_num'] == 2: _['day'] <<= 'Wednesday',
   _['day_num'] == 3: _['day'] <<= 'Thursday',
   _['day_num'] == 4: _['day'] <<= 'Friday',
   _['day_num'] == 5: _['day'] <<= 'Saturday',
   _['day_num'] == 6: _['day'] <<= 'Sunday',
}

days >>= {
   _['day_num'] == [0, 1, 2, 3, 4, 5, 6]: 
       _['day'] <<= ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
}

mapping = {
   0: 'Monday',
   1: 'Tuesday',
   2: 'Wednesday',
   3: 'Thursday',
   4: 'Friday',
   5: 'Saturday',
   6: 'Sunday',
}

days >>= (_['day'] <<= _['day_num'] == mapping)

all(_['day_num']) => 0 & 1 & 2 & 3 & 4 & 5 & 6

# Elementwise equality with a dictionary returns the value matching the key
[0, 2, 5, 3] == mapping
>>> ['Monday', 'Wednesday', 'Saturday', 'Sunday']

# But is this really the method we want to go with? We want to treat this more like a Boolean mask!
# But then this is the exact methodology we want to use!

# We could possibly utilize run this as a function (as a stand-in for equality/match)
days >>= (_['day'] <<= _['day_num'](mapping))

mapping = {
   None: -1,
   _:    _
}
ids >>= (
    _['ID'] <<= _['ID']({None: -1, _: _['ID']})
)

# Direct mapping dictionary?
ids['ID'] <<= _ == {None: -1}

# This seems to have the clearest intent
ids['ID'] <<= {_ == None: -1}

# Possibly functions are inplace?
ids['ID']({_ == None: -1})

ids['ID']({_ == None: _ <<= -1})

ids({_['ID'] == None: _['ID'] <<= -1})

# I like the idea of the function call because these can be variadic
# Which means we can stack/prestore operations in sequence!

ops = [
   {_['ID'] == None: _['ID'] <<= -1}, 
   {_['Notes'] == "": _['Notes'] <<= "N/A"}
]
ids(*ops)

# Since these fields modify the same fields they filter on
# We can simplify the assignment only specifying once
ops = [
   _['ID'] <<= {_ == None: -1},
   _['Notes'] <<= {_ == "": "N/A"},
]
ids(*ops)

# We can go further, as the matching mechanism has a shortcut
# Where underscore equality can omit the equals altogether
ops = [
   _['ID'] <<= {None: -1},
   _['Notes'] <<= {"": "N/A"},
]
ids(*ops)

# Sometimes I wonder: is <<= the best assignment operator here?
# We can also try |= or @=

ops = [_['ID'] |= {None: -1}, _['Notes'] |= {"": "N/A"}]
ids(*ops)  # Maybe functional unpacking is the wrong approach

ids[ops]

# Alternative syntax
ops = [_['ID'] |= {None: 0, not isinstance(_, int): -1}, _['Notes'] |= {"N/A": None, "NA": None, "None": None, "": None}]
ids |= ops

# Nested syntax???
ops = {'ID': {None: 0, not isinstance(_, int): -1}, 'Notes': {"N/A": None, "NA": None, "None": None, "": None}}

ops = {'ID': {None: 0, not isinstance(_, int): -1}, 'Notes': {"N/A": None, "NA": None, "None": None, "": None}}

# Switching Order of Assignment
none_notes = _['Notes'] |= {_['Notes'] in ["N/A", "NA", "None", ""]: None}

# Letting underscore stand-in for current level, otherwise specify
none_notes = _['Notes'] |= {_ in ["N/A", "NA", "None", ""]: None}
non_int_id = _['ID'] |= {~isinstance(_, int) | (_ < 0): None}

# Creating new field 'generation' and populating based on logic
# This is highly inefficient usage of code and not super portable
people |= {
   _['generation'] |= _['birthday'] < 1965: 'Boomer',
   _['generation'] |= _['birthday'] < 1981: 'Gen X',
   _['generation'] |= _['birthday'] < 1997: 'Millennial',
   _['generation'] |= _['birthday'] < 2013: 'Zoomer',
   _['generation'] |= _['birthday'] < 2025: 'Gen Alpha'
}

# Group all the dates/generations into 1 dict for faster filtering
people |= (
   _['generation'] |= _['birthday'] < {1965: 'Boomer', 1981: 'Gen X', 1997: 'Millennial', 2013: 'Zoomer', 2025: 'Gen Alpha'}
)

# Since it only references the 'generation' field once, no need to use underscore
# (needs to be clear in code that the underscore refers to the people df, not the subset)
people['generation'] |= _['birthday'] < {1965: 'Boomer', 1981: 'Gen X', 1997: 'Millennial', 2013: 'Zoomer', 2025: 'Gen Alpha'}

people |= {
   'generation': _['birthday'] < {1965: 'Boomer', 1981: 'Gen X', 1997: 'Millennial', 2013: 'Zoomer', 2025: 'Gen Alpha'},
   'address': ' '.join(_['street'],  _['city'], ',', _['state'], _['zip_code']),
   'age': dt.today().year - int(_['birthday'].split("-")[0]) + (dt.strptime(_['birthday'], "%Y-%m-%d").strftime("%m-%d") < dt.today().strftime("%m-%d")),
   'id': {~isinstance(_['id'], int) | (_['id'] <= 0): None},
   'notes': {_['notes'] in ["N/A", "NA", "None", ""]: None, _: _['notes'][:500]},
   'email': (_['first'] + "." + _['last'] + '@company.com').lower()
}



# Using people dictionary to calculate ages
people['age'] |= [
   today.year - int(_['birthday'].split("-")[0]) + (month_portion < current_day)
]

# Swoop

ids[_['ID'][{None: -1}], _['Notes'][{"": "N/A"}]] 

dates['day_num'] == [0, 5, 3, 2, 4, 6, 1]

mapping = {
   0: 'Monday',
   1: 'Tuesday',
   2: 'Wednesday',
   3: 'Thursday',
   4: 'Friday',
   5: 'Saturday',
   6: 'Sunday',
}

mapping[dates]
>>> ['Monday', 'Saturday', 'Thursday', 'Wednesday', 'Friday', 'Sunday', 'Tuesday']


days |= (_['day'] |= mapping[_['day_num']])

# Pseudo Operator Options
|-
++
-- 
** (actual operator)
-+
+-
~~ (unary)
<-
>- 


days @= [
   _['address'] |= ' '.join(_['street'],  _['city'], ',', _['state'], _['zip_code'])
   _/'address' |= ' '.join(_/'street',  _/'city', ',', _/'state', _/'zip_code')
   _|'address' |= ' '.join(_|'street',  _|'city', ',', _|'state', _|'zip_code')
]

def address_from_dict(d):
   ' '.join(d['street'],  d['city'], ',', d['state'], d['zip_code'])

people |= {
   'address': address_from_dict(_),
   
}

|= is different for _ objects vs for dataframes

people |= [
   _['address'] |= ' '.join(_['street'],  _['city'], ',', _['state'], _['zip_code'])
]

# The | is used as the pipe operator (like Linux)


   



# Now how would we automate this!?
def equal_with_nulls(df1, df2):
    return df1.select([
        ((df1[col].eq(df2[col])) | ((df1[col].is_null()) & (df2[col].is_null()))).alias(col)
        for col in df1.columns
    ])

def equal_with_nulls(df1, df2):
    return df1[
        (df1[col] == df2[col]) | ((df1[col] == None) & (df2[col] == None))
        for col in df1.columns
    ]

def equal_with_nulls(df1, df2):
    return df1[
        (df1[_] == df2[_]) | ((df1[_] == None) & (df2[_] == None))
    ]

_ is assumed to be `for col in df1.columns`
_ is often iterating over the first value, so it's actu ally rows, no?
so we may need separate syntax to indicate it's columns
so we can indicate this at the start of a slice!!

df1[_ in df1.columns: (df1[_] == df2[_]) | ((df1[_] == None) & (df2[_] == None))] 

# Example of a logex being put to work!
(df1[_] & df2[_]) == None
(df1 & df2)[_] == None

# In our example--
df1[_ in df1.columns: (df1[_] == df2[_]) | ((df1[_] & df2[_]) == None)] 

# Simplified logex example
df1[_ in df1.columns: (df1[_] == df2[_]) | ((df1 & df2)[_] == None)] 


## Special regex support using _/ prefix
regex = _/'[a-z0-9\.+-_]+@[a-z0-9-_]+\.[a-z]{2,}'

regex = _/

# Building regex in sequence based on underscore
_/'#' = _/'[0-9]'
parens = _/'`(###`) ###-####'
dashes = _/'###-###-####'
number = _/'#{10}'

def validate_phone(s: str):
   return s in [parens, dashes, number]


# ++ and -- pseudo operators can work on the objects themselves
# We can possibly use this to designate table relations?

-- one-to-one
-+ one-to-many
+- many-to-one
++ many-to-many

df1['Transaction_ID'] -+ df2['Transaction_ID']

# Vacuum operator using <- 
df['cell'] <- df['cell2']

# Use -- for SQL like comment injection (bad idea, strings cannot be negated)

# use |= for bind/unification operator
food['meal1', 'calories'] |= sum(menu['meal1', :, 'calories'])

# This formula binds the calories of 'meal1' to the sum of that meal's ingredients' calories in the menu
# If the menu changes for whatever reason, this would affect the food call here
# This is lazily evaluated, therefore only when it is called would it need to be calculated
# In this sense, the binding treats the `food` get_item more like a function call
# In pseudocode, it is as if we wrote the following:

def food(['meal1', 'calories']):
   return sum(menu['meal1', :, 'calories'])




# Alternative Mapping Syntax By Cheating Slices:
df[_: _+10]


################################################
Science-Based Emissions
Using 2019 As Our Baseline
2025 & 2035 (2 Goals)
3 Simple Sets & Functionality
Reduce Emissions by 50% by 2031
Reduce Scope 1 & 2 by 67% by 2035
Record and Upload (salesforce AEI)

AEI is only Calendar (not fiscal right now)
Custom Target Setting
Annual Emissions Inventory 2019
Add Dummy Data to the end of 2018
Take Calendar Year 2019 into fiscal year 2019
We are moving entirely to Fiscal Year
Doublecheck goals percentages makes sense


cutoff = _ < {XXXX: ''}
_['birthday'].year[cutoff]
_['birthday'](r'^(\d{4}).+')[cutoff]
_['birthday'](r'^(\d{4}).+') < cutoff_dates
_['birthday'](r'^(\d{4}).+') < cutoff_dates

SELECT orders.order_id, customers.customer_name
FROM orders
JOIN customers ON orders.customer_id = customers.customer_id
WHERE customers.city = 'New York';

(orders['order_id'], customers['customer_id']) |-

(  orders['customer_id'] -- customers['customer_id'] |
   customers['city'] == 'New York'
)

# This is valid, so |- can be a line-item unary operator
(+ 1 
|- 2)

# >- |- 
SELECT COUNT(CustomerID), Country
FROM Customers
GROUP BY Country
ORDER BY COUNT(CustomerID) DESC;

(  Customers
   >- _['Country']
   |- 

Customers
|- _['Country']
<< _['CustomerID']

LEFT JOIN  +-
RIGHT JOIN -+
INNER JOIN --
OUTER JOIN ++

|- GROUP BY
>> ORDER BY (ASC)
<< ORDER BY (DESC)


SELECT 
    c.customer_id,
    c.customer_name,
    o.order_date,
    SUM(oi.quantity * oi.unit_price) AS total_order_value,
    COUNT(DISTINCT oi.product_id) AS product_count
FROM customers AS c
INNER JOIN orders AS o
    ON c.customer_id = o.customer_id
LEFT OUTER JOIN order_items AS oi
    ON o.order_id = oi.order_id
WHERE 
    o.order_date >= '2024-01-01'
    AND c.status = 'Active'
    AND o.order_id IN (
        SELECT order_id
        FROM payments
        WHERE payment_status = 'Completed'
    )
GROUP BY 
    c.customer_id, c.customer_name, o.order_date
ORDER BY 
    total_order_value DESC,
    o.order_date ASC;


c = customer_id; o = orders

# Appropriate place for walrus operator here
(c := customers) -- (o := order) ++ (oi := order_items)

(c -- o ++ oi
 |= c['customer_id'] == o['customer_id']
 |= o['order_id'] == oi['order_id']
 |= 
)

c -- o ++ oi
_______________________________________
|= c['customer_id'] == o['customer_id']
|= o['order_id'] == oi['order_id']
|= 

(c := customers) -- (o := order) ++ (oi := order_items) |= (
    c['customer_id'] == o['customer_id'],
    o['order_id'] == oi['order_id'],
    o['order_date'] >= '2024-01-01',
    c['status'] == 'Active',
    o['order_id'] in payments[_['payment_status'] == 'Completed']['order_id']
)[
    c['customer_id'],
    c['customer_name'],
    o['order_date'],
    oi['total_order_value'] := sum(oi['quantity'] * oi['unit_price']),
    oi['product_count'] := len({*oi['product_id']})
]
|- c['customer_id'], c['customer_name'], o['order_date']
>> (-oi['total_order_value'], +o['order_date'])

# Ordering ASC (+) and DESC (-) with sign

# GROUP BY does not care about ordering
GROUP BY col1, col2 === GROUP BY col2, col1
# Therefore, it should use a set {} mechanism

table[{'customer_id', 'customer_name', 'order_date'}]
table({'customer_id', 'customer_name', 'order_date'})

# ORDER BY does care about ordering
# And it cares about ascending/descending
# Which is captured by +/- prefixes
# So it must be a list or tuple (preferably tuple)
# 

table[
   [select1, select2, select3, ...],
   {groupby1, groupby2, ...},
   (+orderby1, -orderby2)
]

# Possibly use commas instead of & operators?
merged = _(
   orders[_['order_date'] >= '2024-01-01', _['order_id'] in completed_orders],
   customers[_['status'] == 'Active'],
   _['customer_id']
)

merged = (
   orders[_['order_date'] >= '2024-01-01', _['order_id'] in completed_orders]
   ----------------------------------
   customers[_['status'] == 'Active']
)


merged = (
   orders[_['order_date'] >= '2024-01-01', _['order_id'] in completed_orders],
   customers[_['status'] == 'Active'],
   customers['customer_id'] == orders['customer_id']
)

# What is meant by a join
& inner join (has both)
| outer join (has either)

# JOINS
(customers['customer_id'] >> orders['customer_id'])
(customers['customer_id'] << orders['customer_id'])
(customers['customer_id'] == orders['customer_id'])
(customers['customer_id'] != orders['customer_id'])

(customers['customer_id'] -* orders['customer_id'])
(customers['customer_id'] *- orders['customer_id'])
(customers['customer_id'] -- orders['customer_id'])
(customers['customer_id'] ** orders['customer_id'])

(customers['customer_id'] <- orders['customer_id'])
(customers['customer_id'] << orders['customer_id'])
(customers['customer_id'] == orders['customer_id'])
(customers['customer_id'] != orders['customer_id'])

Maybe a prefix of unpacking * before equality means optionally null?

(customers['customer_id'] == orders['customer_id'])
(customers['customer_id'] == *orders['customer_id'])
(*customers['customer_id'] == orders['customer_id'])
(*customers['customer_id'] == *orders['customer_id'])

(customers['customer_id'] == orders['customer_id'])
(customers['customer_id'] == +orders['customer_id'])
(+customers['customer_id'] == orders['customer_id'])
(+customers['customer_id'] == +orders['customer_id'])

(customers['customer_id'] == orders['customer_id'])
(customers['customer_id'] == ~orders['customer_id'])
(~customers['customer_id'] == orders['customer_id'])
(~customers['customer_id'] == ~orders['customer_id'])

# Not all joins are equality, some are inequality!
# All we care about is the nullability really
SELECT c2.id, c2.city_name, c1.id, c1.city_name
FROM city c1
INNER JOIN city c2 ON c1.id <> c2.id

# Replicating the above

c1, c2 := city, city
c1[
   c1['id'] == c2['id']]

   c2['id'],
   c2['city_name'],
   c1['id', '

# Can we benefit from null value filtering 
customers['cost'] >= +orders['cost']





join = (c := customers) -- (o := order) ++ (oi := order_items)

join
    c['customer_id'] == o['customer_id'],
    o['order_id'] == oi['order_id'],
    o['order_date'] >= '2024-01-01',
    c['status'] == 'Active',
    o['order_id'] in payments[_['payment_status'] == 'Completed']['order_id']
)[
    c['customer_id'],
    c['customer_name'],
    o['order_date'],
    oi['total_order_value'] := sum(oi['quantity'] * oi['unit_price']),
    oi['product_count'] := len({*oi['product_id']})
]

|- could be the 'print' operator?

SELECT 
    c.customer_id,
    c.customer_name,
    o.order_date,
    SUM(oi.quantity * oi.unit_price) AS total_order_value,
    COUNT(DISTINCT oi.product_id) AS product_count
FROM customers AS c
INNER JOIN orders AS o
    ON c.customer_id = o.customer_id
LEFT OUTER JOIN order_items AS oi
    ON o.order_id = oi.order_id
WHERE 
    o.order_date >= '2024-01-01'
    AND c.status = 'Active'
    AND o.order_id IN (
        SELECT order_id
        FROM payments
        WHERE payment_status = 'Completed'
    )
GROUP BY 
    c.customer_id, c.customer_name, o.order_date
ORDER BY 
    total_order_value DESC,
    o.order_date ASC;


#%% TRIPLE UNDERSCORE FOR MULTILINE ACTIVATION

# Must be in this order!
table[filter][selection]

c, o, oi = customers, order, order_items

c << o << oi
c >> o >> oi

<- in
>- has

-- Creates DISTINCT?

# Load up tables into wump
_(c, o, oi)[
    c['customer_id'] == o['customer_id'],   # Join c&o 
    o['order_id'] == oi['order_id'],        # Join Condition
    o['order_date'] >= '2024-01-01',
    c['status'] == 'Active',
    o['order_id'] in payments[_['payment_status'] == 'Completed']['order_id']
    

# Maybe no load ups are necessary?
# Perhaps the comparison on the join itself it enough to reference


c = customers
o = orders
oi = order_items
_[
    c['customer_id'] == o['customer_id'],   # Join c&o 
    o['order_id'] == oi['order_id'],        # Join Condition
    o['order_date'] >= '2024-01-01',
    c['status'] == 'Active',
    o['order_id'] in payments[_['payment_status'] == 'Completed']['order_id'],
    {c['customer_id'], c['customer_name'], o['order_date']},
    (-_['total_order_value'], o['order_date']),
][
    c['customer_id'],
    c['customer_name'],
    o['order_date'],
    _['total_order_value'] := SUM(oi['quantity'] * oi['unit_price']),
    _['product_count'] := len(--oi['product_id'])
]

c >> o >> oi |= [
    c['customer_id'],
    c['customer_name'],
    o['order_date'],
    _['total_order_value'] := SUM(oi['quantity'] * oi['unit_price']),
    _['product_count'] := len(--oi['product_id']),
    #--------------------------------------------
    c['customer_id'] == o['customer_id'],   # Join c&o 
    o['order_id'] == oi['order_id'],        # Join Condition
    o['order_date'] >= '2024-01-01',
    c['status'] == 'Active',
    o['order_id'] in payments[_['payment_status'] == 'Completed']['order_id'],
    {c['customer_id'], c['customer_name'], o['order_date']},
    (-_['total_order_value'], o['order_date']),
]

c >> o >> oi |= [*selection, *filters, groupby, orderby]
c @ o @ oi

(c | o | oi)[
   [ c['customer_id'],
     c['customer_name'],
     o['order_date'],
     _['total_order_value'] := SUM(oi['quantity'] * oi['unit_price']),
     _['product_count'] := len(--oi['product_id'])
   ],
   [ c['customer_id'] == o['customer_id'],   # Join c&o 
     o['order_id'] == oi['order_id'],        # Join Condition
     o['order_date'] >= '2024-01-01',
     c['status'] == 'Active',
     o['order_id'] in payments[_['payment_status'] == 'Completed']['order_id'],
     {c['customer_id'], c['customer_name'], o['order_date']},
     (-_['total_order_value'], o['order_date'])
   ]
]

# Again, I still feel there is no need to specify the tables we draw from

c = customers
o = orders
oi = order_items
_[
    c['customer_id'] == o['customer_id'],   # Join c&o 
    o['order_id'] == oi['order_id'],        # Join Condition
    o['order_date'] >= '2024-01-01',
    c['status'] == 'Active',
    o['order_id'] in payments[_['payment_status'] == 'Completed']['order_id'],
    {c['customer_id'], c['customer_name'], o['order_date']},
    (-_['total_order_value'], o['order_date']),
    \
     c['customer_id'],
     c['customer_name'],
     o['order_date'],
     _['total_order_value'] := SUM(oi['quantity'] * oi['unit_price']),
     _['product_count'] := len(--oi['product_id'])
]

# This is valid Python, so I kinda like this syntax potentially
(1,
 \
 2)

# Let's rewrite this in the order SQL intended

_(
    c['customer_id'],
    c['customer_name'],
    o['order_date'],
    _['total_order_value'] := SUM(oi['quantity'] * oi['unit_price']),
    _['product_count'] := len(--oi['product_id']),
    \
     c['customer_id'] == o['customer_id'],   # Join c&o 
     o['order_id'] == oi['order_id'],        # Join Condition
     o['order_date'] >= '2024-01-01',
     c['status'] == 'Active',
     o['order_id'] in payments[_['payment_status'] == 'Completed']['order_id'],
     \
      {c['customer_id'], c['customer_name'], o['order_date']},
      (-_['total_order_value'], +o['order_date']),
)

customers[+_['customer_id']]	# Sort by customer_id ASC
customers[-_['customer_id']]	# Sort by customer_id ASC

customers[--_['customer_id']]	# Sort by customer_id ASC

# POSSIBLY DOUBLE OPERATORS FOR SORTING
-- DESCENDING
++ ASCENDING

customers(++_['customer_id'])
customers(--_['customer_id'])

++customers['customer_id']
--customers['customer_id']

_(
    c['customer_id'],
    c['customer_name'],
    o['order_date'],
    _['total_order_value'] := SUM(oi['quantity'] * oi['unit_price']),
    _['product_count'] := len(--oi['product_id']),
    \
     c['customer_id'] == o['customer_id'],   # Join c&o 
     o['order_id'] == oi['order_id'],        # Join Condition
     o['order_date'] >= '2024-01-01',
     c['status'] == 'Active',
     o['order_id'] in payments[_['payment_status'] == 'Completed']['order_id'],
     \
      {c['customer_id'], c['customer_name'], o['order_date']},
      -_['total_order_value'], 
      +o['order_date']
)

_(
    c.customer_id,
    c.customer_name,
    o.order_date,
    _.total_order_value := sum(oi.quantity * oi.unit_price),
    _.product_count := len(uniq(oi.product_id)),
    \
     c.customer_id == o.customer_id,   # Join c&o 
     o.order_id == oi.order_id,        # Join Condition
     o.order_date >= '2024-01-01',
     c.status == 'Active',
     o.order_id in payments[_.payment_status == 'Completed'].order_id,
     \
      {c.customer_id, c.customer_name, o.order_date},
      -_.total_order_value, 
      +o.order_date
)

_(
    c.customer_id,
    c.customer_name,
    o.order_date,
    _.total_order_value := sum(oi.quantity * oi.unit_price),
    _.product_count := len(uniq(oi.product_id)),
    \
     c.customer_id == o.customer_id,   # Join c&o 
     o.order_id == oi.order_id,        # Join Condition
     o.order_date >= '2024-01-01',
     c.status == 'Active',
     o.order_id in payments[_.payment_status == 'Completed'].order_id,
     \
      *c.customer_id, 
      *c.customer_name, 
      *o.order_date,
      -_.total_order_value, 
      +o.order_date
)

# The only way the * gets hacked properly is thru the following--
Unpacks a single object, which is different from the original object
Which has a flag to indicate the groupby nature of the result

# Possibly singular sets could also indicate the groupby condition!

c = customers
o = orders
oi = order_items
_(
    c.customer_id,
    c.customer_name,
    o.order_date,
    _.total_order_value := sum(oi.quantity * oi.unit_price),
    _.product_count := len(uniq(oi.product_id)),
    \
    c.customer_id == o.customer_id,   # Join c&o 
    o.order_id == oi.order_id,        # Join Condition
    o.order_date >= '2024-01-01',
    c.status == 'Active',
    o.order_id in payments[_.payment_status == 'Completed'].order_id,
    \
    {c.customer_id, 
     c.customer_name, 
     o.order_date},
    -_.total_order_value, 
    +o.order_date
)

customers[+_['id']]	 # Sort ID ASC
customers[-_['id']]	 # Sort ID DESC
customers[{_['id']}]	 # Sort ID DESC

# PANDAS
result = df.groupby('Product_Category')['Sales'].sum()
# VOLVE
result = df[{'Product_Category'}, 'Sales'](_+_)
result = df('Product_Category')['Sales'].sum()

# PANDAS AGGREGATE EXAMPLE
data[data['item'] == 'call'].groupby('month').agg(
   max_duration=pd.NamedAgg(column='duration', aggfunc=max),
   min_duration=pd.NamedAgg(column='duration', aggfunc=min),
   total_duration=pd.NamedAgg(column='duration', aggfunc=sum),
   num_days=pd.NamedAgg(column='date', aggfunc=lambda x: (max(x) - min(x)).days)
)

# REDUCED SYNTAX EQUIVALENT
data[
   _.item == 'call',
   {_.month},
   _.max_duration := _.duration.max(),
   _.min_duration := _.duration.min(),
   _.total_duration := _.duration.sum(),
   _.num_days := _.date[(_.max() - _.min()).days]
]

data[
   _.item == 'call',
   {_.month},
   _.max_duration := max(_.duration)
   _.min_duration := min(_.duration)
   _.total_duration := sum(_.duration)
   _.num_days := _.date[(max(_) - min(_)).days]
]

data[
   _['item'] == 'call',
   {_['month']},
   _['max_duration'] := max(_['duration'])
   _['min_duration'] := min(_['duration'])
   _['total_duration'] := sum(_['duration'])
   _['num_days'] := _['date'][(max(_) - min(_)).days]
]

filter = _.item = 'call'
groupby = {_.month}
aggregates = (
   _.max_duration := max(_.duration),
   _.min_duration := min(_.duration),
   _.total_duration := sum(_.duration),
   _.num_days := _.date[(max(_) - min(_)).days],
)

query = [filter, groupy, aggregates]

data[filter, groupby, *aggregates]
data[*query]


d = data
_[
   d.item == 'call',
   {d.month},
   d.max_duration := max(d.duration),
   d.min_duration := min(d.duration),
   d.total_duration := sum(d.duration),
   d.num_days := d.date[(max(_) - min(_)).days]
]

# Could you potentially store up the values?
d = data           # create copy of data called `d`
#--------
d.item == 'call'
*d.month
d.max_duration := max(d.duration)
d.min_duration := min(d.duration)
d.total_duration := sum(d.duration)
d.num_days := d.date[(max(_) - min(_)).days]
+d.num_days
__


# Could we also do that for this?
c = customers
o = orders
oi = order_items
#-----------------
c.customer_id
c.customer_name
o.order_date
_.total_order_value = sum(oi.quantity * oi.unit_price)
_.product_count = len(uniq(oi.product_id))
c.customer_id == o.customer_id   # Join c&o 
o.order_id == oi.order_id        # Join Condition
o.order_date >= '2024-01-01'
c.status == 'Active'
o.order_id << payments[_.payment_status == 'Completed'].order_id
c.customer_id()
c.customer_name()
o.order_date()
-_.total_order_value
+o.order_date

# Possibly usage of ~
~c.customer_id
~c.customer_name
~o.order_date

_.c.customer_id
_.c.customer_name
_.o.order_date

c._.customer_id
c._.customer_name
o._.order_date

###########################
# Now With Strings Instead
c = customers
o = orders
oi = order_items
#-----------------
c['customer_id']
c['customer_name']
o['order_date']
_['total_order_value'] = sum(oi['quantity'] * oi['unit_price'])
_['product_count'] = len(uniq(oi['product_id']))
c['customer_id'] == o['customer_id']   # Join c&o 
o['order_id'] == oi['order_id']        # Join Condition
o['order_date'] >= '2024-01-01'
c['status'] == 'Active'
o['order_id'] << payments[_['payment_status'] == 'Completed']['order_id']
c['customer_id']()
c['customer_name']() 
o['order_date']()
-_['total_order_value']
+o['order_date']

#_
__(c:=customers, o:=orders, oi:=order_items)
__(
    c['customer_id'] == o['customer_id'],   #JOIN c&o 
    o['order_id'] == oi['order_id'],        #JOIN Condition
    o['order_date'] >= '2024-01-01',
    c['status'] == 'Active',
    o['order_id'] |= payments[{'payment_status': 'Completed'}]['order_id'],
    {c['customer_id'], c['customer_name'], o['order_date']}, #GROUPBY
    c['customer_id'],
    c['customer_name'],
    o['order_date'],
    _['total_order_value'] := sum(oi['quantity'] * oi['unit_price']),
    _['product_count'] := len(uniq(oi['product_id'])),
    -_['total_order_value'],
    +o['order_date'],
)

#_
c = customers
o = orders
oi = order_items
__(
    c['customer_id'] == o['customer_id'],   #JOIN c&o 
    o['order_id'] == oi['order_id'],        #JOIN Condition
    o['order_date'] >= '2024-01-01',
    c['status'] == 'Active',
    o['order_id'] |= payments[{'payment_status': 'Completed'}]['order_id'],
    {   #GROUPBY
        c['customer_id'], 
        c['customer_name'], 
        o['order_date'] 
    },
    {   #TRANSFORMATION
        'customer_id': c['customer_id'],
        'customer_name': c['customer_name'],
        'order_date': o['order_date'],
        'total_order_value': sum(oi['quantity'] * oi['unit_price']),
        'product_count': len(uniq(oi['product_id']))
    }
    (
        -_['total_order_value'],
        +o['order_date'],
    )
)

#_ Sort could be a function, which automatically does ASCENDING
#_ Which means + can be reused (for clarity) and - can do DESCENDING
sort(-_['total_order_value'], +o['order_date'])

#_ 3 DICTIONARIES PROBLEM
# 1: Use dicts to match patterns
# 2: Use dicts as if-then syntax
# 3: Use dicts as final transformation outputs




# POLARS EQUIVALENT (743 chars)
completed_orders = payments.filter(pl.col("payment_status") == "Completed").select("order_id")
orders_filtered = orders.filter(
    (pl.col("order_date") >= pl.lit("2024-01-01")) &
    (pl.col("order_id").is_in(completed_orders["order_id"]))
)
cust_orders = customers.filter(pl.col("status") == "Active").join(
    orders_filtered, on="customer_id", how="inner"
)
merged = cust_orders.join(order_items, on="order_id", how="left")
result = (
    merged.group_by(["customer_id", "customer_name", "order_date"])
    .agg([
        (pl.col("quantity") * pl.col("unit_price")).sum().alias("total_order_value"),
        pl.col("product_id").n_unique().alias("product_count")
    ])
    .sort(by=["total_order_value", "order_date"], descending=[True, False])
)
output = result

# PANDAS EQUIVALENT (813 chars)
completed_orders = payments.loc[payments['payment_status'] == 'Completed', 'order_id']
orders_filtered = orders[
    (orders['order_date'] >= '2024-01-01') &
    (orders['order_id'].isin(completed_orders))
]
cust_orders = pd.merge(
    customers[customers['status'] == 'Active'],
    orders_filtered,
    on='customer_id',
    how='inner'
)
merged = pd.merge(
    cust_orders,
    order_items,
    on='order_id',
    how='left'
)
result = (
    merged.groupby(['customer_id', 'customer_name', 'order_date'])
    .agg(
        total_order_value=pd.NamedAgg(column='quantity', aggfunc=lambda x: (x * merged.loc[x.index, 'unit_price']).sum()),
        product_count=pd.NamedAgg(column='product_id', aggfunc=lambda x: x.nunique())
    )
    .reset_index()
    .sort_values(['total_order_value', 'order_date'], ascending=[False, True])
)
result

# VOLVE SOLUTION (428)
c = customers
o = orders
oi = order_items
c.customer_id
c.customer_name
o.order_date
_.total_order_value = sum(oi.quantity * oi.unit_price)
_.product_count = len(uniq(oi.product_id))
c.customer_id == o.customer_id
o.order_id == oi.order_id
o.order_date >= '2024-01-01'
c.status == 'Active'
o.order_id << payments[_.payment_status == 'Completed'].order_id
c().customer_id
c().customer_name
o().order_date 
-(_.total_order_value)
+(o.order_date)
__


# And for this?
d = data
d.item == 'call'
d.month()
d.date
d.max_duration = d.duration.max()
d.min_duration = d.duration.min()
d.total_duration = d.duration.sum()
d.num_days = d.date[(_.max() - _.min()).days]
-d.total_duration
+d.date
print(d)

# Alternatively as strings:
d = data
d['item'] == 'call'
d['month']()
d['date']
d['max_duration'] = d['duration'].max()
d['min_duration'] = d['duration'].min()
d['total_duration'] = d['duration'] .sum()
d['num_days'] = d['date'][(_.max() - _.min()).days]
-d['total_duration']
+d['date']
print(d)

# And for this
j.role == 'Employee'
j.dept << ['IT', 'HR']
j.hire_date < '2025-01-01'
-j.salary
+j.id

# ALL COLUMNS FROM A TABLE
table_alias.*	(typical SQL syntax)
table_alias[:]	(this makes the most sense in Python)
table_alias._   (this is clean amongst method syntax)

SELECT table1.*, table2.column1, table2.column2
FROM table1
JOIN table2 ON table1.id = table2.id;

t1 = table1
t2 = table2
t1._
t2.col1
t2.col2
t1.id == +t2.id

# This means that theoretically:
t1._ === t1


# The selection hinges on the result NOT being boolean (or boolean masks)
# There should be a way to force booleans

~ FALSE
~~ TRUE
+ NULL
~+ NOT NULL


# [c + 3, (c := 5)] This is valid, it stores c as a reference


//////////////
FULL OUTER JOIN EXCLUSIVE

SELECT 
FROM A
FULL OUTER JOIN B
ON A.key = B.key
WHERE A.key is NULL OR B.key is NULL

# Perhaps the + is the shortcut for "is null" check!
# Which then makes ~+ the "is not null" as well (pseudo-operator)

+A['key'] == +B['key']	#Join condition (allows for nulls)
+A['key'] | +B['key']   #Filter for either A or B nulls

# Reorder arguments
(+A == +B)['key']	#Join condition (allows for nulls)
(+A | +B)['key']         #Filter for either A or B nulls

((+A == +B) & (+A | +B))['key'] 


###
array = _(*items)
dict = _({**json})

_/[1, 2, 3]	
_/{'a': 1}
_/r'(\d+)'

_[1, 2, 3]	
_@{'a': 1}
_@r'(\d+)'

# HOLD ON!
# Ordered dictionaries which abuse slices for key-value pairs?
_[1: 1, _ % 2 == 0: _/2, _: 3*_ + 1]
_({1: 1, _ % 2 == 0: _/2, _: 3*_ + 1})

# In general, this seems like a terrible idea
# We want to distinguish between the concepts of a dict and an array!

array |= {1: 1, _ % 2 == 0: _/2, _: 3*_ + 1}

x = _(x)  # Populates object with element x (isolate)
l = _()   # Empty object (not necessarily tuple)
while x>1:
   l <<= x
   x |= {_%2 == 0: _/2, _: 3*_+1}
l << 1

(l := [x]) <<= x

# Rove solution
x>1::x.={~_%2:_/2,_:3*_+1};l<<=x;;l

i=0;n=input()
while~-n:n=(n//2,n*3+1)[n%2];i+=1
i

n=input()
len(_[n::n:=(n//2,n*3+1)[n%2]])


# Codegolf Solution
x=_(x);l=_();while x:(

while array != [0] * len(array):
    

///////////////////////////
DICT ELEMENTWISE KEYS!

keys = _['a', 'b', 'c']
vals = _[1, 2, 3]

dct = _({keys: vals})

dct['a']
>>> 1
dct['b']
>>> 2
dct['c']
>>> 3

# Theoretically, but you have to load it into the object!
{_['a', 'b', 'c']: _[1, 2, 3]} == {'a': 1, 'b': 2, 'c': 3}
>>> True

# MATCH ALL PATTERN
_[1, 3] >= {1: 'a', 2: 'b', 3: 'c'}
>>> [['a'], ['a', 'b', 'c']]

# MATCH FIRST PATTERN
(_[1, 3] >= {1: 'a', 2: 'b', 3: 'c'})[:, 0] # Brute Force Method
>>> ['a', 'a']


people |= (
   _['generation'] |= _['birthday'] < {1965: 'Boomer', 1981: 'Gen X', 1997: 'Millennial', 2013: 'Zoomer', 2025: 'Gen Alpha'}
)

# PROBLEM: Does not grab 1st entry
# There needs to be a way to specify if-elif-else chains VS if-if-else chains
# Elif chains are THE MOST COMMON, so arguably they should be the default
# BUT I'm unsure, since 
birthdays = _[1944, 1974, 1983, 2001, 2017]
generations = {1965: 'Boomer', 1981: 'Gen X', 1997: 'Millennial', 2013: 'Zoomer', 2025: 'Gen Alpha'}
birthdays < generations
>>> _[['Boomer'], ['Boomer', 'Gen X'], ['Boomer', 'Gen X', 'Millennial'], ['Boomer', 'Gen X', 'Millennial', 'Zoomer']]

# GETS FIRST MATCH! (ELIF)
birthdays < generations

# GETS ALL (IF) {EACH}
birthdays[:] < generations

# BRUTE FORCE GRAB 1ST OF EACH
(birthdays < generations)[:, 0]

# SYNTACTIC CONVENIENCE
birthdays[:] <= generations 

# Returns NULL where match fails
+birthdays[:] <= generations


///////////////////////////////////////////////////////////
IDEA: USE THE UNPACK OPERATOR FOR ELEMENTWISE CONSIDERATION

_[1, 3] >= {0: '', 1: 'a', 2: 'b', 4: 'd'}
>>> ['a', 'd']

_[1, 3][:] >= {0: '', 1: 'a', 2: 'b', 4: 'd'}
>>> [['a', 'b', 'd'], ['d']]

_[1, 3][] >= {0: '', 1: 'a', 2: 'b', 4: 'd'}
>>> [['a', 'b', 'd'], ['d']]

@= match operator? Or just straight up ==

# PATTERN MATCHING (AGEX)
[_, _ in ['A', 'B'], re.match(]

df['


# PSUEDO-OPERATORS
~~ BOOL COERCION
++ NULL COERCION 
-- NUMBER COERCION


--_['123']

/////////////////////////////////
REVERSAL, TRANSPOSE, & EXTENSION

X = {'A': [1,2,3], 'B': [4,5,6], 'C': [7,8,9]}

# UPDATE/APPEND SYNTAX (<<)
X << {'D': [0,0,0]}
{'A': [1,2,3], 
 'B': [4,5,6], 
 'C': [7,8,9], 
 'D': [0,0,0]}

# 
X << {'A': [0], 'B': [0], 'C': [0]}
{'A': [1,2,3,0], 
 'B': [4,5,6,0], 
 'C': [7,8,9,0]}

X << {('A', 'B', 'C'): (0, 0, 0)}
X << [{'A': [0]}, {'B': [0]}, {'C': [0]}]
X << {_['A', 'B', 'C']: [[0, 0, 0],[0, 0, 0]]}
X << {columns: values}

X >> function


# PLUG OPERATOR (APPLIES INDEXING & REASSIGNS)

# APPLY EQUALS OPERATOR
DF = DF[filter][select]
DF @= _[filter][select] 
DF @= filter @ select
DF @ index === DF[index]

DF[{*groupby}]

DF |= filter |= groupby |= select



TIMESHEET TRACKER!!!!


Renuka
Chase
Windy
Keri
Andy (Optional)

12-1  Thursday
10-11 Friday

If necessary we can schedule for
10-11 Monday

SCHEDULE FOLLOOWUP MEETING WITH BENEVITY

Update SSR



//////////////
FUNCTIONAL MAPPING

_: # Represents the else clause!

collatz = {1: 1, _ % 2 == 0: _/2, _: 3*_ + 1}

# Load Array
nums = _(5, 9, 22)
nums[collatz]
>>> [16, 19, 11]

# Define Functions
def halve(x): return x/2
def triple_plus_one(x): return 3*x + 1
def even(x): return x % 2 == 0
def odd(x): return x % 2 != 0

# Create Dict with Functions
collatz = {1: 1, even(_): halve(_), odd(_): triple_plus_one(_)}

#! Future usage has determined that df[dict] usage is for matches
#! So df[_ == dict] is for conditional branching instead!
#! Not |= because other ops like > < >= <= != can be used
#! Curious: can arithmetic be used? Like df[_ + dict], matching keys?

# https://codegolf.stackexchange.com/questions/12177/collatz-conjecture-oeis-a006577
i=0
n=_(n)
while n != 1:
   n |= {_%2==0: _//2, _: 3*_+1}	
   i += 1

i=0
while n != 1:
   n = (n//2,3*n+1)[n%2]
   i += 1

# Evaluates n
n == {_%2==0: _//2, _: 3*_+1}
5 == {_%2==0: _//2, _: 3*_+1}
>>> 16
8 == {_%2==0: _//2, _: 3*_+1}
>>> 4

# Evaluates n and reassigns to it
n |= {_%2==0: _//2, _: 3*_+1}



##################################################
DIRECT COMPARISONS TO JMESPATH

SLICES & PROJECTIONS
https://jmespath.org/tutorial.html#list-and-slice-projections

people[*].first
people[:].first

ops.*.numArgs
ops._.numArgs
_['ops', :, 'numArgs']

[]  # flatten
[_] # flatten

reservations[].instances[].state
reservations[_].instances[_].state
_['reservations', _, 'instances', _, 'state']

_[*'reservations', *'instances', 'state']  # need to use magic for these

reservations[*_].instances[*_].state   # this makes the most logical sense
reservations[_].instances[_].state     # whereas this just gets all of them (implicit mapping)
[_] is unnecessary, can simply be nothing (tho nestedness is unclear)

(_>0) filters
[_+1] maps

table[filter](transformation)

machines[?state=='running'].name
machines[_.state=='running'].name
_['machines', _['state'] == 'running', 'name']  # Uncurried version
_['machines'][_['state'] == 'running']['name']  # Curried version
_['machines'][{'state': 'running'}]['name']     # Dict match version
_['machines', {'state': 'running'}, 'name']     # Splayed version
filter = {'state': 'running'}                   # Stored vars version
_['machines', filter, 'name']

people[*].first | [0]
(people[_].first)[0]        # Shortest way of doing this
(people..first)[0]          # If only this were possible
_['people', _, 'first'][0]  # Non-method approach
_['people', :, 'first'][0]  # Slice syntax approach

#: Note: curried indexing may be impossible with the above provision
#: Since this syntax needs to be for `stop execution` queries

# This one is tricky, since it generates an output of 2 items apiece
# The 2nd [...] is explicitly for the output 2x3 matrix generated
people[].[name, state.name]
people[_][_.name, _.state.name]
[people[_]['name'], people[_]['state']]   # Doesn't quite do it...
people[*_](['name', ('state', 'name')])   # Seems close, but muddies callables

#: This has most of the design elements for this to work, but is untested
#: [*_] flattens the original array (of dicts)
#: Invokes nested select statement of 'name' and 'state.name'
#: Isolated deep indexing using a tuple to retrieve state's name
people[*_, ['name', ('state', 'name')]]

{
  "people": [
    {
      "name": "a",
      "state": {"name": "up"}
    },
    {
      "name": "b",
      "state": {"name": "down"}
    },
    {
      "name": "c",
      "state": {"name": "up"}
    }
  ]
}

#! Assuming `people = dict['people']`

people[].{Name: name, State: state.name}             # JMESPATH approach
people[_]({_.Name: _.name, _.State: _.state.name})
people[_]({'Name': _.name, 'State': _.state.name})   # The 2nd one is more straightforward
_['people']({'Name': _.name, 'State': _.state.name}) # Equally valid metaview
people[*_]({'Name': _.name, 'State': _.state.name})  # If this is considered flattening (dubious)

people[*_, {'Name': 'name', 'State': ('state', 'name')}]  # Could work, if using nested indexing

#: The question surrounds where this is the optimal usage of dicts in indexing
#: Alternatively, dicts can be used for filtering (which is more useful), like here:
#: (filter names > 'a', isolated deep index (plunge) using tuple keys)
people[_, {'name': (_>'a'), ('state', 'name'): 'up'}] 

[
  {
    "name": "c",
    "state": {"name": "up"}
  }
]

filter = {'name': (_>'a'), ('state', 'name'): 'up'}
people[_, filter]

# Is it possible to both filter and return a new dict shape at the same time? Why not!
people[_]({"Name": {'name': (_>'a')}, "State": {('state', 'name'): 'up'}})

[
  {
    "Name": "c",
    "State": "up"
  }
]

#: Note that the filter doesn't apply until one of the keys is a dict itself (?)

name_filter = {'name': (_>'a')}
state_filter = {('state', 'name'): 'up'}
map = {"Name": name_filter, "State": state_filter}
people[_](map)						# Alt. people[:](map)

# Nested dictionary filters, list [] for multiple OR match
people[{'name': (_>'a'), 'state': {'name': ['up', 'down']}}]
>>>
[
  {
    "name": "b",
    "state": {"name": "down"}
  },
  {
    "name": "c",
    "state": {"name": "up"}
  }
]

# Like Regex:
# [] for OR
# () for AND

# Use >> (remove) for list selection omission
df[_ >> 'col_a']   # everything except 'col_a'

# Modify Script
df['B'] += 1
df['B'] |= _ + 1
df['B'] = df['B'](_ + 1)




length(people)
len(people)

{
  "people": [
    {
      "name": "b",
      "age": 30
    },
    {
      "name": "a",
      "age": 50
    },
    {
      "name": "c",
      "age": 40
    }
  ]
}
>>> "a"

max_by(people, &age).name
people[argmax(_.age)].name  #argmax syntax
_.people...

# Explicit approach, referencing actual max values, filtering, then reindexing
people[_, _['age'] == max(people[_, 'age'])][_, 'name']

# The nestedness of indexing is a bit dubious
people[_, _['age'].argmax(), 'name']

# This is a bit more sensible...
people[_[:, 'age'].argmax()]['name']  # using method syntax
people[maxby(_[:, 'age'])]['name']    # alt function syntax
people[:, maxby(_['age'])]            # DOES NOT do the same thing!

# Using the `arg` function
people[arg(max, _[:, 'age'])]['name'] # possible magic function
people[_ @ max(_[:, 'age'])]['name']  # Interesting usage of the @ operator...

# Modular approach without any argmaxes whatsoever!
oldest = _[:, 'age'] == max(_[:, 'age']) 
people[oldest]['name']

# Define `arg` function for any argfunction possible!
def arg(func, select):
   return (select == func(select))


myarray[?contains(@, 'foo') == `true`]
myarray[_ >> 'foo']  # myarray contains/has (using >>)
myarray['foo' in _]
myarray[_.contains('foo')]  # method syntax here adulterates _ conventions
myarray[contains(_, 'foo')] # this is superior, but need not be required

myarray[_.contains('foo')]  # not bad if a universal method usage
myarray['foo' in _]         # most natural way of doing this possible
myarry['foo' in myarray]    # possibly works in pandas as is!

# UNPACKING
# *_ unpacks each element (if a list/tuple/object), value if otherwise (no unpack)
list = [[1, 2], [3, 4], [5, 6]]
list[*_]
>>> [1, 2, 3, 4, 5, 6]

# **_ unpacks keys into a higher-order dictionary layer
dict = {
    'name': 'Jane Smith',
    'sex': 'Female',
    'age': 29,
    'email': 'jane.smith@company.com',
    'address': {
        'street': '123 Memory Ln',
        'city': 'Anaheim',
        'state': 'CA',
	'zip': '92000'
    }
}

# The simplest approach would be to overrule the key pointing to the subdict
# This is what happens for indices for nested lists anyway, so it's consistent
dict[**_]
{
    'name': 'Jane Smith',
    'sex': 'Female',
    'age': 29,
    'email': 'jane.smith@company.com',
    'street': '123 Memory Ln',
    'city': 'Anaheim',
    'state': 'CA',
    'zip': '92000'
}

# Now imagine I want to join the address together instead of unpack each piece
# Here's the simple approach, with a basic join of only spaces and address values
dict(_['address'] := ' '.join(_['address']))

dict(
    _['address'] |= _['address'][
        ' '.join(_['street'], ',', _['city'], ',', _['state'], _['zip'])
    ]
)

dict[_['address'] |= f"{_['street']}, {_['city']}, {_['state']} {_['zip']}"]
dict[_.address |= f"{_.street}, {_.city}, {_.state} {_.zip}"]

# This does not modify `dict` inplace, you must have direct = or |= for that to happen
# This is simply a map-filter operation!
#: Using square brackets [] works just fine 

# Native Python (with reassignment >< not ideal)
person['address'] = f"{address['street']}, {address['city']}, {address['state']} {address['zip']}"
person

# Volve (grabs whole dict, but with transformation, not inplace)
#? Does `|=` automatically apply the _ to the _['address'] variable or to the `person` dict as a whole?
#? It seems that out of consistency it might simply apply to the _['address'] variable
person[_['address'] |= f"{_['street']}, {_['city']}, {_['state']} {_['zip']}"]

#? This gets a bit odd, however, since there would be a succession of |= in reassignment
person |= (_['address'] |= f"{_['street']}, {_['city']}, {_['state']} {_['zip']}")

#? What if we use walrus := for this...
person |= (_['address'] := f"{_['street']}, {_['city']}, {_['state']} {_['zip']}")

# Not sure if Walrus can be reinterpreted the way we're hoping, since it's literal assignment
# person |= _['address'] would have to mean something special apart from the usual usage
# WORKAROUND: calling _['address'] performs magic which detaches it from the assignment
# Very similar to the pop() method used on queues

# More Explicit Method `_[col] = _[col](transformation)`
_['address'] = _['address'](f"{_['street']}, {_['city']}, {_['state']} {_['zip']}")

#? Would this work....
#(1) assignment `=` merely assigns the pattern to be applied later
#(2) pipe `|=` assigns the transformation
#(3) _() takes the object on the left, _['address'] and applies to the current situation
#(4) f"" uses each piece of the 
join_address_ = _['address'] |= _(f"{_['street']}, {_['city']}, {_['state']} {_['zip']}")
people[join_address_]

#! isinstance shortcut (just use == != for match, mismatch)
# These 3 represent the same exact calculation——
isinstance(df['col'], int)
df['col'] == int
df['col'] == isinstance(_, int)



# Reduction via _°_
math(_+_)
sum(math)
math(sum)
# Slides?
table.scores(_0+_1)  # No idea yet!

# Dictionaries mean 2 different things?
table({k: v})	# create new dict with k and v from table
table[{k: v}]   # if the value equals k, return v
table[_ == {k: v}]  # Same as previous
table[_ == {k: v, _: 0}]  # if value == k, return v, otherwise 0

// Sidenote (we can do sorts, but use () as these are transformations)
people.last(+_)   # Sort ASC by last name (only getting last names)
people.first(-_)  # Sort DESC by first name (only getting first names)

people(+_.last) 
people(-_.first)

#? How would we retrieve the entire JSON yet only sort part of it?
# The reassignment step (this doesn't call it inplace, however)
json.people = json.people(+_.last)

# Inplace call on sort (but doesn't reassign)
json(_.people := _.people(+_.last))

# We can also mimic this for reassignment (would this even work?)
json |= (_.people := _.people(+_.last))

#: Explore more ways to exploit Walrus := operator in Python
#: Must be done inside of brackets [] or parentheses ()
#: Freestanding walrus usage is permissible (as long as in parens)

d = data()		# Call data table and activate it
d.item == 'call'
d(_.month)
(d.date)
(d.max_duration := d.duration.max())
(d.min_duration := d.duration.min())
(d.total_duration := d.duration.sum())
(d.num_days := d.date[(_.max() - _.min()).days])
-d.total_duration
+d.date

d = data[_.item == 'call']()   # Filter & Activate Query Engine
# SELECT
d.date
d.max_duration = d.duration.max()
d.min_duration = d.duration.min()
d.total_duration = d.duration.sum()
d.num_days = d.date[(_.max() - _.min()).days]
# GROUP BY
d(_.month)
# ORDER BY
-d.total_duration; +d.date

# It's possible to keep track of it all internally
# When the assignment is simply made
# Making all this := unnecessary

# Possibly groupby is simply non-boolean (or non-bool mask)
# Entries into function call on table

d(_.month).duration.max()
d(_.month)[[_.duration.max(), _.duration.min(), _.duration.sum()]]  # Is the double necesary?
d(_.month)[_.duration[max(), min(), sum()]]                         # Fairly simple, some magic
d(_.month)[_.duration[max, min, sum]()]                             # Possibly, but dubious () usage

# PANDAS vs POLARS vs VOLVE
df[["Category", "Price"]]
df.select(["Category", "Price"])
df[[_.Category, _.Price]]

df[df["Quantity"] > 3]
df.filter(pl.col("Quantity") > 3)
df[_.Quantity > 3]

df.groupby("Category").agg({"Quantity": "sum"})
df.group_by("Category").agg([pl.col("Quantity").sum()])
df(_.Category).Quantity.sum()


######################
 SQL WINDOW FUNCTIONS
######################

SELECT duration_seconds,
       SUM(duration_seconds) OVER (ORDER BY start_time) AS running_total
FROM tutorial.dc_bikeshare_q1_2012

t = tutorial.dc_bikeshare_q1_2012()
t.duration_seconds
t.running_total = t.duration_seconds(+t.start_time).sum_over()

SELECT start_terminal,
       duration_seconds,
       SUM(duration_seconds) OVER
         (PARTITION BY start_terminal ORDER BY start_time)
         AS running_total
FROM   tutorial.dc_bikeshare_q1_2012
WHERE  start_time < '2012-01-08'

t = tutorial.dc_bikeshare_q1_2012()
t.start_terminal
t.duration_seconds
t.running_total = t.duration_seconds(+t.start_time).sum_over(t.start_terminal)
t.start_time < '2012-01-08'

# Although partition-by possibly should be the step variable in a slice?

t = tutorial.dc_bikeshare_q1_2012()
t.start_terminal
t.duration_seconds
t.running_total = t.duration_seconds(+t.start_time)[::t.start_terminal].sum()
t.start_time < '2012-01-08'

splits = [100,200,300]
[[0:]+:[100,200]]
[[0:splits]+:splits]
[[:splits]+:splits]
[[0:splits] : [0:splits] + splits]

# PARTITION BY is almost the same a GROUP BY
# So we should unify their syntax wheresoever possible

t(_.start_terminal)(+_.start_time).duration_seconds.sum()

t(groupby|partition)(orderby).attribute.formula()

t(_.start_terminal)(+_.start_time).duration_seconds.sum()
t(+_.start_terminal, +_.start_time)(_.start_terminal).duration_seconds.sum(_)

# I think ordering isn't transformation so much as indexing
# Since +_.field will simply return an array of indices in the proper order
# Which when indexed returns the full array in that order
#? How does this work for multi-sort?

t[(+_.start_terminal, +_.start_time)](_.start_terminal)[:_].duration_seconds.sum()

# How do we specify cumulative without it being a field in sum?
# Possible solution [:_]
# Which means the same as [0:_]
# Or 0 until current index
# So it creates a series of slices
[0:_] === [0:0, 0:1, 0:2, 0:3, 0:4, 0:5, ..., 0:len(_)]

# [:_] cumulative up to (_ loops thru every index) [[0], [0, 1], [0, 1, 2], ...]
# [_:] cumulative until end (_ also loops) [[0, ..., end], [1, ..., end], ..., [end]]
# This nests the entire table in a higher dimension
# Which then gets reduced by the summation

t[+_.start_time](_.start_terminal).duration_seconds[:_].sum()
TABLE  ORDER ASC     GROUP BY      SELECTION  PARTITION SUM

[[[0], [0, 1], [0, 1, 2], ...] === [0:[0:]] === [:[:]] === [:_[:]] === [:_]

t = tutorial.dc_bikeshare_q1_2012	# Assign t from other table
t					# Calls __repr__ to activate script
t.start_terminal			# SELECT
t.duration_seconds
t.running_total = (			# AS
   +t.start_time			# ORDER BY
   t(t.start_terminal)			# GROUP BY
   sum(t.duration_seconds[:_])		# SUM PARTITION
)
t.start_time < '2012-01-08'

# I'm frankly astonished, this is actually shorter than SQL
# And much easier to write and even read to a large extent!

# UNIFIED FUNCTION SYNTAX (from C) IS A STANDARD HERE!
t[+_.start_time](_.start_terminal)[[*_, _.duration_seconds[:_].sum()]]  # Not Ideal


# INDEXING everything EXCEPT
table[~_.field]
del table.field === table = table[~_.field] 

# UNIQUE/DISTINCT FUNCTION?
df.field_name[{}]     # This is more like empty mapping dict, returns nothing!
df.field_name[~_]     # Returns notted values
df.field_name[*_]     # Returns flattened field_name values
df.field_name[**_]    # Returns flattened field_name key-value pairs
df.field_name(*_)
# Option 1: Let _ refers to different values
df.field_name[_!=_]   # Checks each value against all others
df.field_name[_==_]   # Opposite: has duplicates
df.field_name[_>_][0] # Selects the maximum value
df.field_name[_0!=_1]
# Option 2: Let _ refer to the same value each time
df.field_name[_!=_.lower()] # Name has uppercase letters

df[{_.field_name}]

# WAIT I THINK I HAVE IT
# It's simply a groupby, but on _
df.field_name(_)
df(_.field_name).field_name  # technically this should work
df(_.field_name).field_name  # 

# The groupby on all columns by default does a distinct reduction!

# CUMULATIVE REDUCTION
X = [1, 2, 3, 4, 5]
X[:_]
>>[[1],[1,2],[1,2,3],[1,2,3,4],[1,2,3,4,5]]
X[:_](*)     # Rove syntax
X[:_].prod() # Reduction function

X[:_](_*_) ?= X[:_](_**2)
X[:_](_0*=_1)

X[:_].sum()
sum(X[:_], 0)   # SUM AXIS 0
sum(X[:_]@0)    # AXIS OPERATOR (BAD IDEA)
sum(X[:_](0))   # AXIS PARAM (good)
X[:_](0)

# How to do cartesian sums/operations
def grid(g): return sum(2g-1, 0)(0) + sum(2g-1, 1)(0)
def grid(g): return sum(2g-1, 0)[:] + sum(2g-1, 1)[:]

# JMESPATH 
{
  "locations": [
    {"name": "Seattle", "state": "WA"},
    {"name": "New York", "state": "NY"},
    {"name": "Bellevue", "state": "WA"},
    {"name": "Olympia", "state": "WA"}
  ]
}

{"WashingtonCities": "Bellevue, Olympia, Seattle"}

locations[?state == 'WA'].name | sort(@) | {WashingtonCities: join(', ', @)}
(locations[_.state == 'WA'].name)[+_]({'WashingtonCities': ', '.join(_)})
_['locations', _['state'] == 'WA', 'name'][+_]({'WashingtonCities': ', '.join(_)})
_WA_city_search = {'WashingtonCities': ', '.join(_['locations', _['state'] == 'WA', 'name'][+_])}
json(_WA_city_search)

# Using `locations` as dict name
locations[{'state': 'WA'}, 'name'][+_]({'WashingtonCities': ", ".join(_)})

# Using generic table with 'locations' as a key (the nesting with the filter is inconsistent?)
# Technically not inconsistent since it's filtering on the list of dicts (otherwise would be `:`)
# Layers: (1) first key 'locations', (2) list of dicts, (3) dict key-value pairs
geo['locations', {'state': 'WA'}, 'name'][+_]({'WashingtonCities': ", ".join(_)})

# The filtering method works on both scenarios in a similar way
# (1) list of dicts checks each dict, confirms match (returns indices)   [indices, :]
# (2) dict of lists checks each item in list, confirms (returns indices) [:, indices]

# Now, with stored patterns
WA_cities_ = {'WashingtonCities': ", ".join(_)}
WA_filter_ = _['state'] == 'WA'

geo['locations', WA_filter_, 'name']

# Synonymous dict structure (considered equal in 
{
  "locations": {
    "name": ["Seattle", "New York", "Bellevue", "Olympia"],
    "state": ["WA", "NY", "WA", "WA"]
}

# These 2 dicts are the same dataframe (?) [can they be indexed the same?]
{"A": [1, 2, 3], 
 "B": [4, 5, 6], 
 "C": [7, 8, 9]}

[{"A": 1, "B": 4, "C": 7},
 {"A": 2, "B": 3, "C": 8}
 {"A": 3, "B": 5, "C": 9}]

dict["A", :] => [1, 2, 3]
list[:, "A"] => [1, 2, 3]

# How can we transform one into the other?
###

# Maybe equality comparison DOES NOT produce a boolean mask
# But merely produces the indices matching the value
df.index[df['B'] > 4]
df.index[[False, True, True]]
>>> [1, 2]
# This process is convoluted and not what we want each time
# We don't even need to calculate it inplace, merely prep for it
df['B'] > 4
>>> [1, 2]
# Uh oh, this exposes part of why this is done
# Since the bool mask makes indexing agnostic to the 1st dimension
# But indexing directly makes it suddenly ambiguous... or does it?
# It depends on whether it's a dict of lists or list of dicts!
df[:, [1, 2]]   # dict of lists
df[[1, 2], :]   # list of dicts
=== df[[1, 2]]
# We clearly default to dict of lists in most cases
# Is there a way to index this in a single entry?

_[:, [1, 2]]

# OPTION 1: dict indices selection (matches key, selects values by index)
# This option is terrible because of all the needless repetition
# It also supplants our serviceable filtering syntax!
df[{'A': [1, 2], 'B': [1, 2], 'C': [1, 2]}]

# OPTION 2: Set collection syntax for index retrieval
df[{_['B'] > 4}] 
>>> [:, [1, 2]]

# OPTION 3: Let equality return 

# OPTION 4: Let 

# Technically, you can retrieve indexes from the boolean mask itself...



#! Do not use leading underscores for special pattern objects
#! These get excluded by the Python interpreter doing `import *`
#! Use trailing underscores instead for more clarity!

X = X(Y) === X |= Y
X = X(Y,Z) === X |= (Y,Z)
X = X(*args) === X |= (*args)
X = X(**kwargs)

table |= map === table = table[map]
If anything, |= is a proxy for [=

long_table_name['min'] |= _['secs'] // 60
long_table_name['hrs'] |= _['secs'] // 3600
long_table_name['mls'] |= _['secs'] % 1

# Pipeable Blocks of Code (Plocks)
long_table_name |=
   _['min'] |= _['secs'] // 60
   _['hrs'] |= _['secs'] // 3600
   _['mls'] |= _['secs'] % 1

long_table_name |= (
   _['min'] |= _['secs'] // 60,
   _['hrs'] |= _['secs'] // 3600,
   _['mls'] |= _['secs'] % 1, 
)

plock = (
   _['min'] |= _['secs'] // 60,
   _['hrs'] |= _['secs'] // 3600,
   _['mls'] |= _['secs'] % 1, 
)

plock = _[['min', 'hrs', 'mls']] |= _['secs']([_//60, _//3600, _%1])

plock = (
   _.min |= _.secs // 60,
   _.hrs |= _.secs // 3600,
   _.mls |= _.secs % 1, 
)

# SETS {} for |
# TUPS () for &
year % (400 | !100 & 4) == 0
year % {400 (!100 4)} == 0
y[{_%400==0, (~_%100==0, _%4==0)}]
y[(_%400==0) | ((~_%100==0) & (_%4==0))]
y[((_%400) | ((~_%100)&(_%4)))==0]

year % (400 | (~100 & 4)) == 0   # Not possible right now
# Rove (18)
y%(400|(~100&4))<1
year % (400, 100, 4)(_0|(~_1&_2)) == 0

# Codegolf solution (27)
y[(_%400)|((~_%100)&(_%4))]<1

year[(_%400)|((~_%100)&(_%4))] == 0

# Actually, since % is higher precedence than &|^ we don't need parens
# Additionally, & has higher precedence than | (removing another parens)
# Shortened Codegolf solution (19)
y[_%400|~_%100&_%4]<1

# Good syntax for collections, not for individual `y`
def is_leap_year(y: int):
   return y[_ % 400 | ~_ % 100 & _ % 4] < 1

# Can simply do as anonymous function with `_`
leap = (_ % 400 | ~_ % 100 & _ % 4) < 1
leap(y)

# HOW THE HECK DO I DO THIS???

(~_%2 & _%3 < 1)(i)
i == 4: 
~4%2 & 4%3 < 1
~0 & 1 < 1
False & False



_leap = (_ % 400) | ((~_ % 100) & (_ % 4))
_leap(year) == 0
year(_leap) == 0
year[_leap] == 0

# WRONG (will not compile as expected)
' '.join(_['street'],  _['city'], ',', _['state'], _['zip_code']) 

# CORRECT (will compile as expected)
''.join(_[['street', 'city', 'state', 'zip_code']] + [' ', ', ', ' ', ''])


# PRECOMPILED PATTERN
import jmespath

data1 = {
    "foo": {
        "bar": "baz"
    }
}
data2 = {
    "foo": {
        "bar": "other"
    }
}

# Compile the expression once
compiled_path = jmespath.compile('foo.bar')

# Use the search method on the compiled object
result1 = compiled_path.search(data1)
result2 = compiled_path.search(data2)

compiled_path = _.foo.bar
compiled_path = _['foo', 'bar']

##########################
####### TERMINOLOGY ######
Volve (name of library)
Plock (pipeable blocks)
Un(s) (underscore(s))
Lo (lowbar/underscore)
Plug (|= operator)
Logex (Junction &|^~) [junks]
Agex (Array Pattern)  [pats]
Jux (Juxtapose >>)

<< Append/Update
>> Remove/Delete

#############################
# _() should be upload method
d = _(dict)

[(p:=_),p+1]
[_, _+1]

# DOES NOT COMPILE (no __rcontains__ method)
_['notes'] in ["N/A", "NA", "None", ""]

# OPTION 1:
# OR EQUALS (means the same as 'in')
_['notes'] |= ["N/A", "NA", "None", ""]
(_['notes'] == "N/A") | (_['notes'] == "NA") | (_['notes'] == "None") | (_['notes'] == "")
# AND EQUALS (where all conditions apply)
_['num'] &= [_%10==0, _>99]
(_['num'] & (_%10==0)) & (_['num'] & (_>99))

# The AND EQUALS feels a bit strange and doesn't need an operator
_['num'][(_%10==0) & (_>99)]

# USE () for &
# USE {} for |
_['num'][(_%10==0, _>99)] === _['num'][(_%10==0) & (_>99)]
_['num'][{_%10==0, _>99}] === _['num'][(_%10==0) | (_>99)]

# OPTION 2: Overload _() to create free tuples
_['notes'] in _("N/A", "NA", "None", "")

# OPTION 3: Define set equality to membership
_['notes'] == {"N/A", "NA", "None", ""}

# OPTION 4: Overload @ to mean membership
_['notes'] @ ("N/A", "NA", "None", "")

# OPTION 5: Overload << (for in) and >> (for contains)
_['notes'] << ("N/A", "NA", "None", "")


### VERDICT
# Option 2 seems to be the most viable and unsurprising approach
# Option 3 may be viable depending on how we interpret sets


##########################
#### PATTERN MATCHING ####

# Capture Group -> reuse in calculation
_[('start', 'end')] == (t := _, _ < t + dt(years=1))

t := _			# Assigns t to the 'start' value
_ < t + dt(years=1)     # checks whether the 'end' value < 'start' + 1 year

# Although this would be much easier to do inplace
_['end'] < _['start'] + dt(years=1)

# The above method is convenient if I'm considering storing it
_year_gap = (t := _, _ < t + dt(years=1))
table[_[('start', 'end')] == _year_gap]

# Or we can simply store the column inplace pattern
_year_gap = _['end'] < _['start'] + dt(years=1)
table[_year_gap]

# We can also use := to match on patterns first
# Filters on dates in 2025+, and no longer than 1 year gap
_[('start', 'end')] == (t := _ > dt('2024-12-31'), _ < t + dt(years=1))

# The 't :=' applies the filter, but assigns the value to t when called
# It does not assign 't' to the value of True or False, as it is not useful



# TIC TAC TOE PATTERN MATCH!
def tictactoe(board: _[3,3]):
   O = 'O'
   X = 'X'
   O_across = [O, O, O]
   X_across = [X, X, X]
   O_down = [[O],[O],[O]]
   X_down = [[X],[X],[X]]
   X_diag = [[X,_,_],[_,X,_],[_,_,X]]
   O_diag = [[O,_,_],[_,O,_],[_,_,O]]

   Os = O_across | O_down | O_diag | O_diag.flip
   Xs = X_across | X_down | X_diag | X_diag.flip

   if board in Os: return 'O'
   if board in Xs: return 'X'
   else:           return '-'

# Use sets {} or groups of ORs
# Main issue is left operand MUST be our dataset
# Whereas in the above code, it can merely be a list of lists

   Os = {O_across, O_down, O_diag, O_diag.flip}
   Xs = {X_across, X_down, X_diag, X_diag.flip}

   if board == Os: return 'O'
   if board == Xs: return 'X'
   else:           return '-'
   

# -- coerce to int
# ++ coerce to non-null?
# ~~ coerce to bool



#################################
########### DONATION ############
#################################

cols = {
    'sprk_foundation': ['Foundation_ID', 'Foundation_Name'],
    'sprk_donate_donation_report': ['DR_ID', 'DR_Code', 'DR_Date'],
    'sprk_users': ['User_Alias_ID', 'User_Employee_ID'],
    'sprk_donation_tag': ['Transaction_ID', 'Field_Name', 'Field_Value'],
    'sprk_foundation_cause': ['Benevity_Cause_ID', 'Cause_ID', 'Cause_Name', 'Cause_Country', 'Cause_Category', 'Cause_Subcategory'],
    'sprk_donate_payment': ['Payment_ID', 'Payment_Status', 'Payment_Status_Update_Date'],
}
tables['sprk_donate_giving_transaction']['Foundation_ID'] == tables['sprk_foundation'][cols['sprk_foundation']]['Foundation_ID']

# Can we match all tables at once with an inner join?
titles = [
   'sprk_donate_giving_transaction',
   'sprk_foundation',
   'sprk_donate_donation_report',
   'sprk_users',
   'sprk_donation_tag',
   'sprk_foundation_cause',
   'sprk_donate_payment'
]
joins = {
    'sprk_foundation': 'Foundation_ID',
    'sprk_donate_donation_report': 'DR_ID',
    'sprk_users': 'User_Alias_ID',
    'sprk_donation_tag': 'Transaction_ID',
    'sprk_foundation_cause': 'Benevity_Cause_ID',
    'sprk_donate_payment': 'Payment_ID',
}

# Literal 1:1 comparison
tables[['sprk_donate_giving_transaction']*6][joins.values()] == tables[titles][cols[titles]][joins[titles]]
# Non-nested broadcasting example
tables['sprk_donate_giving_transaction'][joins.values()] == tables[titles][cols[titles]][joins[titles]]

titles = [
   'sprk_donate_giving_transaction',
   'sprk_foundation',
   'sprk_donate_donation_report',
   'sprk_users',
   'sprk_donation_tag',
   'sprk_foundation_cause',
   'sprk_donate_payment'
]
cols = [
    ['Foundation_ID', 'Foundation_Name'],
    ['DR_ID', 'DR_Code', 'DR_Date'],
    ['User_Alias_ID', 'User_Employee_ID'],
    ['Transaction_ID', 'Field_Name', 'Field_Value'],
    ['Benevity_Cause_ID', 'Cause_ID', 'Cause_Name', 'Cause_Country', 'Cause_Category', 'Cause_Subcategory'],
    ['Payment_ID', 'Payment_Status', 'Payment_Status_Update_Date'],
]
joins = [
    'Foundation_ID',
    'DR_ID',
    'User_Alias_ID',
    'Transaction_ID',
    'Benevity_Cause_ID',
    'Payment_ID',
]

# Simple comparison/join
tables['sprk_donate_giving_transaction'][:][joins] == tables[titles][cols][joins]

# Single Indexing Approach (even cleaner to read)
tables['sprk_donate_giving_transaction', :, joins] == tables[titles, cols, joins]

# Doubts: I don't think the single indexing approach actually works here
# While the `titles` is indeed a higher layer (justifying the dimensional indexing)
# The `cols` and `joins` are on the same layer, so it breaks the logic altogether
# Instead, the join must be singularly exposed off the tables
tables['sprk_donate_giving_transaction', :][joins] == tables[titles, cols][joins]

# Variable storage & unpacking
main = _['sprk_donate_giving_transaction', :, joins]
others = _[titles, cols, joins]
tables[main] == tables[others]

# JOIN TYPES (which side does the -- go?)
tables[main] == --tables[others]

# ++ coerces into number
# ~~ coerces into boolean
# -- coerces nulls into _ (wildcard)??
# --1 == 10 === True?

# Will this retrieve the outcome of a join?
df = tables[main] == tables[others]
tables |= _[main] == _[others]

# Dot methods?
table |= method(*args) === table = table.method(*args)

# KEYS vs VALUES?
dict[_:] === dict.keys()   # entries left of colon
dict[:_] === dict.values() # entries right of colon
dict[:,_:]                 # nested keys
dict[:,:_]                 # nested values

# ^^^ This is hard to visually distinguish IMO

# TABULAR INNER JOIN
customers = _({
   'customer_id': [1,2,3,4,5], 
   'first_name': ['John', 'Robert', 'David', 'John', 'Betty'],
})
orders = _({
   'order_id': [1,2,3,4,5],
   'amount': [200,500,300,800,150],
   'customer': [10,3,6,5,8],
})

# Elementwise usage
customers['customer_id'] == orders['customer']
>>> [F, F, F, F, F]

# INNER JOIN
customers('customer_id') == orders('customer')
>>> {
   'customer_id': [3,5],
   'first_name': ['David','Betty'],
   'amount': [500,800],
}

# CARTESIAN EQUALITY
customers['customer_id']() == orders['customer']()
[[F,F,F,F,F],[F,F,F,F,F],[F,T,F,F,F],[F,F,F,F,F],[F,F,F,T,F]]

cartesian = customers['customer_id']() == orders['customer']()
orders[cartesian]['amount']
>>> [500, 800]

# SPRK Tables example with () (great example of using lists)
tables['sprk_donate_giving_transaction', :](joins) == tables[titles, cols](joins)
tables |= _['sprk_donate_giving_transaction', :](joins) == _[titles, cols](joins)

# This indicates that the usage of lists computes the joins elementwise in an & sequence too?
#? Should the `joins` variable be a tuple instead? Or unpacked into the ()
#? But this wouldn't work elementwise alongside the `cols` variable which we desperately need!

#! Curiously, the () syntax mirrors the GROUP BY approach we've devised
# Let's reexplore the durations table
durations |= (
    _['item'] == 'call',
    _('month'),
    _['date'],
    _['max_duration'] := _['duration'].max(),
    _['min_duration'] := _['duration'].min(),
    _['total_duration'] := _['duration'].sum(),
    _['num_days'] := _['date'][(_.max() - _.min()).days],
    -_['total_duration'],
    +_['date'],
)
durations

# Problem: _('month') is being used, which conflicts with the read-in syntax from previously!


# SQL Query with both GROUP BY and JOIN
SELECT a.productid, SUM(amount) AS TotalAmount, b.name
FROM sales a
JOIN products b ON b.Id = a.productid
GROUP BY a.productid, b.name;

s = sales; p = products			# SOURCE TABLES
p('id') == s('product_id')		# INNER JOIN
s('product_id')				# GROUP BY (SALES)
p('name')				# GROUP BY (PRODUCT)
s['product']				# SELECT (SALES)
s['total_amount'] = sum(s['amount'])	# SELECT (agg field)
p['name']				# SELECT (PRODUCT)

s | p    # should print their join

totals = (s | p)(
   s['product'],
   s['total_amount'] = sum(s['amount']),
   p['name'],
   p('id') == s('product_id'),
   s('product_id'),
   p('name'),
)

# SETS are for cartesian? (still unclear how sets are to be used)
X[{0,1}] + Y[{0,1}] 
>>> {X[0]+Y[1], X[0]+Y[0], X[1]+Y[0], X[1]+Y[1]}


# SPRK Tables, but as a for loop (#? Fix later)
for join in joins:
   tables |= tables['sprk_donate_giving_transaction', :](join) == tables[titles, cols](join)

# Multiple Joins on
SELECT
    A.Col1,
    B.Col2
FROM
    A
INNER JOIN B ON A.ColX = B.ColY AND A.ColZ > B.ColW;

# Conversion to Volve
((A('ColX') == B('ColY')) & (A('ColZ') > B('ColW')))[['Col1','Col2']]

#? Does this actually work once `&` is brought in?

# Alternative usage for &= (means total equality)
X &= Y 

# Axis comparison
X(0) == Y(1)    # Axis 0 for X, Axis 1 for Y
X() == Y()	# Does Total Equality
X == Y          # Does elementwise (last axis)
X == Y === X(-1) == Y(-1)


#######################
#### NEO4J QUERIES ####
#######################

MATCH (keanu:Person {name:'Keanu Reeves'})
RETURN keanu.name AS name, keanu.born AS born

keanu = Person[{'name': 'Keanu Reeves'}]
{'name': keanu['name'], 'born': keanu['born']}

keanu = Person[{_.name: 'Keanu Reeves'}]
{'name': keanu.name, 'born': keanu.born}

(keanu:=Person[{'name': 'Keanu Reeves'}]({'name': keanu['name'], 'born': keanu['born']})
Person[{'name': 'Keanu Reeves'}]({'name': _['name'], 'born': _['born']})
Person[{'name': 'Keanu Reeves'}] \ 
    ({'name': _['name'], 'born': _['born']})

# TOM HANKS (NOT ACTED, possibly DIRECTED)
MATCH (:Person {name:'Tom Hanks'})-[r:!ACTED_IN]->(m:Movie)
Return type(r) AS type, m.title AS movies

Person[{'name': 'Tom Hanks'}][r:=~_['ACTED_IN']](m:=Movie)
{'type': type(r), 'movies': m['title']}

# CO-CO-ACTOR RECOMMENDATIONS
MATCH (keanu:Person {name:'Keanu Reeves'})-[:ACTED_IN]->(m:Movie)<-[:ACTED_IN]-(coActors:Person),
  (coActors:Person)-[:ACTED_IN]->(m2:Movie)<-[:ACTED_IN]-(cocoActors:Person)
WHERE NOT (keanu)-[:ACTED_IN]->()<-[:ACTED_IN]-(cocoActors) AND keanu <> cocoActors
RETURN cocoActors.name AS recommended, count(cocoActors) AS strength
ORDER BY strength DESC
LIMIT 7

# Rough 1st Translation
(keanu:=Person[{'name': 'Keanu Reeves'}])['ACTED_IN'](m:=Movie)['ACTED_IN'](coActors:=Person)
(coActors:=Person)['ACTED_IN'](m2:=Movie)['ACTED_IN'](cocoActors:=Person)
~(keanu)['ACTED_IN']()['ACTED_IN'](cocoActors) & (keanu != cocoActors)
recommended = cocoActors['name']
strength = len(cocoActors)
-strength
_[:7]

# Use slice syntax to indicate directionality
# [line:] ->
# <- [:line] 
# -- [:line:] --
# -- [line] --

(keanu:=Person[{'name': 'Keanu Reeves'}])['ACTED_IN':](m:=Movie)[:'ACTED_IN'](coActors:=Person)
(coActors:=Person)['ACTED_IN':](m2:=Movie)[:ACTED_IN'](cocoActors:=Person)
~(keanu)['ACTED_IN':]()[:'ACTED_IN'](cocoActors) & (keanu != cocoActors)
recommended = cocoActors['name']
strength = len(cocoActors)
-strength
_[:7]

keanu = Person[{'name': 'Keanu Reeves'}]
m, m2 = Movie, Movie
coActors, cocoActors = Person, Person

(keanu)[:'ACTED_IN'](m)['ACTED_IN':](coActors)
(coActors)[:'ACTED_IN'](m)['ACTED_IN':](cocoActors)
~(keanu)[:'ACTED_IN']()['ACTED_IN':](cocoActors) & (keanu != cocoActors)

# Functional Approach
def acted_with(actor, coActors):
   m = Movie
   return (actor)['ACTED_IN':](m)[:'ACTED_IN'](coActors)

keanu, coActors, cocoActors = Person[[{'name': 'Keanu Reeves'}, _, _]]
films = acted_with(keanu, coActors) & acted_with(coActors, cocoActors) & ~acted_with(keanu, cocoActors) & (keanu != cocoActors)
films({
    'recommended': cocoActors['name'],
    'strength': len(cocoActors)
})

films |= (
   _['recommended'] := cocoActors[-_['strength']]['name'],
   _['strength'] := len(cocoActors)
)
films[:7]

# Elementwise Functional Approach
def acted_with(actor, coActors):
   m = Movie
   return (actor)['ACTED_IN':](m)[:'ACTED_IN'](coActors)

keanu, coActors, cocoActors = Person[[{'name': 'Keanu Reeves'}, {}, {}]]   # No filters for the last 2
films = acted_with(_[keanu, coActors, ~keanu], _[coActors, cocoActors, cocoActors]) & (keanu != cocoActors)
films = acted_with([(keanu, coActors), (coActors, keanu), (~keanu, cocoActors)]) & (keanu != cocoActors)
films = all(acted_with(*co) for co in [(keanu, coActors), (coActors, keanu), (~keanu, cocoActors)]) & (keanu != cocoActors)

# The (keanu != cocoActors) filter is unnecessary if we filter from the getgo
keanu, coActors, cocoActors = Person[[_['name'] == 'Keanu Reeves'], _['name'] != 'Keanu Reeves', _['name'] != 'Keanu Reeves']]] 
keanu, coActors, cocoActors = Person[_[_['name'], ~_['name'], ~_['name']] == 'Keanu Reeves']]  # Exceptionally hard to read

# Logical negation on the dictionary itself!
is_keanu = __({'name': 'Keanu Reeves'})
keanu, coActors, cocoActors = Person[is_keanu, ~is_keanu, ~is_keanu]

# Co-actors who've worked with both Tom Hanks and Keanu Reeves
MATCH (:Person {name: 'Keanu Reeves'})-[:ACTED_IN]->(:Movie)<-[:ACTED_IN]-(coActor:Person),
  (coActor)-[:ACTED_IN]->(:Movie)<-[:ACTED_IN]-(:Person {name:'Tom Hanks'})
RETURN DISTINCT coActor.name AS coActor

keanu, tom = Person[{'name': ['Keanu Reeves', 'Tom Hanks']}]
match = (keanu)['ACTED_IN':](Movie)[:'ACTED_IN'](coActor:=Person) & (coActor)['ACTED_IN':](Movie)[:'ACTED_IN'](tom)
match({'coActor': coActor['name'].uniq()})

keanu, tom = Person[{'name': ['Keanu Reeves', 'Tom Hanks']}]
(acted_with(keanu, coActor:=Person) & acted_with(coActor, tom))({'coActor': coActor['name'].uniq()})

#? Can you call the `coActors` table like that in the result?
#? Seems like a strange workaround, what are the implications?

MATCH path = shortestPath(
  (First:Person {name:"Kevin Bacon"})-[*]-(Second:Person {name:"Keanu Reeves"})
)
UNWIND nodes(path) AS node
RETURN coalesce(node.name, node.title) AS text

# Attempted Rewrite?
path = shortestPath(
   (First:=Person[{'name': 'Kevin Bacon'}])[*_](Second:=Person[{'name': 'Keanu Reeves'}])
)
node = unwind(path)
coalesce(node['name'], node['title'])

# Possible Usecase for the ellipsis
(First:=Person[{'name': 'Kevin Bacon'}])[...](Second:=Person[{'name': 'Keanu Reeves'}])

# Filter people who've acted in 10+ movies
MATCH (p:Person)-[:ACTED_IN]->(m:Movie)
WITH p, count(m) AS movieCount
WHERE movieCount > 10
RETURN p.name, movieCount

(p:=Person)['ACTED_IN':](m:=Movie)
(p)(movieCount := len(m))
movieCount > 10
[p['name'], movieCount]

# Filters in the table call
# Retrieves entire `Person` table, but with filters applied
(adults_S_Z := Person[{'name': (_.split(' ')[1] > 'S'), 'age': (_ >= 18)}])
S_Z = (_.split(' ')[1] > 'S')
adult = (_ >= 18)
(adults_S_Z := Person[{'name': S_Z, 'age': adult}])

# CUSTOM METHOD CREATION (ANYTIME)
def method(_, *args): return ??

_.method is valid!

# LENGTH FUNCTION
X = [[1, 2, 3], [1, 2, 3, 4, 5]]
len(X) == 2
len(X[:]) == (2, (3, 5))

# DICT COMPREHENSION (CONVOLUTED)
# api_has is a dict of sets: {(str: set)*}
{k: v for (k, v) in api_has.items() if v != set()}

# By default, filter acts on values (right?)
api_has[_ != set()]

# What would we do to filter the keys?
api_has[:_ != set()]
api_has["Cause" in _:]

api_has("Cause" in _)


#### COMPARISON TO PYPHER ######################################################
https://neo4j.com/blog/cypher-and-gql/express-cypher-queries-pure-python-pypher/
################################################################################

MATCH (u:User)
RETURN u

p = Pypher()
p.MATCH.node('u', labels='User').RETURN.u
str(p) # MATCH (u:`User`) RETURN u

(u:=User)

#---------

OPTIONAL MATCH (user:User)-[:FRIENDS_WITH]-(friend:User)
WHERE user.Id = 1234
RETURN user, count(friend) AS number_of_friends

p.OPTIONAL.MATCH.node('user', 'User').rel(labels='FRIENDS_WITH').node('friend', 'User')
# continue later
p.WHERE.user.__id__ == 1234
p.RETURN(__.user, __.count('friend').alias('number_of_friends'))

(user:=User)['FRIENDS_WITH'](friend:=User)[user['Id'] == 1234][user, _['number_of_friends'] := len(friend)]

# MODULARITY APPROACH
graph = (user:=User)['FRIENDS_WITH'](friend:=User)
filter = (user['Id'] == 1234)
select = [user, _['number_of_friends'] := len(friend)]

query = graph[filter][*select]

# FILTER & SELECT IN THE SAME PLACE
(user:=User)['FRIENDS_WITH'](friend:=User)[
    (user['Id'] == 1234),
    user, 
    _['number_of_friends'] := len(friend)
]

# INPLACE CALCULATION
P = (user:=User)['FRIENDS_WITH'](friend:=User)
(user['Id'] == 1234)
user
_['number_of_friends'] := len(friend)
P() # Run & Retrieve

### Finding User's Friends Who Share a Common Friend ###

MATCH (user:User {name: $userName}) // Find the starting user
MATCH (user)-[:FRIENDS_WITH]-(friend)-[:FRIENDS_WITH]-(friendOfAFriend) // Find friends and their friends
WHERE friendOfAFriend <> user AND friendOfAFriend <> friend // Exclude the original user and their immediate friends
WITH DISTINCT user, friend, friendOfAFriend
RETURN user.name AS User,
       collect(DISTINCT friend.name) AS Friends,
       collect(DISTINCT friendOfAFriend.name) AS FriendsOfFriends

user = User[{'name': userName}]
match = (user)['FRIENDS_WITH'](friend)['FRIENDS_WITH'](friendOfAFriend)
where = (friendOfAFriend != user) & (friendOfAFriend != friend)
select = [
   User := user['name'], 
   Friends := {*friend['name']},
   FriendsOfAFriend := {*friendOfAFriend['name']}
]
match[where][*select]

# Possible implication here is that `User` being called creates a column with the name
# Or we could be more explicit?

friend = User
friendOfAFriend = User
user = User[_.name == userName]
match = (user)[_.FRIENDS_WITH](friend)[_.FRIENDS_WITH](friendOfAFriend)
where = (friendOfAFriend != user) & (friendOfAFriend != friend)
select = [
   _.User := user.name, 
   _.Friends := {*friend.name},
   _.FriendsOfAFriend := {*friendOfAFriend.name}
]
match[where][*select]


def common_friends(username):
   return (user:=User)['FRIENDS_WITH'](friend:=User)['FRIENDS_WITH'](friendOfAFriend:=User)[
      (friendOfAFriend != user),
      (friendOfAFriend != friend),
      _['user'] := user['name'], 
      _['friends'] := {*friend['name']},
      _['friendsOfAFriend'] := {*friendOfAFriend['name']},
   ]

# Using (_) to calculate distinct
def common_friends(username):
    user = User[{'name': username}]
    friend = User
    friendOfAFriend = User
    return (user)['FRIENDS_WITH'](friend)['FRIENDS_WITH'](friendOfAFriend)[
        (friendOfAFriend != (user & friend)),
        _['user'] := user['name'], 
        _['friends'] := friend['name'](_),
        _['friendsOfAFriend'] := friendOfAFriend['name'](_)
    ]

# Using _.column for references of things
# While it is occasionally more readable
# It is inconsistent syntax:
# 1) lists of attributes start to fall apart
# 2) clashes with method syntax
def common_friends(username):
    user = User[_.name == username]
    friend = User
    friendOfAFriend = User
    return (user)[_.FRIENDS_WITH](friend)[_.FRIENDS_WITH](friendOfAFriend)[[
        (friendOfAFriend != (user & friend)),
        _.user := user.name, 
        _.friends := friend.name(_),
        _.friendsOfAFriend := friendOfAFriend.name(_)
    ]]

def common_friends(username):
    user = User[{'name': username}]
    friend = User
    friendOfAFriend = User
    return (user)['FRIENDS_WITH'](friend)['FRIENDS_WITH'](friendOfAFriend)[
        (friendOfAFriend != (user & friend)),
        _['user'] := user['name'], 
        _['friends'] := friend['name'](_),
        _['friendsOfAFriend'] := friendOfAFriend['name'](_)
    ]

# I love how bidirectional calls use `['string']` without slicing

# METALOGICAL COMPARISONS (DEMORGAN'S LAW)
(friendOfAFriend != (user & friend)) === (friendOfAFriend == (~user | ~friend))
(friendOfAFriend != (user | friend)) === (friendOfAFriend == (~user & ~friend))

# The logic here seems flawed!
friendOfAFriend != (user | friend)
(friendOfAFriend != user) | (friendOfAFriend != friend)   # This is an incorrect usage!

(X != 0) | (X != 1)
Which means X == 0 or X == 1 work just fine!
The only forbidden value would be X = (0 & 1)
(X != 0) & (X != 1)
This is much clearer

# Order of events is more clearly displayed as logical negation, then distribution
# However step 2 should be sufficient to work for this example!
(friendOfAFriend != (user & friend))
(friendOfAFriend == ~(user & friend))
(friendOfAFriend == (~user | ~friend))

##### CYPHER ASSIGNMENT
CREATE (john:Person {name: 'John Doe', born: 1980})
CREATE (jane:Person {name: 'Jane Smith', born: 1985})
CREATE (john)-[:KNOWS]->(jane)

Person(['john', 'jane']) |= [{'name': 'John Doe', 'born': 1980}, {'name': 'Jane Smith', 'born': 1985}]
Person('john') |= _['knows':]('jane')
# Node piping/reassignment
Person |= _('john')['knows':]('jane')


MATCH (p:Person) WHERE p.born < 1990 RETURN p.name, p.born ORDER BY p.born DESC LIMIT 5

(p:=Person)[p.born > 1990][[p.name, p.born, -p.born]][:5]

### PYPHER ###

OPTIONAL MATCH (user:User)-[:FRIENDS_WITH]-(friend:User)
WHERE user.Id = 1234
RETURN user, count(friend) AS number_of_friends

p.OPTIONAL.MATCH.node('user', 'User').rel(labels='FRIENDS_WITH').node('friend', 'User')
# continue later
p.WHERE.user.__id__ == 1234
p.RETURN(__.user, __.count('friend').alias('number_of_friends'))

connection = (user:=User)['FRIENDS_WITH':](friend:=User)
connection[
   (user['id'] == 1234),
   user,
   _['number_of_friends'] := len(friend)
]

# Not sure if this is even remotely viable in its current form!

# Pypher Bound Parameters

name = Param('my_param', 'Mark')
p.MATCH.node('n').WHERE(__.n.__name__ == name).RETURN.n
str(p) # MATCH (n) WHERE n.`name` = $my_param RETURN n
print(dict(p.bound_params)) # {'my_param': 'Mark'}

p[{'name': name}]

#### COMPARING SQL & CYPHER & VOLVE ####

SELECT DISTINCT c.CompanyName
FROM customers AS c
JOIN orders AS o ON (c.CustomerID = o.CustomerID)
JOIN order_details AS od ON (o.OrderID = od.OrderID)
JOIN products AS p ON (od.ProductID = p.ProductID)
WHERE p.ProductName = 'Chocolade';

MATCH (p:Product {productName:'Chocolade'})<-[:ORDERS]-(:Order)<-[:PURCHASED]-(c:Customer)
RETURN DISTINCT c.companyName;

#? How do I reference a table without assigning it to an alias/object call?
# Use (_) to indicate DISTINCT_by doing groupby on value
(Product[{'productName': 'Chocolade'}])[:'ORDERS'](Order)[:'PURCHASED'](Customer)[Customer['companyName'](_)]

(Product[{'productName': 'Chocolade'}])[:'ORDERS'](Order)[:'PURCHASED'](c:=Customer)[c['companyName'](_)]

# Separated by lines of code cascaded
(Product[{'productName': 'Chocolade'}])[:'ORDERS']\
(Order)[:'PURCHASED']\
(c:=Customer)['companyName'](_)                   # exposed connection as a select?

#? The (_) makes it look like pattern matching for any node
#? Which I feel is the right approach in a node-based network search

c = customers; o = orders; od = order_details; p = products
__(
   c['CustomerID'] == o['CustomerID'],
   o['OrderID'] == od['OrderID'],
   od['ProductID'] == p['ProductID'],
   p['ProductName'] == 'Chocolade',
   c['CompanyName']()
)

# Perhaps function call itself is a uniquifier/distinguisher?
# Like a default GROUP BY calculation, but without _

# Determine what company (named 'Drachen...') paid in total per product::

SELECT p.Product_Name, sum(od.Unit_Price * od.Quantity) AS TotalPrice
FROM customers AS c
LEFT OUTER JOIN orders AS o ON (c.Customer_ID = o.Customer_ID)
LEFT OUTER JOIN order_details AS od ON (o.Order_ID = od.Order_ID)
LEFT OUTER JOIN products AS p ON (od.Product_ID = p.Product_ID)
WHERE c.Company_Name = 'Drachenblut Delikatessen'
GROUP BY p.Product_Name;

# Cypher requires 2 steps, 1st turning unitPrice into an integer
# Then do the join!
MATCH (p:Product)<-[o:ORDERS]-(order:Order)
SET o.unitPrice = toInteger(o.unitPrice)
RETURN o

MATCH (c:Customer {companyName:'Drachenblut Delikatessen'})
OPTIONAL MATCH (c)-[:PURCHASED]->(:Order)-[o:ORDERS]->(p:Product)
RETURN p.productName, toInteger(sum(o.unitPrice * o.quantity)) AS totalPrice

# Volve approach! Simple & shorter than the Cypher Query itself!
#? How do we represent OPTIONAL matches in the query? (1 idea: trailing ())
Orders |= int(_['unitPrice'])
(c:=Customer[{'companyName': 'Drachenblut Delikatessen'}])['PURCHASED':](o:=Order())['ORDERS':](p:=Product())[[
   p['productName'],
   _['totalPrice'] := sum(o['unitPrice'] * o['quantity'])
]]

# Scalable to multiple companies at once! The axes become a bit questionable here...
Orders = int(Orders['unitPrice'])
joins = (c:=Customer[{'companyName': companies}])['PURCHASED':](o:=Order)['ORDERS':](p:=Product)
joins[:, [p['productName'], _['totalPrice'] := sum(o['unitPrice'] * o['quantity'])]]

joins['Drachenblut Delikatessen']   # Grab just the 1 company

#! Rewritten as a SQL Query
SELECT p.Product_Name, sum(od.Unit_Price * od.Quantity) AS TotalPrice
FROM customers AS c
LEFT OUTER JOIN orders AS o ON (c.Customer_ID = o.Customer_ID)
LEFT OUTER JOIN order_details AS od ON (o.Order_ID = od.Order_ID)
LEFT OUTER JOIN products AS p ON (od.Product_ID = p.Product_ID)
WHERE c.Company_Name = 'Drachenblut Delikatessen'
GROUP BY p.Product_Name;

c, o, od, p = customers, orders, order_details, products
(c == o == od == p)(
   c['Customer_ID'] == o()['Customer_ID']
   o['Customer_ID'] == od()['Customer_ID']
   od['Product_ID'] == p()['Product_ID']
   c['Company_Name'] == 'Drachenblut Delikatessen'
   p('Product_Name')
   p['Product_Name'], 
   _['totalPrice'] := sum(o['unitPrice'] * o['quantity'])
)

(c == o == od == p)(
   c['Customer_ID'] == +o['Customer_ID'],
   o['Customer_ID'] == +od['Customer_ID'],
   od['Product_ID'] == +p['Product_ID'],
   c['Company_Name'] == 'Drachenblut Delikatessen',
   p('Product_Name'),
   p['Product_Name'], 
   _['totalPrice'] := sum(o['unitPrice'] * o['quantity']),
)

# Alternative to + or () for nullability
c['Customer_ID'] == _|o['Customer_ID']

# I still really LOVE the idea of equality on doing joins by default
# Maybe [:] appended actually compares the tables elementwise like occasionally expected
# But this just isn't the most common usage of the == between tables!

# Let's explore this in more depth!
cartesian_rows = []
for __, cust_row in customers.iterrows():
    for __, order_row in orders.iterrows():
        cartesian_rows += [{
            'customer_id_customers': cust_row['customer_id'],
            'customer_name': cust_row['customer_name'],
            'customer_id_orders': order_row['customer_id'],
            'order_id': order_row['order_id'],
            'amount': order_row['amount']
        }]

df = vl(cartesian_rows)

inner_join = df[df['customer_id_customers'][:] == df['customer_id_orders'][:]]

result = inner_join[['custom_id_customers', 'customer_name', 'order_id', 'amount']]



#---------------------------------------------------------------
### JOINS ###

# EXPLICIT INNER JOIN (PROGRAMATIC)
# Step 1: Create Cartesian product manually
cartesian_rows = []
for _, cust_row in customers.iterrows():
    for _, order_row in orders.iterrows():
        cartesian_rows.append({
            'customer_id_customers': cust_row['customer_id'],
            'customer_name': cust_row['customer_name'],
            'customer_id_orders': order_row['customer_id'],
            'order_id': order_row['order_id'],
            'amount': order_row['amount']
        })

cartesian_df = pd.DataFrame(cartesian_rows)

# Step 2: Filter where IDs match (inner join condition)
inner_join = cartesian_df[
    cartesian_df['customer_id_customers'] == cartesian_df['customer_id_orders']
]

# Step 3: Clean up columns
result = inner_join[['customer_id_customers', 'customer_name', 'order_id', 'amount']]
result.rename(columns={'customer_id_customers': 'customer_id'}, inplace=True)

#### Recreate Cartesian ####
# Boolean mask via cartesian
customer_mask = customers['customer_id'][:] == orders['customer_id'][:]
>>> [[F,F,F,F,F],[F,F,F,F,F],[F,T,F,F,F],[F,F,F,F,F],[F,F,F,T,F]]

customers[customer_mask] 
>>> {'customer_id': [3, 5],
     'customer_name': ['David', 'Betty']}

order_mask = orders['customer_id'][:] == customers['customer_id'][:]  # Transpose of earlier comparison
>>> [[F,F,F,F,F],[F,F,T,F,F],[F,F,F,F,F],[F,F,F,F,T],[F,F,F,F,F]]

orders[order_mask]
>>> {'order_id': [2, 4],
     'amount': [500, 800],
     'customer_id': [3, 5],
}

customers[customer_mask] >> orders[order_mask][~_('customer_id')] 

id = _('customer_id')    # Create specialized string object
def cartesian(u, v, on):
   return u[on][:] == v[on][:]

customers[cartesian(customers, orders, id)] >> orders[cartesian(orders, customers, id)][~id]

# Rove syntax
id = 'customer_id'
customers[.customer_id\1\ == orders.customer_id\1\] >> orders[.customer_id\1\ == customers.customer_id\1\][!'customer_id']
customers[_[id][:] == orders[id][:]] >> orders[_[id][:] == customers[id][:]][!id]

# customers
# customers.merge(orders, left_on='customer_id', right_on='customer_id', how='inner')

customers('customer_id') == orders('customer_id')
orders[orders['customer'] == customers['customer_id']][

#%%%%%%%%%%%%%

for idx, row in missing[core_columns].iterrows():
    exists = (drt[core_columns] == row.values).all(axis=1).any()

(drt[core_columns] == row).all(1).any(0)

(drt[core_columns] == row).all(1).any(0)

all(missing[:] in drt[core_columns])
(missing[:] in drt[core_columns]).all()
_all(missing[:] in drt[core_columns])

# Junction version approach!
_all(missing) in drt[core_columns]

### SPECIAL REGEX APPROACH ###
# You can circumvent need for a regex library
# If you simply define strings starting with a char as regex
# For example, the backtick character

/^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/
"`^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"

domain = r"[a-zA-Z0-9.-]+"
tld = r"[a-zA-Z]{2,}$"
name = r"^[a-zA-Z0-9._%+-]+"

_/(name + "@" + domain + r"\." + tld)
_/f'{name}@{domain}\\.{tld}'

name   = r"[a-zA-Z0-9._%+-]+"  # First.Middle.Last999+this%
domain = r"[a-zA-Z0-9.-]+"     # we-are-open247
tld    = r"\.[a-zA-Z]{2,}"     # .com, .io, .shop

_(f'^{name}@{domain}{tld}$')   # converts into regex object

#######################
####### PYSPARK #######

from pyspark.sql.functions import col, expr, when

# Example DataFrame
data = [("Alice", 1), ("Bob", 2)]
columns = ["name", "id"]
df = spark.createDataFrame(data, columns)

# Select columns
df.select("name", "id").show()

# Filter rows
df.filter(col("id") > 1).show()

# Conditional logic using when
df.select("name", when(col("id") == 1, "True").otherwise("False")).show()

### These are complex, verbose, and unpipable
df = __(columns, data)
df[['name', 'id']]
df[_['id'] > 1]
df[{_['id']: 1, _: 



######################
LIBRARY TERMS
Jux (to append/juxtapose)
Pipable (can be piped)

 .         _  _  _  _  _
 || |\/_|_/_\|_|| ||_ |_
_/|_|/\ | | ||  |_| _||_

######################
LIBRARY NAME IDEAS
Rove (like the language)
Volve (like evolve, a next step in Python evolution)
Underpy (taken)
Splace (like displace)

TIMEBOXING 
Timefly 
Timewide
Overworld
Timewheel
