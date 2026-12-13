def test_launcher(monkeypatch, tmp_path):
    from icc_editor.launcher import install

    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    install()
    file = tmp_path / "applications/icc-profile-editor.desktop"
    assert "-m icc_editor %f" in file.read_text()
    assert (tmp_path / "icons/hicolor/scalable/apps/icc-profile-editor.svg").exists()
