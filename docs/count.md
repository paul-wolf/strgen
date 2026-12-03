# `StringGenerator.count()`

`count()` returns the number of potential outcomes of a template, calculated
mathematically rather than by generating them. Read
[Limitations](#limitations) before relying on it as the number of distinct
strings.

How many strings five characters long can we make from uppercase ASCII letters
and digits?

```pycon
>>> SG(r"[\u\d]{5}").count()
60466176
```

Because:

```pycon
>>> len("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") ** 5
60466176
```

Another example:

```pycon
>>> SG(r"[abc]{1:3}|[\d]{2}|[\l]{3}").count()
140747
>>> (3**1 + 3**2 + 3**3) + 10**2 + 52**3
140747
```

You can check the result by generating every outcome. First count them:

```pycon
>>> SG(r"[abc]{5}").count()
243
```

Then produce every one:

```pycon
>>> len(SG(r"[abc]{5}").render_list(243, unique=True))
243
```

Ask for 244 unique results and there is an error:

```pycon
>>> SG(r"[abc]{5}").render_list(244, unique=True)
Traceback (most recent call last):
  ...
strgen.StringGenerator.UniquenessError: couldn't satisfy uniqueness
```

`render_list()` does not calculate the count and refuse up front. It tries to
produce the results and gives up after a certain number of attempts.
`render_set()` does not check up front either: it raises only after many draws
in a row produce nothing new (see [render_set()](render_set.md)).

Remember that every specified character is counted, even if it repeats another
character in the class:

```pycon
>>> SG("[xxxxxxxxxxxx]{10}").count()
61917364224
```

## Limitations

`count()` returns the size of the *generation sample space*: the number of ways
the template can be filled in. This equals the number of distinct strings only
when the assumptions below hold. Where they do not, `count()` overcounts the
distinct results. The shuffle operator is the exception: it is counted as
distinct strings (see below).

### Duplicate characters in a class

As shown above, every specified character is counted even if it repeats another
character in the class: the alphabet size is the length of the class, not the
number of *distinct* characters.

```pycon
>>> SG(r"[0-9\d]{2}").count()  # 20 ** 2, but only 100 distinct results
400
```

This mirrors rendering, where repeated characters are simply more likely to be
chosen, so the number reflects that weighting rather than the distinct results.

### Overlapping alternation

For alternation (`|`), `count()` adds up the size of each branch. That equals
the number of distinct results only when the branches cannot produce the same
string. Overlapping branches overcount:

```pycon
>>> SG(r"[ab]|[ab]").count()  # 2 + 2, but only 2 distinct results
4
```

### Variable-length parts in a sequence

A sequence multiplies the counts of its parts. When parts can vary in length,
two different fillings can join into the same string, and that string is
counted twice:

```pycon
>>> SG(r"[a]{0:1}[a]{0:1}").count()  # "", "a" (two ways), "aa": only 3 distinct
4
```

### The shuffle operator

The shuffle operator (`&`) permutes together the characters produced by all of
its operands. `count()` gives the number of *distinct* strings it can produce.
When every operand is fixed (it has exactly one possible value), this is the
number of arrangements of a known set of characters:

```pycon
>>> SG(r"1&abc").count()  # distinct arrangements of "1abc" = 4!
24
```

Operands that vary are counted exactly too. A string counts if its characters
can be shared out among the operands, each operand getting a length it allows
and only characters from its own class:

```pycon
>>> SG(r"[ab]&[bc]").count()  # ab ba ac ca bb bc cb
7
>>> SG(r"[ab]&[ab]").count()  # aa ab ba bb
4
>>> SG(r"[\w\p]{10}&[\p]{2}").count()
452712008749262032601088
```

Because a `&` counts distinct strings, none of the assumptions above apply
inside it. Each class is taken as a *set* of characters, a string counts once
however many ways the operands could produce it, and `|` inside a `&` counts a
string once if any choice of branches can produce it. For a class with repeats
this differs from the generation space used elsewhere:

```pycon
>>> SG(r"[aab]").count()  # generation space: three ways to fill the class
3
>>> SG(r"[aab]&c").count()  # distinct strings: ac ca bc cb
4
```

Counting a `&` whose operands vary takes work that grows quickly with the number
of overlapping operands and the width of their length ranges. Past a fixed
budget (`strgen.SHUFFLE_COUNT_BUDGET`), `count()` raises `NotImplementedError`
rather than run for minutes, and `dump()` shows the count as `n/a`:

```pycon
>>> SG(r"[ab]{0:9}&[bc]{0:9}&[cd]{0:9}&[de]{0:9}").count()
Traceback (most recent call last):
  ...
NotImplementedError: count() for this '&' would take 5690800 steps, over the budget of 200000 set by strgen.SHUFFLE_COUNT_BUDGET
```

### Source variables

`count()` cannot count a `${somevariable}` source, because the variable may be
a callable or a list whose size is unknown. It raises `NotImplementedError`.
