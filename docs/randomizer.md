# Seeding and custom randomization

## Seeding

For consistent results, for example in tests, use the `seed` option:

```pycon
>>> SG(r"[\w]{10}&[\d]{10}", seed=4318).render_list(10)
['qix8tW4u188389tFe835',
 '0u7r88n7z3tB5y3F9zn5',
 '2131K8l303032fm40B7T',
 '93x232W68L626475Sju6',
 '1hCP8Xl959H90149978i',
 '0V5w8127842sakg349jX',
 '7Cks8rz4W735x9Q6K3h0',
 '1Aj4548N60SKSS4c7285',
 '1A1S23M622s69b5I93Jt',
 '9o09XRDcj9502jo54G74']
```

Run it again with the same seed and you get exactly the same list.

Without a seed, StringGenerator uses `random.SystemRandom`, which draws from the
operating system's cryptographically secure entropy source. With a seed, it uses
`random.Random` (the Mersenne Twister) seeded with your value, so the output is
the same every time. Any value `random.seed()` accepts works, including `0`.

Seeded output is predictable by design, so never use a seed for passwords,
tokens or anything else that must stay secret.

## Fast, secure generation

`random.SystemRandom` is cryptographically secure, but it reads from the
operating system's entropy pool on every draw: one system call per random value.
For large batches, for example `render_set(1000000)`, that overhead dominates.

`BufferedSecureRandom` solves this. It draws the same `os.urandom` entropy as
`SystemRandom` (each byte used once and never stretched by a userspace
generator) but reads it in bulk, so the system call is shared across many
values. It is as secure as `SystemRandom` and several times faster for bulk
generation. You can reach it without an extra import as
`StringGenerator.BufferedSecureRandom`:

```python
from strgen import StringGenerator as SG

sg = SG(r"[\w\p]{32}", randomizer=SG.BufferedSecureRandom())
tokens = sg.render_set(50000)
```

Being entropy-based, it ignores any seed. One instance can be shared between
threads, and across `os.fork()`: a forked child discards the buffer it
inherited, so parent and child never produce the same bytes.

One trade-off: it holds up to 1 MB of not-yet-used random bytes in memory (set
by the `bufsize` argument). Anyone who can read the process's memory could
predict the next values drawn. `SystemRandom` keeps no such buffer.

If you do not need cryptographic randomness at all, for example for test data,
a seed or a plain `random.Random` uses the faster Mersenne Twister. Choose
according to your needs:

| Randomizer                          | Relative speed | Cryptographically secure |
|-------------------------------------|----------------|--------------------------|
| `seed=...` or `random.Random()`     | fastest        | no                       |
| `SG.BufferedSecureRandom()`         | fast           | yes                      |
| `random.SystemRandom()` (default)   | slowest        | yes                      |

## Custom random class

You can also pass your own random number generator as `randomizer`.
StringGenerator currently uses these methods:

- `choice()`
- `choices()`
- `randint()`
- `shuffle()`

They must take the same arguments and return the same types as the methods of
Python's [`random.Random`](https://docs.python.org/3/library/random.html). If
any of them is missing, `StringGenerator()` raises `TypeError` straight away.

The simplest way to get this right is to subclass `random.Random`, as
`BufferedSecureRandom` does. Future versions of StringGenerator may use other
methods of `Random`, so a subclass is safer than a class that implements only
these four.
