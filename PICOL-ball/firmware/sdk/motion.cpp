// Calibration, fusion, causal segmentation and DTW inference on Pico.
// Parent: Pico processing plan. Status: native port; next: device parity.
#include "core.hpp"
#include "profile.hpp"
#include <cstring>
#include <limits>

Quat tilt(Vec a) {
    float roll = std::atan2(a.y, a.z), pitch = std::atan2(-a.x, std::sqrt(a.y * a.y + a.z * a.z));
    float cr = std::cos(roll / 2), sr = std::sin(roll / 2), cp = std::cos(pitch / 2),
          sp = std::sin(pitch / 2);
    return {cr * cp, sr * cp, cr * sp, -sr * sp};
}
void Motion::reset_segment() {
    inference_active = false;
    lead_count = active_count = 0;
    quiet = -1;
    armed = false;
    blocked = -1;
}
void Motion::calibrate() {
    calibrating = true;
    centered = false;
    cal_count = 0;
    cal_start = -1;
    std::fill(mean, mean + 6, 0);
    std::fill(m2, m2 + 6, 0);
    reset_segment();
}
bool Motion::recenter() {
    reset_segment();
    centered = false;
    if (!calibrated || calibrating)
        return false;
    Vec head = q.rotate({-1, 0, 0}).unit();
    if (head.z < C::RECENTER_MIN_UP)
        return false;
    forward = q.rotate({0, 0, -1}).unit();
    right = forward.cross(head).unit();
    up = right.cross(forward).unit();
    reference = q;
    centered = true;
    return true;
}
void Motion::sample(float now, Vec accel, Vec gyro) {
    float dt = last < 0 ? -1 : now - last;
    last = now;
    Vec rates = gyro - bias;
    if (calibrating) {
        float magnitude = accel.norm();
        if (magnitude < 0.75f || magnitude > 1.25f || rates.norm() > 10)
            calibrate();
        else {
            if (cal_start < 0)
                cal_start = now;
            float values[] = {gyro.x, gyro.y, gyro.z, accel.x, accel.y, accel.z};
            ++cal_count;
            for (int i = 0; i < 6; ++i) {
                float delta = values[i] - mean[i];
                mean[i] += delta / cal_count;
                m2[i] += delta * (values[i] - mean[i]);
            }
            if (now - cal_start >= 2) {
                float vg = std::max({m2[0], m2[1], m2[2]}) / cal_count;
                float va = std::max({m2[3], m2[4], m2[5]}) / cal_count;
                if (cal_count < 80 || vg > 0.36f || va > 0.003f)
                    calibrate();
                else {
                    bias = {mean[0], mean[1], mean[2]};
                    Vec average{mean[3], mean[4], mean[5]};
                    gravity = average.norm();
                    q = tilt(average);
                    calibrated = true;
                    calibrating = false;
                    centered = false;
                    reset_segment();
                }
            }
        }
    }
    if (dt <= 0 || dt > C::MAX_GAP_S) {
        q = tilt(accel);
        centered = false;
        reset_segment();
    } else {
        rates = gyro - bias;
        rate = rates.norm();
        Vec radians = rates * (PI / 180);
        float magnitude = accel.norm();
        if (rate < C::FUSION_GATE_DPS && std::fabs(magnitude / gravity - 1) < C::FUSION_GATE_G &&
            magnitude > 1e-6f) {
            Vec predicted{2 * (q.x * q.z - q.w * q.y), 2 * (q.y * q.z + q.w * q.x),
                          1 - 2 * (q.x * q.x + q.y * q.y)};
            radians = radians + (accel * (1 / magnitude)).cross(predicted) * C::FUSION_KP;
        }
        float x = radians.x, y = radians.y, z = radians.z;
        q = Quat{q.w + .5f * dt * (-q.x * x - q.y * y - q.z * z),
                 q.x + .5f * dt * (q.w * x + q.y * z - q.z * y),
                 q.y + .5f * dt * (q.w * y + q.z * x - q.x * z),
                 q.z + .5f * dt * (q.w * z + q.x * y - q.y * x)}
                .unit();
    }
    Vec face = q.rotate({0, 0, -1}), head = q.rotate({-1, 0, 0});
    pose = {{face.dot(right), face.dot(forward), face.dot(up)},
            {head.dot(right), head.dot(forward), head.dot(up)}};
}

