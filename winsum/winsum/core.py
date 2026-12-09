"""winsum"""

import struct

MAXN = 1024
WIDTH = {1: 1, 2: 2, 3: 4}


def _dec(body):
    return float((lambda v: sum(1 for i in range(len(v) - 3) if sum(v[i:i + 4]) > 20))(struct.unpack('<%di' % (len(body) // 4), body)))


class WinSumCount:
    def __init__(self):
        raise NotImplementedError

    def feed(self, chunk):
        raise NotImplementedError

    def close(self):
        raise NotImplementedError

    def errors(self):
        raise NotImplementedError
