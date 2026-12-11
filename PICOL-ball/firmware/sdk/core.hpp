// Native motion types and arithmetic. Parent: Pico processing plan. Next: parity tests.
#pragma once
#include "settings.hpp"
#include <algorithm>
#include <cmath>
#include <cstdint>
namespace C = settings;
constexpr float PI = 3.14159265358979323846f;
inline float clamp(float x, float low, float high) {
    return std::max(low, std::min(high, x));
}
struct Vec {
    float x = 0, y = 0, z = 0;
    Vec operator+(Vec b) const {
        return {x + b.x, y + b.y, z + b.z};
    }
    Vec operator-(Vec b) const {
        return {x - b.x, y - b.y, z - b.z};
    }
    Vec operator*(float b) const {
        return {x * b, y * b, z * b};
    }
    float dot(Vec b) const {
        return x * b.x + y * b.y + z * b.z;
    }
    Vec cross(Vec b) const {
        return {y * b.z - z * b.y, z * b.x - x * b.z, x * b.y - y * b.x};
    }
    float norm() const {
        return std::sqrt(dot(*this));
    }
    Vec unit() const {
        float n = norm();
        return n > 1e-12f ? *this * (1 / n) : *this;
    }
};
struct Quat {
    float w = 1, x = 0, y = 0, z = 0;
    Quat unit() const {
        float n = std::sqrt(w * w + x * x + y * y + z * z);
        return {w / n, x / n, y / n, z / n};
    }
    Vec rotate(Vec v) const {
        return {
            (1 - 2 * (y * y + z * z)) * v.x + 2 * (x * y - w * z) * v.y + 2 * (x * z + w * y) * v.z,
            2 * (x * y + w * z) * v.x + (1 - 2 * (x * x + z * z)) * v.y + 2 * (y * z - w * x) * v.z,
            2 * (x * z - w * y) * v.x + 2 * (y * z + w * x) * v.y +
                (1 - 2 * (x * x + y * y)) * v.z};
    }
    Quat inverse() const {
        return {w, -x, -y, -z};
    }
};
struct Pose {
    Vec face{0, 1, 0}, head{0, 0, 1};
};
// One detected swing. label: 0 forehand, 1 backhand, 2 smash (downward), 3 dink (lift),
// taken from the direction at the peak. time is the peak; accel is peak dynamic acceleration (g).
struct Swing {
    bool valid = false;
    int label = 0;
    float peak = 0, time = 0, decision = 0, power = 0, accel = 0;
};
int swing_label(float yaw, float pitch);
float swing_power(float peak_dps, float accel_g);
struct SwingTrack {
    bool active = false;
    float start = 0, peak = 0, peak_time = 0, accel = 0, yaw = 0, pitch = 0;
};
struct Row {
    float time = 0;
    Vec gyro, accel;
    float sweep_rate = 0;
};
struct Motion {
    float feature_points[20][6]{}, scores[8]{};
    float feature_peak = 0, feature_duration = 0;
    int next_template = 0;
    bool inference_active = false;
    bool has_stroke_motion = false;
    Swing candidate;
    Swing recognize_step();
    Quat q, reference;
    Vec face_axis{0, 0, -1};
    Vec bias, right{1, 0, 0}, forward{0, 1, 0}, up{0, 0, 1};
    Pose pose;
    bool calibrated = false, calibrating = true, centered = false;
    float gravity = 1, rate = 0, last = -1, cal_start = -1;
    int cal_count = 0;
    float mean[6]{}, m2[6]{};
    Row lead[16]{}, active[64]{};
    int lead_count = 0, active_count = 0;
    float quiet = -1, started = 0, blocked = -1;
    bool armed = false;
    int last_label = -1;
    float last_distance = 0, last_margin = 0;
    uint32_t recognized = 0, rejected = 0;
    // Timing-and-force swing detector; hits never wait for the template classifier.
    SwingTrack track;
    float swing_refractory = -1, accel_recent[C::SWING_ACCEL_LEAD_SAMPLES]{};
    int accel_index = 0;
    Swing detect(float now, Vec accel, Vec gyro);
    void reset_segment();
    void calibrate();
    bool recenter(bool edge_on);
    void sample(float now, Vec accel, Vec gyro);
    Swing segment(float now, Vec accel, Vec gyro);
};
Quat tilt(Vec accel);