static float distance(const float points[20][6], float peak, float duration, const Template &t) {
    float previous[21], current[21];
    std::fill(previous, previous + 21, INFINITY);
    previous[0] = 0;
    for (int i = 1; i <= 20; ++i) {
        std::fill(current, current + 21, INFINITY);
        for (int j = std::max(1, i - C::MOTION_WARP_BAND);
             j <= std::min(20, i + C::MOTION_WARP_BAND); ++j) {
            float cost = 0;
            for (int k = 0; k < 6; ++k) {
                float d = points[i - 1][k] - t.points[j - 1][k];
                cost += d * d;
            }
            current[j] =
                std::sqrt(cost / 6) + std::min({previous[j], current[j - 1], previous[j - 1]});
        }
        std::copy(current, current + 21, previous);
    }
    return previous[20] / 20 + C::MOTION_AMPLITUDE_WEIGHT * std::fabs(std::log(peak / t.peak)) +
           C::MOTION_DURATION_WEIGHT * std::fabs(std::log(duration / t.duration));
}
Swing Motion::segment(float now, Vec accel, Vec gyro) {
    Row row{now * 1000, reference.inverse().rotate(q.rotate(gyro - bias)),
            reference.inverse().rotate(q.rotate(accel))};
    float t = row.time, magnitude = row.gyro.norm();
    while (lead_count && t - lead[0].time > C::MOTION_LEAD_MS) {
        std::move(lead + 1, lead + lead_count, lead);
        --lead_count;
    }
    if (lead_count == 16) {
        reset_segment();
        return {};
    }
    lead[lead_count++] = row;
    if (magnitude < C::GESTURE_IDLE_DPS) {
        if (quiet < 0)
            quiet = t;
        if (t - quiet >= C::GESTURE_QUIET_MS && t >= blocked)
            armed = true;
    } else
        quiet = -1;
    if (!active_count) {
        if (armed && magnitude >= C::GESTURE_START_DPS) {
            std::copy(lead, lead + lead_count, active);
            active_count = lead_count;
            started = t;
            armed = false;
        }
        return {};
    }
    if (active_count == 64) {
        reset_segment();
        return {};
    }
    active[active_count++] = row;
    float peak = 0, peak_time = 0;
    int strong = 0;
    for (int i = 0; i < active_count; ++i) {
        float value = active[i].gyro.norm();
        if (value > peak) {
            peak = value;
            peak_time = active[i].time;
        }
        strong += value >= C::GESTURE_START_DPS;
    }
    if (t - started < C::GESTURE_MIN_S * 1000 ||
        (t - started < C::MOTION_WINDOW_MS && magnitude > peak * C::GESTURE_DROP))
        return {};
    int count = active_count;
    active_count = 0;
    blocked = t + C::GESTURE_COOLDOWN_MS;
    armed = false;
    if (strong < 3) {
        blocked = t;
        armed = true;
        lead_count = 1;
        lead[0] = row;
        return {};
    }
    if (inference_active)
        return {};
    float normalized[64][6], duration = active[count - 1].time - active[0].time;
    for (int i = 0; i < count; ++i) {
        Vec g = active[i].gyro * (1 / std::max(peak, C::GESTURE_START_DPS));
        Vec a = (active[i].accel - active[0].accel) * C::MOTION_ACCEL_WEIGHT;
        float values[] = {g.x, g.y, g.z, a.x, a.y, a.z};
        std::copy(values, values + 6, normalized[i]);
    }
    int index = 0;
    for (int i = 0; i < 20; ++i) {
        float at = active[0].time + duration * i / 19;
        while (index < count - 2 && active[index + 1].time < at)
            ++index;
        float fraction = (at - active[index].time) /
                         std::max(1e-6f, active[index + 1].time - active[index].time);
        for (int k = 0; k < 6; ++k)
            feature_points[i][k] =
                normalized[index][k] + fraction * (normalized[index + 1][k] - normalized[index][k]);
    }
    std::fill(scores, scores + 8, INFINITY);
    feature_peak = peak;
    feature_duration = duration;
    candidate = {true, 0, peak, peak_time / 1000, now, 0};
    next_template = 0;
    inference_active = true;
    return {};
}

Swing Motion::recognize_step() {
    if (!inference_active)
        return {};
    const Template &entry = TEMPLATES[next_template++];
    scores[entry.label] = std::min(scores[entry.label],
                                   distance(feature_points, feature_peak, feature_duration, entry));
    if (next_template < TEMPLATE_COUNT)
        return {};
    inference_active = false;
    int best = 0;
    for (int i = 1; i < 8; ++i)
        if (scores[i] < scores[best])
            best = i;
    float runner = INFINITY;
    for (int i = 0; i < 8; ++i)
        if (i != best)
            runner = std::min(runner, scores[i]);
    last_distance = scores[best];
    last_margin = runner - scores[best];
    bool accepted = best < 4 && scores[best] <= LIMITS[best] && last_margin >= C::MOTION_MARGIN;
    last_label = accepted ? best : -1;
    if (!accepted) {
        ++rejected;
        return {};
    }
    ++recognized;
    float power = std::pow(
        clamp((feature_peak - C::POWER_MIN_DPS) / (C::POWER_MAX_DPS - C::POWER_MIN_DPS), 0, 1),
        C::POWER_EXPONENT);
    candidate.label = best;
    candidate.power = power;
    return candidate;
}
