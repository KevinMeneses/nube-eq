-- CPU: render de 60 s en varios casos (peor caso en fase minima: 16 bandas dinamicas en Mid; en fase lineal:
-- 16 bandas fijas, con Mid/Side, y moviendo una banda todo el tiempo = rediseno del FIR en cada bloque; igual en natural).
-- NUBE_FX elige la carpeta del efecto (por defecto "Nube EQ").
local OUT = debug.getinfo(1, "S").source:match("^@(.*)/[^/]*$") .. "/out"
local AUDIO = os.getenv("HOME") .. "/Music/ClaudeBeats/Master/Nube baja (master X20).wav"
local f = io.open(OUT .. "/perf.txt", "w")
reaper.Main_OnCommand(40859, 0)
reaper.InsertTrackAtIndex(0, false); local tr = reaper.GetTrack(0, 0)
local item = reaper.AddMediaItemToTrack(tr); local take = reaper.AddTakeToMediaItem(item)
reaper.SetMediaItemTake_Source(take, reaper.PCM_Source_CreateFromFile(AUDIO))
reaper.SetMediaItemInfo_Value(item, "D_LENGTH", 60)
local function render(name, nfx, setup)
  while reaper.TrackFX_GetCount(tr) > 0 do reaper.TrackFX_Delete(tr, 0) end
  for k = 1, nfx do local fx = reaper.TrackFX_AddByName(tr, "JS:" .. (os.getenv("NUBE_FX") or "Nube EQ") .. "/nube_eq.jsfx", false, -1); setup(fx) end
  os.remove(OUT .. "/" .. name .. ".wav")
  reaper.GetSetProjectInfo(0, "RENDER_SETTINGS", 0, true); reaper.GetSetProjectInfo(0, "RENDER_BOUNDSFLAG", 1, true)
  reaper.GetSetProjectInfo_String(0, "RENDER_FILE", OUT, true); reaper.GetSetProjectInfo_String(0, "RENDER_PATTERN", name, true)
  local t0 = reaper.time_precise(); reaper.Main_OnCommand(42230, 0); return reaper.time_precise() - t0
end
local t_empty = render("perf_vacio", 0, function() end)
local t_full = render("perf_16din", 1, function(fx)
  for b = 1, 16 do local o = 6 + (b - 1) * 12
    reaper.TrackFX_SetParam(tr, fx, o, 1); reaper.TrackFX_SetParam(tr, fx, o + 1, 0)
    reaper.TrackFX_SetParam(tr, fx, o + 3, 2); reaper.TrackFX_SetParam(tr, fx, o + 6, 1)
    reaper.TrackFX_SetParam(tr, fx, o + 7, -6); reaper.TrackFX_SetParam(tr, fx, o + 8, -50)
    reaper.TrackFX_SetParamNormalized(tr, fx, o + 2, (b - 0.5) / 16)
  end end)
local LIN = 6 + 16 * 12
local function bells(fx, chan_of, mode)
  reaper.TrackFX_SetParam(tr, fx, LIN, mode or 1)
  for b = 1, 16 do local o = 6 + (b - 1) * 12
    reaper.TrackFX_SetParam(tr, fx, o, 1); reaper.TrackFX_SetParam(tr, fx, o + 1, 0)
    reaper.TrackFX_SetParam(tr, fx, o + 3, (b % 2 == 0) and 2 or -2); reaper.TrackFX_SetParam(tr, fx, o + 6, chan_of(b))
    reaper.TrackFX_SetParamNormalized(tr, fx, o + 2, (b - 0.5) / 16)
  end
end
local t_lin = render("perf_lin16", 1, function(fx) bells(fx, function() return 0 end) end)
local t_lin_ms = render("perf_lin16ms", 1, function(fx) bells(fx, function(b) return (b % 2) + 1 end) end)
local t_lin_mov = render("perf_lin_mov", 1, function(fx)
  bells(fx, function(b) return (b % 2) + 1 end)
  local env = reaper.GetFXEnvelope(tr, fx, 6 + 3, true)   -- ganancia de la banda 1: rampa continua 60 s
  reaper.InsertEnvelopePoint(env, 0, -6, 0, 0, false, true); reaper.InsertEnvelopePoint(env, 60, 6, 0, 0, false, true)
  reaper.Envelope_SortPoints(env)
end)
local t_nat_ms = render("perf_nat16ms", 1, function(fx) bells(fx, function(b) return (b % 2) + 1 end, 2) end)
local t_nat_mov = render("perf_nat_mov", 1, function(fx)
  bells(fx, function(b) return (b % 2) + 1 end, 2)
  local env = reaper.GetFXEnvelope(tr, fx, 6 + 3, true)
  reaper.InsertEnvelopePoint(env, 0, -6, 0, 0, false, true); reaper.InsertEnvelopePoint(env, 60, 6, 0, 0, false, true)
  reaper.Envelope_SortPoints(env)
end)
-- 1.4: 16 shelfs dinamicos en Mid, con la pendiente de siempre y con 48 dB/oct (4 etapas por banda)
local function shelfs(name, sl) return render(name, 1, function(fx)
  for b = 1, 16 do local o = 6 + (b - 1) * 12
    reaper.TrackFX_SetParam(tr, fx, o, 1); reaper.TrackFX_SetParam(tr, fx, o + 1, 1 + b % 2); reaper.TrackFX_SetParam(tr, fx, o + 6, 1)
    reaper.TrackFX_SetParam(tr, fx, o + 7, -6); reaper.TrackFX_SetParam(tr, fx, o + 8, -50); reaper.TrackFX_SetParam(tr, fx, LIN + b, sl)
    reaper.TrackFX_SetParamNormalized(tr, fx, o + 2, (b - 0.5) / 16)
  end end) end
local t_s12, t_s48 = shelfs("perf_shelf12", 1), shelfs("perf_shelf48", 5)
local function pc(t) return (t - t_empty) / 60 * 100 end
f:write(string.format("sin plugin %.2f s | minima 16 dinamicas M/S %.2f s (%.2f %% de un nucleo)\n", t_empty, t_full, pc(t_full)))
f:write(string.format("lineal 16 fijas %.2f s (%.2f %%) | lineal 16 M/S %.2f s (%.2f %%) | lineal moviendo una banda %.2f s (%.2f %%)\n",
  t_lin, pc(t_lin), t_lin_ms, pc(t_lin_ms), t_lin_mov, pc(t_lin_mov)))
f:write(string.format("natural 16 M/S %.2f s (%.2f %%) | natural moviendo una banda %.2f s (%.2f %%)\n", t_nat_ms, pc(t_nat_ms), t_nat_mov, pc(t_nat_mov)))
f:write(string.format("16 shelfs dinamicos: 12 dB/oct %.2f %% | 48 dB/oct %.2f %%\n", pc(t_s12), pc(t_s48)))
reaper.Main_SaveProjectEx(0, OUT .. "/_tmp_perf.rpp", 0); reaper.Main_openProject("noprompt:" .. OUT .. "/_tmp_perf.rpp"); reaper.Main_OnCommand(40860, 0)
f:write("done\n"); f:close()
