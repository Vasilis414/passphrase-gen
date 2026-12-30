# Contributing to passphrase-gen

Thanks for taking the time to help! Bug reports, questions, documentation fixes
and code are all welcome, and first-time contributors are too.

## Reporting a problem

Open an [issue](https://github.com/Vasilis414/passphrase-gen/issues) with the command you ran, what you expected, what
happened instead, and your operating system and Python version.

## Working on the code

```sh
git clone https://github.com/Vasilis414/passphrase-gen.git
cd passphrase-gen
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
python -m pip install -e ".[test]"
python -m pytest
```

Randomness must always come from the `secrets` module, and a change to how secrets
are generated must keep `entropy_bits` exact.

## Pull requests

- Keep each pull request to one topic, and add a test for changed behaviour.
- Stay compatible with Python 3.9 and avoid new required dependencies.
- For anything large, open an issue first so we can agree on the direction.

Especially useful: clearer documentation and better words for the built-in list (keep it at 256, all distinct).
