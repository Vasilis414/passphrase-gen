"""Password and passphrase generation, with exact entropy figures.

All randomness comes from the ``secrets`` module.
"""

from __future__ import annotations

import math
import secrets
import string
from dataclasses import dataclass
from itertools import combinations
from typing import Iterable, List, Tuple

from passphrase_gen.words import WORDS

AMBIGUOUS = "Il1|O0o`'\""


@dataclass(frozen=True)
class PasswordPolicy:
    """What a password looks like. Every enabled character class appears in it."""

    length: int = 20
    lower: bool = True
    upper: bool = True
    digits: bool = True
    symbols: str = string.punctuation
    exclude_ambiguous: bool = False

    def __post_init__(self) -> None:
        if any(char.isalnum() or char.isspace() or not char.isprintable() for char in self.symbols):
            raise ValueError("symbols cannot contain letters, digits or spaces")
        classes = self.classes
        if not classes:
            raise ValueError("enable at least one character class")
        if not all(classes):
            raise ValueError("no symbols are left after excluding ambiguous characters")
        if self.length < len(classes):
            raise ValueError(
                f"length must be at least {len(classes)} to fit every enabled character class"
            )

    @property
    def classes(self) -> Tuple[str, ...]:
        """The characters of each enabled class."""
        chosen = [
            string.ascii_lowercase if self.lower else "",
            string.ascii_uppercase if self.upper else "",
            string.digits if self.digits else "",
            "".join(dict.fromkeys(self.symbols)),
        ]
        enabled = [chars for chars in chosen if chars]
        if self.exclude_ambiguous:
            enabled = ["".join(c for c in chars if c not in AMBIGUOUS) for chars in enabled]
        return tuple(enabled)

    def generate(self) -> str:
        classes = self.classes
        alphabet = "".join(classes)
        while True:
            # Redrawing the whole password, rather than patching in a missing
            # class, keeps every acceptable password equally likely.
            password = "".join(secrets.choice(alphabet) for _ in range(self.length))
            if all(any(char in chars for char in password) for chars in classes):
                return password

    @property
    def entropy_bits(self) -> float:
        """log2 of the number of passwords this policy can produce."""
        sizes = [len(chars) for chars in self.classes]
        total = sum(sizes)
        # Inclusion-exclusion: drop the passwords that miss a class.
        possible = sum(
            (-1) ** missing * (total - sum(group)) ** self.length
            for missing in range(len(sizes) + 1)
            for group in combinations(sizes, missing)
        )
        return math.log2(possible)


@dataclass(frozen=True)
class PassphrasePolicy:
    """What a passphrase looks like."""

    words: int = 8
    separator: str = "-"
    capitalize: bool = False
    number: bool = False
    wordlist: Tuple[str, ...] = WORDS

    def __post_init__(self) -> None:
        if self.words < 1:
            raise ValueError("a passphrase needs at least 1 word")
        if len(set(self.wordlist)) != len(self.wordlist):
            raise ValueError("the word list contains duplicates")
        if len(self.wordlist) < 2:
            raise ValueError("the word list needs at least 2 different words")

        rendered = [self._render(word) for word in self.wordlist]
        if len(set(rendered)) != len(rendered):
            raise ValueError("capitalization must uniquely identify each word")
        if self.words > 1:
            # Append a virtual separator after the last word. Prefix-free
            # tokens then guarantee that the output identifies one sequence.
            tokens = sorted(word + self.separator for word in rendered)
            if any(right.startswith(left) for left, right in zip(tokens, tokens[1:])):
                raise ValueError("choose a separator that uniquely delimits the words")

    def _render(self, word: str) -> str:
        return word[:1].upper() + word[1:] if self.capitalize else word

    def generate(self) -> str:
        parts = [self._render(secrets.choice(self.wordlist)) for _ in range(self.words)]
        if self.number:
            parts.append(f"{secrets.randbelow(100):02d}")
        return self.separator.join(parts)

    @property
    def entropy_bits(self) -> float:
        bits = self.words * math.log2(len(self.wordlist))
        return bits + (math.log2(100) if self.number else 0)


def parse_wordlist(lines: Iterable[str]) -> Tuple[str, ...]:
    """Read one word per line, also accepting diceware lists (``11111 word``)."""
    words: List[str] = []
    for line in lines:
        fields = line.split()
        if not fields or fields[0].startswith("#"):
            continue
        if len(fields) == 2 and fields[0].isdigit():
            fields = fields[1:]
        if len(fields) != 1:
            raise ValueError(f"expected one word per line, got {line.strip()!r}")
        # Lower case, so that words cannot become equal when capitalised.
        words.append(fields[0].lower())
    return tuple(dict.fromkeys(words))


def strength(bits: float) -> str:
    """A rough label for an entropy figure."""
    for limit, label in ((50, "weak"), (60, "fair"), (100, "strong")):
        if bits < limit:
            return label
    return "very strong"
