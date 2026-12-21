"""Static checks of the ESPHome packages (no ESPHome install needed)."""
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
ESPHOME_DIR = ROOT / "firmware" / "esphome"
PKG = ESPHOME_DIR / "packages"
IFACE_PATH = ROOT / "hardware" / "interface.yaml"


class _Loader(yaml.SafeLoader):
    """SafeLoader that ignores ESPHome's `!secret`, `!lambda`, `!include`, ... tags."""


def _ignore_tag(loader, tag_suffix, node):
    # Keep the raw scalar for scalar nodes; None for anything else.
    if isinstance(node, yaml.ScalarNode):
        return loader.construct_scalar(node)
    return None


_Loader.add_multi_constructor("!", _ignore_tag)


def load_yaml(path):
    """Plain single-file loader: every `!tag` is ignored (raw scalar or None)."""
    return yaml.load(Path(path).read_text(encoding="utf-8"), Loader=_Loader)


class _IncludeLoader(yaml.SafeLoader):
    """Loader that records `!include` targets and ignores all other `!` tags."""

    includes: list


def _include(loader, node):
    if isinstance(node, yaml.ScalarNode):
        loader.includes.append(loader.construct_scalar(node))
    elif isinstance(node, yaml.MappingNode):
        mapping = loader.construct_mapping(node, deep=True)
        if "file" in mapping:
            loader.includes.append(mapping["file"])
    return None


def _other_tag(loader, tag_suffix, node):
    return _ignore_tag(loader, tag_suffix, node)


_IncludeLoader.add_constructor("!include", _include)
_IncludeLoader.add_multi_constructor("!", _other_tag)


def load_merged(path):
    """Load an ESPHome YAML file and everything it `!include`s, recursively.

    Returns a list of all loaded documents: the root document first, then every
    included package in depth-first order. Handles both `!include path.yaml` and
    `!include {file: path.yaml, vars: ...}`; paths are relative to the including
    file. `!secret`, `!lambda` and any other `!` tag are ignored (raw scalar or
    None). Model-level tests (Tasks 4-6) use it to assert on the merged config
    of a device, e.g. `any("light" in doc for doc in load_merged(f))`.
    """
    path = Path(path)
    docs = []
    seen = set()

    def _load(p):
        p = p.resolve()
        if p in seen:
            return
        seen.add(p)
        text = p.read_text(encoding="utf-8")
        loader = _IncludeLoader(text)
        loader.includes = []
        try:
            doc = loader.get_single_data()
        finally:
            loader.dispose()
        docs.append(doc)
        for inc in loader.includes:
            _load(p.parent / inc)

    _load(path)
    return docs


@pytest.fixture(scope="module")
def board():
    return load_yaml(PKG / "board.yaml")


@pytest.fixture(scope="module")
def sensors():
    return load_yaml(PKG / "sensors.yaml")


def test_pins_mirror_interface():
    iface = yaml.safe_load(IFACE_PATH.read_text(encoding="utf-8"))
    subs = load_yaml(PKG / "pins.yaml")["substitutions"]
    expected = {f"pin_{k.lower()}": v for k, v in iface["signals"].items()}
    pins = {k: v for k, v in subs.items() if k.startswith("pin_")}
    assert pins == expected
    addrs = {k: int(v, 0) for k, v in subs.items() if k.startswith("addr_")}
    assert addrs == {f"addr_{k}": v for k, v in iface["i2c_addresses"].items()}
    assert set(subs) == set(pins) | set(addrs)


def test_offline_safe(board):
    assert board["wifi"]["reboot_timeout"] == "0s"
    assert board["api"]["reboot_timeout"] == "0s"


def test_low_heat_cpu(board):
    # esp32.cpu_frequency is a documented top-level option:
    # https://esphome.io/components/esp32/ (cpu_frequency)
    assert board["esp32"]["cpu_frequency"] == "80MHz"
    assert board["wifi"]["power_save_mode"] == "LIGHT"


def test_esp_idf_c6(board):
    assert board["esp32"]["variant"] == "esp32c6"
    assert board["esp32"]["framework"]["type"] == "esp-idf"
    # ESP32-C6-WROOM-1-N8 on the main board (hardware/bom/parts.csv): 8 MB, not ESPHome's 4 MB default.
    assert board["esp32"]["flash_size"] == "8MB"


