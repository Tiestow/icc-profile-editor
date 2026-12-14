import pytest

from icc_editor.curves import linear
from icc_editor.preview import Preview
from icc_editor.system import Device

d = Device("/dev", "monitor", "DP-2", "vendor", "model", "serial", True, ())
original = [[0, 1024, 65535]] * 3


class API:
    devices = [d]
    ramps = original

    def scan(self):
        return self.devices

    def gamma(self, device):
        assert device == d
        return (3, 1), self.ramps

    def set_gamma(self, target, ramps):
        assert target == (3, 1)
        self.ramps = ramps


def test_preview(tmp_path):
    api = API()
    p = Preview(api, tmp_path)
    for gain in (0.85, 0.8):
        p.update(d, linear() * gain)
        assert api.ramps[-1][-1] == round(65535 * gain)
    p.cancel()
    assert api.ramps == original
    assert not p.pending()


def test_lost(tmp_path):
    api = API()
    p = Preview(api, tmp_path)
    p.update(d, linear())
    api.devices = []
    with pytest.raises(RuntimeError):
        p.cancel()
    assert p.pending()
    p.release()
    api.devices = [d]
    Preview(api, tmp_path).recover(d)
    assert api.ramps == original


def test_external(tmp_path):
    api = API()
    p = Preview(api, tmp_path)
    p.update(d, linear())
    api.ramps = [[1, 2, 3]] * 3
    with pytest.raises(RuntimeError):
        p.cancel()
    assert api.ramps == [[1, 2, 3]] * 3


def test_ignored(tmp_path):
    api = API()
    api.set_gamma = lambda target, ramps: None
    p = Preview(api, tmp_path)
    with pytest.raises(RuntimeError, match="confirm"):
        p.update(d, linear())
    p.cancel()
    assert not p.pending()


def test_lock_and_no_blackout(tmp_path):
    api = API()
    p = Preview(api, tmp_path)
    with pytest.raises(ValueError):
        p.update(d, linear() * 0)
    assert api.ramps == original
    p.update(d, linear() * 0.9)
    with pytest.raises(RuntimeError, match="Another"):
        Preview(api, tmp_path).update(d, linear())
    p.cancel()
    assert api.ramps == original


def test_cancel_before_write(tmp_path):
    api = API()
    p = Preview(api, tmp_path)
    api.set_gamma = lambda *_: pytest.fail("stale write")
    p.update(d, linear(), lambda: True)
    p.cancel()
    assert not p.pending()


def test_ramp_changed_between_snapshot_and_write(tmp_path):
    api = API()
    p = Preview(api, tmp_path)
    readings = iter([original, [[0, 7000, 65535]] * 3])
    api.gamma = lambda device: ((3, 1), next(readings))
    api.set_gamma = lambda *_: pytest.fail("overwrote external gamma")
    with pytest.raises(RuntimeError, match="changed"):
        p.update(d, linear())


def test_missing_record(tmp_path):
    p = Preview(API(), tmp_path)
    p.update(d, linear())
    p.path.unlink()
    with pytest.raises(RuntimeError, match="missing"):
        p.cancel()


def test_failed_readback_retry(tmp_path):
    api = API()
    p = Preview(api, tmp_path)
    p.update(d, linear())

    def fail(target, ramps):
        api.ramps = ramps
        raise TimeoutError

    api.set_gamma = fail
    with pytest.raises(TimeoutError):
        p.cancel()
    assert p.pending()
    Preview(api, tmp_path).recover(d)
    assert not p.pending()


def test_changed_profile_and_busy_writer(tmp_path):
    from dataclasses import replace

    from icc_editor.system import Entry

    api = API()
    p = Preview(api, tmp_path)
    p.update(d, linear())
    with pytest.raises(RuntimeError, match="Another"):
        Preview(api, tmp_path).exclusive(lambda: pytest.fail("concurrent write"))
    api.devices = [
        replace(d, default_path="/new", profiles=(Entry("/new", "new", ""),))
    ]
    with pytest.raises(RuntimeError, match="default"):
        p.cancel()
    assert p.pending()


def test_black_except_single_spike(tmp_path):
    c = linear() * 0
    c[2, -1] = 1
    with pytest.raises(ValueError):
        Preview(API(), tmp_path).update(d, c)


def test_readback_failure_retains_recovery(tmp_path):
    api = API()
    p = Preview(api, tmp_path)
    p.update(d, linear())

    def ignored(target, ramps):
        pass

    api.set_gamma = ignored
    with pytest.raises(RuntimeError, match="verify"):
        p.cancel()
    assert p.pending()
    api.set_gamma = API.set_gamma.__get__(api)
    Preview(api, tmp_path).recover(d)
    assert api.ramps == original


def test_unsafe_recovery_data(tmp_path):
    import json

    api = API()
    p = Preview(api, tmp_path)
    p.update(d, linear())
    record = json.loads(p.path.read_text())
    record["original"] = [[0] * 3] * 3
    p.path.write_text(json.dumps(record))
    with pytest.raises(ValueError):
        p.cancel()
    assert api.ramps[0][-1] == 65535
