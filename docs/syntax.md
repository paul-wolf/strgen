# Syntactical details

The grammar is tolerant: StringGenerator tries to produce something unless a
template is genuinely ambiguous or malformed.

## The shuffle operator

The shuffle operator `&` produces a permutation, without replacement, of the
characters from all its operands.

It is most useful as a binary operator, but it also works as a unary one. These
all do the same thing:

```python
SG("123456789&").render()
SG("&123456789").render()
SG("&123456789&").render()
```

## The OR operator

The binary `|` operator does not raise an error if there is only one operand:

```python
SG("1|")
```

or if there is a trailing operator:

```python
SG("1|2|3|")
```

## How operators group

An operator binds the operands immediately to its left and right, and a
character class that follows a literal starts a new element. So this produces
two-character strings, a digit from the alternation followed by a letter:

```pycon
>>> SG("1|2|3[abc]").render_list(10)
['1b', '1a', '2c', '2b', '1a', '1c', '2b', '1c', '2c', '1b']
```

With another `|` before the class, the class becomes a fourth alternative, so
this produces exactly one of `1`, `2`, `3`, `a`, `b` or `c`:

```pycon
>>> SG("1|2|3|[abc]").render_list(10)
['2', '1', '3', '1', 'c', 'b', '2', '1', 'a', 'b']
```

Without square brackets, `abc` is a literal and one of the four alternatives:

```pycon
>>> SG("1|2|3|abc").render_list(10)
['2', '1', '3', '1', 'abc', 'abc', 'abc', 'abc', '2', '1']
```

The same applies to the left-hand side. Each operand is a single element: one
literal, one character class with its quantifier, one `${source}` or one
group. A literal is a whole run of ordinary or escaped characters, so `abc|def`
chooses between `abc` and `def` as you would expect. But an alternative made of
more than one element is not taken as a unit. Here only the class `[xy]` is an
operand of `|`; `ab` is always produced, followed by `x`, `y` or `cd`:

```pycon
>>> SG("(ab[xy]|cd)").render_list(6)
['abx', 'abcd', 'abcd', 'abx', 'abx', 'abcd']
```

Put such an alternative in its own parentheses to make it one operand:

```pycon
>>> SG("((ab[xy])|cd)").render_list(6)
['abx', 'cd', 'cd', 'abx', 'abx', 'cd']
```

The shuffle operator groups the same way. In `ab[xy]&cd` only the class is
shuffled with `cd`, and every result starts with `ab`; write `(ab[xy])&cd` to
shuffle all five characters.

When in doubt, use parentheses to make the grouping explicit, for example
`(1|2|3)[abc]` or `((ab[xy])|cd)`.
