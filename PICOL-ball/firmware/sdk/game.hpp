// Native game state. Parent: Pico processing plan. Next: desktop parity checks.
#pragma once
#include "core.hpp"
enum Side { NONE = -1, PLAYER = 0, AI = 1 };
enum Stage { READY, SERVE, SERVE_WAIT, RALLY, POINT, OVER };
// STROKE_PROFILES rows: the four motion actions, then the volley (tools/build_sdk.py).
constexpr int VOLLEY_PROFILE = 4;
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
    bool volley = false; // met in the air at the kitchen line instead of after the bounce
};
// Per-ball state for the two-ball option (plan M1-P2-doubles-two-balls). The Game's own fields
// hold the active ball; use_flight() exchanges it with the spare, so the one-ball code is unchanged.
struct Flight {
    bool has_ball = false, is_serve = true, ai_miss = false, blending = false, done = false,
         waiting = false;
    Ball ball;
    Side hitter = NONE, receiver = NONE, won = NONE;
    int bounced = 0, shots = 0, buffered = 0, ball_seat = 0, ball_cpu = 0;
    Contact contact, tracking;
    Swing pending, buffer[C::SWING_BUFFER];
    float error = 0, launched = 0, flight_scale = C::BALL_SPEED_SCALE;
};
// Per near-side human in 2v2 (seat 0 = P1 on the left); use_seat() exchanges.
struct Seat {
    Vec paddle{0, C::PLAYER_Y, C::CONTACT_Z};
    bool net = false;
    Pose pose, live_pose, blend_start;
    float stroke_started = 0, stroke_contact = -1, flash = 0;
    int stroke = 0;
};
// Per far-side CPU in 2v2 (CPU 0 covers screen-left); use_cpu() exchanges.
struct Cpu {
    Vec ai{0, C::AI_Y, 0};
    bool net = false;
};
struct Game {
    // Modes: solo, versus (two humans, split screen) or team (two humans vs two CPUs); 1 or 2 balls.
    bool team = false;
    int balls = 1;
    int flight = 0, seat = 0, cpu = 0;    // which ball, near player and CPU the fields below hold
    Flight spare;
    Seat other_seat;
    Cpu other_cpu;
    bool done = false;                    // this ball is dead (two-ball points)
    Side won = NONE;                      // and who won it
    int ball_seat = 0, ball_cpu = 0;      // near player and CPU this ball concerns
    float second_at = -1;                 // when the CPU puts the second ball in play
    float served_at = -1;                 // two-ball versus: the first serve of the point
    void use_flight(int index);
    void use_seat(int index);
    void use_cpu(int index);
    void activate(int index) {
        use_flight(index);
        use_seat(ball_seat);
        use_cpu(ball_cpu);
    }
    void rest() {
        use_flight(0);
        use_seat(0);
        use_cpu(0);
    }
    int flights() const {
        return balls == 2 ? 2 : 1;
    }
    int seats() const {
        return team || versus2() ? 2 : 1;
    }
    // Two balls in player vs player (plan M1-P2-versus-two-balls): seat 1 is P2, and each ball is
    // simulated in the frame of the player it flies to (ball_seat), so P2 hits like P1. The court
    // never turns; to_p1_frame() converts a copy for the snapshot.
    bool versus2() const {
        return versus && balls == 2;
    }
    void to_p1_frame();
    float home_x(int index) const {
        return team ? (index ? C::TEAM_HOME_X : -C::TEAM_HOME_X) : 0.0f;
    }
    // Teams alternate every two points; teammates take turns when their team regains the serve.
    int serve_seat() const {
        return team ? ((score[0] + score[1]) / 4) % 2 : 0;
    }
    void set_mode(bool team_mode, int ball_count);
    void set_live(int index, Pose value);
    void finish(Side winner, const char *text, float now);
    void settle(float now);
    void second_ball(float now);
    void move_paddle(float now, float dt);
    void move_cpu(float dt);
    void animate(float now);
    void physics(float now, float dt, bool clock);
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
    // Net play: a side at the kitchen line volleys from shot VOLLEY_FROM_SHOT on (two-bounce rule).
    bool at_net[2]{};
    int shots = 0;       // shots this point; the serve is shot 1
    float launched = 0;  // last hit time; earlier swings are follow-throughs
    Swing pending;
    // Swings seen while this flight is incoming; the latest strong one in the window is chosen.
    Swing buffer[C::SWING_BUFFER];
    int buffered = 0;
    bool blending = false;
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
    void choose(float now);
    float ideal() const {
        return contact.time + C::SWING_TIMING_OFFSET_S;
    }
    int contact_bounces() const {
        return contact.volley ? 0 : 1;
    }
    void resolve(float now);
    // `swing` is P1's (or, in versus, the near human's); `swing2` is P2's in team mode.
    void update(float now, float dt, bool ready, Swing swing = {}, Swing swing2 = {});
    void rule(Collision collision, float now);
    void ai_contact(float now);
    Vec ai_shot(Vec pos, bool serve, float gravity);
};
// Player 2's swing relayed by the PC. A missing peak (older desktop) counts as the minimum swing,
// so the game's strength comparison never discards a relayed hit.
Swing relayed_swing(int label, float stamp, float now, float power, float peak, float accel = 0);
Collision ball_step(Ball &ball, float dt);
Contact plan_contact(Ball ball, Side side, bool volley = false);
float landing_y(const Ball &ball);
float landing_x(const Ball &ball);
Vec solve_launch(Vec pos, Vec target, float apex, float gravity);
bool in_court(float x, float y);
const char *side_name(Side side);
const char *stage_name(Stage stage);
const char *stroke_name(int stroke);
