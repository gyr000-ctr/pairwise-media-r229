import struct


def _dec(body):
    return float(sum(1 for a, b in zip(struct.unpack('<%di' % (len(body) // 4), body), struct.unpack('<%di' % (len(body) // 4), body)[1:]) if abs(b - a) >= 10))


import os
import random
import struct
import sys
import time
import tracemalloc

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gapcount import GapCount

MAXN = 1024
WIDTH = {1: 1, 2: 2, 3: 4}
PROBE_VALS = (1, 20, 3)
PROBE = b"".join(struct.pack("<i", v) for v in PROBE_VALS)


def _hdr(ver, count):
    return bytes([ver]) + count.to_bytes(WIDTH[ver], "big")


def _rec(ver, values):
    body = b"".join(struct.pack("<i", v) for v in values)
    if ver == 3:
        return _hdr(ver, len(values)) + body + bytes([sum(body) & 0xFF])
    return _hdr(ver, len(values)) + body


def _corpus(seed, count):
    rnd = random.Random(seed)
    out = []
    for _ in range(count):
        n = rnd.randint(1, 8)
        vals = [rnd.randint(-30, 30) for _ in range(n)]
        out.append(_rec(rnd.choice([1, 2, 3]), vals))
    return b"".join(out)


def _expected(data):
    vals = []
    errs = []
    i = 0
    n = len(data)
    while i < n:
        ver = data[i]
        if ver not in (1, 2, 3):
            errs.append(3)
            i += 1
            continue
        w = WIDTH[ver]
        if i + 1 + w > n:
            errs.append(4)
            break
        cnt = int.from_bytes(data[i + 1:i + 1 + w], "big")
        size = 4
        if cnt > MAXN:
            errs.append(1)
            i += 1 + w
            continue
        tail = 1 if ver == 3 else 0
        need = 1 + w + cnt * size + tail
        if i + need > n:
            errs.append(4)
            break
        body = data[i + 1 + w:i + 1 + w + cnt * size]
        if ver == 3 and (sum(body) & 0xFF) != data[i + 1 + w + cnt * size]:
            errs.append(2)
            i += need
            continue
        try:
            vals.append(_dec(body))
        except Exception:
            errs.append(5)
        i += need
    return vals, errs


def _run(data, chunk=None):
    p = GapCount()
    vals = []
    if chunk is None:
        vals.extend(p.feed(data))
    else:
        for i in range(0, len(data), chunk):
            vals.extend(p.feed(data[i:i + chunk]))
    p.close()
    return vals, p.errors()


def _split(data, cuts):
    p = GapCount()
    vals = []
    prev = 0
    for c in cuts:
        vals.extend(p.feed(data[prev:c]))
        prev = c
    vals.extend(p.feed(data[prev:]))
    p.close()
    return vals, p.errors()


def _peak(data):
    tracemalloc.start()
    p = GapCount()
    for i in range(0, len(data), 256):
        p.feed(data[i:i + 256])
    p.close()
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return peak


def _rate(data):
    p = GapCount()
    t0 = time.perf_counter()
    for i in range(0, len(data), 256):
        p.feed(data[i:i + 256])
    p.close()
    dt = time.perf_counter() - t0
    return len(data) / dt if dt else 1e9


DATA = _corpus(5, 40)
MIX = _rec(1, [1, 20]) + _rec(3, [3]) + _rec(2, [25, 30])
BIG = _corpus(13, 4 * 1024 * 1024 // 16)

CASES = [
    ("whole", lambda: _run(DATA) == _expected(DATA)),
    ("expected_table", lambda: _run(MIX) == ([1.0, 0.0, 0.0], [])),
    ("byte_split", lambda: _split(DATA, list(range(1, len(DATA)))) == _expected(DATA)),
    ("halves", lambda: _run(DATA, chunk=len(DATA) // 2) == _expected(DATA)),
    ("field_boundaries", lambda: all(_split(MIX, [k]) == _expected(MIX) for k in range(1, len(MIX)))),
    ("random_300", lambda: all(
        _split(DATA, sorted(random.Random(s).sample(range(1, len(DATA)), 12))) == _expected(DATA)
        for s in range(300))),
    ("version_mix", lambda: _run(MIX) == _expected(MIX)),
    ("bad_version", lambda: _run(_rec(1, PROBE) + bytes([9]) + _rec(1, PROBE))[1] == [3]),
    ("bad_checksum", lambda: _run(_rec(3, PROBE_VALS)[:-1] + bytes([_rec(3, PROBE_VALS)[-1] ^ 0xFF]))[1] == [2]),
    ("truncated", lambda: _run(bytes([2, 0, 9]) + PROBE)[1] == [4]),
    ("too_long", lambda: _run(bytes([2, 9, 9]))[1] == [1]),
    ("precision", lambda: abs(_run(MIX)[0][0] - 1.0) <= 1e-12),
    ("mem_4mb", lambda: _peak(BIG) <= 4096),
    ("throughput", lambda: _rate(BIG) >= 1024 * 1024),
    ("deterministic", lambda: _run(DATA) == _run(DATA)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
