from unittest.mock import MagicMock

from cloud_sql import CloudSQLError, CloudSQLManager
from execution_lock import ExecutionLock, LockError


class FakeSQL:
    def __init__(self):
        self.state = "STOPPED"
        self.policy = "NEVER"
        self.ops = []

    def instances(self):
        return self

    def operations(self):
        return self

    def get(self, project, instance=None, operation=None):
        request = MagicMock()
        if operation:
            request.execute.return_value = {"status": "DONE"}
        else:
            request.execute.return_value = {
                "state": self.state,
                "settings": {"activationPolicy": self.policy},
            }
        return request

    def patch(self, project, instance, body):
        self.ops.append(body)
        policy = body["settings"]["activationPolicy"]
        self.policy = policy
        self.state = "RUNNABLE" if policy == "ALWAYS" else "STOPPED"
        request = MagicMock()
        request.execute.return_value = {"name": "op-1"}
        return request


def test_start_sets_activation_policy_always():
    client = FakeSQL()
    manager = CloudSQLManager("p", "i", poll_interval_seconds=0, start_timeout_seconds=5, client=client, sleeper=lambda _: None)
    instance = manager.ensure_started()
    assert instance["state"] == "RUNNABLE"
    assert client.policy == "ALWAYS"


def test_keep_cloud_sql_running_defaults_off(monkeypatch):
    monkeypatch.delenv("KEEP_CLOUD_SQL_RUNNING", raising=False)
    from config import load_settings

    assert load_settings().keep_cloud_sql_running is False


def test_keep_cloud_sql_running_can_be_enabled(monkeypatch):
    monkeypatch.setenv("KEEP_CLOUD_SQL_RUNNING", "true")
    from config import load_settings

    assert load_settings().keep_cloud_sql_running is True


def test_cleanup_skips_stop_when_keep_running(monkeypatch):
    from types import SimpleNamespace

    import main

    stopped = {"called": False}

    class FakeSQL:
        def stop(self):
            stopped["called"] = True

    class FakeLock:
        def __init__(self):
            self.state = {"started_at": 100}

        def release(self, handle):
            return None

        def read_state(self):
            return self.state

        def write_state(self, state):
            self.state = state

    lock = FakeLock()
    settings = SimpleNamespace(keep_cloud_sql_running=True)
    main._cleanup(settings, FakeSQL(), lock, object(), True, 100.0, "exec-1", "intelligence")
    assert stopped["called"] is False
    assert lock.state["status"] == "idle"
    assert lock.state["started_at"] == 100


def test_cleanup_stops_sql_by_default():
    from types import SimpleNamespace

    import main

    stopped = {"called": False}

    class FakeSQL:
        def stop(self):
            stopped["called"] = True

    class FakeLock:
        def __init__(self):
            self.state = {}

        def release(self, handle):
            return None

        def read_state(self):
            return self.state

        def write_state(self, state):
            self.state = state

    lock = FakeLock()
    settings = SimpleNamespace(keep_cloud_sql_running=False)
    main._cleanup(settings, FakeSQL(), lock, object(), True, 100.0, "exec-1", "intelligence")
    assert stopped["called"] is True
    assert "started_at" not in lock.state


def test_stop_sets_activation_policy_never():
    client = FakeSQL()
    client.state = "RUNNABLE"
    client.policy = "ALWAYS"
    manager = CloudSQLManager("p", "i", poll_interval_seconds=0, start_timeout_seconds=5, client=client, sleeper=lambda _: None)
    manager.stop()
    assert client.policy == "NEVER"
    assert client.state == "STOPPED"


def test_start_timeout():
    client = FakeSQL()

    def never_ready(project, instance=None, operation=None):
        request = MagicMock()
        if operation:
            request.execute.return_value = {"status": "DONE"}
        else:
            request.execute.return_value = {"state": "PENDING_CREATE", "settings": {"activationPolicy": "ALWAYS"}}
        return request

    client.get = never_ready
    manager = CloudSQLManager(
        "p",
        "i",
        poll_interval_seconds=0,
        start_timeout_seconds=0,
        client=client,
        sleeper=lambda _: None,
        clock=iter([0, 0, 1]).__next__,
    )
    try:
        manager.wait_until_runnable()
        assert False, "expected timeout"
    except CloudSQLError as exc:
        assert "Timed out" in str(exc)


class FakeBlob:
    def __init__(self):
        self.generation = None
        self.data = None

    def reload(self):
        if self.data is None:
            from google.api_core.exceptions import NotFound

            raise NotFound("missing")

    def download_as_text(self):
        return self.data

    def upload_from_string(self, data, content_type=None, if_generation_match=None):
        if if_generation_match == 0 and self.data is not None:
            from google.api_core.exceptions import PreconditionFailed

            raise PreconditionFailed("exists")
        self.data = data
        self.generation = 1 if self.generation is None else self.generation + 1

    def delete(self, if_generation_match=None):
        self.data = None


class FakeBucket:
    def __init__(self, blob):
        self._blob = blob

    def blob(self, name):
        return self._blob


class FakeStorage:
    def __init__(self):
        self._blob = FakeBlob()

    def bucket(self, name):
        return FakeBucket(self._blob)


def test_lock_prevents_concurrent_execution():
    storage = FakeStorage()
    lock = ExecutionLock("bucket", ttl_seconds=60, storage_client=storage, clock=lambda: 100)
    first = lock.acquire("intelligence")
    try:
        lock.acquire("subscriptions")
        assert False, "expected lock error"
    except LockError:
        pass
    lock.release(first)
