// Native deadline-driven acquisition, processing, simulation and USB transport.
// Parent: Pico processing plan. Status: candidate; next: sustained hardware tests.
#include "core.hpp"
#include "game.hpp"
#include "hardware/i2c.h"
#include "pico/bootrom.h"
#include "pico/stdlib.h"
#include "pico/unique_id.h"
#include "pico/rand.h"
#include "profile.hpp"
#include "tusb.h"
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <cstring>

// Hardware settings mirror firmware/main.py, exported by build_sdk.py.
#include "hardware_settings.hpp"
static Motion motion;
static bool controller = false;
static uint64_t peer_seen = 0;
static Pose peer_pose;
static Swing peer_swing, latest_swing;
static uint32_t event_id = 0;
static bool peer_ready(uint64_t now) {
    return peer_seen && now - peer_seen < C::DEVICE_HEARTBEAT_S * 1e6f;
}
static Game game;
// `linked`: this Pico hosts a match with a relayed controller (COM6). The `mode` command picks 2v2
// (needs the link; otherwise the link plays paddle against paddle) and one or two balls.
static bool linked = false, team_mode = false;
static int ball_count = 1;
// Live matches must not replay the fixed seed used by synthetic parity tests.
static void reset_game() {
    game = Game{};
    do {
        game.rng = get_rand_32();
    } while (game.rng == 0);
    game.versus = linked && !team_mode;
    game.set_mode(linked && team_mode, ball_count);
}
static char session[40];
static int64_t last_command = -1;
static uint32_t state_sequence = 0, sample_sequence = 0, missed = 0, i2c_errors = 0,
                game_overruns = 0;
static uint32_t sample_max = 0, recognition_max = 0, game_max = 0, encode_max = 0, loop_max = 0;
static uint64_t heartbeat = 0, last_sample = 0;
static bool sensor_ok = false, raw_mode = false, benchmark = false;
static Vec last_accel, last_gyro;
static float temperature = 25;
static Swing queued;
static bool ready(uint64_t now) {
    return sensor_ok && motion.calibrated && !motion.calibrating && motion.centered && heartbeat &&
           now - heartbeat < static_cast<uint64_t>(C::DEVICE_HEARTBEAT_S * 1e6f) && last_sample &&
           now - last_sample < static_cast<uint64_t>(C::MAX_GAP_S * 1e6f);
}
static void invalidate() {
    motion.centered = false;
    motion.reset_segment();
    queued = {};
    game.cancel();
}
static bool read_register(uint8_t reg, uint8_t *buffer, size_t count) {
    return i2c_write_timeout_us(i2c0, 0x68, &reg, 1, true, 1000) == 1 &&
           i2c_read_timeout_us(i2c0, 0x68, buffer, count, false, 1000) == static_cast<int>(count);
}
static bool write_register(uint8_t reg, uint8_t value) {
    uint8_t buffer[] = {reg, value};
    return i2c_write_timeout_us(i2c0, 0x68, buffer, 2, false, 1000) == 2;
}
static bool configure_sensor() {
    uint8_t who;
    if (!read_register(0x75, &who, 1) || who != 0x68)
        return false;
    if (!write_register(0x6b, 1))
        return false;
    sleep_ms(100);
    return write_register(0x1a, HW_DLPF_CFG) && write_register(0x19, 1000 / HW_SAMPLE_HZ - 1) &&
           write_register(0x1c, 0x18) && write_register(0x1b, 0x18) && write_register(0x38, 1);
}
static int16_t signed_word(const uint8_t *bytes) {
    return static_cast<int16_t>((bytes[0] << 8) | bytes[1]);
}
static void sample_sensor(uint64_t now) {
    uint8_t flag = 0;
    if (!read_register(0x3a, &flag, 1)) {
        ++i2c_errors;
        sensor_ok = false;
        invalidate();
        return;
    }
    if (!(flag & 1))
        return;
    uint64_t began = time_us_64();
    uint8_t raw[14];
    if (!read_register(0x3b, raw, sizeof(raw))) {
        ++i2c_errors;
        sensor_ok = false;
        invalidate();
        return;
    }
    bool zero = true;
    for (uint8_t byte : raw)
        zero = zero && byte == 0;
    if (zero) {
        ++i2c_errors;
        sensor_ok = false;
        invalidate();
        return;
    }
    if (last_sample && now - last_sample > 8000)
        missed += static_cast<uint32_t>((now - last_sample) / 5000 - 1);
    last_sample = now;
    ++sample_sequence;
    last_accel = {signed_word(raw) / HW_ACCEL_LSB_PER_G, signed_word(raw + 2) / HW_ACCEL_LSB_PER_G,
                  signed_word(raw + 4) / HW_ACCEL_LSB_PER_G};
    last_gyro = {signed_word(raw + 8) / HW_GYRO_LSB_PER_DPS,
                 signed_word(raw + 10) / HW_GYRO_LSB_PER_DPS,
                 signed_word(raw + 12) / HW_GYRO_LSB_PER_DPS};
    temperature = signed_word(raw + 6) / 340.0f + 36.53f;
    motion.sample(now / 1e6f, last_accel, last_gyro);
    sample_max = std::max(sample_max, static_cast<uint32_t>(time_us_64() - began));
    if (ready(now) && !raw_mode) {
        began = time_us_64();
        // Template segmentation only labels the style; the detector event is the hit.
        motion.segment(now / 1e6f, last_accel, last_gyro);
        Swing swing = motion.detect(now / 1e6f, last_accel, last_gyro);
        if (swing.valid) {
            queued = swing;
            latest_swing = swing;
            ++event_id;
        }
        recognition_max = std::max(recognition_max, static_cast<uint32_t>(time_us_64() - began));
    }
}

