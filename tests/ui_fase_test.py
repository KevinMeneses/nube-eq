"""Pruebas de clic de las vistas Volumen / Fase / Retardo y del medidor de picos (headroom).

Corre en una instancia PROPIA de REAPER (-newinst): no toca un REAPER abierto. Antes de cada clic comprueba que la
ventana bajo el mouse sea de esa instancia (si no, aborta). Mueve el mouse de verdad (cliclick): no tocarlo mientras corre.
Uso: NUBE_FX="Nube EQ Dev" NUBE_PY=.../python tests/ui_fase_test.py   (sin dependencias: lee los PNG con zlib)
"""
import os, subprocess, sys, time, pathlib, math, struct, zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "tests" / "out"
KICK = os.environ.get("NUBE_AUDIO", str(pathlib.Path.home() / "Music/ClaudeBeats/Libreria/01 Kicks/mr-trap_Kick_09.wav"))
LOCK = pathlib.Path("/tmp/nube-reaper.lock")
fails = 0


def ok(name, cond, extra=""):
    global fails
    print(("OK  " if cond else "MAL ") + name + (f"  ({extra})" if extra else ""))
    fails += not cond


# ------------------------------------------------------------------ ventanas y capturas
def winat_bin():
    b = OUT / "winat"
    if not b.exists():
        subprocess.run(["swiftc", "-O", str(ROOT / "tests/winat.swift"), "-o", str(b)], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return str(b)


def fx_window(pid):
    r = subprocess.run([winat_bin(), "winid", str(pid)], capture_output=True, text=True).stdout.split()
    return (int(r[0]), float(r[1]), float(r[2])) if r else None


def owner_at(x, y):
    r = subprocess.run([winat_bin(), str(x), str(y)], capture_output=True, text=True).stdout.split()
    return int(r[0]) if r else -1


def read_png(path):
    """PNG RGBA/RGB 8 bits sin dependencias (screencapture escribe PNG sin entrelazar)."""
    data = pathlib.Path(path).read_bytes(); pos = 8; idat = b""; w = h = ct = 0
    while pos < len(data):
        n, typ = struct.unpack(">I4s", data[pos:pos + 8]); body = data[pos + 8:pos + 8 + n]; pos += 12 + n
        if typ == b"IHDR": w, h, _, ct = struct.unpack(">IIBB", body[:10])
        elif typ == b"IDAT": idat += body
    bpp = 4 if ct == 6 else 3; raw = zlib.decompress(idat); stride = w * bpp
    rows = []; prev = bytearray(stride); i = 0
    for _ in range(h):
        f = raw[i]; line = bytearray(raw[i + 1:i + 1 + stride]); i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0; b = prev[x]; c = prev[x - bpp] if x >= bpp else 0
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + b) & 255
            elif f == 3: line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(bytes(line)); prev = line
    return w, h, bpp, rows


def count(img, box, test):
    w, h, bpp, rows = img; x0, y0, x1, y1 = box; n = 0
    for y in range(max(0, y0), min(h, y1)):
        r = rows[y]
        for x in range(max(0, x0), min(w, x1)):
            p = x * bpp
            if test(r[p], r[p + 1], r[p + 2]): n += 1
    return n


# colores de la interfaz (ver la plantilla)
ORANGE = lambda r, g, b: r > 235 and 140 <= g <= 172 and 40 <= b <= 90           # curva de fase/retardo (1, .62, .25)
LOSS = lambda r, g, b: r > 235 and 125 <= g <= 150 and 70 <= b <= 105            # "Pierdes headroom" (1, .55, .35)
BLUE = lambda r, g, b: 110 <= r <= 150 and 180 <= g <= 215 and b > 235           # botón encendido (.42, .78, 1)
GAIN = lambda r, g, b: g > 185 and r < 165 and b < 180 and g - r > 45            # "Ganas headroom" (.42, .85, .55)
# (screencapture convierte al perfil de color de la pantalla: los valores medidos no son exactamente los de gfx_set)


