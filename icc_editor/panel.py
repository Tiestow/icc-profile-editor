"""Serial worker for colord and Mutter. Only GUI callbacks touch widgets."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import SimpleQueue
from threading import Event
from time import monotonic

from PySide6 import QtWidgets as W
from PySide6.QtCore import QSignalBlocker, QTimer

from .activation import Activation
from .preview import Preview
from .system import Manager, check_output, verify_mapping
from .widgets import button, label, row


class Decision:
    """Worker owns expiry even if the GUI event loop is stalled."""

    def __init__(self, d, seconds, issues):
        self.device = d
        self.issues = issues
        self.deadline = monotonic() + seconds
        self.done = Event()
        self.accepted = False

    def answer(self, yes):
        if not self.done.is_set():
            self.accepted = yes and monotonic() < self.deadline
            self.done.set()

    def wait(self, cancelled):
        while not self.done.wait(0.05):
            if cancelled() or monotonic() >= self.deadline:
                self.answer(False)
        return self.accepted and not cancelled()


class Panel:
    def __init__(self, w, api):
        self.w = w
        self.api = api
        self.manager = Manager(api)
        self.preview = Preview(api)
        self.activation = Activation(self.manager)
        self.prompts = SimpleQueue()
        self.dialog = None
        self.closing = Event()
        self.pool = ThreadPoolExecutor(1)
        self.tasks = []
        self.device = None
        self.devices = []
        self.cancelled = Event()
        self.refreshing = False
        self.deadline = 0
        self.next_scan = 0
        self.scan_cancel = Event()
        self.catalog = api.start_catalog() if hasattr(api, "start_catalog") else None
        self.change_due = 0
        self.busy = False
        self.closed = False
        w.panel = self
        section = W.QVBoxLayout()
        w.sidebar.insertLayout(0, section)
        section.addWidget(label("Target monitor", True))
        self.monitors = W.QComboBox()
        self.monitors.setAccessibleName("Target monitor")
        self.monitors.addItem("Offline editing", None)
        self.monitors.currentIndexChanged.connect(self.choose)
        section.addWidget(self.monitors)
        self.details = label("Looking for displays…")
        section.addWidget(self.details)
        self.open_current = button("Open current profile", self.open_default)
        section.addWidget(self.open_current)
        self.auto_load = W.QCheckBox("Load on monitor switch")
        section.addWidget(self.auto_load)
        self.mismatch_label = label("Source may belong to another display.")
        self.mismatch_label.setObjectName("warning")
        section.addWidget(self.mismatch_label)
        self.entries = W.QComboBox()
        self.entries.setAccessibleName("Associated profiles")
        section.addWidget(self.entries)
        self.open = button("Open", self.open_entry)
        self.default = button("Set default…", self.make_default)
        section.addLayout(row(self.open, self.default))
        self.restore = button(
            "Restore previous…",
            lambda: self.confirm(
                "Restore the previous profile",
                previous=True,
            ),
        )
        section.addWidget(self.restore)
        self.countdown = label("")
        self.countdown.setObjectName("warning")
        w.statusBar().addPermanentWidget(self.countdown)
        self.live = W.QCheckBox("Live preview · 20 s")
        self.live.clicked.connect(self.toggle)
        w.timeout.valueChanged.connect(self.update_timeout)
        self.update_timeout()
        section.addWidget(self.live)
        self.apply = button("Apply…", lambda: w.attempt(self.install))
        self.apply.setObjectName("primary")
        self.cancel = button("Cancel", self.stop)
        section.addLayout(row(self.apply, self.cancel))
        self.recover = button(
            "Recover changes…",
            lambda: self.confirm(
                "Restore the interrupted display change", recovery=True
            ),
        )
        self.live.setToolTip(
            "Temporarily replace display ramps. Each edit restarts automatic rollback. Cancel keeps your edits."
        )
        self.restore.setToolTip(
            "Make the preceding recorded default active again if still associated."
        )
        self.apply.setToolTip(
            "End preview, install a new ICC and activate it on this target. Excludes pattern effects."
        )
        section.addWidget(self.recover)
        self.recover.setVisible(
            (self.preview.pending() or self.activation.path.exists())
        )
        self.refresh_controls()
        self.timer = QTimer(w)
        self.timer.timeout.connect(self.tick)
        self.timer.start(60)
        self.tick()

    def update_timeout(self):
        if not self.live.isChecked():
            self.live.setText(f"Live preview · {self.w.timeout.value()} s")

    def mismatch(self):
        d = self.device
        if not d:
            return False
        p = self.w.profile
        if self.w.source_key and self.w.source_key != d.key:
            return True
        try:
            verify_mapping(d, p.tags.get(b"meta", b""))
        except ValueError:
            return True
        owners = {
            device.key
            for device in self.devices
            for entry in device.profiles
            if p.path and str(p.path) == entry.file
        }
        return bool(owners and d.key not in owners)

    def allow_source(self):
        return (
            not self.mismatch()
            or W.QMessageBox.question(
                self.w,
                "Check source profile",
                "The open source may belong to another monitor. Continue with the selected target?",
                W.QMessageBox.Yes | W.QMessageBox.No,
                W.QMessageBox.No,
            )
            == W.QMessageBox.Yes
        )

    def open_default(self):
        d = self.device
        if d and d.default:
            self.w.attempt(lambda: self.w.open_file(d.default.file, d.key))

    def refresh_controls(self):
        live = self.live.isChecked()
        active = bool(self.device and self.device.enabled and not self.busy)
        self.monitors.setEnabled(not live and not self.busy)
        self.entries.setEnabled(not live and self.entries.count() > 0 and not self.busy)
        self.open_current.setEnabled(
            bool(self.entries.isEnabled() and self.device.default)
        )
        self.mismatch_label.setVisible(self.mismatch())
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
                if p.path == d.default_path:
                    self.entries.setCurrentIndex(self.entries.count() - 1)
            current = (
                d.default.name
                if d.default
                else ("None" if d.enabled else "Unavailable")
            )
            self.details.setText(
                f"{d.vendor}\n"
                + ("RGB · colord" if d.enabled else "Unavailable or mirrored")
                + f"\nDefault   {current[:55]}"
            )
            self.details.setToolTip("Default profile · " + current)
            self.w.device_info.setPlainText(
                f"{d.vendor} {d.model}\n{d.connector}\n\nAssociated profiles\n"
                + "\n\n".join(f"{p.name}\n{Path(p.file).name}" for p in d.profiles)
            )
        else:
            self.details.setToolTip("")
            self.details.setText("Select a display to apply a profile.")
            self.w.device_info.setPlainText("No monitor selected.")
        self.refresh_controls()
        if self.auto_load.isChecked() and not self.refreshing:
            self.open_default()

    def display(self, devices):
        old = self.device
        self.devices = devices
        if (
            self.live.isChecked()
            and old
            and not any(
                device.enabled
                and device.key == old.key
                and device.path == old.path
                and device.default_path == old.default_path
                and device.model == old.model
                and device.vendor == old.vendor
                for device in devices
            )
        ):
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
                if (
                    old
                    and old.key == d.key
                    and sum(x.key == d.key for x in devices) == 1
                ):
                    self.monitors.setCurrentIndex(self.monitors.count() - 1)
        if old != self.monitors.currentData() or not old:
            self.refreshing = True
            self.choose()
            self.refreshing = False
        self.refresh_controls()
        if not devices:
            self.details.setText("No displays found. Offline editing available.")

    def open_entry(self):
        entry = self.entries.currentData()
        if entry:
            self.w.attempt(lambda: self.w.open_file(entry.file, self.device.key))

    def make_default(self):
        entry = self.entries.currentData()
        self.confirm(
            f"Set {entry.name} as default",
            entry=entry,
        )

    def install(self):
        check_output(self.w.chart.modified)
        if not self.allow_source():
            return
        data = self.w.generated()
        self.confirm(
            f"Install {self.w.name.text()} and make it the default",
            data=data,
        )

    def ask(self, d, seconds, issues=None, cancelled=lambda: False):
        request = Decision(d, seconds, issues)
        self.prompts.put(request)
        return request.wait(lambda: self.closing.is_set() or cancelled())

    def show_prompt(self, request):
        from PySide6.QtCore import Qt

        if request.done.is_set():
            return
        box = W.QMessageBox(self.w)
        self.dialog = box
        box.setTextFormat(Qt.PlainText)
        box.setWindowTitle(
            "Check calibration" if request.issues else "Keep display changes?"
        )
        box.setIcon(W.QMessageBox.Warning if request.issues else W.QMessageBox.Question)
        d = request.device
        box.setText(f"{d.model} ({d.connector})")
        yes = box.addButton(
            "Continue" if request.issues else "Keep changes", W.QMessageBox.AcceptRole
        )
        no = box.addButton(
            "Cancel" if request.issues else "Revert", W.QMessageBox.RejectRole
        )
        box.setDefaultButton(no)
        box.setEscapeButton(no)
        timer = QTimer(box)

        def update():
            if request.done.is_set():
                box.reject()
                return
            seconds = max(0, int(request.deadline - monotonic()) + 1)
            if request.issues:
                message = (
                    "The display may become unreadable. Continue only if intentional.\n"
                    + "\n".join(request.issues)
                    + f"\nCancel in {seconds} s"
                )
            else:
                message = f"Restore the previous profile automatically in {seconds} s unless you keep these changes."
            box.setInformativeText(message)

        timer.timeout.connect(update)
        timer.start(100)
        update()

        def finish(_):
            request.answer(box.clickedButton() == yes)
            timer.stop()
            self.dialog = None
            box.deleteLater()

        box.finished.connect(finish)
        screens = W.QApplication.screens()
        if any(screen.name() == d.connector for screen in screens):
            other = next(
                (screen for screen in screens if screen.name() != d.connector), None
            )
            if other:
                box.setScreen(other)
                box.move(other.availableGeometry().center() - box.rect().center())
        box.setWindowModality(Qt.ApplicationModal)
        box.show()

    def confirm(self, text, *, entry=None, data=None, previous=False, recovery=False):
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
        if msg.exec() != W.QMessageBox.Yes or self.busy or self.device != d:
            return
        self.disable_live()
        self.busy = True
        self.refresh_controls()

        seconds = self.w.timeout.value()

        def execute():
            try:
                self.preview.cancel()
            except Exception as exc:
                future_error(exc, "rollback")
            if recovery and not self.activation.path.exists():
                return self.preview.recover(d)

            def locked():
                if recovery:
                    return self.activation.recover(d)
                if self.closing.is_set():
                    raise RuntimeError("Display change cancelled")
                selected = self.manager.previous_entry(d) if previous else entry
                return self.activation.run(
                    d,
                    selected,
                    data,
                    lambda issues: self.ask(d, seconds, issues),
                    lambda: self.ask(d, seconds),
                )

            return self.preview.exclusive(locked)

        self.submit("recovery" if recovery else "apply", execute)
        self.w.statusBar().showMessage("Updating display…", 10000)

    def submit(self, kind, fn):
        self.tasks.append((kind, self.pool.submit(fn)))

    def toggle(self, on):
        if on:
            if (
                not self.allow_source()
                or not self.device
                or self.busy
                or not self.live.isChecked()
            ):
                self.disable_live()
                return
            self.changed()
            self.refresh_controls()
        else:
            self.stop()

    def changed(self):
        if self.live.isChecked():
            self.cancelled.set()
            self.cancelled = Event()
            self.change_due = monotonic() + 0.35
            self.deadline = self.change_due + self.w.timeout.value()

    def disable_live(self):
        self.scan_cancel.set()
        self.cancelled.set()
        self.countdown.clear()
        self.live.setChecked(False)
        self.deadline = self.change_due = 0
        self.update_timeout()

    def stop(self):
        self.disable_live()
        self.busy = True
        self.refresh_controls()
        self.countdown.setText("Ending preview…")
        self.submit("rollback", self.preview.cancel)

    def tick(self):
        if not self.dialog and not self.prompts.empty():
            self.show_prompt(self.prompts.get())
        if self.catalog and not self.catalog.results.empty():
            self.w.set_catalog(self.catalog.results.get())
        now = monotonic()
        while self.tasks and self.tasks[0][1].done():
            kind, future = self.tasks.pop(0)
            if kind in ("apply", "rollback", "recovery"):
                self.countdown.clear()
                self.busy = False
                self.next_scan = 0
                self.recover.setVisible(
                    (self.preview.pending() or self.activation.path.exists())
                )
                self.refresh_controls()
            try:
                result = future.result()
            except Exception as e:
                if kind == "catalog" or (
                    kind in ("scan", "check") and isinstance(e, InterruptedError)
                ):
                    continue
                if self.live.isChecked():
                    self.stop()
                if kind == "apply":
                    self.w.statusBar().showMessage(
                        "Display change unconfirmed. Check GNOME Color."
                    )
                if kind == "scan":
                    self.display([])
                    self.details.setText(
                        "Display service unavailable. Editing offline."
                    )
                    self.details.setToolTip(str(e))
                else:
                    self.w.attempt(lambda err=e: future_error(err, kind))
            else:
                if kind == "scan":
                    self.display(result)
                if kind == "catalog":
                    self.w.set_catalog(result)
                if kind in ("apply", "rollback", "recovery"):
                    self.w.statusBar().showMessage(
                        ("Profile kept" if result else "Previous profile restored")
                        if kind == "apply"
                        else "Display recovery complete",
                        4000,
                    )
        if self.deadline:
            self.live.setText(
                f"Live preview · {max(0, int(self.deadline - now) + 1)} s"
            )
            self.countdown.setText(self.live.text())
            if now >= self.deadline:
                self.stop()
            elif self.change_due and now >= self.change_due and not self.tasks:
                d = self.device
                ramps = self.w.chart.modified.copy()
                self.change_due = 0
                token = self.cancelled
                deadline = self.deadline
                self.submit(
                    "preview",
                    lambda: self.preview.update(
                        d,
                        ramps,
                        lambda: token.is_set() or monotonic() >= deadline,
                        lambda issues: self.ask(
                            d, max(0, deadline - monotonic()), issues, token.is_set
                        ),
                    ),
                )
        if now >= self.next_scan and not self.tasks:
            self.recover.setVisible(
                not self.live.isChecked()
                and (self.preview.pending() or self.activation.path.exists())
            )
            self.next_scan = now + 4
            self.scan_cancel = Event()
            cancel = self.scan_cancel
            self.submit(
                "scan",
                (lambda: self.api.discover(cancel))
                if hasattr(self.api, "discover")
                else self.api.scan,
            )
            if self.live.isChecked():
                self.submit(
                    "check",
                    (lambda: self.api.discover(cancel, self.preview.check))
                    if hasattr(self.api, "discover")
                    else self.preview.check,
                )
            elif not self.catalog and hasattr(self.api, "descriptions"):
                self.submit("catalog", self.api.descriptions)

    def shutdown(self):
        if self.closed:
            return
        self.closed = True
        self.closing.set()
        if self.catalog:
            self.catalog.stop.set()
        if self.dialog:
            self.dialog.reject()
        self.timer.stop()
        self.disable_live()
        pending = self.pool.submit(self.preview.cancel)
        if hasattr(self.api, "close"):
            self.pool.submit(self.api.close)
        self.pool.shutdown()
        for kind, future in [*self.tasks, ("rollback", pending)]:
            if kind not in ("scan", "catalog") and (error := future.exception()):
                if kind != "check" or not isinstance(error, InterruptedError):
                    self.w.attempt(lambda: future_error(error, kind))


def future_error(exc, kind):
    reason = str(exc) or "Display service timed out"
    if kind in ("rollback", "recovery"):
        reason = f"Restoration unverified. {reason}\nReconnect the original monitor and select its original default, then use Recover changes. If another app changed the display, check GNOME Color before retrying."
    elif kind in ("preview", "check"):
        reason = (
            f"Preview stopped. {reason} Check the display while rollback completes."
        )
    raise RuntimeError(reason)
