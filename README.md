# passphrase-gen

[![CI](https://github.com/Vasilis414/passphrase-gen/actions/workflows/ci.yml/badge.svg)](https://github.com/Vasilis414/passphrase-gen/actions/workflows/ci.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Generate strong passwords and memorable passphrases in the terminal, and see
exactly how strong they are.

## Demo

The command discards the generated passphrase and displays the entropy on stderr.

```console
$ passphrase-gen --passphrase --entropy >/dev/null
Entropy: 64.0 bits (strong)
```

## Features

- Randomness from Python's `secrets` module, meant for security use
- Passwords contain every character type you enable, without favouring any password
- Passphrases from a built-in list of 256 short words, or from your own list
- Entropy calculated exactly, not guessed from the result
- Optional copy to the clipboard without showing the secret
- Works offline; no required dependencies beyond Python 3.9+

## Install

With [pipx](https://pipx.pypa.io/) (recommended for command-line tools):

```sh
pipx install git+https://github.com/Vasilis414/passphrase-gen
```

Or with pip:

```sh
python -m pip install git+https://github.com/Vasilis414/passphrase-gen
```

For `--copy`, install the `clipboard` extra, which adds
[pyperclip](https://pypi.org/project/pyperclip/):

```sh
pipx install "passphrase-gen[clipboard] @ git+https://github.com/Vasilis414/passphrase-gen"
```

## Usage

```sh
passphrase-gen                          # one 20-character password
passphrase-gen -l 32 -n 5               # five passwords of 32 characters
passphrase-gen --no-symbols -x          # letters and digits, no look-alikes
passphrase-gen --symbols "!@#%"         # only the symbols a site accepts
passphrase-gen -p -w 10 -s " "          # ten words separated by spaces
passphrase-gen -p --capitalize --number # Like-This-With-A-Number-42
passphrase-gen --copy                   # to the clipboard, not the screen
```

| Password option | Effect |
| --- | --- |
| `-l`, `--length N` | Number of characters (default 20) |
| `--no-lower`, `--no-upper`, `--no-digits`, `--no-symbols` | Leave out a character type |
| `--symbols CHARS` | Use only these symbols |
| `-x`, `--exclude-ambiguous` | Leave out look-alikes such as `I`, `l`, `1`, `O` and `0` |

| Passphrase option (with `-p`) | Effect |
| --- | --- |
| `-w`, `--words N` | Number of words (default 8) |
| `-s`, `--separator TEXT` | Text between words (default `-`) |
| `--capitalize` | Capitalise every word |
| `--number` | Add a two-digit number at the end |
| `--wordlist FILE` | Use your own list: one word per line, or a diceware list |

| General option | Effect |
| --- | --- |
| `-n`, `--count N` | How many to generate |
| `-e`, `--entropy` | Show the entropy |
| `-c`, `--copy` | Copy instead of printing; prints if copying is not possible |

Only the secrets are written to standard output, so piping is safe. Messages and
entropy go to standard error.

Choose a separator that uniquely delimits words from your list. For example,
use a space with a list of single words. The generator rejects options that
could make distinct word choices produce the same passphrase.

## How strong is strong enough?

Entropy counts how many results were equally possible: each extra bit doubles
the work of guessing. The labels are rough guidance: below 50 bits is weak, 60
and up is strong, 100 and up is very strong. Weak settings trigger a warning.

Each built-in word adds exactly 8 bits. The list is deliberately small and easy
to type, so use at least 8 words, or bring a larger list with `--wordlist`: the
7,776-word diceware lists give 12.9 bits per word. The figures only hold for
secrets used as generated; picking the nicest of several lowers them slightly.

## Contributing

Contributions are welcome, see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE) © 2026 Vasilis Papaspyrou
