"""Which database errors are a failover, and when a request that met one may run again (db/failover.py)."""
import psycopg
import pytest
from psycopg import errors
from psycopg_pool import PoolTimeout
from sqlalchemy.exc import OperationalError

from gotobeds_app.db import failover
from gotobeds_app.saves.interface import Unavailable


@pytest.mark.parametrize("error, kind", [
    (errors.ReadOnlySqlTransaction("read-only"), "readonly"),
    (errors.AdminShutdown("shutting down"), "connection"),          # 57P01
    (errors.ConnectionFailure("lost"), "connection"),               # 08006
    (psycopg.OperationalError("server closed the connection"), "client"),
    (PoolTimeout("no writable connection"), "no_connection"),
])
def test_a_failover_error_is_classified(error: Exception, kind: str):
    found = failover.classify(error)
    assert found is not None and found.kind == kind


def test_other_errors_are_not_a_failover():
    for error in (errors.UniqueViolation("dup"), errors.SyntaxError("bad"), ValueError("x"), KeyError("k")):
        assert failover.classify(error) is None


def test_a_wrapped_failover_is_found_through_its_causes():
    wrapped = OperationalError("SELECT 1", None, errors.ReadOnlySqlTransaction("read-only"))
    assert failover.classify(wrapped) is not None
    with pytest.raises(Unavailable) as caught, failover.translating(lambda: Unavailable("database")):
        raise wrapped
    assert caught.value.__cause__ is wrapped
    assert failover.classify(caught.value) is not None


def test_translating_lets_every_other_error_through():
    with pytest.raises(ValueError), failover.translating(lambda: Unavailable("database")):
        raise ValueError("not a failover")


def test_replay_waits_on_what_could_have_committed():
    readonly = failover.Failure("readonly", "25006")
    assert failover.replayable(failover.Attempt(), readonly)
    assert failover.replayable(failover.Attempt(wrote=True), readonly)       # open, never reached COMMIT
    assert not failover.replayable(failover.Attempt(committed_write=True), readonly)
    assert not failover.replayable(failover.Attempt(), failover.Failure("no_connection", ""))


def test_reads_are_not_writes():
    assert not failover.is_write("  select 1") and not failover.is_write("SHOW transaction_read_only")
    assert failover.is_write("INSERT INTO accounts DEFAULT VALUES") and failover.is_write("with x as (select 1) delete from t")