struct Json {
    char data[4096]{};
    size_t used = 0;
    bool valid = true;
    void add(const char *format, ...) {
        if (!valid)
            return;
        va_list args;
        va_start(args, format);
        int size = vsnprintf(data + used, sizeof(data) - used, format, args);
        va_end(args);
        if (size < 0 || static_cast<size_t>(size) >= sizeof(data) - used) {
            valid = false;
            return;
        }
        used += size;
    }
    void vec(Vec v) {
        add("[%.6f,%.6f,%.6f]", v.x, v.y, v.z);
    }
    void pose(Pose p) {
        add("[");
        vec(p.face);
        add(",");
        vec(p.head);
        add("]");
    }
    void side(Side s) {
        if (s == NONE)
            add("null");
        else
            add("\"%s\"", side_name(s));
    }
};
static Json output;
static size_t written = 0;
static const char *boolean(bool value) {
    return value ? "true" : "false";
}
// Optional `extra` (plan M1-P2-doubles-two-balls): the mode, the second ball, P2's paddle and CPU B.
// The `match` list keeps ball 1, P1 and CPU A, so older desktops still show a solo view.
// Between updates the game rests on ball 1 / seat 0 / CPU 0; the spares hold the others.
// `serve`: which balls wait for their serve.
static void extra(const Game &g) {
    const Flight &f = g.spare;
    const Seat &s = g.other_seat;
    output.add(",\"extra\":{\"mode\":\"%s\",\"balls\":%d,\"seat\":[%d,%d],\"cpu\":[%d,%d],"
               "\"done\":[%s,%s],\"ball2\":",
               g.team ? "team" : g.versus ? "versus" : "solo", g.balls, g.ball_seat,
               f.ball_seat, g.ball_cpu, f.ball_cpu, boolean(g.done), boolean(f.done));
    if (g.balls == 2 && f.has_ball) {
        output.add("{\"pos\":");
        output.vec(f.ball.pos);
        output.add(",\"vel\":");
        output.vec(f.ball.vel);
        output.add("}");
    } else
        output.add("null");
    output.add(",\"contact2\":");
    if (g.balls == 2 && f.contact.valid) {
        output.add("[%.6f,", f.contact.time);
        output.vec(f.contact.pos);
        output.add("]");
    } else
        output.add("null");
    output.add(",\"receiver2\":");
    output.side(g.balls == 2 ? f.receiver : NONE);
    output.add(",\"bounced2\":%d,\"scale2\":%.6f,\"paddle2\":", f.bounced, f.flight_scale);
    output.vec(s.paddle);
    output.add(",\"pose2\":");
    output.pose(s.pose);
    output.add(",\"flash2\":%.6f,\"cpu2\":[%.6f,%.6f],\"serve\":[%s,%s]}", s.flash, g.other_cpu.ai.x,
               g.other_cpu.ai.y, boolean(g.waiting), boolean(f.waiting));
}
// The snapshot reads a copy: two-ball versus keeps each ball in its receiver's frame, and the
// desktop expects P1's (plan M1-P2-versus-two-balls).
static Game shown;
static void snapshot(uint64_t now) {
    uint64_t began = time_us_64();
    shown = game;
    if (shown.versus2())
        shown.to_p1_frame();
    const Game &g = shown;
    output.used = 0;
    output.valid = true;
    written = 0;
    const char *status = !sensor_ok           ? "IMU disconnected"
                         : motion.calibrating ? "Calibrating: keep still"
                         : !motion.centered   ? (EDGE_ON_READY
                             ? "Head up, edge toward screen, hitting face to your left, then R"
                             : "Hold head up, face toward screen, then R")
                                              : "Pico owns motion and game";
    output.add("{\"v\":3,\"type\":\"state\",\"engine\":\"sdk\",\"session\":\"%s\",\"seq\":%lu,"
               "\"ack\":%lld,\"now\":%.6f,",
               session, static_cast<unsigned long>(++state_sequence),
               static_cast<long long>(last_command), now / 1e6);
    output.add("\"config\":\"%s\",\"profile\":\"%s\",\"ready\":%s,\"pose\":", CONFIG_ID, PROFILE_ID,
               boolean(ready(now)));
    output.pose(motion.pose);
    output.add(",\"duel\":1,\"role\":\"%s\",\"near\":%d,\"event\":[%lu,%d,%.6f,%.6f,%.1f,%.3f]",
               controller ? "controller" : linked ? "host" : "solo", g.near_is_p2 ? 2 : 1,
               static_cast<unsigned long>(event_id), latest_swing.label, latest_swing.time, latest_swing.power,
               latest_swing.peak, latest_swing.accel);
    output.add(",\"rate\":%.3f,\"status\":\"%s\",\"motion\":\"%s\",\"match\":[", motion.rate,
               status, stroke_name(motion.last_label));
    output.add("[%.6f,%.6f],%d,%d,", g.ai.x, g.ai.y, g.best_rally, g.bounced);
    if (g.contact.valid) {
        output.add("[%.6f,", g.contact.time);
        output.vec(g.contact.pos);
        output.add("]");
    } else
        output.add("null");
    output.add(",%.6f,", g.flash);
    output.pose(g.pose);
    if (*g.feedback)
        output.add(",[\"%s\",\"%s\",%.6f]", g.feedback, g.feedback_kind, g.feedback_until);
    else
        output.add(",null");
    output.add(",%.6f,", g.flight_scale);
    if (g.hits)
        output.vec(g.impact);
    else
        output.add("null");
    output.add(",%.6f,", g.last_power);
    if (g.hits)
        output.add("[[%.6f,%.6f],%.6f,%.6f]", g.last_target.x, g.last_target.y,
                   g.last_apex, g.last_speed);
    else
        output.add("null");
    output.add(",");
    output.vec(g.paddle);
    output.add(",%s,%d,", boolean(g.paused), g.rally);
    output.side(g.receiver);
    output.add(",{\"player\":%d,\"ai\":%d},\"%s\",%s,%s,\"%s\",%.6f,%.6f,%.6f,", g.score[0],
               g.score[1], stage_name(g.state), boolean(g.user_paused),
               boolean(g.waiting), side_name(g.server()), g.intensity(),
               g.miss_chance(), g.gravity());
    if (g.has_ball) {
        output.add("{\"pos\":");
        output.vec(g.ball.pos);
        output.add(",\"vel\":");
        output.vec(g.ball.vel);
        output.add(",\"trail\":[]}");
    } else
        output.add("null");
    output.add(",%s]", g.pending.valid ? "true" : "null");
    extra(g);
    output.add(",\"timing\":{\"samples\":%lu,\"missed\":%lu,\"elapsed_ms\":%llu,\"sample_us_"
               "max\":%lu,\"recognition_us_max\":%lu,\"game_us_max\":%lu,\"encode_us_max\":%lu,"
               "\"busy_us_max\":%lu,\"i2c_errors\":%lu,\"game_overruns\":%lu},\"benchmark\":%s}\n",
               static_cast<unsigned long>(sample_sequence),
               static_cast<unsigned long>(missed), static_cast<unsigned long long>(now / 1000),
               static_cast<unsigned long>(sample_max), static_cast<unsigned long>(recognition_max),
               static_cast<unsigned long>(game_max), static_cast<unsigned long>(encode_max),
               static_cast<unsigned long>(loop_max), static_cast<unsigned long>(i2c_errors),
               static_cast<unsigned long>(game_overruns), boolean(benchmark));
    if (!output.valid)
        output.used = 0;
    encode_max = std::max(encode_max, static_cast<uint32_t>(time_us_64() - began));
}

