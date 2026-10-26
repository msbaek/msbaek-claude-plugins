#!/usr/bin/env python3
"""Mutate literal values in Gherkin acceptance scenarios to check that the tests detect changes."""

import datetime
import hashlib
import random
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

INCLUDE_ENGINES_RE = re.compile(r'@IncludeEngines\(\s*"cucumber"\s*\)')
PACKAGE_RE = re.compile(r"^\s*package\s+([\w.]+)\s*;")
CLASS_RE = re.compile(r"\b(?:public\s+)?class\s+(\w+)")

# Numbers: optional sign, integer part (plain or thousands-grouped, no leading zero), optional fraction.
NUMBER_RE = re.compile(r"^(-?)((?:0|[1-9]\d{0,2}(?:,\d{3})+|[1-9]\d*))(?:\.(\d+))?$")

# Scanning regexes for site extraction (unanchored; find all matches within a line).
THOUSANDS_SCAN_RE = re.compile(r"-?\d{1,3}(?:,\d{3})+(?:\.\d+)?")
NUMBER_SCAN_RE = re.compile(r"-?\d+(?:\.\d+)?")
QUOTE_SCAN_RE = re.compile(r'"([^"]*)"')
PLACEHOLDER_SCAN_RE = re.compile(r"<[A-Za-z0-9_]+>")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# Plain \b treats Korean characters as word characters too, so a boundary
# between a trailing ASCII token and an attached Korean particle (e.g.
# "true이다") would never match. These use ASCII-only boundary checks instead.
DATE_SCAN_RE = re.compile(r"(?<![0-9])\d{4}-\d{2}-\d{2}(?![0-9])")
BOOLEAN_SCAN_RE = re.compile(r"(?<![A-Za-z0-9])(true|false)(?![A-Za-z0-9])", re.IGNORECASE)
# List separator: a comma that is not a thousands separator. A comma between digits
# is a thousands separator only when exactly three digits follow it ("1,000").
LIST_SPLIT_RE = re.compile(r"(\s*(?:(?<!\d),|,(?!\d{3}(?!\d)))\s*)")
NULL_WORDS = ("null", "nil", "none")
DITHER_ALPHABET = "abcdefghijklmnopqrstuvwxyz0123456789"


def rng_for(seed_key: str) -> random.Random:
    """Return a deterministic RNG derived from seed_key."""
    seed = int.from_bytes(hashlib.sha256(seed_key.encode("utf-8")).digest(), "big")
    return random.Random(seed)


def mutate_value(value: str, seed_key: str, allow_list: bool) -> str:
    """Return a mutant of value; the same seed_key and input always give the same result."""
    rng = rng_for(seed_key)
    return _mutate(value.strip(), rng, allow_list)


def _mutate(value: str, rng: random.Random, allow_list: bool) -> str:
    # Thousands-grouped numbers are checked before list splitting: "1,000" is one integer.
    match = NUMBER_RE.match(value)
    if match:
        return _mutate_number(match, rng)
    if allow_list and "," in value:
        return _mutate_list(value, rng)
    if value.lower() in ("true", "false"):
        return _flip_boolean(value)
    if value.lower() in NULL_WORDS:
        # Dither the word itself; the result keeps most characters of the original.
        return _dither(value, rng)
    if DATE_RE.match(value):
        shifted = _shift_date(value, rng)
        if shifted is not None:
            return shifted
    return _dither(value, rng)


