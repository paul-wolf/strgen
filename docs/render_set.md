# `render_set()` vs. `render_list()`

Both methods generate many strings at once.

`render_set(count)` returns a `set` of `count` unique strings. It is the method
to use for unique ids, tokens and vouchers.

`render_list(count)` returns a list, which may contain duplicates unless you
pass `unique=True`. It also accepts a `progress_callback` (see
[Progress callback](progress.md)), which `render_set()` does not.

The two run at about the same speed. On a typical laptop, 100,000 unique
20-character strings take about a second with the default secure randomizer:

```python
tokens = SG(r"[\w]{20}").render_set(100000)
```

For much larger batches, the default `random.SystemRandom` becomes the
bottleneck, because it makes a system call for every draw. If you need
cryptographic security, pass `SG.BufferedSecureRandom()` as the `randomizer`.
If you do not, a seed is faster still. Roughly, for the example above:

| Randomizer                    | Time     |
|-------------------------------|----------|
| default (`SystemRandom`)      | ~0.9 s   |
| `SG.BufferedSecureRandom()`   | ~0.2 s   |
| `seed=1`                      | ~0.15 s  |

See [Seeding and custom randomization](randomizer.md) for the trade-offs.

## When a template can't produce enough strings

A template may not be able to produce as many unique strings as you ask for.
This pattern has only 9 × 9 × 9 = 729 possible results:

```pycon
>>> SG("[123456789]{3}").render_list(800, unique=True)
Traceback (most recent call last):
  ...
strgen.StringGenerator.UniquenessError: couldn't satisfy uniqueness
```

`render_list()` gives up after `count * 10` attempts in total.

`render_set()` does not check up front whether the request is feasible either.
Instead, if many draws in a row (`unique_attempts_factor` times the larger of
`count` and 1000) produce nothing new, it gives up rather than looping forever:

```pycon
>>> SG("[123]{2}").render_set(100)  # only 9 distinct strings exist
Traceback (most recent call last):
  ...
strgen.StringGenerator.UniquenessError: couldn't satisfy uniqueness: 10010 draws in a row added no new string (have 9 of 100)
```

## Seeding

The `seed` parameter works the same way with `render_set()`. Two generators
with the same seed produce the same set:

```pycon
>>> sorted(SG(r"[\u\d]{46}", seed=100).render_set(5))
['1SKVTM4NR136XJ46Z1SRUFY5F1ZEBVHLWX0UMAEGSZHO7O',
 'CKXW43MYP0G9AWM2F6A0ZSGNQHF4TJWWEVVDK5UIOQZ4DB',
 'FQ1Z0P2TCQB78ML1HGGMW8H8T63FXEAO1UG46IQW6ET8VZ',
 'PAFDDWDU8F1VG80N5D44E626K02MBASTEWBRSHB64VBS81',
 'ZWXRTZF25BHIDFXEC8OTRMQGUJFHO7V9OJZG9OJJK79UIA']
>>> SG(r"[\u\d]{46}", seed=100).render_set(5) == SG(r"[\u\d]{46}", seed=100).render_set(5)
True
```
