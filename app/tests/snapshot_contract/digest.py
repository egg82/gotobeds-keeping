"""A build with other rules, for the tests of what a snapshot is read under: the digest a snapshot is made under is
`rules_digest()` over the package (`saves/rules.py`), so pointing `PACKAGE` at a different directory is a different build."""
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

import pytest

from gotobeds_app.saves import rules


@contextmanager
def other_rules(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str) -> Generator[str]:
    """Inside, `rules_digest()` is that of a package holding one file called `name`; the digest, which differs for each
    name and from the real package's."""
    root = tmp_path / name
    root.mkdir()
    (root / "rules.py").write_text(name)
    real = rules.rules_digest()
    with monkeypatch.context() as inside:
        inside.setattr(rules, "PACKAGE", root)
        rules.rules_digest.cache_clear()
        try:
            digest = rules.rules_digest()
            assert digest != real
            yield digest
        finally:
            rules.rules_digest.cache_clear()
    assert rules.rules_digest() == real
