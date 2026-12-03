# Sphinx configuration for the StringGenerator documentation.
# Pages are written in Markdown (MyST); see https://myst-parser.readthedocs.io

import datetime
import os
import sys

# Make the package importable for autodoc and for reading the version.
sys.path.insert(0, os.path.abspath(".."))

import strgen  # noqa: E402

# -- Project information -----------------------------------------------------

project = "StringGenerator"
author = "Paul Wolf"
copyright = f"2013-{datetime.date.today().year}, {author}"
release = strgen.__version__
version = ".".join(release.split(".")[:2])

# -- General configuration ---------------------------------------------------

extensions = [
    "myst_parser",
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx_rtd_theme",
]

source_suffix = {".md": "markdown"}

# Generate anchors for headings down to ### so pages can link to sections,
# e.g. [limitations](count.md#limitations).
myst_heading_anchors = 3

autodoc_member_order = "bysource"
napoleon_google_docstring = True
napoleon_numpy_docstring = False

templates_path = ["_templates"]
exclude_patterns = [".venv", "_build", "Thumbs.db", ".DS_Store"]

# -- HTML output -------------------------------------------------------------

html_theme = "sphinx_rtd_theme"

# Publish llms.txt (kept in the repo root) next to the built pages, e.g. /en/latest/llms.txt.
html_extra_path = ["../llms.txt"]

# Show the build time in every page footer ("Last updated on ...").
html_last_updated_fmt = "%Y-%m-%d %H:%M UTC"
html_last_updated_use_utc = True
html_theme_options = {
    "prev_next_buttons_location": "bottom",
    "collapse_navigation": True,
    "sticky_navigation": True,
    "navigation_depth": 4,
    "includehidden": True,
    "titles_only": False,
}
