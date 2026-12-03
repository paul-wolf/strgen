# Debugging

Call `dump()` on a generator to print useful information:

- the version of StringGenerator
- the version of Python
- the class used for random numbers
- the parse tree
- the number of potential outcomes (see [count()](count.md)), or `n/a` where
  it cannot be counted
- an example result

The output looks something like this:

```pycon
>>> SG(r"[\w]{8}&xyz|(zzz&yyy)", seed=7).dump()
StringGenerator version: 0.6.0
Python version: 3.10.12 (main, Aug 31 2026, 10:18:17) [GCC 11.4.0]
Random method provider class: Random
Sequence
SequenceOR
    SequenceAND
        CharacterSet: start=-1, cnt=8, chars=_abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789
        Literal: xyz
    Sequence
        SequenceAND
            Literal: zzz
            Literal: yyy
Potential outcome count: 202973571349057826
Example result:
'yzyzyz'
```

`dump()` prints everything except the example result, which it returns. Pass
`cnt` to get a list of that many results instead of one.

The parse tree shows how the template was grouped. Here `&` binds `[\w]{8}` and
`xyz`, and `|` chooses between that and the parenthesized group. In a
`CharacterSet` line, `start=-1` means a fixed length of `cnt` characters;
otherwise the length ranges from `start` to `cnt`.
