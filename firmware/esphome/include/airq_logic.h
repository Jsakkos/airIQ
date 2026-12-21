// airq_logic.h - dependency-free decision logic for the airQ v3 firmware.
// Standard library only, so it is unit-tested on the host (firmware/tests)
// and #included from ESPHome lambdas.
#pragma once

#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <string>

namespace airq {

enum class Band : uint8_t { Unknown, Green, Yellow, Orange, Red, Purple, Maroon };

struct Rgb {
  float r, g, b;
};

// Band thresholds (spec 6.5). The defaults are the spec values; the firmware
// passes the user-overridable substitutions (co2_yellow, ..., pm25_purple_max).
// CO2 (ppm): Green below `yellow`, Yellow below `orange`, Orange below `red`, else Red.
struct Co2Bands {
  float yellow = 800.0f, orange = 1000.0f, red = 1500.0f;
};

// PM2.5 (ug/m3): each *_max is the inclusive upper edge of that band; above purple_max is Maroon.
struct Pm25Bands {
  float green_max = 9.0f, yellow_max = 35.4f, orange_max = 55.4f, red_max = 125.4f, purple_max = 225.4f;
};

// CO2 bands (ppm). NaN or negative -> Unknown.
inline Band co2_band(float ppm, Co2Bands b = {}) {
  if (std::isnan(ppm) || ppm < 0.0f) return Band::Unknown;
  if (ppm < b.yellow) return Band::Green;
  if (ppm < b.orange) return Band::Yellow;
  if (ppm < b.red) return Band::Orange;
  return Band::Red;
}

// PM2.5 bands (ug/m3). NaN or negative -> Unknown.
inline Band pm25_band(float ugm3, Pm25Bands b = {}) {
  if (std::isnan(ugm3) || ugm3 < 0.0f) return Band::Unknown;
  if (ugm3 <= b.green_max) return Band::Green;
  if (ugm3 <= b.yellow_max) return Band::Yellow;
  if (ugm3 <= b.orange_max) return Band::Orange;
  if (ugm3 <= b.red_max) return Band::Red;
  if (ugm3 <= b.purple_max) return Band::Purple;
  return Band::Maroon;
}

namespace detail {
// Keep prev if it lies between lo and hi (enum order), else use the raw band.
inline Band apply_hyst(Band raw, Band lo, Band hi, Band prev) {
  if (prev == Band::Unknown) return raw;
  if (lo > hi) {
    Band t = lo;
    lo = hi;
    hi = t;
  }
  if (prev >= lo && prev <= hi) return prev;
  return raw;
}
}  // namespace detail

inline Band co2_band_hyst(float ppm, Band prev, Co2Bands b = {}) {
  if (std::isnan(ppm) || ppm < 0.0f) return Band::Unknown;
  const float margin = 25.0f;
  return detail::apply_hyst(co2_band(ppm, b), co2_band(ppm - margin, b), co2_band(ppm + margin, b), prev);
}

inline Band pm25_band_hyst(float ugm3, Band prev, Pm25Bands b = {}) {
  if (std::isnan(ugm3) || ugm3 < 0.0f) return Band::Unknown;
  const float margin = 0.5f;
  return detail::apply_hyst(pm25_band(ugm3, b), pm25_band(ugm3 - margin, b), pm25_band(ugm3 + margin, b), prev);
}

// Worst of two bands; a known band always beats Unknown.
inline Band worse(Band a, Band b) {
  if (a == Band::Unknown) return b;
  if (b == Band::Unknown) return a;
  return a > b ? a : b;
}

// Band for the single airQ light. Like worse(), but never claims Green while
// the other reading is missing (a known Yellow-or-worse is still truthful).
inline Band glance_band(Band co2, Band pm) {
  if (co2 == Band::Unknown && pm == Band::Unknown) return Band::Unknown;
  if ((co2 == Band::Unknown || pm == Band::Unknown) && worse(co2, pm) == Band::Green) return Band::Unknown;
  return worse(co2, pm);
}

inline Rgb band_color(Band b) {
  switch (b) {
    case Band::Green: return {0.0f, 1.0f, 0.0f};
    case Band::Yellow: return {1.0f, 0.93f, 0.0f};
    case Band::Orange: return {1.0f, 0.4f, 0.0f};
    case Band::Red: return {1.0f, 0.0f, 0.0f};
    case Band::Purple: return {0.85f, 0.0f, 1.0f};
    case Band::Maroon: return {1.0f, 0.0f, 0.22f};
    case Band::Unknown:
    default: return {0.0f, 0.0f, 0.0f};
  }
}

// Brightness in [0, cap]: <=1 lux -> 0.05*cap, >=300 lux -> cap, log-linear
// between; NaN -> 0.5*cap.
inline float light_brightness(float lux, float cap) {
  if (std::isnan(lux)) return cap * 0.5f;
  if (lux <= 1.0f) return cap * 0.05f;
  if (lux >= 300.0f) return cap;
  const float t = std::log10(lux) / std::log10(300.0f);
  return cap * (0.05f + 0.95f * t);
}

enum class Press : uint8_t { None, ToggleLight, ForceCo2Calibration, SafeModeReboot };

// <50 ms ignored; <1 s toggle; 1-5 s ignored; 5-15 s CO2 calibration; >=15 s safe mode.
inline Press classify_press(uint32_t held_ms) {
  if (held_ms < 50) return Press::None;
  if (held_ms < 1000) return Press::ToggleLight;
  if (held_ms < 5000) return Press::None;
  if (held_ms < 15000) return Press::ForceCo2Calibration;
  return Press::SafeModeReboot;
}

// Sensirion CRC-8 (poly 0x31, init 0xFF) over len bytes of a 16-bit word stream.
inline uint8_t sensirion_crc8(const uint8_t* data, size_t len) {
  uint8_t crc = 0xFF;
  for (size_t i = 0; i < len; i++) {
    crc ^= data[i];
    for (int b = 0; b < 8; b++) crc = (crc & 0x80) ? (uint8_t) ((crc << 1) ^ 0x31) : (uint8_t) (crc << 1);
  }
  return crc;
}

// SEN66 "perform forced CO2 recalibration" (command 0x6707): command word plus
// the target ppm as a CRC-protected word. Source: Sensirion/embedded-i2c-sen66,
// sen66_i2c.h (SEN66_PERFORM_FORCED_CO2_RECALIBRATION_CMD_ID = 0x6707) and
// sen66_i2c.c (write cmd + target, wait 500 ms, read one word + CRC).
inline std::array<uint8_t, 5> sen6x_frc_command(uint16_t target_ppm) {
  const uint8_t hi = (uint8_t) (target_ppm >> 8), lo = (uint8_t) (target_ppm & 0xFF);
  const uint8_t w[2] = {hi, lo};
  return {0x67, 0x07, hi, lo, sensirion_crc8(w, 2)};
}

// Parse the 3-byte FRC response (word + CRC). False on CRC mismatch or 0xFFFF
// (calibration failed); else correction = word - 0x8000 (ppm).
inline bool sen6x_frc_correction(const uint8_t resp[3], int* correction_ppm) {
  if (sensirion_crc8(resp, 2) != resp[2]) return false;
  const uint16_t word = (uint16_t) ((resp[0] << 8) | resp[1]);
  if (word == 0xFFFF) return false;
  *correction_ppm = (int) word - 0x8000;
  return true;
}

// "--" for anything that is not a finite, non-negative reading (NaN, +-inf, negative).
inline std::string co2_text(float ppm) {
  if (!std::isfinite(ppm) || ppm < 0.0f) return "--";
  return std::to_string(std::lround(ppm));
}

inline std::string pm25_text(float ugm3) {
  if (!std::isfinite(ugm3) || ugm3 < 0.0f) return "--";
  return std::to_string(std::lround(ugm3));
}

enum class Refresh : uint8_t { None, Partial, Full };

// True if the display text still shows a "--" placeholder.
inline bool has_placeholder(const std::string& s) { return s.find("--") != std::string::npos; }

// Refresh only if text changed and >=180000 ms since last refresh; every 6th
// refresh is full. The first paint is always Full. uint32 subtraction handles
// millis() wrap-around.
// Exception (R26): the first paint happens while the sensors are still starting
// and shows "--". When the shown text has a placeholder and the new text has
// none, the 180 s floor is skipped so real numbers appear promptly.
inline Refresh decide_refresh(uint32_t now_ms, uint32_t last_ms, bool ever_refreshed, bool changed,
                              uint8_t partials_since_full, bool shown_has_placeholder = false,
                              bool new_has_placeholder = false) {
  if (!ever_refreshed) return Refresh::Full;
  if (!changed) return Refresh::None;
  const uint32_t elapsed = now_ms - last_ms;
  const bool bypass = shown_has_placeholder && !new_has_placeholder;
  if (elapsed < 180000u && !bypass) return Refresh::None;
  return partials_since_full >= 5 ? Refresh::Full : Refresh::Partial;
}

// Forced CO2 recalibration is only valid after the sensor has been measuring for
// at least 3 minutes (SCD4x-class requirement, R19). The argument is the time since
// the SEN6x last started measuring (boot, or the restart at the end of the previous FRC),
// so unsigned wrap-around of millis() is harmless.
constexpr uint32_t kFrcMinMeasuringMs = 180000u;
inline bool frc_allowed(uint32_t measuring_ms) { return measuring_ms >= kFrcMinMeasuringMs; }

// SEN63C/SEN69C condition their CO2 sensor for 24 s after every start and must not be
// restarted in that window (SEN6x datasheet 4.8.1; esphome sen6x CO2_CONDITIONING_DELAY).
// esphome's start_measurement() just logs "Device busy" and returns if called too early, so
// the sensor would stay stopped. Keep every restart (FRC) and reboot past this window.
constexpr uint32_t kSen6xCo2ConditioningMs = 24000u;
static_assert(kFrcMinMeasuringMs > kSen6xCo2ConditioningMs,
              "FRC's stop/start must never fall inside the SEN69C CO2 conditioning window");
// The firmware's start timestamp is taken a little before the sensor actually starts
// (setup steps, FRC retry), hence the margin.
constexpr uint32_t kSen6xRestartMarginMs = 2000u;
inline bool sen6x_restart_ok(uint32_t since_start_ms) {
  return since_start_ms >= kSen6xCo2ConditioningMs + kSen6xRestartMarginMs;
}

// ---- Temperature offset calibration ----
// Saturation vapour pressure (hPa), Magnus formula over water (Sensirion's
// constants, valid -45..60 C).
inline float sat_vapour_hpa(float t_c) { return 6.112f * std::exp(17.62f * t_c / (243.12f + t_c)); }

// Relative humidity at the offset-corrected temperature. The sensor measured
// rh_pct at t_c; the air's water content (vapour pressure) is the same, only the
// temperature is wrong, so RH scales by the ratio of saturation pressures.
// A sensor reading warm (negative offset) therefore gets a higher RH.
// NaN in -> NaN out; result clamped to 0..100 %.
inline float rh_at_offset(float rh_pct, float t_c, float offset_c) {
  if (std::isnan(rh_pct) || std::isnan(t_c) || std::isnan(offset_c)) return NAN;
  const float rh = rh_pct * sat_vapour_hpa(t_c) / sat_vapour_hpa(t_c + offset_c);
  return rh < 0.0f ? 0.0f : (rh > 100.0f ? 100.0f : rh);
}

}  // namespace airq
