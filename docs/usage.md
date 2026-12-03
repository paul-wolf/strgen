# Usage

Throughout, we import the `StringGenerator` class as `SG`:

```python
from strgen import StringGenerator as SG
```

Render one string from a template:

```python
SG(template).render()
```

or a set of unique strings:

```python
SG(template).render_set(count)
```

- `template` is a string in the StringGenerator template language described
  on this page.
- `count` is the number of strings you want. `render_set()` returns a set of
  unique strings. Use `render_list(count)` if you need a list, which may contain
  duplicates unless you pass `unique=True`.

Example:

```pycon
>>> SG(r"[\l\d]{4:18}&[\d]&[\p]").render()
'LTZS4H)KjfLytP69A6d'
```

A template is a sequence of one or more of the following:

- *literal text*, for example `UID`
- a *character class*, for example `[a-z\s]`
- a *group*: literals, character classes and other groups, optionally
  separated by operators, in parentheses, for example `(UID[\d]{4}&[\w]{4})`

A character class can be followed by a *quantifier* such as `{8}` or `{4:8}`
to set the length of what it generates. Without a quantifier, a character class
produces exactly one character.

## Use raw strings

Write templates as raw strings, `r"..."`. Templates use backslashes for
character set codes and escapes, and in an ordinary Python string `\u` and `\U`
start Unicode escapes, so `"[\u]{8}"` is a Python syntax error. `r"[\u]{8}"`
works as intended.

Quantifiers use curly braces, so in an f-string you need to double them. Raw
f-strings work too:

```pycon
>>> x = "foo"
>>> SG(rf"[\d\u]{{1:20}}{x}").render()
'3Cfoo'
```

## Seeding

For reproducible results, for example in tests, pass a seed:

```python
SG(r"[\w]{20}", seed=1234).render_set(10000)
```

