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
