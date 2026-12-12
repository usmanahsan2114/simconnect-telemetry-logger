-- Air Manager Demo Instrument: Cross-Platform Digital Airspeed & Pitch Readout
-- Clean-room reference script supporting MSFS/Prepar3D (SimConnect) and X-Plane datarefs.
-- Author: Usman Ahsan | MIT License

local canvas_w = 320
local canvas_h = 180

local bg_rect = canvas_add(0, 0, canvas_w, canvas_h, function()
    _rect(0, 0, canvas_w, canvas_h)
    _fill("#0B1117")
    _stroke("#1F3344", 3)
end)

local ias_label = txt_add("IAS (KT)", "font:monospace; size:16px; color:#7F98AE; halign:left;", 20, 18, 140, 24)
local ias_value = txt_add("000", "font:monospace; size:42px; color:#3BE0A6; halign:left;", 20, 46, 150, 52)

local pitch_label = txt_add("PITCH (DEG)", "font:monospace; size:16px; color:#7F98AE; halign:right;", 160, 18, 140, 24)
local pitch_value = txt_add("+0.0", "font:monospace; size:36px; color:#52B7FF; halign:right;", 160, 50, 140, 48)

local status_text = txt_add("ENVELOPE: NOMINAL", "font:monospace; size:15px; color:#3BE0A6; halign:center;", 20, 134, 280, 26)

local function update_display(ias_kt, pitch_deg)
    local ias = math.max(0, ias_kt or 0)
    local pitch = pitch_deg or 0
    txt_set(ias_value, string.format("%03d", math.floor(ias + 0.5)))
    txt_set(pitch_value, string.format("%+.1f", pitch))

    if ias < 55 then
        txt_set(status_text, "ALERT: LOW AIRSPEED")
        txt_style(status_text, "font:monospace; size:15px; color:#FFB23E; halign:center;")
    elseif math.abs(pitch) > 20 then
        txt_set(status_text, "ALERT: PITCH LIMIT")
        txt_style(status_text, "font:monospace; size:15px; color:#FF6B7A; halign:center;")
    else
        txt_set(status_text, "ENVELOPE: NOMINAL")
        txt_style(status_text, "font:monospace; size:15px; color:#3BE0A6; halign:center;")
    end
end

-- MSFS / Prepar3D / FSX subscription via SimConnect
fsx_variable_subscribe(
    "AIRSPEED INDICATED", "Knots",
    "PLANE PITCH DEGREES", "Degrees",
    function(ias_kt, pitch_deg)
        -- SimConnect reports nose-up pitch as negative; invert to aerospace convention.
        update_display(ias_kt, -(pitch_deg or 0))
    end
)

-- X-Plane 11/12 dataref subscription
xpl_dataref_subscribe(
    "sim/cockpit2/gauges/indicators/airspeed_kts_pilot", "FLOAT",
    "sim/cockpit2/gauges/indicators/pitch_electric_deg_pilot", "FLOAT",
    function(ias_kt, pitch_deg)
        update_display(ias_kt, pitch_deg)
    end
)