# ------------------------------------------------------------------ layout (puntos, ventana del FX por defecto 980x633)
GY0 = 53                     # cabecera de REAPER sobre el área gráfica
W, H = 980, 633 - GY0
GX, GYc = 46, 50; GW = W - GX - 16; GH = H - 44 - 176 - 26 - 20 - 14
PY = H - 176 - 26
def fx(f): return GX + GW * math.log10(f / 20) / 3
def dy(d, rng=12): return GYc + GH / 2 - d / rng * (GH / 2 - 8)
BTN = {"Volumen": GX + GW / 2 - 74, "Fase": GX + GW / 2, "Retardo": GX + GW / 2 + 74}
BTN_Y = GYc + 16
HR = (W - 214, PY + 72, W - 14, PY + 160)          # cuadro de picos
GRAPH = (GX, GYc + 30, GX + GW, GYc + GH)           # sin la fila de botones


class UI:
    def __init__(self, pid, wid, ox, oy): self.pid, self.wid, self.ox, self.oy = pid, wid, ox, oy
    def pt(self, x, y): return round(self.ox + x), round(self.oy + GY0 + y)
    def safe(self, x, y):
        X, Y = self.pt(x, y); o = owner_at(X, Y)
        if o != self.pid:
            print(f"ABORTADO: en ({X},{Y}) hay una ventana de otro proceso (pid {o}), no de la instancia de prueba")
            cleanup(); sys.exit(2)
        return f"{X},{Y}"
    def click(self, x, y, dbl=False): subprocess.run(["cliclick", "-w", "60", ("dc:" if dbl else "c:") + self.safe(x, y), "w:150"], check=True); time.sleep(0.6)
    def move(self, x, y): subprocess.run(["cliclick", "-w", "60", "m:" + self.safe(x, y), "w:150"], check=True); time.sleep(0.6)
    def drag(self, x0, y0, x1, y1):
        a, b = self.safe(x0, y0), self.safe(x1, y1)
        subprocess.run(["cliclick", "-w", "80", "dd:" + a, "dm:" + b, "du:" + b, "w:150"], check=True); time.sleep(0.8)
    def shot(self, name):
        p = OUT / f"ui_{name}.png"
        subprocess.run(["screencapture", "-x", "-o", "-l", str(self.wid), str(p)], check=True)
        return read_png(p)


def box2x(b):   # puntos del área gráfica -> píxeles de la captura (retina 2x, con la cabecera)
    return (int(b[0] * 2), int((b[1] + GY0) * 2), int(b[2] * 2), int((b[3] + GY0) * 2))


def live():
    for _ in range(40):
        try:
            t = (OUT / "live.txt").read_text()
            if "done" in t: return t
        except FileNotFoundError: pass
        time.sleep(0.25)
    return ""


def cmd(c): (OUT / "cmd.txt").write_text(c + "\n"); time.sleep(1.2)


proc = None
def cleanup():
    if proc and proc.poll() is None:
        cmdline = subprocess.run(["ps", "-o", "command=", "-p", str(proc.pid)], capture_output=True, text=True).stdout
        if "REAPER -newinst" in cmdline: proc.kill()
    try: LOCK.rmdir()
    except OSError: pass


def wait_idle(sec=20):
    """la prueba mueve el mouse de verdad: espera a que nadie use la Mac"""
    while True:
        o = subprocess.run("ioreg -c IOHIDSystem | awk '/HIDIdleTime/ {print int($NF/1000000000); exit}'", shell=True, capture_output=True, text=True).stdout
        if int(o or 0) >= sec: return
        time.sleep(3)


