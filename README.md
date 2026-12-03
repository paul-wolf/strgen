# strgen

[![Python package](https://github.com/paul-wolf/strgen/actions/workflows/main.yml/badge.svg)](https://github.com/paul-wolf/strgen/actions/workflows/main.yml)
[![Documentation Status](https://readthedocs.org/projects/strgen/badge/?version=latest)](https://strgen.readthedocs.io/en/latest/?badge=latest)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/StringGenerator?color=brightgreen)](https://pypi.org/project/StringGenerator/)
[![PyPI Version](https://badge.fury.io/py/StringGenerator.svg)](https://badge.fury.io/py/StringGenerator)

[Full documentation](https://strgen.readthedocs.io)

<!-- intro-start -->

Generate test data, unique ids, passwords, vouchers or other randomized
textual data very quickly using a template language. The template language is
superficially similar to regular expressions, but instead of defining how to
match or capture strings, it defines how to generate randomized strings.

A random string of 30 word characters:

```pycon
>>> from strgen import StringGenerator as SG
>>> SG(r"[\w]{30}").render()
'nHwLMd_Zpn9CZDNiM1FTPdUKra1CS2'
```

A password policy such as "12 characters, at least two of them punctuation" is
one short template. The `&` operator shuffles its operands together, so the two
punctuation characters can land anywhere:

```pycon
>>> SG(r"[\w\p]{10}&[\p]{2}").render()
"`C`e4h;'4&=!"
```

Plausible fake email addresses for test data:

```pycon
>>> SG(r"[\c]{10}.[\c]{5:10}@[\c]{3:12}.(com|net|org)").render()
'yybcvtripp.rzquwnjyn@wjy.net'
```

50,000 unique secure tokens:

```python
secure_tokens = SG(r"[\w\p]{32}").render_set(50000)
```

## Installation

```shell
pip install StringGenerator
```

StringGenerator requires Python 3.10 or later and has no dependencies beyond the
standard library. For Python 3.7 to 3.9 use version 0.5.1, and for Python 2.7
use version 0.3.4.

## Why not just `random.choice`?

The usual hand-written alternative looks like this:

```python
my_secret_key = "".join(random.choice(string.ascii_uppercase + string.digits) for x in range(30))
```

That code is:

1. Hard to read, even at this simple level.
2. Hard to change safely. Modest additions to the requirements need
   unreasonably verbose code.
3. Not suitable for secrets: `random.choice` uses the Mersenne Twister, which
   is predictable. StringGenerator uses a cryptographically secure source by
   default.
4. Unable to guarantee that characters from a given set occur at all.
5. Hard to trace back to requirements ("must be between x and y in length and
   have characters from sets Q, R and S").

## Secure by default, fast when you need it

By default `StringGenerator` uses `random.SystemRandom`, which is
cryptographically secure and reads from the operating system's entropy pool on
every draw. That is the right default for passwords, keys and tokens, but the
per-draw system call makes very large batches slow. For large batches there are
two faster options:

- If you **do** need cryptographic randomness, use `BufferedSecureRandom`. It
  draws the same `os.urandom` entropy as `SystemRandom` but reads it in bulk,
  making secure bulk generation several times faster:

  ```python
  SG(r"[\w\p]{32}", randomizer=SG.BufferedSecureRandom()).render_set(50000)
  ```

- If you do **not** need cryptographic randomness (test data, for example),
  pass a seed to get the faster, reproducible Mersenne Twister:

  ```python
  SG(r"[\d]{10}", seed=1).render_set(1_000_000)
  ```

## License

Released under the BSD license.

## Acknowledgements

Thanks to Robert LeBlanc, who caught some important errors in escaping special
characters, and to Andreas Motl for the progress callback.

Original author: paul.wolf@yewleaf.com

<!-- intro-end -->
