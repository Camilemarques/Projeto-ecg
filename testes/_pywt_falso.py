"""PyWavelets FALSO (Haar para qualquer família), só para testar a ligação do código
onde o PyWavelets real não está instalado. NÃO testa as famílias de verdade."""
import numpy as np


class Wavelet:
    def __init__(self, nome):
        self.name = nome
        self.dec_len = 2


def dwt_max_level(n, flen):
    return int(np.floor(np.log2(n / (flen - 1))))


def wavedec(x, w, level, mode="symmetric"):
    a, dets = np.asarray(x, float), []
    for _ in range(level):
        if len(a) % 2:
            a = np.r_[a, a[-1]]
        dets.append((a[0::2] - a[1::2]) / np.sqrt(2))
        a = (a[0::2] + a[1::2]) / np.sqrt(2)
    return [a] + dets[::-1]


def waverec(c, w, mode="symmetric"):
    a = c[0]
    for d in c[1:]:
        a = a[:len(d)]
        up = np.empty(2 * len(d))
        up[0::2] = (a + d) / np.sqrt(2)
        up[1::2] = (a - d) / np.sqrt(2)
        a = up
    return a


def threshold(c, thr, mode="soft"):
    return np.sign(c) * np.maximum(np.abs(c) - thr, 0.0)
