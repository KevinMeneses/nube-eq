<!-- en -->
# Nube EQ

A free parametric equalizer for [REAPER](https://www.reaper.fm), written as a JSFX (macOS / Windows / Linux), part of the
[Nube plugins](https://github.com/KevinMeneses/nube-plugins).

![Nube EQ](docs/captura.png)

16 bands, 7 filter types, 6–48 dB/oct slopes for cuts and shelves, per-band channel (stereo / mid / side / L / R), dynamic bands with external sidechain, solo, delta listen, auto gain, live analyzer with explained frequency zones, phase and group-delay views, a peak/headroom meter (input vs after the EQ), and presets. Minimum phase, zero latency, ~0.3 % CPU in the worst case.

**Install** — with [ReaPack](https://reapack.com): *Extensions → ReaPack → Import repositories*, paste
`https://github.com/KevinMeneses/nube-plugins/raw/main/index.xml`, then install **Nube EQ**. Or copy `nube_eq.jsfx`
into `REAPER/Effects/Nube EQ/` (on macOS `./install.sh` links it). It shows up as **JS: Nube EQ**. The interface is in Spanish.

**How it was made** — designed and built with [Claude Code](https://claude.com/claude-code). Since an AI can't
listen, every feature is verified by rendering test cases inside REAPER and comparing them with the theory
(`tests/run.sh`), plus mouse-driven UI tests (`tests/ui_test.py`).

**License** — GPL-3.0-or-later (see `LICENSE`).

---

## Español
Ecualizador paramétrico para REAPER (JSFX, macOS/Windows/Linux), pensado para mezclar voz y beats sin pelearse con la interfaz.

![Nube EQ](docs/captura.png)

- **Hasta 16 bandas**, se agregan y quitan cuando quieras.
- **7 tipos**: campana, shelf grave, shelf agudo, corte grave (HPF), corte agudo (LPF), notch y pasa banda.
- **Pendientes de corte** de 6, 12, 18, 24, 36 y 48 dB/oct (Butterworth; el Q de un corte es su resonancia).
- **Pendiente de los shelfs** (1.4): 6, 12, 18, 24, 36 o 48 dB/oct; 12 es el shelf de siempre y viene por defecto. Con más
  pendiente el cambio ocurre en menos espacio (se nota sobre todo con mucha ganancia: con 3 dB, 24 y 48 se parecen). Un Q
  de 0.71 no rebota; más alto deja un rebote en los bordes. En 6 dB/oct el Q no hace nada. Funciona en los tres modos de
  fase y con la dinámica. Se guarda en 16 sliders nuevos al final (204–219), sin mover los anteriores.
- **Shelfs cerca del tope de agudos** (1.4): hasta la 1.3 un shelf agudo que subía mucho (o uno grave que bajaba, muy
  arriba) abría un hueco en fase Mínima: agudo +12 dB en 12 kHz perdía 5 dB en 7.3 kHz. Ahora sigue a la curva analógica
  (±0.4 dB). Un proyecto viejo con esos ajustes extremos suena distinto; con ajustes normales cambia hasta 0.03 dB.
- **Canal por banda**: Estéreo, Centro (Mid), Lados (Side), Izquierda o Derecha. Así se "separan zonas":
  por ejemplo, bajar 1.5 kHz solo en el centro de un Rhodes y dejar los lados abiertos.
- **Bandas dinámicas**: la banda solo actúa cuando esa zona suena fuerte (de-esser, caja que aparece a ratos).
  Con fuente **Sidechain 3/4** reacciona a otra pista: la voz le abre espacio al Rhodes o a los coros.
- **Solo de banda**: escuchas solo la zona de esa banda (en un corte, lo que estás quitando).
- **Escuchar cambios (Δ)**: suena solo lo que la EQ quita o agrega.
- **Salida y Auto gain**: compensa el volumen para comparar sin engañarte.
- **Analizador** de salida (y entrada), con inclinación de 4.5 dB/oct.
- **Zonas explicadas** debajo de la gráfica (sub, graves, cuerpo/caja, medios, presencia, eses, aire):
  pasa el mouse por encima y abajo aparece qué hay ahí y qué se suele hacer.
- **Vistas Fase y Retardo** (botones arriba de la gráfica): encima de la curva de volumen se dibuja cuánto gira la fase
  (grados) o cuántos ms llega tarde cada frecuencia, con lectura bajo el cursor. Muestra lo que un corte le hace al
  golpe del kick: un HPF en 30 Hz a 48 dB/oct atrasa la zona de 30–40 Hz unos 20–50 ms y gira la fase hasta más
  arriba de 200 Hz; una campana o un shelf apenas la mueven.
- **Picos (headroom)**: pico de entrada contra pico con la EQ (sin Salida ni Auto gain) y la diferencia. Si la EQ
  sube el pico sin que subieras nada (típico de un corte de graves en un kick), dice "Pierdes headroom". Se reinicia
  al cambiar la EQ, al dar play o con un clic.
- **Presets**, entre ellos la cadena de voz de *Nube baja* sumada en una sola EQ.
- **Modo de fase** (menú *Fase* arriba de la gráfica):
  - *Mínima* (por defecto): sin latencia, gira la fase como una EQ analógica.
  - *Lineal*: las bandas fijas no giran la fase, así que el golpe del kick queda intacto y sirve en paralelo o en
    buses con mics que se suman. A cambio hay 128 ms de latencia a 44.1/48 kHz, que REAPER compensa solo.
    Sirve para mezclar o masterizar, no para tocar en vivo. Las bandas dinámicas siguen en fase mínima (ya no hay
    latencia extra), y las vistas Fase/Retardo muestran solo lo que giran ellas.
  - *Natural*: volumen y fase como los de una EQ analógica de verdad, también en los agudos. Una campana de aire
    en 16 kHz suena como se dibuja, sin pre-eco y con solo 4 ms de latencia (REAPER también la compensa). Es la
    opción para voces y buses cuando quieres el carácter "de consola" sin perder agudos.
  - Cambiar de modo corta el sonido un instante (hay que recargar el FIR); mover bandas en Lineal o Natural no hace
    clic, porque pasa de un filtro al otro con un crossfade.
- **Anti-cramping** (en todos los modos): las bandas cerca de 20 kHz ya no se aplastan contra el límite de 24 kHz
  (a 48 kHz). Una campana de +6 dB en 16 kHz conserva su ancho: antes se desviaba hasta 2.9 dB de la curva
  analógica, ahora 0.6 dB; un corte de agudos en 16 kHz, de 7.6 dB a 0.6 dB. En Natural el error es de 0 dB.
  - Ojo: en fase lineal un corte o una campana muy angosta en graves deja un "pre-eco" (la oscilación empieza antes
    del golpe); en kicks suele notarse menos que el giro de fase, pero conviene escuchar los dos modos.
- CPU (render de 60 s, % de un núcleo): peor caso en Mínima, 16 bandas dinámicas en M/S, ~5.7 %. En Lineal:
  16 bandas ~1.1 %, en M/S ~1.9 %, moviendo una banda todo el tiempo ~3.4 %. En Natural, 16 bandas M/S ~5.7 %.

## Instalar

```sh
./install.sh
```

Crea un enlace en `~/Library/Application Support/REAPER/Effects/Nube EQ/`. En REAPER aparece como
**JS: Nube EQ** en el navegador de FX. Si cambias el código, vuelve a insertar el FX: la instancia
abierta sigue con el código anterior.

## Cómo se usa

| Acción | Cómo |
|---|---|
| Agregar banda | Doble clic en la gráfica (cerca de 20 Hz crea un corte grave, cerca de 20 kHz uno agudo), botón **+**, o clic derecho → elegir tipo |
| Mover | Arrastra el punto: horizontal = frecuencia, vertical = ganancia. **Shift** = fino |
| Ancho (Q) | Rueda del mouse sobre el punto o la perilla Q |
| Encender / apagar | Doble clic sobre el punto, botón *Encendida*, o tecla **B** |
| Borrar | **Alt+clic** sobre el punto, botón *Eliminar*, o tecla **delete** (la de borrar del Mac; la "Supr" de teclado extendido la usa REAPER) |
| Menú de la banda | Clic derecho sobre el punto o su número: tipo, canal, pendiente, dinámica, solo, duplicar |
| Solo | Botón *Solo* o tecla **S** |
| Modo de fase | Menú *Fase* a la izquierda de los botones de vista: *Mínima*, *Lineal* o *Natural* |
| Ver fase / retardo | Botones *Volumen*, *Fase*, *Retardo* arriba de la gráfica; pasa el mouse para leer el valor en esa frecuencia |
| Reiniciar los picos | Clic en el cuadro *Picos (headroom)* |
| Perillas | Arrastra arriba/abajo o usa la rueda; **Shift** = fino; doble clic = valor por defecto |

En el pie de la ventana siempre hay una ayuda de lo que tienes bajo el mouse.

### Banda dinámica

1. Selecciona una campana o shelf y aprieta **Dinámica**.
2. **Rango**: cuánto se mueve (negativo baja, positivo sube). **Umbral**: desde qué nivel actúa.
   El medidor al lado del umbral muestra el nivel de esa zona; la banda actúa cuando la barra pasa la línea amarilla.
3. **Ataque / Release**: 1 ms / 80 ms para las s; 10 / 200 ms para cosas más suaves.

### Sidechain (abrir hueco a la voz)

1. En la pista del instrumento (Rhodes, coros) pon Nube EQ y elige el preset *Hueco para la voz*.
2. En la pista de la voz, crea un envío hacia el instrumento en los canales **3/4** (la pista destino necesita 4 canales).
3. La banda de Centro baja hasta −5 dB en 1.5 kHz solo mientras cantas.

## Presets

| Preset | Qué hace |
|---|---|
| Voz Tonor - Nube baja (cadena exacta) | La EQ de la voz de *Nube baja* (cadenas *Voz Tonor 1* + *5*) en una sola instancia: HPF 80, shelfs 110 −6 / 200 −4, cuerpo 250–315, 2.5k −3.5 angosto, 3.5k −4.5, de-esser dinámico en 4.5 kHz, aire 7.5k +5.5, shelf 11k −4.5 |
| Voz rap - punto de partida | HPF 85, caja 310 −4, presencia 3k +2, de-esser 6k, aire 10k +2.5 |
| Voz hablada tipo radio / teléfono | Pasa banda 400 Hz–3.5 kHz con 1.5 kHz +4 |
| De-esser | Campana dinámica en 6 kHz, −8 dB |
| Hueco para la voz | Centro 1.5 kHz −5 dB con sidechain 3/4 + Lados 1.5 kHz +1.5 |
| 808 / bajo limpio | HPF 25, shelf 60 +2, 95 Hz −5 |
| Hi-hats y clap sin siseo | HPF 300 suave, shelf 11k −5 |
| Master sutil (Nube baja) | HPF 25, 250 −0.8, 3k +0.9, shelf 10k +1.4 |

Los presets también se pueden elegir desde la lista de parámetros de REAPER ("Cargar preset").
Para guardar los tuyos usa el botón **+** de la ventana del FX (presets normales de REAPER).

## Estructura

- `src/nube_eq.template.jsfx`: el código (DSP + interfaz). **Editar aquí.**
- `tools/build.py`: genera `nube_eq.jsfx` (declara los 215 sliders y el acceso por índice).
- `tests/`: pruebas que corren dentro de REAPER.
  - `tests/run.sh`: arma el plugin, renderiza los casos en una instancia **propia** de REAPER (`tests/reaper_propio.sh`,
    `-newinst`: no toca un REAPER abierto) y compara contra la teoría (filtros RBJ/Butterworth de scipy, ±0.2 dB):
    tipos, pendientes, M/S/L/R, 16 bandas, bypass, salida, auto gain, Δ, dinámica, sidechain y presets.
    Además corre `phase_gd` (el código de la vista Fase/Retardo, extraído de la plantilla por `tests/make_phase_eval.py`)
    como ReaScript EEL y lo compara con la fase y el retardo medidos en los renders (±1°, ±5 %).
    Casos `lin_*`: en fase lineal la curva es la misma que en mínima (±0.3 dB) con fase 0 tras quitar el retardo;
    M/S, solo L, Δ, una banda dinámica después del FIR, latencia bien compensada por REAPER, y un salto de +6 dB
    automatizado sin clic (residuo de la 2.ª diferencia de un seno < 0.005; sin el crossfade da 0.29).
    La teoría es la EQ analógica (prototipos RBJ sin bilineal, Butterworth analógico); casos `hf_*` en 8–20 kHz
    comprueban el anti-cramping y muestran cuánto se apartaba el RBJ. Casos `nat_*`: en Natural volumen (±0.3 dB) y
    fase (±3°) iguales a la analógica, M/S, Δ, dinámica, latencia y salto sin clic.
    `NUBE_CASE=nombre` renderiza un solo caso. `NUBE_FX="Nube EQ Dev"` prueba una rama enlazada en `Effects/Nube EQ Dev/` en vez del FX instalado.
  - `tests/ui_demo.lua` / `tests/ui_close.lua`: abren y cierran una pestaña de demo con el plugin y audio.
  - `tests/ui_fase_test.py` (+ `ui_bridge.lua`, `winat.swift`): pruebas de clic de las vistas Volumen / Fase / Retardo
    y del medidor de picos, en una instancia propia de REAPER con un kick en loop (`NUBE_DEMO=kick`). Antes de cada
    clic comprueba que la ventana bajo el mouse sea de esa instancia. Verifica con capturas y el estado de las bandas:
    curva naranja solo en Fase/Retardo, botón encendido, lectura bajo el cursor, arrastrar un punto en vista Fase,
    doble clic en un botón no agrega banda, "Pierdes headroom" con el HPF en 30 Hz, clic reinicia los picos,
    play vuelve a medir ("Ganas headroom" con el HPF en 60 Hz, que ya quita la fundamental del kick), y en fase
    lineal: fase y retardo planos, la nota de la latencia, y que el menú *Fase* abra y diga "Lineal".
  - `tests/shelf.sh`: pendientes de shelf (20 renders cortos): curvas en los tres modos de fase, sin el hueco de la 1.3.0,
    dinámica, rampa de ganancia sin clics, guardar y reabrir, y un proyecto de la 1.3.0 (sin ajustes extremos) idéntico.
  - `tests/perf.lua`: mide la CPU en el peor caso de cada modo. 16 shelfs dinámicos: 5.9 % de un núcleo con 12 dB/oct,
    11.9 % con 48.
    `tests/ui_fase_test.py` también prueba Natural: el HPF vuelve a girar la fase, nota de 4 ms, menú "Natural"; y la pendiente de los shelfs: menú, Q y Duplicar.
  - `tests/ui.py` + `tests/ui_dump.lua` + `tests/scroll.swift`: para probar la interfaz con el mouse
    (`cliclick`; la rueda con `swift tests/scroll.swift N`). `ui_dump.lua` lee el estado real de las bandas.
    Probado: doble clic para agregar, arrastrar puntos, rueda (Q y perillas), menús y submenús, presets,
    perillas, chips, Alt+clic, doble clic para apagar, teclas S y delete, Duplicar, Eliminar, +, Salida y zonas.

## Detalles técnicos

- Filtros SVF trapezoidales (Simper): misma respuesta que los biquads RBJ, pero estables al modular
  (frecuencia, ganancia y Q se suavizan en ~25 ms; la dinámica recalcula cada 16 muestras).
- Banda dinámica: detector pasa banda en la frecuencia de la banda (pasa bajos/altos en shelfs), envolvente
  de pico con ataque/release, y ganancia = rango · mín(1, exceso·0.75/|rango|) (≈ 4:1).
- Auto gain: −10·log10 de la potencia media de la curva en 48 puntos log entre 40 Hz y 16 kHz, pesada como el espectro
  de una mezcla (cae arriba de 2 kHz y abajo de 60 Hz), limitado a ±12 dB. No bombea. No se aplica en "Escuchar cambios".
- Fase y retardo: con la bilineal (SVF trapezoidal) la respuesta es exactamente la del prototipo analógico en
  Ω = tan(πf/fs)/g, así que la fase de cada etapa es arg(numerador) − arg(denominador) y el retardo de grupo es
  −dφ/dΩ · dΩ/dω, con dΩ/dω = (1 + T²)/(2g): todo analítico, en la interfaz, sin tocar el audio. La fase se dibuja
  envuelta en ±180° (como Pro-Q o Equilibrium); el retardo, con escala automática 0.5–1000 ms.
- Anti-cramping: cada etapa es un biquad "matched" (Vicanek, *Matched Second Order Digital Filters*). Los polos
  salen de la etapa analógica por invariancia al impulso, y el volumen se iguala al analógico en 0 Hz, en Nyquist y en
  la frecuencia de la etapa. Ese biquad se guarda como SVF (la bilineal inversa de cualquier biquad estable da g, k y
  m0..m2), así que el audio, la curva, la fase y el retardo dibujados se calculan con el mismo código de antes.
  Un biquad no puede copiar la caída analógica completa: en la caída de un corte de agudos queda hasta ~1 dB.
- Fase natural: las bandas fijas siguen como IIR matched, y después va un FIR corto de corrección por bin,
  C = H analógica / H del IIR (complejo, casi 1). Es una matriz 2×2 por bin para M/S, con 256 taps (512 arriba de
  60 kHz) y el mismo motor particionado en bloques de 64: latencia 192 muestras. Las vistas dibujan la fase del IIR,
  que solo se aparta de la analógica arriba de ~10 kHz (unos pocos grados).
- Fase lineal: las bandas fijas se juntan en un FIR simétrico de 8192 taps (16384 arriba de 60 kHz), diseñado por
  muestreo en frecuencia (|H| de la EQ analógica, IFFT, ventana Hann). Se aplica con convolución particionada
  uniforme (overlap-save, bloques de 2048, FFT de 4096). La latencia es bloque + mitad del FIR = 6144 muestras, y se
  informa con `pdc_delay`. Mid/Side: H = M·diag(HM, HS)·M⁻¹·diag(HL, HR), una matriz 2×2 real por bin; sin bandas
  M/S los cruces L↔R valen 0 y no se calculan. Al cambiar la EQ se diseña el otro juego de kernels y se cruzan
  durante un bloque (como mucho un rediseño por bloque). Detectores, solo y Δ usan la entrada retrasada lo mismo.
- Trampas de EEL2 que ya mordieron: los nombres de variables **no distinguen mayúsculas** (`B` = `b`),
  no usar notación científica (`1e-9`), y la interfaz corre en otro hilo que el audio (por eso las funciones de
  coeficientes de la interfaz son copias `_ui` y las variables del audio llevan prefijo `a_`).
  REAPER expone los sliders con forma `:log` normalizados 0–1 en `TrackFX_SetParam`.

Nota sobre las pruebas: necesitan REAPER y Python con numpy, scipy y soundfile (`NUBE_PY=/ruta/a/python tests/run.sh`). Los casos con voz o música real usan grabaciones propias que no están en el repo (`tests/signals/`); sin ellas esos casos no se pueden correr.
