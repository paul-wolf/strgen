# Installation

Install from PyPI:

```shell
pip install StringGenerator
```

StringGenerator requires Python 3.7 or later. There are no dependencies beyond
the Python standard library.

Support for Python 2 was dropped in version 0.4.0. If you still need Python 2.7,
use version 0.3.4.

## Development

To run the tests or work on the package, create a virtual environment and
install the development requirements:

```shell
python -m venv .venv && source .venv/bin/activate
pip install --upgrade pip
pip install -e . -r requirements.txt
pytest
```

Some of the tests use [Hypothesis](https://github.com/HypothesisWorks/hypothesis)
to generate random templates and check them against an independent model.

To build this documentation locally:

```shell
pip install -r docs/requirements.txt
make -C docs html
```

The pages are Markdown, read by Sphinx through
[MyST-Parser](https://myst-parser.readthedocs.io). The built site is in
`docs/_build/html/index.html`.