def test_logger_off_uart0(board):
    # GPIO16/17 (UART0) are the aux UART header; log over the USB serial/JTAG.
    # https://esphome.io/components/logger/ (hardware_uart)
    assert board["logger"]["hardware_uart"] == "USB_SERIAL_JTAG"


def test_no_bluetooth(board):
    assert "bluetooth_proxy" not in board and "esp32_ble_tracker" not in board


def test_airq_logic_included(board):
    assert "include/airq_logic.h" in board["esphome"]["includes"]
    assert (ESPHOME_DIR / "include" / "airq_logic.h").is_file()


def test_index_keys(sensors):
    sen6x = next(s for s in sensors["sensor"] if s["platform"] == "sen6x")
    assert "voc_index" in sen6x and "nox_index" in sen6x
    assert "temperature_compensation" in sen6x
    assert sen6x["temperature_acceleration"] == {"t1": 100, "t2": 300, "k": 20, "p": 20}
    assert sen6x["co2"]["ambient_pressure_compensation_source"] == "room_p"


def test_pressure_in_hpa_for_sen6x(sensors):
    sen6x = next(s for s in sensors["sensor"] if s["platform"] == "sen6x")
    src = sen6x["co2"]["ambient_pressure_compensation_source"]
    ms = next(s for s in sensors["sensor"] if s["platform"] == "ms5611")
    # TE MS5611-01BA03, CSB tied low on the board -> 0x77 (from the substitution).
    assert ms["address"] == "${addr_ms5611}"
    p = ms["pressure"]
    assert p["id"] == src
    assert p["name"] == "Pressure"
    # esphome's ms5611 already reports hPa (calculate_values_ divides by 100): no scaling filter.
    assert p["unit_of_measurement"] == "hPa"
    assert not any("multiply" in f for f in p["filters"])
    assert {"timeout": "120s"} in p["filters"]


def test_led_chipset_sk6812():
    light = load_yaml(PKG / "light-common.yaml")
    strip = next(l for l in light["light"] if l["id"] == "led_strip")
    assert strip["chipset"] == "SK6812"


def test_lux_smoothed(sensors):
    veml = next(s for s in sensors["sensor"] if s["platform"] == "veml7700")
    filters = veml["ambient_light"]["filters"]
    assert any("sliding_window_moving_average" in f for f in filters)


def test_co2_asc_substitution(sensors, board):
    sen6x = next(s for s in sensors["sensor"] if s["platform"] == "sen6x")
    assert sen6x["co2"]["automatic_self_calibration"] == "${co2_asc}"
    assert board["substitutions"]["co2_asc"] == "true"
    # R25: the HA switch exists; its boot-time setter runs after the switch restores
    # (798) and before sen6x setup (600).
    sw = next(x for x in sensors["switch"] if x["id"] == "co2_asc_sw")
    assert sw["name"] == "CO2 auto-calibration"
    assert sw["optimistic"] is True
    assert sw["entity_category"] == "config"
    assert "RESTORE_DEFAULT_ON" in sw["restore_mode"]
    on_boot = sensors["esphome"]["on_boot"][0]
    assert 600 < on_boot["priority"] < 798
    assert "set_automatic_self_calibration(id(co2_asc_sw).state)" in on_boot["then"][0]["lambda"]
    assert "asc_armed" in str(sw["on_turn_on"]) and "asc_armed" in str(sw["on_turn_off"])
    assert "delay" in str(sw["on_turn_on"]) and "safe_reboot" in str(sw["on_turn_on"])


SEN6X_OUTPUTS = ["pm_1_0", "pm_2_5", "pm_4_0", "pm_10_0", "co2", "voc_index", "nox_index",
                 "sen_t", "sen_rh"]


def _all_outputs(sensors):
    """Yield (id, output config) for every sensor output in sensors.yaml."""
    for plat in sensors["sensor"]:
        for key, val in plat.items():
            if isinstance(val, dict) and "id" in val and key != "i2c":
                yield val["id"], val


def test_stale_readings_time_out_to_nan(sensors):
    outs = dict(_all_outputs(sensors))
    expected = SEN6X_OUTPUTS + ["room_t", "room_rh", "room_p", "room_lux"]
    for oid in expected:
        assert oid in outs, oid
        assert {"timeout": "120s"} in outs[oid].get("filters", []), oid
    # the timeout filter must stay the last filter (its NaN goes straight to the sensor)
    for oid in expected:
        assert outs[oid]["filters"][-1] == {"timeout": "120s"}, oid


