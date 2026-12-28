-- Renders de las pendientes de shelf (1.4) para tests/shelf.py. Lo corre tests/shelf.sh en un REAPER propio.
-- Compatibilidad: arma proyectos con la 1.3.0 (eq13.jsfx), los guarda, cambia solo el nombre del FX y los reabre con la nueva.
local ROOT = debug.getinfo(1, "S").source:match("^@(.*)/[^/]*$"); local OUT = ROOT .. "/out/shelf"
local logf = io.open(OUT .. "/log.txt", "w"); local function log(...) logf:write(table.concat({...}, " "), "\n"); logf:flush() end
local NEW, OLD = "JS:Nube EQ Dev/nube_eq.jsfx", "JS:Nube EQ Dev/eq13.jsfx"
local function B(b, p) return 6 + (b - 1) * 12 + p end
local MODE, SHP = 198, 198          -- "Modo de fase"; pendiente shelf de la banda b = SHP + b
local LOGP = {[2] = {20, 20000, 1000}, [4] = {0.1, 18, 1}, [9] = {0.1, 100, 5}, [10] = {5, 1000, 100}}
local tr, fx
local function set(i, v)
  local s = i >= 6 and i < MODE and LOGP[(i - 6) % 12]
  if s then local r = ((s[2] - s[1]) / (s[3] - s[1]) - 1) ^ 2
    reaper.TrackFX_SetParamNormalized(tr, fx, i, math.log((v - s[1]) / (s[2] - s[1]) * (r - 1) + 1) / math.log(r))
  else reaper.TrackFX_SetParam(tr, fx, i, v) end
end
local function band(b, ty, f, g, q, sl) set(B(b, 1), ty); set(B(b, 2), f); set(B(b, 3), g); set(B(b, 4), q); if sl then set(SHP + b, sl) end; set(B(b, 0), 1) end
local function start(name, sig)
  while reaper.CountTracks(0) > 0 do reaper.DeleteTrack(reaper.GetTrack(0, 0)) end
  reaper.InsertTrackAtIndex(0, false); tr = reaper.GetTrack(0, 0)
  local it = reaper.AddMediaItemToTrack(tr); local tk = reaper.AddTakeToMediaItem(it)
  reaper.SetMediaItemTake_Source(tk, reaper.PCM_Source_CreateFromFile(ROOT .. "/signals/" .. sig))
  reaper.SetMediaItemInfo_Value(it, "D_LENGTH", 2); reaper.SetMediaItemInfo_Value(it, "D_FADEINLEN", 0); reaper.SetMediaItemInfo_Value(it, "D_FADEOUTLEN", 0)
  fx = reaper.TrackFX_AddByName(tr, name, false, -1); if fx < 0 then log("ERROR no cargo", name) end
end
local function render(n)
  for k, v in pairs({RENDER_SETTINGS = 0, RENDER_BOUNDSFLAG = 1, RENDER_SRATE = 48000, RENDER_CHANNELS = 2, RENDER_TAILFLAG = 0}) do reaper.GetSetProjectInfo(0, k, v, true) end
  reaper.GetSetProjectInfo_String(0, "RENDER_FILE", OUT, true); reaper.GetSetProjectInfo_String(0, "RENDER_PATTERN", n, true)
  reaper.GetSetProjectInfo_String(0, "RENDER_FORMAT", "ZXZhdyAAAA==", true)   -- wav 32 bits flotante
  reaper.Main_OnCommand(42230, 0); log("caso", n)
end
local function ramp(i, a, b) local e = reaper.GetFXEnvelope(tr, fx, i, true); reaper.DeleteEnvelopePointRange(e, -1, 100)
  reaper.InsertEnvelopePoint(e, 0, a, 0, 0, false, true); reaper.InsertEnvelopePoint(e, 2, b, 0, 0, false, true); reaper.Envelope_SortPoints(e) end
