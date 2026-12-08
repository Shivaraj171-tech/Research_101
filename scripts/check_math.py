"""Recompute every worked-example number used in scripts/paper_math.py. Run: python3 scripts/check_math.py"""
import math
from statistics import NormalDist
Phi = NormalDist().cdf
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h
checks = {
 "aura: 0.9 ln19 / 4": (0.9 * math.log(19) / 4, 0.66),
 "aura: sigma=2 -> presses": (0.9 * math.log(19) / 1, 2.65),
 "aura: 1-0.05^(1/10)": (1 - 0.05 ** 0.1, 0.259),
 "acp: 96/200": ((0.95 + 0.01) / (0.01 * 200), 0.48),
 "acp: 96/10000": ((0.95 + 0.01) / (0.01 * 10000), 0.0096),
 "robust: e^60 / 1e26": (math.exp(60) / 1e26, 1.14),
 "cpsf: ceil(1001*0.99)": (math.ceil(1001 * 0.99), 991),
 "cpsf: (49-10)/49": ((49 - 10) / 49, 0.796),
 "cpsf: (27-15)/27": ((27 - 15) / 27, 0.444),
 "cpsf: time": ((10.05 - 8.278) / 10.05, 0.176),
 "cdp: (19.2-13.9)/13.9": ((19.2 - 13.9) / 13.9, 0.38),
 "crc: wilson 15/500 lo": (wilson(15, 500)[0], 0.018),
 "crc: wilson 15/500 hi": (wilson(15, 500)[1], 0.049),
 "vidp: wilson 14/20 lo": (wilson(14, 20)[0], 0.48),
 "vidp: wilson 14/20 hi": (wilson(14, 20)[1], 0.85),
 "vidp: wilson 8/20 lo": (wilson(8, 20)[0], 0.22),
 "vidp: wilson 8/20 hi": (wilson(8, 20)[1], 0.61),
 "vidp: z": (0.3 / math.sqrt(0.55 * 0.45 * 0.1), 1.91),
 "vidp: p": (2 * (1 - Phi(0.3 / math.sqrt(0.55 * 0.45 * 0.1))), 0.057),
 "frvla: wilson 12/20 lo": (wilson(12, 20)[0], 0.387),
 "frvla: wilson 12/20 hi": (wilson(12, 20)[1], 0.781),
 "route: n": ((1.96 + 0.84) ** 2 * (0.4969 * 0.5031 + 0.4719 * 0.5281) / 0.025 ** 2, 6260),
 "route: ETS": ((118.45 - 109.87) / 109.87, 0.078),
 "liberopro: 1-0.05^(1/50)": (1 - 0.05 ** (1 / 50), 0.058),
 "liberopro: wilson 19/50 lo": (wilson(19, 50)[0], 0.259),
 "liberopro: wilson 19/50 hi": (wilson(19, 50)[1], 0.518),
 "liberoplus: drop": ((76.5 - 1.1) / 76.5, 0.986),
 "r3m: bias": (1.5388 * math.sqrt(0.25 / 50), 0.109),
 "usf: mix": (0.7 * 75 + 0.3 * 95, 81),
 "rayleigh: mean/sd": (math.sqrt(math.pi / (4 - math.pi)), 1.913),
 "defcor: P(X<0)": (Phi(-14.3 / 20.9), 0.25),
 "resus: 1/cos30": (1 / math.cos(math.radians(30)), 1.155),
 "precise: Phi(0.5)": (Phi(0.5), 0.69),
 "rusopt: 0.02 rad deg": (math.degrees(0.1 / 5), 1.15),
 "spinal: e_T": (0.5 * (1.05 ** 40 - 1) / 0.05, 60),
 "spinal: ratio": (12.87 / 5.18, 2.5),
 "hase: rel": (23.27 / 59.64, 0.39),
 "usq: wilson 22/30 lo": (wilson(22, 30)[0], 0.556),
 "usq: wilson 22/30 hi": (wilson(22, 30)[1], 0.858),
 "soft: 0.023/0.007": (0.023 / 0.007, 3.3),
}
bad = 0
for k, (got, want) in checks.items():
    ok = abs(got - want) <= 0.012 * max(1, abs(want))
    bad += not ok
    print(("ok  " if ok else "FAIL"), k, round(got, 4), "vs", want)
print("ALL PASS" if not bad else f"{bad} FAILED")
