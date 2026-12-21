"""Genera tests/out/phase_eval.eel: un ReaScript EEL con las funciones de coeficientes y de fase de la plantilla
(el mismo texto que corre en el plugin) que escribe en tests/out/phase.txt la fase (grados) y el retardo de grupo
(ms) calculados para algunos casos de render_cases.lua. check.py los compara con la fase medida en los renders."""
import pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "tests" / "out"
SR = 48000
FREQS = [30, 60, 100, 200, 315, 500, 1000, 2000, 3000, 5000, 8000, 12000, 16000]

# nombre: lista de bandas (tipo, frecuencia, ganancia, q, pendiente), igual que en render_cases.lua
CASES = {
    "bell1k_+6": [(0, 1000, 6, 1, 3)],
    "bell1k_-12_q4": [(0, 1000, -12, 4, 3)],
    "hpf100_24": [(3, 100, 0, 0.707, 3)],
    "hpf100_6": [(3, 100, 0, 0.707, 0)],
    "hpf100_48": [(3, 100, 0, 0.707, 5)],
    "lpf5k_12": [(4, 5000, 0, 0.707, 1)],
    "lpf5k_18": [(4, 5000, 0, 0.707, 2)],
    "ls200_-6": [(1, 200, -6, 0.707, 3)],
    "hs8k_+4": [(2, 8000, 4, 0.707, 3)],
    "notch60": [(5, 60, 0, 4, 3)],
    "bp1k": [(6, 1000, 0, 2, 3)],
    "three_bands": [(3, 80, 0, 0.707, 3), (0, 315, -5.5, 1.2, 3), (2, 10000, 3, 0.707, 3)],
}


def block(src, name):
    a = src.index(f"//@@{name}_BEGIN"); b = src.index(f"//@@{name}_END")
    return src[a:b]


def main():
    src = (ROOT / "src" / "nube_eq.template.jsfx").read_text()
    clamp = re.search(r"^function clamp\(.*$", src, re.M).group(0)
    lines = [f"srate = {SR};", clamp, block(src, "COEFFS"), block(src, "PHASE"),
             f'fp = fopen("{OUT}/phase.txt", "w");', "mem = 1000;"]
    for name, bands in CASES.items():
        for f in FREQS:
            lines.append(f"tn = tan($pi * {f} / srate); ph = 0; gd = 0;")
            for ty, fr, g, q, sl in bands:
                lines.append(f"calc_coeffs(mem, {ty}, {fr}, {g}, {q}, {sl}); phase_gd(mem, tn); ph += ph_r; gd += gd_r;")
            lines.append(f'fprintf(fp, "{name} {f} %.6f %.6f\\n", wrap_pi(ph) * 180 / $pi, gd / srate * 1000);')
    lines += ['fprintf(fp, "done\\n");', "fclose(fp);"]
    OUT.mkdir(exist_ok=True)
    (OUT / "phase_eval.eel").write_text("\n".join(lines) + "\n")
    print(OUT / "phase_eval.eel")


if __name__ == "__main__":
    main()
