"""Small binding to the system LittleCMS 2 ABI."""

import ctypes as ct

lib = ct.CDLL("liblcms2.so.2")
P, U = ct.c_void_p, ct.c_uint32


def bind(name, result, *args):
    fn = getattr(lib, "cms" + name)
    fn.restype = result
    fn.argtypes = args
    return fn


create = bind("Create_sRGBProfile", P)
close = bind("CloseProfile", ct.c_int, P)
version_set = bind("SetProfileVersion", None, P, ct.c_double)
save = bind("SaveProfileToMem", ct.c_int, P, P, ct.POINTER(U))
load = bind("OpenProfileFromMem", P, P, U)
read = bind("ReadTag", P, P, U)
transform = bind("CreateTransform", P, P, U, P, U, U, U)
destroy = bind("DeleteTransform", None, P)
RGB16 = (4 << 16) | (3 << 3) | 2


def srgb(version=4):
    p = create()
    if not p:
        raise ValueError("Cannot create sRGB")
    try:
        version_set(p, 4.3 if version == 4 else 2.1)
        n = U()
        if save(p, None, ct.byref(n)):
            buf = ct.create_string_buffer(n.value)
            if save(p, buf, ct.byref(n)):
                return buf.raw
        raise ValueError("Cannot serialize sRGB")
    finally:
        close(p)


def validate(data, tags):
    p = load(data, len(data))
    if not p:
        raise ValueError("LittleCMS rejected the ICC profile")
    try:
        for key in (
            b"desc",
            b"wtpt",
            b"vcgt",
            b"rTRC",
            b"gTRC",
            b"bTRC",
            b"rXYZ",
            b"gXYZ",
            b"bXYZ",
        ):
            if key in tags and not read(p, int.from_bytes(key, "big")):
                raise ValueError(f"LittleCMS cannot read {key.decode()}")
        target = create()
        if not target:
            raise ValueError("Cannot create sRGB")
        try:
            t = transform(p, RGB16, target, RGB16, 0, 0x100)  # cmsFLAGS_NOOPTIMIZE
            if not t:
                raise ValueError("LittleCMS could not construct an RGB transform")
            destroy(t)
        finally:
            close(target)
    finally:
        close(p)
