"""parity"""

import struct

MAXN = 1024
WIDTH = {1: 1, 2: 2, 3: 4}


def _dec(body):
    return float(sum(1 for v in struct.unpack('<%di' % (len(body) // 4), body) if v % 2 != 0))


class ParityCount:
    def __init__(self):
        raise NotImplementedError

    def feed(self, chunk):
        raise NotImplementedError

    def close(self):
        raise NotImplementedError

    def errors(self):
        raise NotImplementedError
