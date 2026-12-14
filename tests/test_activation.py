from dataclasses import replace

import numpy as np
import pytest
from test_system import Fake, a, b, left

from icc_editor.activation import Activation
from icc_editor.curves import linear
from icc_editor.lcms import srgb
from icc_editor.system import Manager, check_output


def test_output():
    assert not check_output(linear())
    c = np.zeros((3, 256))
    c[:, 229:231] = 1
    c[:, -1] = 1
    assert len(check_output(c)) >= 7
    for bad in [c * np.nan, c - 1, c[:2], c[:, :1]]:
        with pytest.raises(ValueError):
            check_output(bad)


@pytest.fixture
def trial(tmp_path):
    api = Fake()
    profiles = []
    for entry in (a, b):
        path = tmp_path / entry.name
        path.write_bytes(srgb())
        profiles.append(replace(entry, file=str(path)))
    d = replace(left, profiles=tuple(profiles))
    api.devices[0] = d
    return Activation(Manager(api, tmp_path)), api, d, profiles[1]


@pytest.mark.parametrize("keep", [True, False])
def test_decision(trial, keep):
    t, api, d, entry = trial

    def decide():
        assert t.path.exists() and api.devices[0].default == entry
        return keep

    assert t.run(d, entry, None, lambda _: True, decide) == keep
    assert api.devices[0].default_path == (b.path if keep else a.path)
    assert not t.path.exists()


def test_external(trial):
    t, api, d, entry = trial

    def external():
        api.devices[0] = replace(d, default_path="/external")
        return False

    with pytest.raises(RuntimeError):
        t.run(d, entry, None, lambda _: True, external)
    assert t.path.exists() and len(api.calls) == 1
    api.devices[0] = replace(d, default_path=b.path)
    Activation(t.manager).recover(api.devices[0])
    assert not t.path.exists() and api.devices[0].default_path == a.path


def test_interrupted_failure(trial):
    t, api, d, entry = trial

    def stop():
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        t.run(d, entry, None, None, stop)
    call = api.device_call

    def fail(*args):
        raise TimeoutError

    api.device_call = fail
    with pytest.raises(RuntimeError, match="unverified"):
        t.recover(api.devices[0])
    assert t.path.exists()
    api.device_call = call
    t.recover(api.devices[0])
    assert api.devices[0].default == d.default


def test_apply_timeout(trial, tmp_path, monkeypatch):
    from icc_editor.panel import Decision
    from icc_editor.profile import Profile
    from icc_editor.writer import render

    t, api, d, entry = trial
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    data = render(Profile(srgb()), "Black", {"brightness": 0})

    def lookup(file):
        assert t.path.exists()
        new = replace(entry, file=file)
        api.devices[0] = replace(d, profiles=(d.default, new))
        return new

    api.lookup = lookup

    def timeout():
        choice = Decision(d, 0, None)
        choice.answer(True)
        return choice.wait(lambda: False)

    with pytest.raises(RuntimeError, match="cancelled"):
        t.run(d, None, data, lambda _: False, timeout)
    assert not api.calls
    assert not t.run(d, None, data, lambda issues: bool(issues), timeout)
    assert len(api.calls) == 2 and api.devices[0].default == d.default


def test_black_preview(tmp_path):
    from test_preview import API, d, original

    from icc_editor.preview import Preview

    api = API()
    p = Preview(api, tmp_path)
    p.update(d, linear() * 0, approve=lambda issues: bool(issues))
    assert api.ramps == [[0] * 3] * 3
    p.cancel()
    assert api.ramps == original


def test_failure_after_switch(trial):
    t, api, d, entry = trial
    call = api.device_call

    def fail_after(d, method, *args):
        call(d, method, *args)
        if args[-1] == entry.path:
            raise TimeoutError("lost reply")

    api.device_call = fail_after
    with pytest.raises(RuntimeError, match="lost reply"):
        t.run(d, entry, None, None, lambda: pytest.fail("unverified activation"))
    assert api.devices[0].default == d.default and not t.path.exists()


def test_no_default(trial):
    t, api, d, entry = trial
    api.devices[0] = replace(d, default_path="")
    with pytest.raises(RuntimeError, match="restorable"):
        t.run(api.devices[0], entry, None, None, None)
    assert not api.calls
