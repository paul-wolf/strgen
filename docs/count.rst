``StringGenerator.count()``
===========================

    Note this feature is experimental and not fully tested at this time. It will
    probably not work for more complicated patterns. 

``count()`` is a somewhat experimental feature that shows the potential unique
outcomes for a template pattern.

How many unique strings can we generate that are five characters long using
upper case ascii and digits:

.. code:: python

    In [18]: SG(r'[\u\d]{5}').count()
    Out[18]: 60466176

Because:

.. code:: python

    In [17]: len("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") ** 5
    Out[17]: 60466176

Another example:

.. code:: python

    In [116]: SG(r'[abc]{1:3}|[\d]{2}|[\l]{3}').count()
    Out[116]: 140747
    
    In [117]: (3**1 + 3**2 + 3**3) + 10**2 + 52**3
    Out[117]: 140747
    
This method calculates the potential unique results mathematically, but we can
count every instance "manually" as well. First count how many we could get:

.. code:: python

    In [19]: SG(r'[abc]{5}').count()
    Out[19]: 243

Produce every potential outcome:

.. code:: python

    In [28]: d = SG(r'[abc]{5}').render_list(243, unique=True)

    In [29]: len(d)
    Out[29]: 243

If we try to get 244 unique results, there will be an error:

.. code:: python

    In [22]: SG(r'[abc]{5}').render_list(244, unique=True)

    ---------------------------------------------------------------------------
    ...
    UniquenessError: couldn't satisfy uniqueness

It does not mathematically calculate and then raise an error. It tries to
produce the results and gives up after trying a certain number of times.
``render_set()`` does not check up front either: it raises only after many
draws in a row produce nothing new (see :doc:`render_set`).

One important thing to remember is each specified character is counted,
even if it repeats another character in the sequence:

.. code:: python

    In [71]: SG("[xxxxxxxxxxxx]{10}").count()
    Out[71]: 61917364224

Limitations
-----------

``count()`` returns the size of the *generation sample space*: the number of
ways the template can be filled in. This equals the number of distinct strings
only when the assumptions below hold. Where they do not, ``count()`` overcounts
the distinct results. The shuffle operator is the exception: it is counted as
distinct strings (see below).

Duplicate characters in a class
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

As shown above, every specified character is counted even if it repeats another
character in the class: the alphabet size is ``len(chars)``, not the number of
*distinct* characters.

.. code:: python

    In [1]: SG(r"[0-9\d]{2}").count()
    Out[1]: 400          # 20 ** 2, but only 100 distinct results

This mirrors rendering, where repeated characters are simply more likely to be
chosen, so the number reflects that weighting rather than the distinct results.

Overlapping alternation
~~~~~~~~~~~~~~~~~~~~~~~~~

For alternation (``|``), ``count()`` sums the size of each branch. That equals
the number of distinct results only when the branches cannot produce the same
string. Overlapping branches overcount:

.. code:: python

    In [2]: SG(r"[ab]|[ab]").count()
    Out[2]: 4           # 2 + 2, but only 2 distinct results

Variable-length parts in a sequence
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A sequence multiplies the counts of its parts. When parts can vary in length,
two different fillings can join into the same string, and that string is
counted twice:

.. code:: python

    In [3]: SG(r"[a]{0:1}[a]{0:1}").count()
    Out[3]: 4           # "", "a" (two ways), "aa": only 3 distinct results

The shuffle operator
~~~~~~~~~~~~~~~~~~~~~~

The shuffle operator (``&``) permutes together the characters produced by all of
its operands. ``count()`` gives the number of *distinct* strings it can produce.
When every operand is fixed -- it has exactly one possible value -- this is the
number of arrangements of a known set of characters:

.. code:: python

    In [4]: SG(r"1&abc").count()
    Out[4]: 24         # distinct arrangements of "1abc" = 4!

Operands that vary are counted exactly too. A string counts if its characters
can be shared out among the operands, each operand getting a length it allows
and only characters from its own class:

.. code:: python

    In [5]: SG(r"[ab]&[bc]").count()
    Out[5]: 7          # ab ba ac ca bb bc cb

    In [6]: SG(r"[ab]&[ab]").count()
    Out[6]: 4          # aa ab ba bb

    In [7]: SG(r"[\w\p]{10}&[\p]{2}").count()
    Out[7]: 452712008749262032601088

Because a ``&`` counts distinct strings, none of the assumptions above apply
inside it. Each class is taken as a *set* of characters, a string counts once
however many ways the operands could produce it, and ``|`` inside a ``&``
counts a string once if any choice of branches can produce it. For a class
with repeats this differs from the generation space used elsewhere:

.. code:: python

    In [8]: SG(r"[aab]").count()
    Out[8]: 3          # generation space: three ways to fill the class

    In [9]: SG(r"[aab]&c").count()
    Out[9]: 4          # distinct strings: ac ca bc cb

Counting a ``&`` whose operands vary takes work that grows quickly with the
number of overlapping operands and the width of their length ranges. Past a
fixed budget (``strgen.SHUFFLE_COUNT_BUDGET``) ``count()`` raises
``NotImplementedError`` rather than run for minutes, and ``dump()`` shows the
count as ``n/a``:

.. code:: python

    In [10]: SG(r"[ab]{0:9}&[bc]{0:9}&[cd]{0:9}&[de]{0:9}").count()
    ---------------------------------------------------------------------------
    NotImplementedError: count() for this '&' would take 5690800 steps ...

Source variables
~~~~~~~~~~~~~~~~~~

``count()`` cannot count a ``${somevariable}`` source, because the variable may
be a callable or list whose size is unknown. It raises ``NotImplementedError``.