def test_temperature_offset(sensors):
    num = next(n for n in sensors["number"] if n.get("id") == "temp_offset")
    assert num["restore_value"] is True and num["initial_value"] == 0
    assert num["entity_category"] == "config"
    # an offset is a difference: a temperature device_class would make HA convert
    # it as an absolute reading (-2.8 C shown as 27 F)
    assert "device_class" not in num
    outs = dict(_all_outputs(sensors))
    t_lambda = outs["room_t"]["filters"][0]["lambda"]
    rh_lambda = outs["room_rh"]["filters"][0]["lambda"]
    assert "temp_offset" in t_lambda
    # humidity uses the uncorrected temperature it was measured at
    assert "rh_at_offset" in rh_lambda and "get_raw_state()" in rh_lambda


def test_fallback_ap_has_password(board):
    ap = board["wifi"]["ap"]
    assert ap.get("password") == "ap_password"  # `!secret ap_password` loads as the raw key
    secrets = load_yaml(ESPHOME_DIR / "secrets.example.yaml")
    assert len(secrets["ap_password"]) >= 8


def _usable_key(key):
    import base64
    import binascii

    try:
        return len(base64.b64decode(str(key), validate=True)) == 32
    except (binascii.Error, ValueError):
        return False


def test_example_api_keys_are_not_usable_keys():
    """The committed example must never hold a valid 32-byte key: a published key
    copied unchanged would be shared by every device (and trips secret scanners)."""
    secrets = load_yaml(ESPHOME_DIR / "secrets.example.yaml")
    keys = {k: v for k, v in secrets.items() if k.endswith("api_key")}
    assert keys, "the example lists each device's api_key"
    assert not any(_usable_key(v) for v in keys.values())


def _device_files():
    return sorted(p for p in ESPHOME_DIR.glob("*.yaml") if not p.name.startswith("secrets"))


def test_keys_are_per_device(board):
    """Each device has its own API key and OTA password: one unit's flash, read out over
    USB, must not unlock any other unit. board.yaml takes them from the device file."""
    assert board["api"]["encryption"]["key"] == "${api_key}"
    ota = board["ota"][0]
    assert ota["password"] == "${ota_password}"
    assert ota["id"] == "airq_ota"  # packages/ota-rekey.yaml refers to it
    files = _device_files()
    assert {"airq-example.yaml", "airq-mini-example.yaml"} <= {p.name for p in files}
    seen = {"api_key": {}, "ota_password": {}}
    for p in files:
        subs = load_yaml(p).get("substitutions", {})
        for k in seen:
            ref = subs.get(k)  # `!secret <name>` loads as the raw secret name
            assert ref, f"{p.name} sets {k} from its own secret"
            assert ref not in ("api_key", "ota_password"), f"{p.name} uses the old shared secret"
            assert ref not in seen[k], f"{p.name} shares {k} secret {ref!r} with {seen[k].get(ref)}"
            seen[k][ref] = p.name
    example = load_yaml(ESPHOME_DIR / "secrets.example.yaml")
    for p in (ESPHOME_DIR / "airq-example.yaml", ESPHOME_DIR / "airq-mini-example.yaml"):
        subs = load_yaml(p)["substitutions"]
        assert subs["api_key"] in example and subs["ota_password"] in example


def test_ota_rekey_package():
    """One upload that moves a device from its current OTA password to its own."""
    doc = load_yaml(PKG / "ota-rekey.yaml")
    lam = str(doc["esphome"]["on_boot"][0]["lambda"])
    assert "id(airq_ota).set_auth_password" in lam and "${ota_password_new}" in lam


def test_entity_names_are_bare():
    """HA already prefixes entities with the device friendly_name (R24)."""
    for f in PKG.glob("*.yaml"):
        for line in f.read_text(encoding="utf-8").splitlines():
            code = line.split("#")[0]
            assert not re.search(r"^\s*(- )?name:\s*\$\{friendly_name\}", code), (f.name, line)
    sensors = load_yaml(PKG / "sensors.yaml")
    names = {oid: o["name"] for oid, o in _all_outputs(sensors)}
    assert names == {
        "room_t": "Temperature", "room_rh": "Humidity", "room_p": "Pressure", "room_lux": "Illuminance",
        "co2": "CO2", "pm_1_0": "PM1.0", "pm_2_5": "PM2.5", "pm_4_0": "PM4.0", "pm_10_0": "PM10",
        "voc_index": "VOC Index", "nox_index": "NOx Index",
        "sen_t": "SEN66 Temperature", "sen_rh": "SEN66 Humidity",
    }
    assert switch("status_light")["name"] == "Status light"
    assert switch("night_mode")["name"] == "Night mode"


