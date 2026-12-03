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

### A nested example

The grouping rule matters most in templates with several levels of choices,
where the options at one level depend on what was chosen at the level above.
Take hostnames built from an environment, a region and zone, and a role. Written
the way you would write a regular expression, the template looks like this:

```pycon
>>> t = (
...     r"(prod|stage)-(eu-(west-(1|2|3)|central-1)|us-(east-(1|2)|west-2)"
...     r"|ap-(south-1|northeast-(1|2)))-(web|api|db-(primary|replica-[1-3]))[0-9]{2}"
... )
>>> SG(t).render_list(4)
['stage-eu-us-east-1northeast-1-db-replica-249', 'prod-eu-west-central-1ap-south-12-apiprimary150', 'stage-eu-us-east-west-2south-12-db-replica-174', 'stage-eu-west-central-1east-west-2south-11-apiprimary248']
>>> SG(t).count()
288000
```

Each `|` has taken one element on each side:

- In `west-(1|2|3)|central-1` the operands are the group `(1|2|3)` and the
  literal `central-1`. The literal `west-` is outside the choice and always
  appears, hence `west-central-1`.
- In `eu-(...)|us-(...)|ap-(...)` the operands are the group after `eu-` and
  the literal `us-`, then the group after `us-` and the literal `ap-`. The
  literal `eu-` and the group after `ap-` always appear.
- `web|api|db-` is a choice of three literals, and the group
  `(primary|replica-[1-3])` that follows it always appears, hence `apiprimary`.

To get the intended result, put every alternative that is more than one element
in its own parentheses. That is two levels of parentheses for each level of
choice: one around each alternative and one around the alternation:

```pycon
>>> t = (
...     r"(prod|stage)-((eu-((west-(1|2|3))|(central-1)))|(us-((east-(1|2))|(west-2)))"
...     r"|(ap-((south-1)|(northeast-(1|2)))))-((web)|(api)|(db-((primary)|(replica-[1-3]))))[0-9]{2}"
... )
>>> SG(t).render_list(4)
['stage-us-west-2-web92', 'prod-us-west-2-api42', 'prod-ap-south-1-db-primary98', 'prod-eu-central-1-web01']
>>> SG(t).count()
12000
```

That is 2 environments × 10 zones × 6 roles × 100 suffixes. `count()` is a
quick way to check a template like this: a total larger than you expect usually
means an alternative is missing its parentheses.
