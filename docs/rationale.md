# Rationale and design goals

In Python, the need to generate random strings comes up often and is usually
met with something like this:

```python
import random
import string

mykey = "".join(random.choice(string.ascii_uppercase + string.digits) for x in range(10))
```

This generates a 10-character string of uppercase letters and digits. The
approach gets cumbersome as soon as real-world requirements are added. Take a
typical password rule: "a password shall have 6 to 20 characters, of which at
least one must be a digit and at least one must be a special character". The
code above becomes much more complicated, and changing the requirements later
is error-prone.

The equivalent of the snippet above with StringGenerator:

```python
from strgen import StringGenerator as SG

SG(r"[\u\d]{10}").render()
```

StringGenerator is more compact, flexible and capable than the hand-written
approach:

- It uses a cryptographically secure random source by default, with faster
  options when you need them (see
  [Seeding and custom randomization](randomizer.md)).
- You can change the specification (the template) with little effort and
  without introducing hard-to-test code paths.
- It covers a broad set of uses: unique ids, unique file names, vouchers, test
  data and so on.
- The template syntax is easy to learn for anyone familiar with regular
  expressions, while being much simpler.
- It supports Unicode: any character can appear in a literal or a class.
- It offers a standard way to express common requirements. The password rule
  above is:

  ```text
  [\l\d]{4:18}&[\d]&[\p]
  ```

The package is designed with these goals in mind:

- Provide an abstract template language that does not depend on a specific
  implementation language.
- Have no dependencies beyond the standard library.
- Keep the syntax as simple as possible while being useful.
- Strike the right balance between ease of implementation and ease of use.
- Stay superficially similar to regular expressions, so developers can pick up
  the syntax quickly.
- Support non-ASCII languages (Unicode).