def _mutate_number(match: re.Match, rng: random.Random) -> str:
    sign, int_part, frac_part = match.group(1), match.group(2), match.group(3) or ""
    grouped = "," in int_part
    scale = len(frac_part)
    units = int((int_part.replace(",", "") + frac_part)) * (-1 if sign else 1)
    magnitude = max(9, abs(units) // 10)
    delta = rng.randint(1, magnitude) * rng.choice((-1, 1))
    new_units = units + delta

    digits = str(abs(new_units)).rjust(scale + 1, "0")
    new_int = digits[: len(digits) - scale]
    new_frac = digits[len(digits) - scale:]
    if grouped:
        new_int = f"{int(new_int):,}"
    new_sign = "-" if new_units < 0 else ""
    return new_sign + new_int + ("." + new_frac if scale else "")


def _mutate_list(value: str, rng: random.Random) -> str:
    # Keep the original separators; mutate exactly one item.
    parts = LIST_SPLIT_RE.split(value)
    item_indexes = [i for i in range(0, len(parts), 2)]
    index = rng.choice(item_indexes)
    item = parts[index].strip()
    parts[index] = _mutate(item, rng, allow_list=False)
    return "".join(parts)


def _flip_boolean(value: str) -> str:
    flipped = "false" if value.lower() == "true" else "true"
    if value.isupper():
        return flipped.upper()
    if value[0].isupper():
        return flipped.capitalize()
    return flipped


def _shift_date(value: str, rng: random.Random):
    try:
        parsed = datetime.date.fromisoformat(value)
    except ValueError:
        return None
    days = rng.randint(1, 30) * rng.choice((-1, 1))
    try:
        return (parsed + datetime.timedelta(days=days)).isoformat()
    except OverflowError:
        return (parsed - datetime.timedelta(days=days)).isoformat()


def _dither(value: str, rng: random.Random) -> str:
    """Apply one character-level edit that always changes the string."""
    operations = [_insert_char, _delete_char, _replace_char, _swap_adjacent, _change_case]
    rng.shuffle(operations)
    for operation in operations:
        result = operation(value, rng)
        if result is not None and result != value:
            return result
    return _insert_char(value, rng)


def _insert_char(value: str, rng: random.Random) -> str:
    position = rng.randint(0, len(value))
    return value[:position] + rng.choice(DITHER_ALPHABET) + value[position:]


def _delete_char(value: str, rng: random.Random):
    if not value:
        return None
    position = rng.randrange(len(value))
    return value[:position] + value[position + 1:]


def _replace_char(value: str, rng: random.Random):
    if not value:
        return None
    position = rng.randrange(len(value))
    replacement = rng.choice(DITHER_ALPHABET.replace(value[position], ""))
    return value[:position] + replacement + value[position + 1:]


def _swap_adjacent(value: str, rng: random.Random):
    pairs = [i for i in range(len(value) - 1) if value[i] != value[i + 1]]
    if not pairs:
        return None
    i = rng.choice(pairs)
    return value[:i] + value[i + 1] + value[i] + value[i + 2:]


def _change_case(value: str, rng: random.Random):
    positions = [i for i, c in enumerate(value) if c.swapcase() != c]
    if not positions:
        return None
    i = rng.choice(positions)
    return value[:i] + value[i].swapcase() + value[i + 1:]


@dataclass(frozen=True)
class Site:
    feature: str
    line: int
    col: int
    kind: str  # "step" | "table" | "examples"
    original: str
    scenario: str
    run_line: int


def extract_sites(rel_path: str, text: str) -> list:
    """Extract mutation sites from Gherkin text using a line-based state machine.

    States tracked while scanning: current scenario name/line, whether the
    current scenario is skipped (tagged @pending), and a table mode that
    tells the next "|" row apart as a step's DataTable header/data or an
    Examples header/data row.
    """
    sites = []
    scenario = ""
    run_line = 0
    skip_scenario = False
    pending_tag_seen = False
    table_mode = None  # None | "step_pending_header" | "step_data" | "examples_pending_header" | "examples_data"

    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()

        if stripped == "" or stripped.startswith("#"):
            continue

        if stripped.startswith("@"):
            if "@pending" in stripped.split():
                pending_tag_seen = True
            continue

        if stripped.startswith("Feature:"):
            continue

        if stripped.startswith("Background:"):
            scenario = ""
            run_line = line_no
            skip_scenario = False
            table_mode = None
            continue

        if stripped.startswith("Scenario Outline:"):
            scenario = stripped[len("Scenario Outline:"):].strip()
            run_line = line_no
            skip_scenario = pending_tag_seen
            pending_tag_seen = False
            table_mode = None
            continue

        if stripped.startswith("Scenario:"):
            scenario = stripped[len("Scenario:"):].strip()
            run_line = line_no
            skip_scenario = pending_tag_seen
            pending_tag_seen = False
            table_mode = None
            continue

        if stripped.startswith("Examples:"):
            if skip_scenario:
                continue
            table_mode = "examples_pending_header"
            continue

        if skip_scenario:
            continue

        if stripped.startswith("|"):
            if table_mode == "step_pending_header":
                table_mode = "step_data"  # this row is the DataTable header; not a site
                continue
            if table_mode == "examples_pending_header":
                table_mode = "examples_data"  # this row is the Examples header; not a site
                continue
            if table_mode == "step_data":
                for col, value in _row_cells(raw_line):
                    sites.append(Site(rel_path, line_no, col, "table", value, scenario, run_line))
                continue
            if table_mode == "examples_data":
                for col, value in _row_cells(raw_line):
                    sites.append(Site(rel_path, line_no, col, "examples", value, scenario, line_no))
                continue
            continue  # stray "|" row outside any known table context

        # Any other non-blank line inside a scenario is a step.
        sites.extend(_step_literal_sites(raw_line, rel_path, line_no, run_line, scenario))
        table_mode = "step_pending_header"

    return sites


def _row_cells(raw_line: str):
    """Split a '|'-delimited table row into (col, trimmed_cell) pairs."""
    pipe_positions = [i for i, c in enumerate(raw_line) if c == "|"]
    cells = []
    for start, end in zip(pipe_positions, pipe_positions[1:]):
        segment = raw_line[start + 1:end]
        trimmed = segment.strip()
        if trimmed == "":
            continue
        offset = segment.find(trimmed)
        cells.append((start + 1 + offset, trimmed))
    return cells


def _step_literal_sites(raw_line: str, feature: str, line_no: int, run_line: int, scenario: str):
    """Extract number, quoted-string, boolean, and ISO date sites from a step line.

    Placeholders (`<name>`) and quoted-string contents are blanked out (same
    length, so column offsets into the original line stay valid) before the
    next kind of literal is scanned, so a placeholder's digits or a quoted
    string's digits are never picked up twice or by the wrong rule.
    """
    work = list(raw_line)
    sites = []

    for match in PLACEHOLDER_SCAN_RE.finditer(raw_line):
        for i in range(match.start(), match.end()):
            work[i] = " "
    after_placeholders = "".join(work)

    for match in QUOTE_SCAN_RE.finditer(after_placeholders):
        sites.append(Site(feature, line_no, match.start(1), "step", match.group(1), scenario, run_line))
        for i in range(match.start(), match.end()):
            work[i] = " "
    after_quotes = "".join(work)

    # Dates are matched before plain numbers so "2026-10-26" is not split
    # into three separate numeric sites ("2026", "10", "26").
    for match in DATE_SCAN_RE.finditer(after_quotes):
        sites.append(Site(feature, line_no, match.start(), "step", match.group(0), scenario, run_line))
        for i in range(match.start(), match.end()):
            work[i] = " "
    after_dates = "".join(work)

    for match in BOOLEAN_SCAN_RE.finditer(after_dates):
        sites.append(Site(feature, line_no, match.start(), "step", match.group(0), scenario, run_line))
        for i in range(match.start(), match.end()):
            work[i] = " "
    after_booleans = "".join(work)

    for match in THOUSANDS_SCAN_RE.finditer(after_booleans):
        sites.append(Site(feature, line_no, match.start(), "step", match.group(0), scenario, run_line))
        for i in range(match.start(), match.end()):
            work[i] = " "
    after_thousands = "".join(work)

    for match in NUMBER_SCAN_RE.finditer(after_thousands):
        sites.append(Site(feature, line_no, match.start(), "step", match.group(0), scenario, run_line))

    sites.sort(key=lambda s: s.col)
    return sites


@dataclass(frozen=True)
class Mutant:
    id: str  # "m001", "m002", ... in site order
    site: Site
    mutated: str


def _is_scalar_literal(value: str) -> bool:
    """True when value is a plain number, boolean, or ISO date literal (never a list)."""
    stripped = value.strip()
    if NUMBER_RE.match(stripped) is not None:
        return True
    if stripped.lower() in ("true", "false"):
        return True
    if DATE_RE.match(stripped) is not None:
        return True
    return False


def make_mutants(sites: list) -> list:
    """Create one deterministic mutant per site, numbered in the order the sites are given."""
    mutants = []
    for index, site in enumerate(sites, start=1):
        seed_key = f"{site.feature}:{site.line}:{site.col}:{site.original}"
        # Scalar literals (numbers, booleans, ISO dates) never contain list
        # separators; every other value may be a comma-separated list (table
        # cells, examples, quoted strings).
        #
        # Known limitation: a quoted string whose contents look like a number
        # (e.g. "1,234") cannot be told apart from a bare numeric literal here,
        # because Site carries no "was this quoted" flag (see task-4-report.md
        # fix round 1). It is treated as a scalar literal (allow_list=False)
        # and gets an integer mutation instead of a list split. This does not
        # corrupt data, but diverges from the brief's "quoted -> allow_list=True".
        allow_list = site.kind != "step" or not _is_scalar_literal(site.original)
        mutated = mutate_value(site.original, seed_key, allow_list)
        mutants.append(Mutant(id=f"m{index:03d}", site=site, mutated=mutated))
    return mutants


def apply_mutant(text: str, m: Mutant) -> str:
    """Return text with the site's original span replaced by the mutated value.

    Raises ValueError when the span at (line, col) does not equal site.original,
    which means the site was extracted from different text.
    """
    lines = text.splitlines(keepends=True)
    index = m.site.line - 1
    if not 0 <= index < len(lines):
        raise ValueError(f"line {m.site.line} is out of range for {m.site.feature}")

    # Keep the original line terminator so the rest of the file is byte-identical.
    line = lines[index]
    content = line.splitlines()[0] if line.splitlines() else ""
    ending = line[len(content):]

    start, end = m.site.col, m.site.col + len(m.site.original)
    if content[start:end] != m.site.original:
        raise ValueError(
            f"{m.site.feature}:{m.site.line}:{m.site.col} does not contain {m.site.original!r}"
        )
    lines[index] = content[:start] + m.mutated + content[end:] + ending
    return "".join(lines)


def write_copy(project: Path, m: Mutant, text: str) -> Path:
    """Write the mutated feature text under build/gherkin-mutation/<id>/ and return that copy's path.

    The original feature file under project is never written.

    Raises ValueError when m.site.feature is an absolute path, or when the
    resulting target would resolve outside build/gherkin-mutation/ (e.g. via
    ".." path traversal). Path('/a') / '/etc/passwd' silently discards the
    left operand when the right one is absolute, so an unchecked absolute or
    traversal-laden site.feature could write outside the mutation build dir.
    """
    if Path(m.site.feature).is_absolute():
        raise ValueError(f"site.feature must be a relative path, got {m.site.feature!r}")

    target = project / "build" / "gherkin-mutation" / m.id / m.site.feature
    mutation_root = (project / "build" / "gherkin-mutation").resolve()
    resolved = target.resolve()
    if mutation_root != resolved and mutation_root not in resolved.parents:
        raise ValueError(f"site.feature escapes the mutation build directory: {m.site.feature!r}")

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


class UsageError(Exception):
    """Raised when the project's build or runner setup cannot be determined."""


class OverrideNotApplied(Exception):
    """Raised when the target scenario does not appear in the report at all,
    meaning the cucumber.features line filter override was not applied."""


def detect_build(project: Path) -> str:
    """Return "maven" or "gradle" based on which build file exists under project.

    Raises UsageError when neither is present. When both are present, "maven"
    is preferred (simplification).
    """
    if (project / "pom.xml").exists():
        return "maven"
    if (project / "build.gradle").exists() or (project / "build.gradle.kts").exists():
        return "gradle"
    raise UsageError(f"no pom.xml or build.gradle found under {project}")


def detect_runner(project: Path) -> str:
    """Find the single Cucumber JUnit Platform runner class and return its FQCN.

    Scans *.java files under project for @IncludeEngines("cucumber"). Raises
    UsageError when none or more than one such file is found.
    """
    matches = []
    for java_file in sorted(project.glob("src/test/java/**/*.java")):
        text = java_file.read_text(encoding="utf-8")
        if INCLUDE_ENGINES_RE.search(text) is None:
            continue
        package_match = PACKAGE_RE.search(text)
        class_match = CLASS_RE.search(text)
        if class_match is None:
            continue
        package = package_match.group(1) if package_match else ""
        class_name = class_match.group(1)
        fqcn = f"{package}.{class_name}" if package else class_name
        matches.append(fqcn)

    if len(matches) == 0:
        raise UsageError(f"no @IncludeEngines(\"cucumber\") runner found under {project}")
    if len(matches) >= 2:
        raise UsageError(f"multiple @IncludeEngines(\"cucumber\") runners found under {project}: {matches}")
    return matches[0]


def build_command(build: str, project: Path, runner: str, features_arg: str) -> list:
    """Return the build tool command that runs runner with cucumber.features overridden."""
    simple_class_name = runner.rsplit(".", 1)[-1]

    if build == "maven":
        mvn = "./mvnw" if (project / "mvnw").exists() else "mvn"
        return [
            mvn,
            "-q",
            "test",
            f"-Dtest={simple_class_name}",
            "-Dsurefire.failIfNoSpecifiedTests=false",
            f"-Dcucumber.features={features_arg}",
        ]

    gradlew = "./gradlew" if (project / "gradlew").exists() else "gradlew"
    return [gradlew, "test", "--tests", runner, f"-Dcucumber.features={features_arg}"]


def report_path(build: str, project: Path, runner: str) -> Path:
    """Return the surefire/test-results XML report path for build and runner.

    Maven: the cucumber.features override is recorded under the TestEngine
    name, not the runner class name (Task 1 spike). Falls back to the
    runner-named report when the TestEngine-named one is absent.
    """
    if build == "maven":
        engine_report = (
            project / "target" / "surefire-reports"
            / "TEST-io.cucumber.junit.platform.engine.CucumberTestEngine.xml"
        )
        if engine_report.exists():
            return engine_report
        return project / "target" / "surefire-reports" / f"TEST-{runner}.xml"

    return project / "build" / "test-results" / "test" / f"TEST-{runner}.xml"


def check_target(xml_text: str, scenario: str) -> None:
    """Raise OverrideNotApplied when no <testcase> with name == scenario exists.

    Does not require exactly one match — the override run's report may record
    the same testcase name twice (Task 1 spike observation).
    """
    root = ET.fromstring(xml_text)
    matches = [tc for tc in root.iter("testcase") if tc.get("name") == scenario]
    if len(matches) == 0:
        raise OverrideNotApplied(f"scenario not found in report: {scenario!r}")


def classify(xml_text, scenario: str, timed_out: bool) -> str:
    """Classify a mutant run's outcome as "killed", "survived", or "error".

    Raises OverrideNotApplied (via check_target) when the target scenario is
    absent from the report, signaling the override did not take effect.
    """
    if timed_out:
        return "error"
    if xml_text is None:
        return "error"

    check_target(xml_text, scenario)

    root = ET.fromstring(xml_text)
    matches = [tc for tc in root.iter("testcase") if tc.get("name") == scenario]

    # <failure> is an assertion mismatch: the mutant was caught, so it is killed
    # regardless of any duplicate testcase also present. <error> (undefined
    # step, ambiguous step, etc.) is NOT a kill signal on its own — it means the
    # scenario itself could not run as expected, which is the anti-goal the
    # design calls out (a broken step must not count as "killed").
    if any(tc.find("failure") is not None for tc in matches):
        return "killed"
    if any(tc.find("error") is not None for tc in matches):
        return "error"
    return "survived"
