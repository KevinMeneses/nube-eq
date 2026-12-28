-- Puente para las pruebas de clic (lo lanza tests/ui_fase_test.py en una instancia PROPIA de REAPER, -newinst).
-- Espera a que REAPER termine de arrancar, arma la demo (tests/ui_demo.lua) y queda en un bucle que:
--   - escribe tests/out/live.txt con el estado de transporte y de las bandas (como ui_dump.lua),
--   - lee tests/out/cmd.txt ("play" / "stop" / "lin1" / "lin0" / "nat" / "shelf") y lo ejecuta.
-- Nunca cierra REAPER (la prueba mata solo su propio proceso).
local ROOT = debug.getinfo(1, "S").source:match("^@(.*)/[^/]*$")
local OUT = ROOT .. "/out"
local t0 = reaper.time_precise()
local last = 0

local function dump()
  local tr = reaper.GetTrack(0, 0)
  local t = {"play " .. reaper.GetPlayState()}
  if tr and reaper.TrackFX_GetCount(tr) > 0 then
    for b = 1, 16 do
      local o = 6 + (b - 1) * 12
      if reaper.TrackFX_GetParam(tr, 0, o) > 0 then
        local v = {}
        for p = 0, 6 do local _, s = reaper.TrackFX_GetFormattedParamValue(tr, 0, o + p); v[#v + 1] = s end
        local _, sh = reaper.TrackFX_GetFormattedParamValue(tr, 0, 198 + b); v[#v + 1] = sh   -- pendiente shelf
        t[#t + 1] = "B" .. b .. ": " .. table.concat(v, " | ")
      end
    end
  end
  local f = io.open(OUT .. "/live.tmp", "w"); f:write(table.concat(t, "\n"), "\ndone\n"); f:close()
  os.rename(OUT .. "/live.tmp", OUT .. "/live.txt")
end

local function loop()
  local now = reaper.time_precise()
  if now - t0 < 3 then reaper.defer(loop) return end
  if not started then started = true; dofile(ROOT .. "/ui_demo.lua") end
  if now - last > 0.25 then
    last = now
    local c = io.open(OUT .. "/cmd.txt", "r")
    if c then
      local cmd = c:read("*l") or ""; c:close(); os.remove(OUT .. "/cmd.txt")
      if cmd == "play" then reaper.OnPlayButton() elseif cmd == "stop" then reaper.OnStopButton()
      elseif cmd == "shelf" then   -- deja solo la banda 1: shelf grave +9 dB, 12 dB/oct
        local tr = reaper.GetTrack(0, 0); local function s(i, v) reaper.TrackFX_SetParam(tr, 0, i, v) end
        for b = 2, 16 do s(6 + (b - 1) * 12, 0) end
        s(7, 1); s(9, 9); s(199, 1); s(6, 1); reaper.TrackFX_SetParamNormalized(tr, 0, 8, 0.5)
      elseif cmd == "lin1" or cmd == "lin0" or cmd == "nat" then   -- "Modo de fase" (slider203, va despues de las bandas)
        reaper.TrackFX_SetParam(reaper.GetTrack(0, 0), 0, 6 + 16 * 12, cmd == "lin1" and 1 or cmd == "nat" and 2 or 0) end
    end
    dump()
  end
  reaper.defer(loop)
end
loop()
