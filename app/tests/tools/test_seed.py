"""seed.sh's logic with no cluster: the helpers on their own, then the whole script against a fake `kubectl` whose
"pod" is a local directory."""
import os
import subprocess
from pathlib import Path

import pytest

SEED = Path(__file__).resolve().parents[3] / "tools" / "assets"
FAKE_KUBECTL = """#!/usr/bin/env bash
# Stands in for kubectl: global flags are dropped, `exec` runs its command locally, the rest is logged and succeeds.
args=("$@")
while [ "${args[0]:-}" = --context ] || [ "${args[0]:-}" = -n ]; do args=("${args[@]:2}"); done
echo "${args[*]}" >> "$KUBE_LOG"
case "${args[0]}" in
  config) printf 'site-a\\nsite-b\\n' ;;
  exec) i=1; while [ "${args[$i]}" != -- ]; do i=$((i + 1)); done; exec "${args[@]:$((i + 1))}" ;;
esac
"""


def lib(snippet: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["bash", "-c", f'source "{SEED}/seedlib.sh"\n{snippet}'], capture_output=True, text=True)


def make_set(root: Path, files: dict[str, bytes]) -> Path:
    for rel, data in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(data)
    return root


def probe(root: Path, *kinds: str) -> str:
    return lib(f'sh -c "$PROBE" _ "{root}" {" ".join(kinds)}').stdout


SET = {"manifest.json": b"{}", "tiles/a.png": b"aaaa", "tiles/b.png": b"bb", "icons/c.png": b"c"}


def test_the_probe_counts_files_and_bytes_per_kind(tmp_path: Path) -> None:
    make_set(tmp_path, SET)
    assert probe(tmp_path, "tiles", "icons", "gone").splitlines() == [
        "tree tiles 2 6", "tree icons 1 1", "absent gone", "top icons", "top manifest.json", "top tiles",
    ]


def test_local_kinds_are_the_subdirectories(tmp_path: Path) -> None:
    make_set(tmp_path, SET)
    assert lib(f'local_kinds "{tmp_path}"').stdout.split() == ["icons", "tiles"]


@pytest.mark.parametrize(("force", "volume", "refused"), [
    (0, "tree tiles 2 6\ntree icons 1 1", False),   # equal
    (0, "tree tiles 1 4\nabsent icons", False),     # smaller or absent
    (0, "tree tiles 3 9\ntree icons 1 1", True),    # one kind fuller
    (1, "tree tiles 3 9\ntree icons 1 1", False),   # forced
])
def test_the_refuse_rule(force: int, volume: str, refused: bool) -> None:
    run = subprocess.run(
        ["bash", "-c", f'source "{SEED}/seedlib.sh"\nrefuse_downgrade {force} "$V" "$W"'],
        capture_output=True, text=True, env={**os.environ, "V": volume, "W": "tree tiles 2 6\ntree icons 1 1"},
    )
    assert (run.returncode != 0) == refused
    if refused:
        assert "kind=tiles volume_files=3 set_files=2" in run.stdout


@pytest.mark.parametrize(("got", "ok"), [
    ("tree tiles 2 6\ntree icons 1 1", True),
    ("tree tiles 2 7\ntree icons 1 1", False),   # bytes differ
    ("tree tiles 1 6\ntree icons 1 1", False),   # count differs
    ("tree tiles 2 6\nabsent icons", False),     # a kind missing
])
def test_verify_set(got: str, ok: bool) -> None:
    run = subprocess.run(
        ["bash", "-c", f'source "{SEED}/seedlib.sh"\nverify_set "$W" "$G"'],
        capture_output=True, text=True, env={**os.environ, "G": got, "W": "tree tiles 2 6\ntree icons 1 1"},
    )
    assert (run.returncode == 0) == ok
    assert ("result=mismatch" not in run.stdout) == ok


class Site:
    """A fake cluster: a local volume directory and a kubectl that records what it was asked."""

    def __init__(self, tmp: Path) -> None:
        self.bin = tmp / "bin"
        self.bin.mkdir()
        (self.bin / "kubectl").write_text(FAKE_KUBECTL)
        (self.bin / "kubectl").chmod(0o755)
        self.log = tmp / "kube.log"
        self.volume = tmp / "volume"
        self.volume.mkdir()
        self.job = tmp / "job.yaml"
        self.job.write_text("kind: Job\n")
        self.cut = make_set(tmp / "cut", SET)

    def seed(self, *flags: str, sites: str = "site-a") -> subprocess.CompletedProcess[str]:
        env = {
            **os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}", "KUBE_LOG": str(self.log), "SITES": sites,
            "ASSETS_OUT": str(self.cut), "JOB_MANIFEST": str(self.job), "VOLUME_PATH": str(self.volume),
        }
        return subprocess.run(["bash", str(SEED / "seed.sh"), *flags], capture_output=True, text=True, env=env)


@pytest.fixture
def site(tmp_path: Path) -> Site:
    return Site(tmp_path)


def test_a_seed_copies_the_set_and_verifies_each_kind(site: Site) -> None:
    run = site.seed(sites="site-a site-b")
    assert run.returncode == 0, run.stderr + run.stdout
    assert (site.volume / "tiles/a.png").read_bytes() == b"aaaa" and (site.volume / "manifest.json").is_file()
    assert run.stdout.count("event=verify kind=tiles result=ok files=2 bytes=6") == 2
    assert run.stdout.count("event=site_result result=ok") == 2


def test_a_seed_refuses_a_fuller_volume_and_changes_nothing(site: Site) -> None:
    make_set(site.volume, {"tiles/old1.png": b"1", "tiles/old2.png": b"2", "tiles/old3.png": b"3"})
    run = site.seed()
    assert run.returncode == 1 and "refusing to overwrite a fuller volume" in run.stdout
    assert sorted(p.name for p in (site.volume / "tiles").iterdir()) == ["old1.png", "old2.png", "old3.png"]


def test_force_clears_a_kind_then_the_volume_equals_the_set(site: Site) -> None:
    make_set(site.volume, {"tiles/old1.png": b"1", "tiles/old2.png": b"2", "tiles/old3.png": b"3"})
    run = site.seed("--force")
    assert run.returncode == 0, run.stdout
    assert sorted(p.name for p in (site.volume / "tiles").iterdir()) == ["a.png", "b.png"]


def test_a_leftover_file_makes_the_check_fail(site: Site) -> None:
    make_set(site.volume, {"tiles/leftover.png": b"x"})
    run = site.seed()
    assert run.returncode == 1 and "result=mismatch" in run.stdout and "does not match the set" in run.stdout


def test_a_dry_run_sends_nothing(site: Site) -> None:
    run = site.seed("--dry-run")
    assert run.returncode == 0 and not any(site.volume.iterdir())
    assert "apply --dry-run=client" in site.log.read_text() and "exec" not in site.log.read_text()


def test_an_unknown_context_and_a_missing_manifest_are_clear_errors(site: Site) -> None:
    assert "no kubeconfig context site-z" in site.seed(sites="site-z").stdout
    (site.cut / "manifest.json").unlink()
    assert "no manifest.json" in site.seed().stdout
