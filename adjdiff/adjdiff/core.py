"""adjdiff"""

import struct

MAXN = 1024
WIDTH = {1: 1, 2: 2, 3: 4}


def _dec(body):
    return float(sum(abs(b - a) for a, b in zip(struct.unpack('<%di' % (len(body) // 4), body), struct.unpack('<%di' % (len(body) // 4), body)[1:])))


class AdjDiffSum:
    def __init__(self):
        raise NotImplementedError

    def feed(self, chunk):
        raise NotImplementedError

    def close(self):
        raise NotImplementedError

    def errors(self):
        raise NotImplementedError
