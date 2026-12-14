"""Bounded file operations for the Linux desktop."""

import os
import stat
from contextlib import contextmanager


@contextmanager
def regular(path, *, follow=False, lock=False):
    flags = os.O_NONBLOCK | (0 if follow else os.O_NOFOLLOW)
    flags |= (os.O_CREAT | os.O_RDWR) if lock else os.O_RDONLY
    with os.fdopen(
        os.open(path, flags, 0o600), "r+b" if lock else "rb", buffering=0
    ) as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ValueError("Select a regular file")
        yield f


def bounded(path, limit, *, follow=False):
    with regular(path, follow=follow) as f:
        if os.fstat(f.fileno()).st_size > limit:
            raise ValueError("File exceeds size limit")
        data = f.read(limit + 1)
        if len(data) > limit:
            raise ValueError("File exceeds size limit")
        return data