def test_band_substitutions(board):
    subs = board["substitutions"]
    assert {k: subs[k] for k in ("co2_yellow", "co2_orange", "co2_red")} == {
        "co2_yellow": "800", "co2_orange": "1000", "co2_red": "1500"}
    assert [subs[k] for k in ("pm25_green_max", "pm25_yellow_max", "pm25_orange_max",
                              "pm25_red_max", "pm25_purple_max")] == ["9.0", "35.4", "55.4", "125.4", "225.4"]
    assert subs["sen6x_has_co2"] == "true"
    for f in ("light-worst.yaml", "light-split.yaml"):
        text = (PKG / f).read_text(encoding="utf-8")
        for k in ("co2_yellow", "co2_orange", "co2_red", "pm25_green_max", "pm25_purple_max"):
            assert "${%s}" % k in text, (f, k)
    assert "${sen6x_has_co2}" in (PKG / "light-worst.yaml").read_text(encoding="utf-8")


def test_short_press_clears_night_mode():
    text = (PKG / "button.yaml").read_text(encoding="utf-8")
    assert "id(night_mode).turn_off()" in text and "id(status_light).turn_on()" in text


def test_display_passes_placeholder_flags():
    text = (PKG / "display.yaml").read_text(encoding="utf-8")
    assert "has_placeholder" in text and "shown_ph, new_ph" in text


def test_model_bundles_include_base():
    for name in ("model-airq.yaml", "model-mini.yaml"):
        docs = load_merged(PKG / name)
        assert len(docs) >= 4  # bundle + pins + board + sensors
    for name in ("airq-example.yaml", "airq-mini-example.yaml"):
        docs = load_merged(ESPHOME_DIR / name)
        assert any("esp32" in d for d in docs if d)


# ---- Task 4: status light and button ----

def _entities(model, domain):
    out = []
    for doc in load_merged(PKG / model):
        if doc and domain in doc:
            out.extend(doc[domain])
    return out


def switch(entity_id, model="model-airq.yaml"):
    return next(s for s in _entities(model, "switch") if s.get("id") == entity_id)


def light_ids(model):
    return {l.get("id") for l in _entities(model, "light")}


def test_light_state_restores():
    for model in ("model-airq.yaml", "model-mini.yaml"):
        assert switch("status_light", model)["restore_mode"] == "RESTORE_DEFAULT_ON"
        assert switch("night_mode", model)["restore_mode"] == "RESTORE_DEFAULT_OFF"


def test_mini_has_two_halves():
    assert {"co2_light", "pm_light"} <= light_ids("model-mini.yaml")


def test_airq_single_light():
    assert "co2_light" not in light_ids("model-airq.yaml")
    assert "worst_light" in light_ids("model-airq.yaml")


def test_lights_are_internal():
    for model in ("model-airq.yaml", "model-mini.yaml"):
        assert all(l.get("internal") is True for l in _entities(model, "light"))


def test_frc_script_and_ids():
    docs = load_merged(PKG / "model-airq.yaml")
    assert any(s.get("id") == "co2_frc" and s.get("mode") == "single"
               for d in docs if d for s in d.get("script", []))
    assert load_yaml(PKG / "board.yaml")["i2c"]["id"] == "i2c_bus"
    sen = next(s for s in load_yaml(PKG / "sensors.yaml")["sensor"] if s["platform"] == "sen6x")
    assert sen["id"] == "sen"


def display(entity_id, model="model-airq.yaml"):
    return next(d for d in _entities(model, "display") if d.get("id") == entity_id)


def test_display_manual_update():
    assert display("epd")["update_interval"] == "never"


def test_display_only_in_airq():
    assert any("display" in d for d in load_merged(PKG / "model-airq.yaml") if d)
    assert not any("display" in d for d in load_merged(PKG / "model-mini.yaml") if d)


