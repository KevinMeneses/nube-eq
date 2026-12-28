"""Pendientes de shelf (1.4): lo medido en tests/out/shelf contra el Butterworth-shelf analogico, y compatibilidad con la 1.3.0."""
import numpy as np, soundfile as sf, pathlib, sys
D = pathlib.Path(__file__).parent / "out/shelf"; SR = 48000; fails = 0
F = np.geomspace(20, 20000, 400)
def load(n): return sf.read(D / f"{n}.wav")[0]
def db(x): return 20 * np.log10(np.abs(x) + 1e-15)
def ok(n, c, x=""):
    global fails
    fails += not c; print(("OK  " if c else "MAL ") + n, x)
N = {0: 1, 1: 2, 2: 3, 3: 4, 4: 6, 5: 8}
def shelf(hi, f0, g, sl, q=0.70710678):
    """prod (s + wz)/(s + wp) de Butterworth: ceros y polos separados por G^(1/n), el Q en el par de mayor Q"""
    n = N[sl]; r = 10 ** (g / 20 / n / 2); s = 1j * F / f0
    if hi: s = 1 / s
    h = np.ones(len(F), complex)
    if n % 2: h *= (s + r) / (s + 1 / r)
    qs = sorted(1 / (2 * np.sin(np.pi * (2 * k + 1) / (2 * n))) for k in range(n // 2))
    if qs: qs[-1] *= q / 0.70710678
    for Q in qs: h *= (s * s + s * r / Q + r * r) / (s * s + s / (r * Q) + 1 / r ** 2)
    return h
def meas(n):
    x = load(n)[:65536, 0]; X = np.fft.rfft(x, 65536); fr = np.fft.rfftfreq(65536, 1 / SR)
    H = X * np.exp(2j * np.pi * fr * (SR // 10) / SR) / 0.5
    return np.interp(F, fr, H.real) + 1j * np.interp(F, fr, H.imag)
nm = ["6", "12", "18", "24", "36", "48"]
for sl in (0, 2, 3, 4, 5):
    e = db(meas(f"s{sl}")) - db(shelf(0, 200, 12, sl) * shelf(1, 5000, -9, sl))
    ok(f"{nm[sl]} dB/oct: grave +12 y agudo -9", abs(e).max() < 0.4, f"error max {abs(e).max():.2f} dB en {F[abs(e).argmax()]:.0f} Hz; plano {db(meas(f's{sl}'))[0]:+.2f} / {db(meas(f's{sl}'))[-1]:+.2f}")
t = shelf(1, 12000, 12, 3)
for n, tol in (("hs12k_24", 0.5), ("nat_hs12k_24", 0.3), ("lin_hs12k_24", 0.3)):
    e = db(meas(n)) - db(t); ok(n, abs(e).max() < tol, f"error max {abs(e).max():.2f} dB en {F[abs(e).argmax()]:.0f} Hz")
for n, h in (("hs12k_12", shelf(1, 12000, 12, 1)), ("ls8k_12", shelf(0, 8000, -24, 1))):
    e = db(meas(n)) - db(h); ok(f"{n}: sin el hueco de la 1.3.0", abs(e).max() < 1, f"error max {abs(e).max():.2f} dB en {F[abs(e).argmax()]:.0f} Hz")
e = db(meas("nor_new")) - db(meas("nor_old")); t = shelf(1, 10000, 3, 1) * shelf(0, 200, -6, 1) * shelf(1, 5000, 4, 1)
ok("ajustes normales contra la 1.3.0", abs(e).max() < 0.1, f"cambia hasta {abs(e).max():.3f} dB en {F[abs(e).argmax()]:.0f} Hz; error contra la teoria: 1.3.0 {abs(db(meas('nor_old')) - db(t)).max():.3f}, ahora {abs(db(meas('nor_new')) - db(t)).max():.3f}")
t = shelf(1, 12000, 12, 3); ph = np.degrees(np.angle(meas("nat_hs12k_24") * np.conj(t))); ok("natural: fase como la analogica", abs(ph).max() < 3, f"{abs(ph).max():.2f} grados")
e = db(meas("q2_48")) - db(shelf(0, 200, -8, 5, 2)); ok("Q 2 con 48 dB/oct", abs(e).max() < 0.2, f"error max {abs(e).max():.2f} dB")
x = load("dyn_48")[SR:int(1.9 * SR), 0]; v = db(np.sqrt((x ** 2).mean() * 2)); ok("dinamica -6 dB con 48 dB/oct", abs(v + 16) < 0.3, f"{v:.2f} (esperado -16)")
y = load("rampa_48")[:, 0]; w = 2 * np.pi * 1000 / SR; r = abs(y[2:] - 2 * np.cos(w) * y[1:-1] + y[:-2])[int(0.1 * SR):int(1.85 * SR)]
ok("rampa de ganancia sin clics", r.max() < 0.005, f"residuo {r.max():.5f}")
for m in ("min", "nat"):
    a, b = load("old_" + m), load("new_" + m); d = abs(a - b).max(); ok(f"proyecto de la 1.3.0 ({m}) identico", d <= (0 if m == 'min' else 1e-9) and abs(a).max() > 0.01, f"diferencia {d:.1e}")
L = {l.split()[0]: l.split()[1:] for l in (D / "log.txt").read_text().splitlines() if l.split()[0] in ("pend", "guardada")}
ok("pendiente por defecto al abrir la 1.3.0 = 12", [float(v) for v in L["pend"][0::1]][:2].count(1.0) >= 1, L["pend"]); ok("la pendiente se guarda", float(L["guardada"][0]) == 5, L["guardada"][0])
print("FALLAS:", fails); sys.exit(1 if fails else 0)
