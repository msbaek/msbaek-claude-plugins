#!/usr/bin/env python3
"""Mutate literal values in Gherkin acceptance scenarios to check that the tests detect changes."""

import datetime
import hashlib
import random
import re

# Numbers: optional sign, integer part (plain or thousands-grouped, no leading zero), optional fraction.
NUMBER_RE = re.compile(r"^(-?)((?:0|[1-9]\d{0,2}(?:,\d{3})+|[1-9]\d*))(?:\.(\d+))?$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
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