local function reopen(from, to)
  reaper.Main_SaveProjectEx(0, OUT .. "/p.rpp", 0); local f = io.open(OUT .. "/p.rpp"); local s = f:read("a"); f:close()
  if from then local n; s, n = s:gsub(from, to); if n < 1 then log("ERROR sin reemplazo") end end
  f = io.open(OUT .. "/p.rpp", "w"); f:write(s); f:close(); reaper.Main_openProject("noprompt:" .. OUT .. "/p.rpp"); tr = reaper.GetTrack(0, 0); fx = 0
end
local function run()
  reaper.Main_OnCommand(40859, 0); reaper.GetSetProjectInfo(0, "PROJECT_SRATE", 48000, true); reaper.GetSetProjectInfo(0, "PROJECT_SRATE_USE", 1, true)
  for _, sl in ipairs({0, 2, 3, 4, 5}) do start(NEW, "impulse.wav"); band(1, 1, 200, 12, 0.707, sl); band(2, 2, 5000, -9, 0.707, sl); render("s" .. sl) end
  start(NEW, "impulse.wav"); band(1, 2, 12000, 12, 0.707, 3); render("hs12k_24")
  set(MODE, 2); render("nat_hs12k_24"); set(MODE, 1); render("lin_hs12k_24")
  -- pendiente de siempre: el hueco de la 1.3.0 (agudo que sube mucho) y ajustes normales contra la 1.3.0
  start(NEW, "impulse.wav"); band(1, 2, 12000, 12, 0.707); render("hs12k_12")
  start(NEW, "impulse.wav"); band(1, 1, 8000, -24, 0.707); render("ls8k_12")
  for n, f in pairs({nor_old = OLD, nor_new = NEW}) do start(f, "impulse.wav"); band(1, 2, 10000, 3, 0.707); band(2, 1, 200, -6, 0.707); band(3, 2, 5000, 4, 0.707); render(n) end
  start(NEW, "impulse.wav"); band(1, 1, 200, -8, 2, 5); render("q2_48")
  -- dinamica con 48 dB/oct: seno de 5 kHz a -10 dBFS sobre un shelf agudo en 1 kHz
  start(NEW, "sine5k.wav"); band(1, 2, 1000, 0, 0.707, 5); set(B(1, 7), -6); set(B(1, 8), -30); set(B(1, 9), 1); render("dyn_48")
  -- rampa de ganancia por 0 dB (cambia de diseno directo a invertido) sin clics
  start(NEW, "sine1k.wav"); band(1, 2, 1000, 0, 0.707, 5); ramp(B(1, 3), -12, 12); render("rampa_48")
  -- proyecto de la 1.3.0: shelfs con "Pendiente" en 24 (por defecto) y en 48, una dinamica, y un corte
  start(OLD, "impulse.wav"); band(1, 1, 200, 5, 0.707); band(2, 2, 12000, -12, 1.2); set(B(2, 5), 5); band(3, 3, 60, 0, 0.707); set(B(3, 5), 4)
  band(4, 2, 3000, -2, 0.707); set(B(4, 7), -6); set(B(4, 8), -50); render("old_min"); set(MODE, 2); render("old_nat"); set(MODE, 0)
  reopen("eq13%.jsfx", "nube_eq.jsfx"); log("fx", select(2, reaper.TrackFX_GetFXName(tr, 0, ""))); log("pend", reaper.TrackFX_GetParam(tr, 0, SHP + 1), reaper.TrackFX_GetParam(tr, 0, SHP + 2))
  render("new_min"); set(MODE, 2); render("new_nat"); set(MODE, 0)
  set(SHP + 1, 5); reopen(); log("guardada", reaper.TrackFX_GetParam(tr, 0, SHP + 1))
  reaper.Main_SaveProjectEx(0, OUT .. "/p.rpp", 0); log("done")
end
local ok, e = xpcall(run, debug.traceback); if not ok then log("ERROR", e, "done") end