def test_display_model_and_refresh_cadence():
    d = display("epd")
    assert d["platform"] == "epaper_spi"
    assert d["model"] == "${epd_model}"
    assert d["full_update_every"] == 6
    assert d["rotation"] == "${epd_rotation}"
    board = load_yaml(PKG / "board.yaml")
    # The v3 main board carries the GoodDisplay GDEY029T94 (hardware/src/main/epd.yaml).
    assert board["substitutions"]["epd_model"] == "goodisplay-gdey029t94-2.9"
    # In the airQ enclosure the panel's tail is on the user's left: 270 reads upright there.
    # (Bench, tail on the right: 90, verified on the first unit 2026-12-15.)
    assert board["substitutions"]["epd_rotation"] == "270"


def test_display_globals():
    ids = {g["id"] for g in _entities("model-airq.yaml", "globals")}
    assert {"epd_last_ms", "epd_ever", "epd_partials", "epd_shown_co2", "epd_shown_pm"} <= ids


def test_hcho_package():
    """Formaldehyde comes from a SEN69C fitted instead of the SEN66 (owner decision 2026-11-29),
    not from a separate SFA40 breakout: the package sets the type and adds the output together."""
    pkg = load_yaml(PKG / "hcho.yaml")
    assert pkg["substitutions"] == {"sen6x_model": "SEN69C"}
    (ext,) = pkg["sensor"]
    assert ext["id"] == "sen"  # `!extend sen` loads as the raw id
    assert set(ext) == {"id", "formaldehyde"}
    hcho = ext["formaldehyde"]
    assert hcho["id"] == "hcho" and hcho["name"] == "Formaldehyde"
    assert hcho["filters"][-1] == {"timeout": "120s"}
    # formaldehyde is only ever enabled through this package, never by default
    sen = next(s for s in load_yaml(PKG / "sensors.yaml")["sensor"] if s["platform"] == "sen6x")
    assert "formaldehyde" not in sen
    assert load_yaml(PKG / "board.yaml")["substitutions"]["sen6x_model"] == "SEN66"
    # both examples offer it as a commented-out line, after the model package
    for name in ("airq-example.yaml", "airq-mini-example.yaml"):
        lines = (ESPHOME_DIR / name).read_text(encoding="utf-8").splitlines()
        hits = [i for i, l in enumerate(lines) if "hcho.yaml" in l]
        assert hits, name
        model = next(i for i, l in enumerate(lines) if "model: !include" in l)
        for i in hits:
            assert lines[i].lstrip().startswith("#"), lines[i]
            assert i > model, name


def test_no_sfa40():
    """The SFA40 option is dropped: no sensor, address or package mentions it."""
    for f in list(PKG.glob("*.yaml")) + list(ESPHOME_DIR.glob("*.yaml")):
        assert "sfa40" not in f.read_text(encoding="utf-8").lower(), f.name
    iface = yaml.safe_load(IFACE_PATH.read_text(encoding="utf-8"))
    assert "sfa40" not in iface["i2c_addresses"]


def test_frc_gated_on_time_since_sensor_start():
    # measured from the SEN6x's last start (boot or the previous FRC's restart), so a
    # second FRC can never restart a SEN69C inside its 24 s CO2 conditioning window
    text = (PKG / "button.yaml").read_text(encoding="utf-8")
    assert "airq::frc_allowed(millis() - id(sen_started_ms))" in text
    assert re.search(r"id\(sen\)\.start_measurement\(\);\s*id\(sen_started_ms\) = millis\(\);", text)
    sensors = load_yaml(PKG / "sensors.yaml")
    assert any(g["id"] == "sen_started_ms" for g in sensors["globals"])
    assert "id(sen_started_ms) = millis();" in sensors["esphome"]["on_boot"][0]["then"][0]["lambda"]


def test_asc_reboot_waits_out_co2_conditioning(sensors):
    sw = next(x for x in sensors["switch"] if x["id"] == "co2_asc_sw")
    for key in ("on_turn_on", "on_turn_off"):
        steps = sw[key][0]["if"]["then"]
        i_wait = next(i for i, st in enumerate(steps) if "wait_until" in st)
        i_boot = next(i for i, st in enumerate(steps) if "safe_reboot" in str(st))
        assert i_wait < i_boot, key
        assert "airq::sen6x_restart_ok(millis() - id(sen_started_ms))" in str(steps[i_wait])
