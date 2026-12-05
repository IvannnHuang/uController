// Native game state. Parent: Pico processing plan. Next: desktop parity checks.
#pragma once
#include "core.hpp"
enum Side { NONE = -1, PLAYER = 0, AI = 1 };
enum Stage { READY, SERVE, SERVE_WAIT, RALLY, POINT, OVER };
struct Ball {
    Vec pos, vel;
    float gravity = C::G;
    bool rolling = false;
};
struct Collision {
    bool net = false, bounce = false;
    Vec position;
};
struct Contact {
    bool valid = false;
    float time = 0;
    Vec pos;
};
struct Game {
    // In two-player mode, simulate each incoming flight in its receiver's court frame.
    bool versus = false, near_is_p2 = false;
    void turn_court();
    Stage state = READY;
    int score[2]{}, rally = 0, best_rally = 0, hits = 0, perfects = 0, bounced = 0, stroke = 0;
    Side hitter = NONE, receiver = NONE, serve_by = PLAYER;
    bool has_ball = false, waiting = false, is_serve = true, ai_miss = false, paused = false,
         user_paused = false;
    Ball ball;
    Vec paddle{0, C::PLAYER_Y, C::CONTACT_Z}, ai{0, C::AI_Y, 0}, impact;
    Pose pose, live_pose, blend_start;
    Contact contact, tracking;
    Swing pending;
    float error = 0, timer = 0, rally_seconds = 0, flight_scale = C::BALL_SPEED_SCALE;
    float stroke_started = 0, stroke_contact = -1, flash = 0, last_power = 0, last_apex = 0,
          last_speed = 0;
    Vec last_target;
    const char *feedback = "", *feedback_kind = "good";
    float feedback_until = 0;
    uint32_t rng = 1;
    Side server() const {
        bool p2_serves = ((score[0] + score[1]) / 2) % 2 != 0;
        return p2_serves == near_is_p2 ? PLAYER : AI;
    }
    float intensity() const {
        return clamp((rally_seconds - C::RALLY_WARMUP_S) /
                         (C::RALLY_MAX_DIFFICULTY_S - C::RALLY_WARMUP_S),
                     0, 1);
    }
    float gravity() const {
        float ratio =
            (C::BALL_SPEED_SCALE + intensity() * (C::RALLY_SPEED_MAX - C::BALL_SPEED_SCALE)) /
            C::BALL_SPEED_SCALE;
        return C::G * ratio * ratio;
    }
    float miss_chance() const {
        float progress = (rally_seconds - C::RALLY_WARMUP_S) / (C::AI_MISS_CAP_S - C::RALLY_WARMUP_S);
        return C::AI_MISS_BASE + clamp(progress, 0, 1) * (C::AI_MISS_MAX - C::AI_MISS_BASE);
    }
    float random();
    float uniform(float low, float high) {
        return low + (high - low) * random();
    }
    void say(const char *text, const char *kind, float now, float duration = 1.4f);
    void cancel();
    void start(float now);
    void new_point(Side side, float now);
    void serve(float now);
    void end_point(Side winner, const char *text, float now);
    void launch(Side side, Vec pos, Vec vel, float now, float gravity);
    void accept(Swing swing, float now);
    void resolve(float now);
    void update(float now, float dt, bool ready, Swing swing = {});
    void rule(Collision collision, float now);
    void ai_contact(float now);
    Vec ai_shot(Vec pos, bool serve, float gravity);
};
Collision ball_step(Ball &ball, float dt);
Contact plan_contact(Ball ball, Side side);
Vec solve_launch(Vec pos, Vec target, float apex, float gravity);
bool in_court(float x, float y);
const char *side_name(Side side);
const char *stage_name(Stage stage);
const char *stroke_name(int stroke);