The seed can be any value accepted by Python's
[`random.seed()`](https://docs.python.org/3/library/random.html#random.seed),
including `0`. Seeded generators are not suitable for secrets. See
[Seeding and custom randomization](randomizer.md).

## Literal: `<any string>`

Any literal text, for example:

```text
orderno
```

[Special characters](#special-characters-and-escaping) must be escaped with a
backslash.

## Character class: `[<class specification>]`

As in regular expressions, a character class is a set of characters, with
hyphens for ranges:

```text
[a-zA-Z0-9_]
```

This picks one character from the lowercase and uppercase letters, the digits
and the underscore. For more than one character, add a quantifier:

```text
[a-zA-Z0-9_]{8}
```

Character set codes are shortcuts for common sets. This renders in exactly the
same way as the previous example:

```text
[\w]{8}
```

## Character set codes

| Code        | Characters                                         |
|-------------|----------------------------------------------------|
| `\d`        | digits, `0-9`                                      |
| `\w`        | `_`, ASCII letters and digits                      |
| `\l`        | ASCII letters, `a-z` and `A-Z`                     |
| `\c`        | lowercase ASCII letters, `a-z`                     |
| `\u` / `\U` | uppercase ASCII letters, `A-Z`                     |
| `\h`        | hex digits, `0-9`, `a-f` and `A-F`                 |
| `\o`        | octal digits, `0-7`                                |
| `\p`        | ASCII punctuation                                  |
| `\s`        | whitespace (space, tab, newline and so on)         |
| `\W`        | whitespace and punctuation                         |
| `\r`        | printable: digits, letters, punctuation, whitespace |

Codes and ranges can be combined freely in one class, for example `[a-f\d_]`.

## Quantifier: `{x:y}`

`x` is the lower bound and `y` the upper bound of the length. A quantifier must
follow its character class immediately, with no space in between.

```text
[\w]        # one word character (no quantifier)
[\w]{8}     # exactly 8 word characters
[\w]{0:8}   # between 0 and 8 word characters
[\w]{:8}    # the same as {0:8}
[\w]{4-8}   # a hyphen works as well as a colon
[a-z0-9_!@] # ranges and single characters can be mixed
```

The range must be closed: `{4:}` raises `SG.SyntaxError`, and so does a
reversed range such as `{8:4}`.

For example, `[a-z]{4}|[0-9]{4}` produces either four lowercase letters or
four digits, and `[abc]` always produces exactly one of `a`, `b` or `c`.

## Weighting with repeated characters

Every character in a class is equally likely to be picked, so a larger set is
picked from more often. This class produces more letters than digits, because
there are 52 letters and only 10 digits:

```text
[\l\d]
```

Repeating a code or character increases its weight. Here each digit appears
four times in the class, so a digit comes up 40 times in 92 rather than 10 in
62:

```text
[\l\d\d\d\d]
```

Overlapping character set codes weight the result in the same way, even when
you did not mean them to. Every code and range is added to the class in full,
so a character that belongs to two of them appears twice:

```text
[\l\u]
```

Here `\l` already contains the uppercase letters, so `\u` adds a second copy of
each. Every uppercase letter is twice as likely as any lowercase letter, and two
thirds of the output is uppercase rather than half. Ranges overlap in the same
way: `[a-z\c]` holds two copies of each lowercase letter. `count()` reflects
this weighting too (see [count()](count.md)).

## Data sources

The `${varname}` syntax inserts a value you supply. Pass `varname` as a keyword
argument to `render()`, `render_list()` or `render_set()`:

```pycon
>>> SG("William of ${names}").render(names=["Orange", "Normandy", "Ockham"])
'William of Ockham'
>>> SG("You have ${chances} chances").render(chances=list(range(1000)))
'You have 512 chances'
```

What gets inserted depends on the type of the value:

- **list or tuple**: StringGenerator picks one item at random.
- **set or frozenset**: one member at random. With a seed, the result is
  reproducible as long as the members can be sorted.
- **callable**: StringGenerator calls it and inserts whatever it returns. Any
  randomization is up to the callable. If it returns a list, the whole list is
  inserted as a string.
- **generator or other iterator**: the next value.
- **anything else**: the value converted with `str()`.

```pycon
>>> import random
>>> SG("William of ${names}").render(names=lambda: random.choice(["Orange", "Normandy", "Ockham"]))
'William of Orange'
```

A callable could, for instance, fetch a random value from a database.

If the keyword argument is missing, the source renders as an empty string.

In an f-string, double the curly braces of the source name:

```pycon
>>> x = "William of "
>>> SG(f"{x}${{names}}").render(names=["Orange", "Normandy", "Ockham"])
'William of Orange'
```

## Groups: `(<group specification>)`

A group is a collection of literals, character classes or other groups in
parentheses, optionally separated by the OR operator `|` or the shuffle
operator `&`.

## OR operator

The `|` operator picks one of its operands at random, each with an equal
chance, and ignores the others.

## Shuffle operator

The `&` operator combines the characters of its operands and shuffles them.
This is the operator for password rules such as "6 to 10 letters, two or more of
them digits":

```text
[\l]{6:10}&[\d]{2}
```

Literals and groups are shuffled along with the rest:

```pycon
>>> SG("foo&bar").render()
'oboarf'
```

## Concatenation and operators

Classes, literals and groups in sequence are concatenated in the order they
occur. The `|` and `&` operators bind the operands immediately to their left
and right:

```pycon
>>> SG(r"[\d]{8}xxx&yyy").render()
'99008763yyxxxy'
```

The digits come first, as written. The template is equivalent to:

```text
[\d]{8}(xxx&yyy)
```

See [Syntactical details](syntax.md) for more on how operators group.

## Special characters and escaping

There are fewer special characters than in regular expressions:

```text
[ ] { } ( ) | & $ \
```

Escape them with a backslash to use them as literals. All other characters are
literals. The hyphen `-` is special only inside a character class.

To produce a literal backslash, escape it with another backslash: `r"a\\b"`
renders as `a\b`. In an ordinary (non-raw) Python string you need four
backslashes for the same result, `"a\\\\b"`, which is another reason to use raw
strings. If you use a template in a shell command or script, also allow for
your shell's quoting rules.

## Spaces

Spaces are literal characters, so do not put spaces in a template unless you
want them in the output:

```pycon
>>> SG("(zzz & yyy)").render()
'y  zzyyz'
```

## Errors

Malformed templates raise `SG.SyntaxError` when the template is parsed, for
example an unbalanced parenthesis, an unescaped `{` or `}`, a space between a
class and its quantifier, an empty class `[]` or a reversed quantifier.

A few inputs are deliberately accepted for backward compatibility:

- An unterminated class such as `[ab` renders zero or one character from the
  class.
- A trailing backslash is ignored.
- A missing `${source}` renders as an empty string.

## Uniqueness

`render_set()` always returns unique strings, and `render_list(count,
unique=True)` returns a list of unique strings. Prefer `render_set()` unless
you need a list or a progress callback. See
[render_set() vs. render_list()](render_set.md).

A template may not be able to produce as many unique strings as you ask for:

```python
SG("[0-1]").render_list(100, unique=True)
```

Only two distinct strings exist, so this raises `SG.UniquenessError`. Neither
method checks this up front. `render_list()` gives up after `count * 10`
attempts in total, so the example above tries 1,000 times before raising. The
factor of 10 is the `uaf` argument to `StringGenerator()`. `render_set()` gives
up when many draws in a row add nothing new.
