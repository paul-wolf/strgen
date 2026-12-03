# API reference

This page is generated from the docstrings in the source code.

## `StringGenerator`

```{eval-rst}
.. autoclass:: strgen.StringGenerator
   :members: render, render_list, render_set, count, dump
   :no-undoc-members:
```

## Exceptions

```{eval-rst}
.. autoexception:: strgen.StringGenerator.SyntaxError

.. autoexception:: strgen.StringGenerator.UniquenessError
```

## `BufferedSecureRandom`

```{eval-rst}
.. autoclass:: strgen.BufferedSecureRandom
   :members: choices
```

## Module constants

`strgen.SHUFFLE_COUNT_BUDGET` caps the work `count()` will do for a `&` whose
operands vary. Past it, `count()` raises `NotImplementedError`. See
[count()](count.md).
