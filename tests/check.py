"""Compara los renders de tests/out con la respuesta teórica. Sale con código 1 si algo falla."""
import numpy as np, soundfile as sf, pathlib, sys
from scipy import signal
D = pathlib.Path(__file__).parent / "out"; SR = 48000
FREQS = np.array([30, 60, 100, 200, 315, 500, 1000, 2000, 3000, 5000, 8000, 12000, 16000])

def rbj_dig(kind, f0, g=0, q=0.7071):   # el RBJ digital de siempre (con cramping): solo para comparar
    A = 10 ** (g / 40); w = 2 * np.pi * f0 / SR; c, s = np.cos(w), np.sin(w); al = s / (2 * q)
    if kind == "bell": b = [1 + al * A, -2 * c, 1 - al * A]; a = [1 + al / A, -2 * c, 1 - al / A]
    elif kind == "notch": b = [1, -2 * c, 1]; a = [1 + al, -2 * c, 1 - al]
    elif kind == "bp": b = [al, 0, -al]; a = [1 + al, -2 * c, 1 - al]
    elif kind in ("ls", "hs"):
        sA = 2 * np.sqrt(A) * al
        if kind == "ls":
            b = [A * ((A + 1) - (A - 1) * c + sA), 2 * A * ((A - 1) - (A + 1) * c), A * ((A + 1) - (A - 1) * c - sA)]
            a = [(A + 1) + (A - 1) * c + sA, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - sA]
        else:
            b = [A * ((A + 1) + (A - 1) * c + sA), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - sA)]
            a = [(A + 1) - (A - 1) * c + sA, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - sA]
    return b, a

# Teoría = la EQ analógica (el plugin tiene anti-cramping desde 1.3.0): mismos prototipos del cookbook RBJ,
# sin la bilineal. s normalizada a f0.
def rbj(kind, f0, g=0, q=0.7071):
    A = 10 ** (g / 40); r = np.sqrt(A) / q
    if kind == "bell": b, a = [1, A / q, 1], [1, 1 / (A * q), 1]
    elif kind == "notch": b, a = [1, 0, 1], [1, 1 / q, 1]
    elif kind == "bp": b, a = [0, 1 / q, 0], [1, 1 / q, 1]
    elif kind == "ls": b, a = [A, A * r, A * A], [A, r, 1]
    elif kind == "hs": b, a = [A * A, A * r, A], [1, r, A]
    return ("A", b, a, f0)

def resp(ba_list, f=FREQS):
    h = np.ones(len(f), complex)
    for item in ba_list:
        if isinstance(item, tuple) and item[0] == "A": h *= signal.freqs(item[1], item[2], worN=f / item[3])[1]
        elif isinstance(item, tuple) and item[0] == "B": h *= signal.freqs(item[1], item[2], worN=2 * np.pi * f)[1]
        elif isinstance(item, np.ndarray): h *= signal.sosfreqz(item, worN=f, fs=SR)[1]
        else: h *= signal.freqz(item[0], item[1], worN=f, fs=SR)[1]
    return h

def db(x): return 20 * np.log10(np.abs(x) + 1e-15)
def bw(n, f0, kind): return [("B",) + tuple(signal.butter(n, 2 * np.pi * f0, kind, analog=True))]
def bw_dig(n, f0, kind): return [signal.butter(n, f0, kind, fs=SR, output="sos")]

