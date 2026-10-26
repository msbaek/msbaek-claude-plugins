"""Load the hyphenated gherkin-mutate.py script as a module for unittest."""

import importlib.util
import pathlib

_SCRIPT_PATH = pathlib.Path(__file__).resolve().parents[2] / "bin" / "gherkin-mutate.py"


def load():
    spec = importlib.util.spec_from_file_location("gherkin_mutate", _SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
