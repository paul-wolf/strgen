# Installation

Install from PyPI:

```shell
pip install StringGenerator
```

StringGenerator requires Python 3.10 or later. There are no dependencies beyond
the Python standard library.

Older Python versions need an older release:

- Python 3.7 to 3.9: version 0.5.1 (`pip install "StringGenerator==0.5.1"`)
- Python 2.7: version 0.3.4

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
