import math
import string
from itertools import product

import pytest

from passphrase_gen.generator import (
    AMBIGUOUS,
    PassphrasePolicy,
    PasswordPolicy,
    parse_wordlist,
    strength,
)
from passphrase_gen.words import WORDS

SAMPLES = 200


# --- passwords -----------------------------------------------------------


@pytest.mark.parametrize("length", [4, 5, 20, 128])
def test_length(length):
    assert len(PasswordPolicy(length=length).generate()) == length


@pytest.mark.parametrize(
    "options, allowed",
    [
        ({"symbols": ""}, string.ascii_letters + string.digits),
        ({"symbols": "", "digits": False}, string.ascii_letters),
        ({"lower": False, "upper": False, "symbols": ""}, string.digits),
        ({"lower": False, "upper": False, "digits": False}, string.punctuation),
        ({"symbols": "#!#"}, string.ascii_letters + string.digits + "#!"),
    ],
)
def test_only_enabled_characters(options, allowed):
    policy = PasswordPolicy(length=40, **options)
    assert set("".join(policy.generate() for _ in range(SAMPLES))) == set(allowed)


def test_every_enabled_class_appears_even_in_short_passwords():
    policy = PasswordPolicy(length=4)
    for _ in range(SAMPLES):
        password = policy.generate()
        for chars in policy.classes:
            assert any(char in chars for char in password)


def test_exclude_ambiguous():
    policy = PasswordPolicy(length=50, exclude_ambiguous=True)
    seen = set("".join(policy.generate() for _ in range(SAMPLES)))
    assert not seen & set(AMBIGUOUS)
    assert len(policy.classes) == 4


@pytest.mark.parametrize(
    "options, message",
    [
        ({"length": 3}, "at least 4"),
        ({"lower": False, "upper": False, "digits": False, "symbols": ""}, "at least one"),
        ({"symbols": "a!"}, "symbols cannot"),
        ({"symbols": " "}, "symbols cannot"),
        ({"symbols": "|", "exclude_ambiguous": True}, "no symbols are left"),
    ],
)
def test_invalid_password_policy(options, message):
    with pytest.raises(ValueError, match=message):
        PasswordPolicy(**options)


def test_entropy_of_a_single_class():
    policy = PasswordPolicy(length=10, lower=False, upper=False, symbols="")
    assert policy.entropy_bits == pytest.approx(10 * math.log2(10))


def test_entropy_counts_only_possible_passwords():
    policy = PasswordPolicy(length=4, lower=False, upper=False, symbols="!?")
    alphabet = "".join(policy.classes)
    possible = sum(
        any(c in string.digits for c in p) and any(c in "!?" for c in p)
        for p in product(alphabet, repeat=4)
    )
    assert policy.entropy_bits == pytest.approx(math.log2(possible))


# --- passphrases ---------------------------------------------------------


def test_builtin_words():
    assert len(WORDS) == len(set(WORDS)) == 256
    assert all(word.isascii() and word.isalpha() and word.islower() for word in WORDS)


@pytest.mark.parametrize("words, separator", [(1, "-"), (6, "-"), (8, " "), (4, "::")])
def test_word_count_and_separator(words, separator):
    parts = PassphrasePolicy(words=words, separator=separator).generate().split(separator)
    assert len(parts) == words
    assert set(parts) <= set(WORDS)


def test_capitalize_and_number():
    *words, number = PassphrasePolicy(words=3, capitalize=True, number=True).generate().split("-")
    assert len(words) == 3 and all(word.istitle() for word in words)
    assert len(number) == 2 and number.isdigit()


def test_passphrase_entropy():
    assert PassphrasePolicy(words=8).entropy_bits == 64
    assert PassphrasePolicy(words=8, number=True).entropy_bits == pytest.approx(64 + math.log2(100))
    assert PassphrasePolicy(words=3, wordlist=("a", "b")).entropy_bits == 3


@pytest.mark.parametrize("options", [{"words": 0}, {"wordlist": ("a",)}, {"wordlist": ("a", "a")}])
def test_invalid_passphrase_policy(options):
    with pytest.raises(ValueError):
        PassphrasePolicy(**options)


def test_parse_wordlist():
    lines = ["# comment", "", "11111\tabacus", "11112 abdomen", "Plain", "plain", "  spaced  "]
    assert parse_wordlist(lines) == ("abacus", "abdomen", "plain", "spaced")
    with pytest.raises(ValueError, match="one word per line"):
        parse_wordlist(["two words"])


def test_strength():
    assert [strength(b) for b in (49, 50, 60, 100)] == ["weak", "fair", "strong", "very strong"]


@pytest.mark.parametrize(
    "options",
    [
        {"wordlist": ("a", "ab", "b", "bb"), "separator": ""},
        {"wordlist": ("a", "a-a")},
        {"wordlist": ("SSet", "ßet"), "capitalize": True},
    ],
)
def test_passphrase_rejects_word_encodings_that_can_overstate_entropy(options):
    with pytest.raises(ValueError, match="uniquely"):
        PassphrasePolicy(words=2, **options)


def test_passphrase_uses_secrets_for_each_word_and_the_suffix(monkeypatch):
    from passphrase_gen import generator

    picks = iter(("be", "an"))

    def choose(words):
        assert words == ("an", "be")
        return next(picks)

    def number(limit):
        assert limit == 100
        return 7

    monkeypatch.setattr(generator.secrets, "choice", choose)
    monkeypatch.setattr(generator.secrets, "randbelow", number)
    policy = PassphrasePolicy(
        words=2, wordlist=("an", "be"), separator="", capitalize=True, number=True,
    )
    assert policy.generate() == "BeAn07"
    assert policy.entropy_bits == pytest.approx(2 + math.log2(100))
