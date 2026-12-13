"""Serial worker for colord and Mutter. Only GUI callbacks touch widgets."""

from concurrent.futures import ThreadPoolExecutor
from time import monotonic

from PySide6 import QtWidgets as W
from PySide6.QtCore import QSignalBlocker, QTimer

from .preview import Preview
from .system import Manager
from .widgets import button, label, row


class Panel:
    def __init__(self, w, api):
        self.w = w
        self.api = api
        self.manager = Manager(api)
        self.preview = Preview(api)
        self.pool = ThreadPoolExecutor(1)
        self.tasks = []
        self.device = None
        self.deadline = 0
        self.next_scan = 0
        self.change_due = 0
        self.busy = False
        self.closed = False
        w.panel = self
        section = W.QVBoxLayout()
        w.sidebar.insertLayout(0, section)
        section.addWidget(label("Monitor", True))
        self.monitors = W.QComboBox()
        self.monitors.setAccessibleName("Target monitor")
        self.monitors.addItem("Offline editing", None)
        self.monitors.currentIndexChanged.connect(self.choose)
        section.addWidget(self.monitors)
        self.details = label("Looking for displays…")
        section.addWidget(self.details)
        self.entries = W.QComboBox()
        self.entries.setAccessibleName("Associated profiles")
        section.addWidget(self.entries)
        self.open = button("Open", self.open_entry)
        self.default = button("Set default…", self.make_default)
        section.addLayout(row(self.open, self.default))
        self.restore = button(
            "Restore previous…",
            lambda: self.confirm("Restore the previous profile", self.manager.restore),
        )
        section.addWidget(self.restore)
        self.live = W.QCheckBox("Live preview · 20 s")
        self.live.clicked.connect(self.toggle)
        section.addWidget(self.live)
        self.apply = button("Apply…", lambda: w.attempt(self.install))
        self.apply.setObjectName("primary")
        self.cancel = button("Cancel", self.stop)
        section.addLayout(row(self.apply, self.cancel))
        self.recover = button(
            "Recover preview…",
            lambda: self.confirm(
                "Restore the interrupted preview's original gamma", self.preview.recover
            ),
        )
        section.addWidget(self.recover)
        self.recover.setVisible(self.preview.pending())
        self.refresh_controls()
        self.timer = QTimer(w)
        self.timer.timeout.connect(self.tick)
        self.timer.start(60)
        self.tick()

    def refresh_controls(self):
        live = self.live.isChecked()
        active = bool(self.device and self.device.enabled and not self.busy)
        self.monitors.setEnabled(not live and not self.busy)
        self.entries.setEnabled(not live and self.entries.count() > 0 and not self.busy)
        self.open.setEnabled(self.entries.isEnabled())
        self.default.setEnabled(active and self.entries.isEnabled())
        self.restore.setEnabled(
            active and not live and self.manager.record(self.device).exists()
        )
        self.recover.setEnabled(active and not live)
        self.cancel.setEnabled(live)
        self.live.setEnabled(active)
        self.apply.setEnabled(active)

    def choose(self):
        d = self.device = self.monitors.currentData()
        self.w.monitor = d.key if d else ""
        self.entries.clear()
        self.w.statusBar().showMessage(
            "Target   "
            + d.model
            + " · "
            + d.connector
            + "    |    Open an associated profile or edit the current document"
            if d
            else "Offline editing"
        )
        if d:
            for p in d.profiles:
                self.entries.addItem(p.name, p)
            current = d.profiles[0].name if d.profiles else "None"
            self.details.setText(
                f"{d.vendor}\n"
                + ("RGB · colord" if d.enabled else "Unavailable or mirrored")
                + f"\nDefault   {current[:55]}"
            )
            self.details.setToolTip(d.id)
            self.w.device_info.setPlainText(
                f"{d.vendor} {d.model}\n{d.connector}\n{d.id}\nEDID  {d.edid}\n\nAssociated profiles (default first)\n"
                + "\n\n".join(f"{p.name}\n{p.file}" for p in d.profiles)
            )
        else:
            self.details.setText("Select a display to apply a profile.")
            self.w.device_info.setPlainText("No monitor selected.")
        self.refresh_controls()

    def display(self, devices):
        old = self.device
        if self.live.isChecked() and old not in devices:
            self.stop()
        if devices and devices == [
            self.monitors.itemData(i) for i in range(1, self.monitors.count())
        ]:
            return
        with QSignalBlocker(self.monitors):
            self.monitors.clear()
            self.monitors.addItem("Offline editing", None)
            for d in devices:
                self.monitors.addItem(f"{d.model} · {d.connector}", d)
                if old and old.key == d.key:
                    self.monitors.setCurrentIndex(self.monitors.count() - 1)
        if old != self.monitors.currentData() or not old:
            self.choose()
        if not devices:
            self.details.setText("No displays found. Offline editing available.")

    def open_entry(self):
        entry = self.entries.currentData()
        if entry:
            self.w.attempt(lambda: self.w.open_file(entry.file))

    def make_default(self):
        entry = self.entries.currentData()
        self.confirm(
            f"Set {entry.name} as default", lambda d: self.manager.assign(d, entry)
        )

    def install(self):
        if self.w.chart.modified.max(axis=1).max() < 0.1:
            raise ValueError("Increase output before applying a near-black profile")
        data = self.w.generated()
        self.confirm(
            f"Install {self.w.name.text()} and make it the default",
            lambda d: self.manager.install(d, data),
        )

    def confirm(self, text, action):
        d = self.device
        if not d:
            return
        msg = W.QMessageBox(self.w)
        msg.setWindowTitle("Confirm display change")
        from PySide6.QtCore import Qt

        msg.setTextFormat(Qt.PlainText)
        msg.setText(f"{text} on {d.model} ({d.connector})?")
        msg.setStandardButtons(W.QMessageBox.Yes | W.QMessageBox.No)
        msg.setDefaultButton(W.QMessageBox.No)
        if msg.exec() != W.QMessageBox.Yes:
            return
        self.disable_live()
        self.busy = True
        self.refresh_controls()

        def execute():
            self.preview.cancel()
            action(d)

        self.submit("apply", execute)
        self.w.statusBar().showMessage("Updating display…")

    def submit(self, kind, fn):
        self.tasks.append((kind, self.pool.submit(fn)))

    def toggle(self, on):
        if on:
            self.changed()
            self.refresh_controls()
        else:
            self.stop()

    def changed(self):
        if self.live.isChecked():
            self.change_due = monotonic() + 0.35
            self.deadline = self.change_due + 20

    def disable_live(self):
        self.live.setChecked(False)
        self.deadline = self.change_due = 0
        self.live.setText("Live preview · 20 s")

    def stop(self):
        self.disable_live()
        self.busy = True
        self.refresh_controls()
        self.submit("rollback", self.preview.cancel)

    def tick(self):
        now = monotonic()
        while self.tasks and self.tasks[0][1].done():
            kind, future = self.tasks.pop(0)
            if kind in ("apply", "rollback"):
                self.busy = False
                self.next_scan = 0
                self.recover.setVisible(self.preview.pending())
                self.refresh_controls()
            try:
                result = future.result()
            except Exception as e:
                if self.live.isChecked():
                    self.stop()
                if kind == "scan":
                    self.display([])
                    self.details.setText(
                        "Display service unavailable. Editing offline."
                    )
                    self.details.setToolTip(str(e))
                else:
                    self.w.attempt(lambda err=e: future_error(err))
            else:
                if kind == "scan":
                    self.display(result)
                if kind in ("apply", "rollback"):
                    self.w.statusBar().showMessage(
                        "Display updated" if kind == "apply" else "Preview ended", 4000
                    )
        if self.deadline:
            self.live.setText(
                f"Live preview · {max(0, int(self.deadline - now) + 1)} s"
            )
            if now >= self.deadline:
                self.stop()
            elif self.change_due and now >= self.change_due and not self.tasks:
                d = self.device
                ramps = self.w.chart.modified.copy()
                self.change_due = 0
                self.submit("preview", lambda: self.preview.update(d, ramps))
        if now >= self.next_scan and not self.tasks:
            self.next_scan = now + 4
            self.submit("scan", self.api.scan)

    def shutdown(self):
        if self.closed:
            return
        self.closed = True
        self.timer.stop()
        pending = self.pool.submit(self.preview.cancel)
        if hasattr(self.api, "close"):
            self.pool.submit(self.api.close)
        self.pool.shutdown()
        try:
            pending.result()
        except Exception as exc:
            self.w.attempt(lambda err=exc: future_error(err))


def future_error(exc):
    raise RuntimeError(str(exc) or "Display service timed out")