def measured(name, ch=0, ref=None, f=FREQS):
    x, sr = sf.read(D / f"{name}.wav"); assert sr == SR
    n = 65536; X = np.fft.rfft(x[:n, ch]); fr = np.fft.rfftfreq(n, 1 / SR)
    H = X / (0.5 * np.exp(-2j * np.pi * fr * (SR // 10) / SR))
    return np.interp(f, fr, H.real) + 1j * np.interp(f, fr, H.imag)

def rms_db(name, t0=1.0, t1=1.9):
    x, _ = sf.read(D / f"{name}.wav"); seg = x[int(t0 * SR):int(t1 * SR), 0]
    return 20 * np.log10(np.sqrt(np.mean(seg ** 2)) * np.sqrt(2))

fails = 0
def check(name, expect_db, tol=0.15, ch=0, mask=None, f=FREQS):
    global fails
    m = db(measured(name, ch, f=f)); e = np.asarray(expect_db)
    ok = np.ones(len(f), bool) if mask is None else mask
    ok &= e > -60   # no comparar en el fondo de un corte profundo
    # en la zona cortada el biquad matched (anti-cramping) se aparta un poco de la analógica: 8 % de lo que pase de -10 dB
    # (un biquad no copia del todo la caída analógica cerca de Nyquist; Natural sí: ver nat_*)
    tv = tol + 0.08 * np.maximum(0, -e - 10)
    err = np.abs(m - e)[ok].max()
    bad = (np.abs(m - e) > tv)[ok].any()
    st = "MAL" if bad else "OK "
    if bad: fails += 1
    print(f"{st} {name:18s} err máx {err:5.2f} dB | " + " ".join(f"{a}:{v:+.1f}" for a, v in zip(f, m)))
    return err

def scalar(name, got, want, tol):
    global fails
    st = "OK " if abs(got - want) <= tol else "MAL"
    if abs(got - want) > tol: fails += 1
    print(f"{st} {name:18s} {got:+.2f} dB (esperado {want:+.2f})")

Z = np.zeros(len(FREQS))
check("flat", Z, 0.01)
check("bell1k_+6", db(resp([rbj("bell", 1000, 6, 1)])))
check("bell1k_-12_q4", db(resp([rbj("bell", 1000, -12, 4)])))
check("hpf100_24", db(resp(bw(4, 100, "high"))))
check("hpf100_6", db(resp(bw(1, 100, "high"))))
check("hpf100_48", db(resp(bw(8, 100, "high"))), 0.3)
check("lpf5k_12", db(resp(bw(2, 5000, "low"))))
check("lpf5k_18", db(resp(bw(3, 5000, "low"))))
check("ls200_-6", db(resp([rbj("ls", 200, -6, 0.707)])))
check("hs8k_+4", db(resp([rbj("hs", 8000, 4, 0.707)])))
check("notch60", db(resp([rbj("notch", 60, 0, 4)])), 0.3)
check("bp1k", db(resp([rbj("bp", 1000, 0, 2)])))
# anti-cramping: arriba de 8 kHz la curva sigue a la analógica (el RBJ digital se aplasta contra Nyquist)
HF = np.array([8000, 10000, 12000, 14000, 16000, 18000, 20000])
for name, an, dg in (("hf_bell16k_+6", [rbj("bell", 16000, 6, 1)], [rbj_dig("bell", 16000, 6, 1)]),
                     ("hf_bell12k_-8_q2", [rbj("bell", 12000, -8, 2)], [rbj_dig("bell", 12000, -8, 2)]),
                     ("hf_hs12k_+6", [rbj("hs", 12000, 6, 0.707)], [rbj_dig("hs", 12000, 6, 0.707)]),
                     ("hf_lpf16k_12", bw(2, 16000, "low"), bw_dig(2, 16000, "low"))):
    e_rbj = np.abs(db(measured(name, f=HF)) - db(resp(dg, HF))).max()
    err = check(name, db(resp(an, HF)), 1.0, f=HF)
    print(f"    (frente al RBJ con cramping la diferencia es {e_rbj:.1f} dB: así de distinto sonaba antes)")
# M/S con impulso solo en L: L = m' + s ; R = m' - s
hm = resp([rbj("bell", 1000, -12, 1)])
# las diferencias (canal L-R, Δ) dependen de la fase: en Minima arriba de ~5 kHz no es la analógica (lo corrige Natural)
LO = FREQS <= 5000
check("mid_bell1k_-12", db(0.5 * hm + 0.5), ch=0)
check("mid_bell1k_-12", db(0.5 * hm - 0.5), ch=1, mask=(np.abs(db(0.5 * hm - 0.5)) < 40) & LO)
check("side_bell1k_-12", db(0.5 + 0.5 * hm), ch=0)
check("side_bell1k_-12", db(0.5 - 0.5 * hm), ch=1, mask=(np.abs(db(0.5 - 0.5 * hm)) < 40) & LO)
check("left_only_+6", db(resp([rbj("bell", 1000, 6, 1)])), ch=0)
check("left_only_+6", Z, 0.01, ch=1)
check("three_bands", db(resp(bw(4, 80, "high") + [rbj("bell", 315, -5.5, 1.2), rbj("hs", 10000, 3, 0.707)])))
check("bypassed", Z, 0.01)
check("out_-6", Z - 6, 0.01)
# auto gain: compensación = -10 log10(media pesada de |H|^2) en 48 puntos log 40 Hz - 16 kHz
fa = 40 * 400 ** (np.arange(48) / 47)
wa = 1 / (1 + (fa / 2000) ** 1.2) / (1 + (60 / fa) ** 2)
comp = -10 * np.log10(np.sum(wa * np.abs(resp([rbj("hs", 5000, 6, 0.707)], fa)) ** 2) / wa.sum())
check("autogain_hs", db(resp([rbj("hs", 5000, 6, 0.707)])) + comp)
check("delta_bell", db(resp([rbj("bell", 1000, 6, 1)]) - 1), 0.2, mask=(db(resp([rbj("bell", 1000, 6, 1)]) - 1) > -40) & LO)
# dinámica: seno 5k a -10 dBFS; detector ~ -10 dB, umbral -30 -> exceso 20 dB -> min(6, 15) = 6 dB
scalar("dyn5k", rms_db("dyn5k"), -16.0, 0.4)
scalar("dyn5k_up", rms_db("dyn5k_up"), -10 + 4, 0.4)
scalar("dyn_off_1k", rms_db("dyn_off_1k"), -10 + db(resp([rbj("bell", 5000, 0, 1.5)], np.array([1000])))[0] - 0.0, 0.6)
e16 = np.zeros(len(FREQS))
for b in range(1, 17):
    e16 += db(resp([rbj("bell", 40 * 1.5 ** b, 1 if b % 2 == 0 else -1, 2)]))
check("16_bands", e16, 0.2)
# presets (impulso: la banda dinámica no actúa)
check("preset1", db(resp(bw(4, 80, "high") + [rbj("ls", 110, -6, 0.7), rbj("ls", 200, -4, 0.7), rbj("bell", 250, -1, 0.9),
      rbj("bell", 300, -3, 1.5), rbj("bell", 315, -5.5, 1.2), rbj("bell", 2500, -3.5, 2.5), rbj("bell", 3500, -4.5, 0.8),
      rbj("bell", 7500, 5.5, 1.2), rbj("hs", 11000, -4.5, 0.7)])), 0.2)
check("preset3", db(resp(bw(4, 400, "high") + bw(4, 3500, "low") + [rbj("bell", 1500, 4, 1.0)])), 0.2)
check("preset6", db(resp(bw(4, 25, "high") + [rbj("ls", 60, 2, 0.7), rbj("bell", 95, -5, 1.4)])), 0.2)
check("preset8", db(resp(bw(4, 25, "high") + [rbj("bell", 250, -0.8, 1.0), rbj("bell", 3000, 0.9, 1.0), rbj("hs", 10000, 1.4, 0.7)])), 0.2)
# presets agregados (las bandas dinámicas no actúan con el impulso; con L = R las bandas de lados no hacen nada)
H, L2, B = lambda f: bw(4, f, "high"), lambda f: bw(2, f, "low"), lambda f, g, q: rbj("bell", f, g, q)
# 12 y 16 llevan un corte de agudos en 9 kHz: en su caída (12-16 kHz) el matched se aparta ~0.5 dB de la analógica
TOLP = {12: 0.6, 16: 0.6}
for p, ex in ((9, H(90) + [B(250, -2.5, 1), B(3500, 2, 0.9), rbj("hs", 12000, 3, 0.7)]),
              (10, H(110) + [B(400, -3, 1.2), B(2000, 2.5, 1), B(5000, 2, 1.5)]),
              (11, H(70) + [rbj("ls", 180, 1.5, 0.7), rbj("hs", 10000, 2, 0.7)]),
              (12, H(200) + [B(3000, -2, 0.8)] + L2(9000)),
              (13, H(28) + [B(100, 2.5, 1.2), B(300, -2, 1)]),
              (14, H(30) + [B(60, 2, 1.2), B(300, -4, 1.5), B(3500, 3, 1.5)]),
              (15, H(120) + [B(200, 2, 1.2), B(800, -2, 2), rbj("hs", 8000, 2.5, 0.7)]),
              (16, H(400) + [B(6000, -2, 1)] + L2(9000)),
              (17, H(120) + [B(2500, -3, 0.8)]),
              (18, H(90) + [B(200, -3, 1.2), B(5000, 2, 1), rbj("hs", 12000, 1.5, 0.7)]),
              (19, H(35) + [B(80, 1.5, 1), B(250, -2.5, 1.2), B(900, 2, 1.5)]),
              (20, bw(2, 250, "high") + L2(5000) + [B(1000, 3, 0.8)]),
              (21, H(25) + [rbj("ls", 80, 1, 0.7), B(400, -0.8, 0.8), rbj("hs", 12000, 1.5, 0.7)]),
              (22, H(25)),
              (23, [])):
    check(f"preset{p}", db(resp(ex)), TOLP.get(p, 0.2))
# de-esser: seno 5k a -10 dBFS, campana 6k Q1.6 rango -8 umbral -32; detector ve ~-10.6 -> exceso ~21 -> -8 dB en 6k; en 5k menos
x5 = db(resp([rbj("bell", 6000, -8, 1.6)], np.array([5000])))[0]
scalar("preset4_s", rms_db("preset4_s"), -10 + x5, 0.5)
# sidechain: con "voz" en 3/4 (0.2-1.0 s) la campana Mid de 1.5 kHz baja hasta -5 dB; sin voz, 0 dB
scalar("sc_duck con voz", rms_db("sc_duck", 0.5, 0.95), -15.0, 0.6)
scalar("sc_duck sin voz", rms_db("sc_duck", 1.6, 1.95), -10.0, 0.3)
# fase y retardo de grupo que dibuja la vista Fase / Retardo (phase_gd del plugin, corrido como ReaScript EEL)
# contra lo medido en los renders del impulso
def measured_at(name, f):
    x, _ = sf.read(D / f"{name}.wav"); n = 65536
    X = np.fft.rfft(x[:n, 0]); fr = np.fft.rfftfreq(n, 1 / SR)
    H = X / (0.5 * np.exp(-2j * np.pi * fr * (SR // 10) / SR))
    return np.interp(f, fr, H.real) + 1j * np.interp(f, fr, H.imag)

pf = D / "phase.txt"
if not pf.exists() or "done" not in pf.read_text():
    print("MAL fase: falta tests/out/phase.txt (corre tests/run.sh)"); fails += 1
else:
    calc = {}
    for ln in pf.read_text().splitlines():
        p = ln.split()
        if len(p) == 4: calc.setdefault(p[0], []).append((float(p[1]), float(p[2]), float(p[3])))
    for name, rows in calc.items():
        f = np.array([r[0] for r in rows]); ph = np.array([r[1] for r in rows]); gd = np.array([r[2] for r in rows])
        h = measured_at(name, f)
        ok = db(h) > -50   # en el fondo de un corte la fase medida es ruido
        dph = (np.degrees(np.angle(h)) - ph + 180) % 360 - 180
        df = np.maximum(f * 0.01, 2.0)
        mg = -np.angle(measured_at(name, f + df) / measured_at(name, f - df)) / (2 * np.pi * 2 * df) * 1000
        ok_gd = ok & (db(measured_at(name, f - df)) > -50) & (db(measured_at(name, f + df)) > -50)
        e_ph = np.abs(dph[ok]).max()
        e_gd = (np.abs(mg - gd) / np.maximum(np.abs(mg), 0.05))[ok_gd].max()
        bad = e_ph > 1.0 or e_gd > 0.05
        fails += bad
        print(f"{'MAL' if bad else 'OK '} fase {name:14s} err máx {e_ph:5.2f} grados | retardo err máx {e_gd * 100:4.1f} % | "
              + " ".join(f"{int(a)}:{b:+.0f}°/{c:.2f}ms" for a, b, c in zip(f[::3], ph[::3], gd[::3])))

# ---- fase lineal: |H| como en minima y fase ~0 (sin giro) una vez quitado el retardo
def measured_off(name, off, ch=0, f=FREQS):
    x, _ = sf.read(D / f"{name}.wav"); n = 65536
    X = np.fft.rfft(x[off - 4096:off - 4096 + n, ch]); fr = np.fft.rfftfreq(n, 1 / SR)
    H = X / (0.5 * np.exp(-2j * np.pi * fr * 4096 / SR))
    return np.interp(f, fr, H.real) + 1j * np.interp(f, fr, H.imag)

if (D / "lin_flat.wav").exists():
    xf, _ = sf.read(D / "lin_flat.wav")
    off = int(np.argmax(np.abs(xf[:, 0])))
    lat = off - SR // 10
    print(f"{'OK ' if lat == 0 else 'MAL'} lin latencia compensada en el render: impulso en {off} (corrimiento {lat} muestras)")
    fails += lat != 0
    def check_lin(name, h_exp, ch=0, tol=0.3, f=FREQS):
        global fails
        h = measured_off(name, off, ch, f); e = db(h_exp)
        okm = e > -30
        err = np.abs(db(h) - e)[okm].max()
        # fase: el FIR es real y >= 0 en frecuencia -> fase 0 donde la curva no es un fondo
        okp = e > -20
        ph = np.degrees(np.angle(h * np.sign(np.real(h_exp)) if np.iscomplexobj(h_exp) else h))
        eph = np.abs(ph[okp]).max()
        bad = err > tol or eph > 3
        fails += bad
        print(f"{'MAL' if bad else 'OK '} {name:20s} err máx {err:5.2f} dB | fase máx {eph:5.2f} grados | "
              + " ".join(f"{a}:{b:+.1f}" for a, b in zip(f, db(h))))
    check_lin("lin_flat", np.ones(len(FREQS)), tol=0.01)
    check_lin("lin_bell1k_+6", np.abs(resp([rbj("bell", 1000, 6, 1)])))
    check_lin("lin_bell1k_-12_q4", np.abs(resp([rbj("bell", 1000, -12, 4)])))
    check_lin("lin_hpf100_24", np.abs(resp(bw(4, 100, "high"))), tol=0.5)
    check_lin("lin_ls200_-6", np.abs(resp([rbj("ls", 200, -6, 0.707)])))
    check_lin("lin_hs8k_+4", np.abs(resp([rbj("hs", 8000, 4, 0.707)])))
    check_lin("lin_three_bands", np.abs(resp(bw(4, 80, "high") + [rbj("bell", 315, -5.5, 1.2), rbj("hs", 10000, 3, 0.707)])), tol=0.5)
    gm = np.abs(resp([rbj("bell", 1000, -12, 1)]))   # impulso solo en L: L = (gm + 1)/2, R = (gm - 1)/2 (fase 0 o 180)
    check_lin("lin_mid_bell1k_-12", 0.5 * gm + 0.5, ch=0)
    check_lin("lin_side_bell1k_-12", 0.5 + 0.5 * gm, ch=0)
    check_lin("lin_left_only_+6", np.abs(resp([rbj("bell", 1000, 6, 1)])), ch=0)
    check_lin("lin_left_only_+6", np.ones(len(FREQS)), ch=1, tol=0.01)
    # delta: H - 1 (real: positivo arriba de ~1 dB de la campana)
    hd = np.abs(resp([rbj("bell", 1000, 6, 1)])) - 1
    check_lin("lin_delta_bell", hd, tol=0.3)
    scalar("lin_dyn5k", rms_db("lin_dyn5k"), -16.0, 0.4)
    # sin clic al cambiar la EQ: residuo de la 2a diferencia de un seno de 1 kHz (~0 si la amplitud cambia suave)
    xs, _ = sf.read(D / "lin_step.wav"); y = xs[:, 0]; w = 2 * np.pi * 1000 / SR
    r = np.abs(y[2:] - 2 * np.cos(w) * y[1:-1] + y[:-2])
    seg = r[int(0.5 * SR):int(1.6 * SR)]
    a0 = np.sqrt(2) * np.sqrt(np.mean(y[int(0.3 * SR):int(0.9 * SR)] ** 2)); a1 = np.sqrt(2) * np.sqrt(np.mean(y[int(1.3 * SR):int(1.9 * SR)] ** 2))
    gain = 20 * np.log10(a1 / a0)
    bad = seg.max() > 0.005 or abs(gain - 6) > 0.3
    fails += bad
    print(f"{'MAL' if bad else 'OK '} lin_step (sin clic)   residuo máx {seg.max():.5f} (límite 0.005) | salto {gain:+.2f} dB (esperado +6)")
else:
    print("MAL fase lineal: faltan los renders lin_*"); fails += 1

# ---- fase natural: volumen Y fase como la EQ analógica (tras quitar la latencia), también en los agudos
FN = np.concatenate([FREQS, [10000, 14000, 18000, 20000]]); FN.sort()
if (D / "nat_flat.wav").exists():
    xf, _ = sf.read(D / "nat_flat.wav")
    offn = int(np.argmax(np.abs(xf[:, 0])))
    lat = offn - SR // 10
    print(f"{'OK ' if lat == 0 else 'MAL'} nat latencia compensada en el render: impulso en {offn} (corrimiento {lat} muestras)")
    fails += lat != 0
    def check_nat(name, h_exp, ch=0, tol=0.3, ptol=3.0):
        global fails
        h = measured_off(name, offn, ch, FN); e = db(h_exp)
        err = np.abs(db(h) - e)[e > -30].max()
        okp = e > -20
        eph = np.abs(np.degrees(np.angle(h[okp] * np.conj(h_exp[okp])))).max()
        bad = err > tol or eph > ptol
        fails += bad
        print(f"{'MAL' if bad else 'OK '} {name:20s} err máx {err:5.2f} dB | fase máx {eph:5.2f} grados vs analógica | "
              + " ".join(f"{a}:{b:+.1f}" for a, b in zip(FN, db(h))))
    check_nat("nat_flat", np.ones(len(FN)), tol=0.01, ptol=0.1)
    check_nat("nat_bell1k_+6", resp([rbj("bell", 1000, 6, 1)], FN))
    check_nat("nat_hpf100_24", resp(bw(4, 100, "high"), FN), tol=0.5, ptol=5)
    check_nat("nat_bell16k_+6", resp([rbj("bell", 16000, 6, 1)], FN))
    check_nat("nat_bell12k_-8_q2", resp([rbj("bell", 12000, -8, 2)], FN))
    check_nat("nat_hs12k_+6", resp([rbj("hs", 12000, 6, 0.707)], FN))
    check_nat("nat_lpf16k_12", resp(bw(2, 16000, "low"), FN))
    check_nat("nat_three_bands", resp(bw(4, 80, "high") + [rbj("bell", 315, -5.5, 1.2), rbj("hs", 10000, 3, 0.707)], FN), tol=0.5, ptol=5)
    gm = resp([rbj("bell", 1000, -12, 1)], FN)
    check_nat("nat_mid_bell1k_-12", 0.5 * gm + 0.5, ch=0)
    check_nat("nat_side_bell1k_-12", 0.5 + 0.5 * gm, ch=0)
    hd = resp([rbj("bell", 1000, 6, 1)], FN) - 1
    check_nat("nat_delta_bell", hd)
    scalar("nat_dyn5k", rms_db("nat_dyn5k"), -16.0, 0.4)
    # en Minima la fase de una campana de aire se aparta de la analógica: Natural es lo que la corrige
    hm_ = measured("hf_bell16k_+6", f=FN); ha_ = resp([rbj("bell", 16000, 6, 1)], FN)
    print(f"    (Minima, campana 16 kHz: fase hasta {np.abs(np.degrees(np.angle(hm_ * np.conj(ha_)))).max():.1f} grados distinta de la analógica)")
    xs, _ = sf.read(D / "nat_step.wav"); y = xs[:, 0]; w = 2 * np.pi * 1000 / SR
    r = np.abs(y[2:] - 2 * np.cos(w) * y[1:-1] + y[:-2]); seg = r[int(0.5 * SR):int(1.6 * SR)]
    bad = seg.max() > 0.005; fails += bad
    print(f"{'MAL' if bad else 'OK '} nat_step (sin clic)   residuo máx {seg.max():.5f} (límite 0.005)")
else:
    print("MAL fase natural: faltan los renders nat_*"); fails += 1

print("\nFALLAS:", fails)
sys.exit(1 if fails else 0)
