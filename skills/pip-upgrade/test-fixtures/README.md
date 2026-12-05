# pip-upgrade test fixtures

Toy project pinning five well-known packages (`requests`, `flask`, `pydantic`, `click`, `numpy`) to
deliberately old versions, in both a plain-`pip` style `requirements.txt` and a Poetry-style
`pyproject.toml`. Use either to see the skill's scripts classify real version gaps.

## Try it: requirements.txt style

```bash
cd skills/pip-upgrade/test-fixtures
python3 -m venv /tmp/upgradepath-fixture-venv
source /tmp/upgradepath-fixture-venv/bin/activate
pip install -r outdated-requirements.txt
pip list --outdated --format=json | python3 ../scripts/classify_updates.py
deactivate
```

(adjust the relative path to `classify_updates.py` if you copy this fixture elsewhere)

## Try it: detect the manager automatically

`check_outdated.sh` looks for files named exactly `requirements.txt` / `requirements.in` /
`pyproject.toml`. The fixtures here are prefixed `outdated-` so both can sit side by side without
colliding — copy the one you want to try into its own directory under its real name first:

```bash
# Poetry-style detection
mkdir -p /tmp/upgradepath-poetry-fixture
cp outdated-pyproject.toml /tmp/upgradepath-poetry-fixture/pyproject.toml
bash ../scripts/check_outdated.sh /tmp/upgradepath-poetry-fixture
# -> detected manager: poetry

# plain-pip-style detection
mkdir -p /tmp/upgradepath-pip-fixture
cp outdated-requirements.txt /tmp/upgradepath-pip-fixture/requirements.txt
bash ../scripts/check_outdated.sh /tmp/upgradepath-pip-fixture
# -> detected manager: pip
```

## Expected shape of the output

`pydantic` (1.10.2 → a 2.x release) should classify as a **major** bump flagged for changelog
review; `requests`, `flask`, and `numpy` typically land as **minor** bumps; `click` typically lands
as a **patch** bump. Exact classifications depend on whatever is actually latest on PyPI at the time
you run this, since the fixture pins old-but-real versions rather than a frozen comparison target.
