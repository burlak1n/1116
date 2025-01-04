# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information


import sys
import os

from recommonmark.parser import CommonMarkParser
import django

project = "Веб-приложение для отработки построения студентами эмпирических моделей"
copyright = "2025, Максим Ликсаков, Ильяс Гасанов"
author = "Максим Ликсаков, Ильяс Гасанов"
release = "0.1.0"

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

templates_path = ["_templates"]
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

language = "ru"

# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = "alabaster"
html_static_path = ["_static"]


sys.path.insert(0, os.path.abspath("/app"))
sys.path.insert(0, os.path.abspath("../../backend"))
sys.path.insert(0, os.path.abspath(".."))
os.environ["DJANGO_SETTINGS_MODULE"] = "backend.settings"

django.setup()

extensions = [
    "recommonmark",
    "sphinx_markdown_tables",
    "sphinx.ext.autodoc",
    'sphinx.ext.viewcode',
    'sphinx.ext.napoleon',
    "sphinxcontrib.httpdomain",
]

source_parsers = {
    ".md": CommonMarkParser,
}
source_suffix = [".rst", ".md"]