def main():
    global proc
    wait_idle()
    OUT.mkdir(exist_ok=True)
    for f in ("live.txt", "cmd.txt", "ui.txt"): (OUT / f).unlink(missing_ok=True)
    while True:
        try: LOCK.mkdir(); break
        except FileExistsError: time.sleep(5)
    env = dict(os.environ, NUBE_DEMO="kick", NUBE_AUDIO=KICK)
    env.setdefault("NUBE_FX", "Nube EQ")
    log = open(OUT / "reaper_ui.log", "w")
    proc = subprocess.Popen(["/Applications/REAPER.app/Contents/MacOS/REAPER", "-newinst", "-nosplash",
                             str(ROOT / "tests/ui_bridge.lua")], stdout=log, stderr=log, env=env)
    time.sleep(4)
    if "activating running instance" in (OUT / "reaper_ui.log").read_text() or proc.poll() is not None:
        print("ABORTADO: REAPER no abrió una instancia propia"); cleanup(); sys.exit(3)
    st = live(); win = None
    for _ in range(40):
        win = fx_window(proc.pid)
        if win and st: break
        time.sleep(0.25); st = live()
    if not win: print("ABORTADO: no apareció la ventana del FX"); cleanup(); sys.exit(4)
    ui = UI(proc.pid, *win)
    subprocess.run(["osascript", "-e", f'tell application "System Events" to set frontmost of (first process whose unix id is {proc.pid}) to true'])
    time.sleep(2.5)   # que el kick suene un par de vueltas para el medidor

    # 1) vista Volumen por defecto: sin curva naranja; el medidor ve el pico que sube con el HPF
    img = ui.shot("1_volumen")
    ok("Volumen: sin curva de fase", count(img, box2x(GRAPH), ORANGE) < 30, count(img, box2x(GRAPH), ORANGE))
    ok("Volumen: botón Volumen encendido", count(img, box2x((BTN["Volumen"] - 20, BTN_Y - 6, BTN["Volumen"] + 20, BTN_Y + 6)), BLUE) > 200)
    n_loss = count(img, box2x(HR), LOSS)
    ok("Picos: HPF en el kick -> 'Pierdes headroom' en naranja", n_loss > 80, n_loss)

    # 2) Fase: aparece la curva y el botón cambia
    ui.click(BTN["Fase"], BTN_Y); ui.move(fx(40), dy(-9))
    img = ui.shot("2_fase")
    n = count(img, box2x(GRAPH), ORANGE)
    ok("Fase: curva naranja dibujada", n > 800, n)
    ok("Fase: botón Fase encendido", count(img, box2x((BTN["Fase"] - 20, BTN_Y - 6, BTN["Fase"] + 20, BTN_Y + 6)), BLUE) > 200)
    ok("Fase: lectura bajo el cursor (texto naranja bajo la fila de botones)",
       count(img, box2x((GX + 6, GYc + 28, GX + 300, GYc + 52)), lambda r, g, b: r > 235 and 170 < g < 205 and 110 < b < 150) > 40)
    # la fase de un HPF en 30 Hz está toda en los graves: arriba de 2 kHz la curva queda en 0 (la línea del medio)
    mid = box2x((fx(3000), dy(0) - 6, fx(15000), dy(0) + 6))
    ok("Fase: arriba de 3 kHz la fase vuelve a ~0", count(img, mid, ORANGE) > 200, count(img, mid, ORANGE))

    # 3) en Fase los puntos se siguen pudiendo arrastrar: banda 1 de 30 Hz a ~60 Hz
    before = live()
    ui.drag(fx(30), dy(0), fx(60), dy(0))
    after = live()
    b1 = [l for l in after.splitlines() if l.startswith("B1:")]
    f1 = float(b1[0].split("|")[2]) if b1 else 0
    ok("Fase: arrastrar el punto 1 mueve la frecuencia", 52 <= f1 <= 70, f"B1 = {f1} Hz")
    nb = lambda t: sum(l.startswith("B") for l in t.splitlines())
    # doble clic sobre el botón Fase no agrega banda
    ui.click(BTN["Fase"], BTN_Y, dbl=True)
    ok("Doble clic en el botón Fase no agrega banda", nb(live()) == nb(before), f"{nb(before)} -> {nb(live())}")

    # 4) Retardo
    ui.click(BTN["Retardo"], BTN_Y); ui.move(fx(60), dy(-9))
    img = ui.shot("3_retardo")
    n = count(img, box2x(GRAPH), ORANGE)
    ok("Retardo: curva naranja dibujada", n > 800, n)
    ok("Retardo: botón Retardo encendido", count(img, box2x((BTN["Retardo"] - 20, BTN_Y - 6, BTN["Retardo"] + 20, BTN_Y + 6)), BLUE) > 200)

    # 5) Picos: con el transporte parado, clic = reiniciar -> sin señal; play -> vuelve a medir
    cmd("stop"); time.sleep(0.5)
    ui.click((HR[0] + HR[2]) / 2, (HR[1] + HR[3]) / 2)
    img = ui.shot("4_picos_reiniciados")
    ok("Picos: clic reinicia (parado: sin señal, sin naranja)", count(img, box2x(HR), LOSS) < 20, count(img, box2x(HR), LOSS))
    cmd("play"); time.sleep(2.0)
    img = ui.shot("5_picos_play")
    # con el corte en 60 Hz el HPF ya se come la fundamental del kick: el pico BAJA (Ganas headroom, en verde)
    n_gain = count(img, box2x(HR), GAIN)
    ok("Picos: al dar play vuelve a medir (HPF en 60 Hz quita la fundamental: 'Ganas headroom')", n_gain > 80, n_gain)

    # 6) fase lineal: sin bandas dinamicas no gira nada -> curva plana en 0 grados / 0 ms, y la nota de la latencia
    cmd("lin1"); time.sleep(1.0)
    ui.click(BTN["Fase"], BTN_Y); ui.move(fx(1000), dy(-9))
    img = ui.shot("6_lineal_fase")
    band0 = box2x((GX, dy(0) - 4, GX + GW, dy(0) + 4))
    n_mid, n_all = count(img, band0, ORANGE), count(img, box2x(GRAPH), ORANGE)
    ok("Lineal: la fase queda plana en 0 (toda la curva en la linea del medio)", n_mid > 1500 and n_all - n_mid < 300, f"{n_mid} en 0, {n_all - n_mid} fuera")
    NOTE = lambda r, g, b: r > 200 and 140 < g < 205 and 85 < b < 150 and r - b > 80
    ok("Lineal: nota de la latencia abajo a la izquierda", count(img, box2x((GX + 8, GYc + GH - 36, GX + 500, GYc + GH - 20)), NOTE) > 100)
    sel = box2x((BTN["Volumen"] - 35 - 156, BTN_Y - 9, BTN["Volumen"] - 35 - 8, BTN_Y + 9))
    ok("Lineal: el menu Fase dice 'Lineal' (texto claro en el boton)", count(img, sel, lambda r, g, b: r > 200 and g > 200 and b > 200) > 40)
    # el menu se abre con un clic (menu nativo: se ve como ventana nueva del mismo proceso) y Esc lo cierra
    ui.click(BTN["Volumen"] - 35 - 82, BTN_Y)
    time.sleep(0.5)
    X, Y = ui.pt(BTN["Volumen"] - 35 - 82, BTN_Y + 40)
    menu_open = owner_at(X, Y) == ui.pid
    subprocess.run(["screencapture", "-x", "-R", f"{X - 40},{Y - 60},420,120", str(OUT / "ui_7_menu_fase.png")])
    # cerrar el menu eligiendo otra vez "Lineal" (Esc no llega al menu nativo; elegir lo mismo no cambia nada)
    subprocess.run(["cliclick", "-w", "60", f"c:{X + 100},{Y}", "w:150"], check=True); time.sleep(0.6)
    ok("Lineal: clic en el menu Fase lo abre", menu_open)
    ui.click(BTN["Retardo"], BTN_Y); ui.move(fx(1000), dy(-9))
    img = ui.shot("8_lineal_retardo")
    ok("Lineal: retardo plano (curva en una sola linea)", count(img, box2x(GRAPH), ORANGE) > 1500)
    ok("Lineal: el menu se cerro y la vista paso a Retardo", count(img, box2x((BTN["Retardo"] - 20, BTN_Y - 6, BTN["Retardo"] + 20, BTN_Y + 6)), BLUE) > 200)
    # natural: el HPF vuelve a girar la fase (como la analogica), nota de 4 ms y el menu dice "Natural"
    cmd("nat"); time.sleep(1.0)
    ui.click(BTN["Fase"], BTN_Y); ui.move(fx(1000), dy(-9))
    img = ui.shot("8b_natural_fase")
    n_mid, n_all = count(img, band0, ORANGE), count(img, box2x(GRAPH), ORANGE)
    ok("Natural: el HPF gira la fase otra vez (curva fuera de la linea del 0)", n_all - n_mid > 300, f"{n_all - n_mid} fuera")
    ok("Natural: nota de la latencia", count(img, box2x((GX + 8, GYc + GH - 36, GX + 500, GYc + GH - 20)), NOTE) > 100)
    ok("Natural: el menu Fase dice 'Natural'", count(img, sel, lambda r, g, b: r > 200 and g > 200 and b > 200) > 40)
    cmd("lin0"); time.sleep(1.0)

    # 7) volver a Volumen: la curva naranja desaparece
    ui.click(BTN["Volumen"], BTN_Y); ui.move(fx(1000), dy(-9))
    img = ui.shot("9_volumen")
    ok("Volumen otra vez: sin curva de fase", count(img, box2x(GRAPH), ORANGE) < 30, count(img, box2x(GRAPH), ORANGE))

    # 8) pendiente de los shelfs (1.4)
    cmd("shelf"); time.sleep(0.6)
    def band(n):
        time.sleep(0.5); return next(([v.strip() for v in l.split(":", 1)[1].split("|")] for l in live().splitlines() if l.startswith(f"B{n}:")), None)
    SLOPE = (582, PY + 47)
    def pick(i): ui.click(*SLOPE); X, Y = ui.pt(SLOPE[0] + 40, SLOPE[1] + 14 + 24 * i); subprocess.run(["cliclick", "-w", "60", f"c:{X},{Y}", "w:150"], check=True); time.sleep(0.6)
    ui.click(85, PY + 15); ui.shot("10_shelf12")
    ok("Shelf: arranca en 12 dB/oct", band(1)[7] == "12 dB/oct", band(1))
    old5 = band(1)[5]
    pick(5); ui.shot("11_shelf48"); ok("Shelf: menu Pendiente -> 48 dB/oct", band(1)[7] == "48 dB/oct", band(1)[7])
    q0 = band(1)[4]; ui.drag(214, PY + 118, 214, PY + 98); ok("Shelf: el Q se mueve", band(1)[4] != q0, f"{q0} -> {band(1)[4]}")
    ui.click(778, PY + 47); ok("Shelf: Duplicar copia la pendiente", (band(2) or [""] * 8)[7] == "48 dB/oct", band(2))
    ui.click(85, PY + 15); pick(0); ok("Shelf: menu Pendiente -> 6 dB/oct", band(1)[7] == "6 dB/oct", band(1)[7])
    ok("Shelf: la pendiente de los cortes no se toca", band(1)[5] == old5, band(1)[5])
    q0 = band(1)[4]; ui.drag(214, PY + 118, 214, PY + 98); ok("Shelf: en 6 dB/oct el Q no hace nada", band(1)[4] == q0, band(1)[4])

    cleanup()
    print("\nFALLAS:", fails, f"| capturas en {OUT}/ui_*.png")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    try: main()
    except Exception: cleanup(); raise