// Commands contain only three scalar fields. Reject malformed framing and oversized values.
static bool string_field(const char *line, const char *key, char *out, size_t capacity) {
    char pattern[32];
    snprintf(pattern, sizeof(pattern), "\"%s\"", key);
    const char *p = strstr(line, pattern);
    if (!p)
        return false;
    p += strlen(pattern);
    while (*p == ' ')
        ++p;
    if (*p++ != ':')
        return false;
    while (*p == ' ')
        ++p;
    if (*p++ != '\"')
        return false;
    size_t length = 0;
    while (*p && *p != '\"') {
        if (length + 1 >= capacity || *p == '\\' || static_cast<unsigned char>(*p) < 32)
            return false;
        out[length++] = *p++;
    }
    if (*p != '\"')
        return false;
    out[length] = 0;
    return true;
}
static void command(const char *line, uint64_t now) {
    char identity[40], action[32];
    if (!string_field(line, "session", identity, sizeof(identity)) || strcmp(identity, session) ||
        !string_field(line, "action", action, sizeof(action)))
        return;
    const char *p = strstr(line, "\"seq\"");
    if (!p)
        return;
    p += 5;
    while (*p == ' ')
        ++p;
    if (*p++ != ':')
        return;
    while (*p == ' ')
        ++p;
    if (*p < '0' || *p > '9')
        return;
    char *end;
    unsigned long sequence = strtoul(p, &end, 10);
    if ((*end != ',' && *end != '}' && *end != ' ') || sequence > 2147483647UL)
        return;
    if (static_cast<int64_t>(sequence) <= last_command) {
        heartbeat = now;
        return;
    }
    if (!strcmp(action, "host") || !strcmp(action, "controller")) {
        controller = !strcmp(action, "controller");
        linked = !controller;
        reset_game();
        peer_seen = 0;
        peer_swing = {};
        queued = {};
        raw_mode = benchmark = false;
        invalidate();
    } else if (!strcmp(action, "hold")) {
        invalidate();
        peer_seen = 0;
        peer_swing = {};
    } else if (!strcmp(action, "mode")) { // data: "<0 solo/versus | 1 team> <1|2 balls>"
        char payload[16];
        int team = 0, count = 1;
        if (!string_field(line, "data", payload, sizeof(payload)) ||
            sscanf(payload, "%d %d", &team, &count) != 2 || team < 0 || team > 1 || count < 1 || count > 2)
            return;
        team_mode = team;
        ball_count = count;
        reset_game();
        queued = peer_swing = {};
    } else if (!strcmp(action, "peer") && linked) {
        char payload[160];
        int connected, label;
        float stamp, power, peak = 0, accel = 0; // 11th (peak dps) and 12th (accel g) are optional
        Pose pose;
        if (!string_field(line, "data", payload, sizeof(payload)) ||
            sscanf(payload, "%d %f %f %f %f %f %f %d %f %f %f %f", &connected,
                   &pose.face.x, &pose.face.y, &pose.face.z, &pose.head.x, &pose.head.y,
                   &pose.head.z, &label, &stamp, &power, &peak, &accel) < 10)
            return;
        peer_seen = connected ? now : 0;
        peer_pose = pose;
        if (!connected) peer_swing = {};
        else if (label >= 0 && label < 4 && (game.near_is_p2 || game.team || game.versus2()) && ready(now))
            peer_swing = relayed_swing(label, stamp, now / 1e6f, power, peak, accel);
    } else if (!strcmp(action, "heartbeat")) {
    } else if (!strcmp(action, "calibrate")) {
        motion.calibrate();
        game.cancel();
        queued = {};
    } else if (!strcmp(action, "recenter")) {
        invalidate();
        motion.recenter(EDGE_ON_READY);
    } else if (!strcmp(action, "start")) {
        if (ready(now) && (!linked || peer_ready(now)))
            game.start(now / 1e6f);
    } else if (!strcmp(action, "pause"))
        game.user_paused = !game.user_paused;
    else if (!strcmp(action, "reset")) {
        reset_game();
        queued = peer_swing = {};
    } else if (!strcmp(action, "raw")) {
        raw_mode = true;
        game.cancel();
    } else if (!strcmp(action, "play")) {
        bool was_linked = linked || controller;
        controller = linked = false;
        if (was_linked) reset_game();
        raw_mode = false;
        invalidate();
        benchmark = false;
    } else if (!strcmp(action, "benchmark")) {
        benchmark = true;
        reset_game();
    } else if (!strcmp(action, "bootloader"))
        reset_usb_boot(0, 0);
    else
        return;
    last_command = sequence;
    heartbeat = now;
}
static void usb_input(uint64_t now) {
    static char line[256];
    static size_t size = 0;
    static bool overflow = false;
    char buffer[128];
    uint32_t count = tud_cdc_read(buffer, sizeof(buffer));
    for (uint32_t i = 0; i < count; ++i) {
        char c = buffer[i];
        if (c == '\n') {
            if (!overflow) {
                line[size] = 0;
                command(line, now);
            }
            size = 0;
            overflow = false;
        } else if (c != '\r') {
            if (size + 1 < sizeof(line))
                line[size++] = c;
            else
                overflow = true;
        }
    }
}
static void raw_packet(uint64_t now, bool button) {
    output.used = 0;
    output.valid = true;
    written = 0;
    output.add("{\"v\":2,\"type\":\"imu\",\"t_ms\":%llu,\"accel_g\":",
               static_cast<unsigned long long>(now / 1000));
    output.vec(last_accel);
    output.add(",\"gyro_dps\":");
    output.vec(last_gyro);
    output.add(",\"temp_c\":%.3f,\"button\":%s}\n", temperature, boolean(button));
}
int main() {
    stdio_init_all();
    reset_game();
    pico_unique_board_id_t id;
    pico_get_unique_board_id(&id);
    snprintf(session, sizeof(session), "%02x%02x%02x%02x-%llx", id.id[0], id.id[1], id.id[2],
             id.id[3], static_cast<unsigned long long>(get_rand_64()));
    gpio_init(HW_BUTTON_PIN);
    gpio_set_dir(HW_BUTTON_PIN, GPIO_IN);
    gpio_pull_up(HW_BUTTON_PIN);
    i2c_init(i2c0, 400000);
    gpio_set_function(HW_SDA_PIN, GPIO_FUNC_I2C);
    gpio_set_function(HW_SCL_PIN, GPIO_FUNC_I2C);
    gpio_pull_up(HW_SDA_PIN);
    gpio_pull_up(HW_SCL_PIN);
    sensor_ok = configure_sensor();
    uint64_t poll_at = 0, game_at = time_us_64(), state_at = 0, retry_at = 0, button_changed = 0,
             button_down = 0, raw_at = 0;
    bool candidate = false, button = false, long_done = false;
    static Motion stress;
    while (true) {
        uint64_t began = time_us_64(), now = began;
        if (sensor_ok && now >= poll_at) {
            sample_sensor(now);
            poll_at = now + 200;
        }
        if (sensor_ok && last_sample && now - last_sample > 50000) {
            sensor_ok = false;
            invalidate();
        }
        if (!sensor_ok && now >= retry_at) {
            sensor_ok = configure_sensor();
            retry_at = time_us_64() + 1000000;
        }
        bool pressed = !gpio_get(HW_BUTTON_PIN);
        if (pressed != candidate) {
            candidate = pressed;
            button_changed = now;
        }
        if (candidate != button && now - button_changed >= HW_DEBOUNCE_MS * 1000) {
            button = candidate;
            if (button) {
                button_down = now;
                long_done = false;
            } else if (!long_done) {
                invalidate();
                motion.recenter(EDGE_ON_READY);
            }
        }
        if (button && !long_done &&
            now - button_down >= static_cast<uint64_t>(C::BUTTON_LONG_S * 1e6f)) {
            motion.calibrate();
            game.cancel();
            queued = {};
            long_done = true;
        }
        usb_input(now);
        if (motion.inference_active || (benchmark && stress.inference_active)) {
            uint64_t recognition_at = time_us_64();
            if (benchmark)
                stress.recognize_step();
            else
                motion.recognize_step(); // sets motion.last_label for the HUD style label
            recognition_max =
                std::max(recognition_max, static_cast<uint32_t>(time_us_64() - recognition_at));
        }
        if (heartbeat && now - heartbeat >= static_cast<uint64_t>(C::DEVICE_HEARTBEAT_S * 1e6f)) {
            invalidate();
            benchmark = false;
        }
        if (now >= game_at + 1000000 / C::DEVICE_GAME_HZ) {
            uint64_t start = time_us_64();
            float dt = (now - game_at) / 1e6f;
            if (dt > .02f)
                ++game_overruns;
            game_at = now;
            game.set_live(0, game.near_is_p2 ? peer_pose : motion.pose);
            if (game.team || game.versus2())
                game.set_live(1, peer_pose);
            if (benchmark) {
                if (game.state == READY || game.state == OVER)
                    game.start(now / 1e6f);
                if (game.waiting || (game.receiver == PLAYER && game.contact.valid &&
                                     now / 1e6f >= game.contact.time))
                    queued = {true, 0, 500, now / 1e6f, now / 1e6f, .5f};
                float phase = std::fmod(now / 1e6f, 1.0f),
                      rate =
                          phase > .2f && phase < .4f ? 500 * std::sin(PI * (phase - .2f) / .2f) : 0;
                uint64_t recognize_at = time_us_64();
                stress.segment(now / 1e6f, {0, 0, 1}, {rate, 0, 0});
                recognition_max =
                    std::max(recognition_max, static_cast<uint32_t>(time_us_64() - recognize_at));
            }
            if (!controller)
                game.update(now / 1e6f, std::min(.05f, dt),
                            (ready(now) && !raw_mode && (!linked || peer_ready(now))) || benchmark,
                            game.near_is_p2 ? peer_swing : queued,
                            game.team || game.versus2() ? peer_swing : Swing{});
            peer_swing = {};
            queued = {};
            game_max = std::max(game_max, static_cast<uint32_t>(time_us_64() - start));
        }
        if (written >= output.used && now - state_at >= 1000000 / C::DEVICE_STATE_HZ) {
            snapshot(now);
            state_at = now;
        } else if (raw_mode && written >= output.used && now - raw_at >= 10000) {
            raw_packet(now, button);
            raw_at = now;
        }
        if (tud_cdc_connected() && written < output.used) {
            uint32_t capacity = tud_cdc_write_available();
            if (capacity) {
                uint32_t sent = tud_cdc_write(output.data + written,
                                              std::min<size_t>(capacity, output.used - written));
                written += sent;
                tud_cdc_write_flush();
            }
        }
        loop_max = std::max(loop_max, static_cast<uint32_t>(time_us_64() - began));
        tight_loop_contents();
    }
}
