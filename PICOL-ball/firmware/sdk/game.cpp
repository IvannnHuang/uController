// Ball flight, contact timing, opponent and scoring ported from desktop/game.
// Parent: Pico processing plan. Next: synthetic and physical parity.
#include "game.hpp"

const char *side_name(Side side) {
    return side == PLAYER ? "player" : side == AI ? "ai" : "";
}
const char *stage_name(Stage stage) {
    const char *names[] = {"ready", "serve", "serve_wait", "rally", "point", "over"};
    return names[stage];
}
const char *stroke_name(int stroke) {
    const char *names[] = {"forehand", "backhand", "smash", "dink"};
    return stroke >= 0 && stroke < 4 ? names[stroke] : "unknown";
}
static float net_height(float x) {
    return C::NET_H_CENTER +
           (C::NET_H_SIDE - C::NET_H_CENTER) * std::min(1.0f, std::fabs(x) / (C::COURT_W / 2));
}
bool in_court(float x, float y) {
    return std::fabs(x) <= C::COURT_W / 2 + C::BALL_R && std::fabs(y) <= C::HALF_L + C::BALL_R;
}
static Side side_of(float y) {
    return y < 0 ? PLAYER : AI;
}
static float toward(float value, float goal, float step) {
    return std::fabs(goal - value) <= step ? goal : value + std::copysign(step, goal - value);
}
Swing relayed_swing(int label, float stamp, float now, float power, float peak, float accel) {
    return {true, label, peak > 0 ? peak : C::SWING_MIN_PEAK_DPS, stamp, now, clamp(power, 0, 1),
            std::max(0.0f, accel)};
}
Collision ball_step(Ball &ball, float dt) {
    Collision event;
    Vec pos = ball.pos, vel = ball.vel;
    if (!ball.rolling)
        vel.z -= ball.gravity * dt;
    Vec next = pos + vel * dt;
    if ((pos.y < 0) != (next.y < 0) && std::fabs(pos.x) < C::NET_POST_X) {
        float fraction = std::fabs(pos.y) / std::max(1e-9f, std::fabs(next.y - pos.y));
        float z = pos.z + (next.z - pos.z) * fraction, x = pos.x + (next.x - pos.x) * fraction;
        if (z - C::BALL_R < net_height(x)) {
            event.net = true;
            next = {x, (pos.y < 0 ? -1.0f : 1.0f) * (C::BALL_R + .01f), z};
            vel = {vel.x * .3f, -vel.y * .15f, std::min(vel.z, 0.0f)};
        }
    }
    if (next.z < C::BALL_R && vel.z < 0) {
        next.z = C::BALL_R;
        event.bounce = true;
        event.position = next;
        vel.z = -vel.z * C::RESTITUTION;
        vel.x *= C::BOUNCE_FRICTION;
        vel.y *= C::BOUNCE_FRICTION;
        if (vel.z < .4f) {
            vel.z = 0;
            ball.rolling = true;
        }
    }
    if (ball.rolling) {
        vel.x *= .995f;
        vel.y *= .995f;
    }
    ball.pos = next;
    ball.vel = vel;
    return event;
}
// With `volley`, a ball passing the kitchen-line plane at a playable height that would land in
// is met in the air there; a lob over or a low ball is played after the bounce.
Contact plan_contact(Ball ball, Side side, bool volley) {
    bool bounced = false;
    Contact air;
    float latest_ideal = INFINITY;
    float time = 0;
    while (time < C::CONTACT_PREDICTION_S) {
        Vec previous = ball.pos;
        Collision event = ball_step(ball, C::PHYSICS_DT);
        time += C::PHYSICS_DT;
        if (event.net)
            return {};
        if (event.bounce) {
            if (bounced)
                return {true, time, previous};
            if (side_of(event.position.y) != side || !in_court(event.position.x, event.position.y))
                return {};
            if (air.valid)
                return air;
            bounced = true;
            if (side == PLAYER) {
                // Leave flight time for the swing peak, recognition and assisted contact.
                float airborne = 2 * ball.vel.z / ball.gravity;
                latest_ideal = time + std::max(C::PHYSICS_DT,
                    airborne - C::HIT_LATE - C::HIT_DECISION_GRACE);
            }
        }
        if (volley && !bounced && !air.valid &&
            (side == PLAYER ? -ball.pos.y : ball.pos.y) >= C::NET_Y) {
            if (ball.pos.z >= C::VOLLEY_MIN_Z && ball.pos.z <= C::VOLLEY_MAX_Z)
                air = {true, time, ball.pos, true};
            else
                volley = false;
        }
        if (bounced && (time >= latest_ideal || (ball.vel.z <= 0 && ball.pos.z <= C::CONTACT_Z) ||
                        (side == PLAYER ? -ball.pos.y : ball.pos.y) > std::fabs(C::CONTACT_MAX_Y)))
            return {true, time, ball.pos};
    }
    return {};
}
float landing_y(const Ball &ball) {
    float time = (ball.vel.z + std::sqrt(ball.vel.z * ball.vel.z +
                  2 * ball.gravity * std::max(0.0f, ball.pos.z - C::BALL_R))) / ball.gravity;
    return ball.pos.y + ball.vel.y * time;
}
float landing_x(const Ball &ball) {
    float time = (ball.vel.z + std::sqrt(ball.vel.z * ball.vel.z +
                  2 * ball.gravity * std::max(0.0f, ball.pos.z - C::BALL_R))) / ball.gravity;
    return ball.pos.x + ball.vel.x * time;
}
static Contact plan_player_tracking(Ball ball) {
    if (ball.vel.y >= 0 || ball.gravity <= 0)
        return {};
    float time = (ball.vel.z + std::sqrt(ball.vel.z * ball.vel.z +
                  2 * ball.gravity * std::max(0.0f, ball.pos.z - C::BALL_R))) / ball.gravity;
    Vec landing = ball.pos + ball.vel * time;
    if (time <= 0 || time > C::CONTACT_PREDICTION_S || landing.y >= 0)
        return {};
    return {true, time, {clamp(landing.x, -C::COURT_W / 2, C::COURT_W / 2),
                        clamp(landing.y, -std::fabs(C::CONTACT_MAX_Y), -C::KITCHEN), C::CONTACT_Z}};
}
Vec solve_launch(Vec pos, Vec target, float apex, float gravity) {
    apex = std::max(apex, pos.z + .05f);
    float vz = std::sqrt(2 * gravity * (apex - pos.z));
    float flight = vz / gravity + std::sqrt(2 * std::max(0.0f, apex - C::BALL_R) / gravity);
    return {(target.x - pos.x) / flight, (target.y - pos.y) / flight, vz};
}
static bool clears(Vec pos, Vec vel, float gravity) {
    if (vel.y == 0 || ((pos.y < 0) == (vel.y < 0)))
        return false;
    float time = -pos.y / vel.y;
    return pos.z + vel.z * time - .5f * gravity * time * time - C::BALL_R - C::NET_CLEAR_MARGIN >
           net_height(pos.x + vel.x * time);
}
float Game::random() {
    rng ^= rng << 13;
    rng ^= rng >> 17;
    rng ^= rng << 5;
    return rng / 4294967296.0f;
}
void Game::say(const char *text, const char *kind, float now, float duration) {
    feedback = text;
    feedback_kind = kind;
    feedback_until = now + duration;
}
void Game::use_flight(int index) {
    if (index == flight)
        return;
    flight = index;
    Flight &f = spare;
    std::swap(has_ball, f.has_ball);
    std::swap(is_serve, f.is_serve);
    std::swap(ai_miss, f.ai_miss);
    std::swap(blending, f.blending);
    std::swap(done, f.done);
    std::swap(waiting, f.waiting);
    std::swap(ball, f.ball);
    std::swap(hitter, f.hitter);
    std::swap(receiver, f.receiver);
    std::swap(won, f.won);
    std::swap(bounced, f.bounced);
    std::swap(shots, f.shots);
    std::swap(buffered, f.buffered);
    std::swap(ball_seat, f.ball_seat);
    std::swap(ball_cpu, f.ball_cpu);
    std::swap(contact, f.contact);
    std::swap(tracking, f.tracking);
    std::swap(pending, f.pending);
    std::swap(buffer, f.buffer);
    std::swap(error, f.error);
    std::swap(launched, f.launched);
    std::swap(flight_scale, f.flight_scale);
}
void Game::use_seat(int index) {
    if (index == seat)
        return;
    seat = index;
    Seat &s = other_seat;
    std::swap(paddle, s.paddle);
    std::swap(at_net[PLAYER], s.net);
    std::swap(pose, s.pose);
    std::swap(live_pose, s.live_pose);
    std::swap(blend_start, s.blend_start);
    std::swap(stroke_started, s.stroke_started);
    std::swap(stroke_contact, s.stroke_contact);
    std::swap(flash, s.flash);
    std::swap(stroke, s.stroke);
}
void Game::use_cpu(int index) {
    if (index == cpu)
        return;
    cpu = index;
    std::swap(ai, other_cpu.ai);
    std::swap(at_net[AI], other_cpu.net);
}
void Game::set_mode(bool team_mode, int ball_count) {
    rest();
    team = team_mode && !versus;
    balls = ball_count == 2 ? 2 : 1;
    spare = Flight{};
    other_seat = Seat{};
    other_cpu = Cpu{};
    paddle.x = home_x(0);
    other_seat.paddle.x = home_x(1);
    ai.x = home_x(0);
    other_cpu.ai.x = home_x(1);
}
void Game::set_live(int index, Pose value) {
    (index == seat ? live_pose : other_seat.live_pose) = value;
}
void Game::cancel() {
    for (int f = flights() - 1; f >= 0; --f) {
        use_flight(f);
        if (waiting && has_ball)
            ball.pos.z = C::CONTACT_Z + C::SERVE_DROP_HEIGHT;
        pending = {};
        buffered = 0;
        blending = false;
    }
    for (int s = seats() - 1; s >= 0; --s) {
        use_seat(s);
        stroke_contact = -1;
        flash = 0;
        pose = live_pose;
    }
    rest();
}
static Vec opposite_view(Vec value) {
    return {-value.x, -value.y, value.z};
}
void Game::turn_court() {
    near_is_p2 = !near_is_p2;
    std::swap(score[0], score[1]);
    std::swap(at_net[0], at_net[1]);
    Vec former_paddle = paddle;
    paddle = opposite_view(ai);
    paddle.z = C::CONTACT_Z;
    ai = opposite_view(former_paddle);
    flash = 0;
    stroke_contact = -1;
}
static Side other_side(Side side) {
    return side == PLAYER ? AI : side == AI ? PLAYER : NONE;
}
void Game::to_p1_frame() {
    for (int f = 0; f < flights(); ++f) {
        use_flight(f);
        if (ball_seat != 1)
            continue;
        ball.pos = opposite_view(ball.pos);
        ball.vel = opposite_view(ball.vel);
        contact.pos = opposite_view(contact.pos);
        receiver = other_side(receiver);
        hitter = other_side(hitter);
    }
    use_flight(0);
    use_seat(1);
    Vec p2 = opposite_view(paddle);
    paddle = p2;
    use_seat(0);
    ai = {p2.x, p2.y, 0};
}
void Game::new_point(Side side, float now) {
    if (versus && side == AI && !versus2()) {
        turn_court();
        side = PLAYER;
    }
    state = SERVE;
    timer = now + C::SERVE_DELAY;
    rally = 0;
    rally_seconds = 0;
    second_at = served_at = -1;
    for (int f = flights() - 1; f >= 0; --f) {
        use_flight(f);
        waiting = false;
        has_ball = false;
        hitter = receiver = NONE;
        bounced = 0;
        is_serve = true;
        flight_scale = C::BALL_SPEED_SCALE;
        pending = {};
        buffered = 0;
        blending = false;
        contact = {};
        tracking = {};
        ai_miss = false;
        shots = 0;
        launched = 0;
        done = false;
        won = NONE;
        ball_seat = ball_cpu = 0;
    }
    for (int s = seats() - 1; s >= 0; --s) {
        use_seat(s);
        stroke_contact = -1;
        at_net[PLAYER] = false;
    }
    for (int c = seats() - 1; c >= 0; --c) {
        use_cpu(c);
        at_net[AI] = false;
    }
    serve_by = side;
}
void Game::start(float now) {
    if (state != READY && state != OVER)
        return;
    if (state == OVER)
        score[0] = score[1] = 0;
    new_point(server(), now);
    if (server() == PLAYER)
        serve(now);
}
void Game::end_point(Side winner, const char *text, float now) {
    if (state != RALLY || winner == NONE)
        return;
    ++score[winner];
    best_rally = std::max(best_rally, rally);
    say(text, winner == PLAYER ? "good" : "bad", now, C::POINT_PAUSE);
    state = POINT;
    timer = now + C::POINT_PAUSE;
    contact = {};
    tracking = {};
    pending = {};
}
void Game::launch(Side side, Vec pos, Vec vel, float now, float acceleration) {
    if (versus && side == PLAYER) {
        if (versus2()) { // the ball flies on in the other player's frame
            float land = landing_y(Ball{pos, vel, acceleration, false});
            if (side_of(land) == AI && std::fabs(land) <= C::NET_ZONE_Y)
                at_net[PLAYER] = true; // the hitter follows a short ball in
            ball_seat ^= 1;
            use_seat(ball_seat);
        } else
            turn_court();
        pos = opposite_view(pos);
        vel = opposite_view(vel);
        side = AI;
    }
    ball = {pos, vel, acceleration, false};
    has_ball = true;
    flight_scale = C::BALL_SPEED_SCALE * std::sqrt(acceleration / C::G);
    hitter = side;
    receiver = side == PLAYER ? AI : PLAYER;
    bounced = 0;
    waiting = false;
    pending = {};
    buffered = 0;
    blending = false;
    ++shots;
    launched = now;
    if (balls == 2 && flight == 0 && shots == 1 && !versus)
        second_at = now + C::BALL2_DELAY;
    if (versus2() && served_at < 0)
        served_at = now;
    float land = landing_y(ball);
    bool short_ball = side_of(land) == receiver && std::fabs(land) <= C::NET_ZONE_Y;
    if (short_ball) // a short ball draws both sides in
        at_net[side] = true;
    if (team) { // the player or CPU covering the half where the ball lands receives it
        int half = landing_x(ball) < 0 ? 0 : 1;
        if (receiver == PLAYER) {
            use_seat(half);
            ball_seat = half;
        } else {
            use_cpu(half);
            ball_cpu = half;
        }
    }
    if (short_ball)
        at_net[receiver] = true;
    contact = plan_contact(ball, receiver, at_net[receiver] && shots >= C::VOLLEY_FROM_SHOT);
    if (contact.valid && !short_ball && !contact.volley)
        at_net[receiver] = std::fabs(contact.pos.y) <= C::NET_ZONE_Y; // deep contact: back
    tracking = receiver == PLAYER && !contact.valid ? plan_player_tracking(ball) : Contact{};
    if (contact.valid)
        contact.time += now;
    if (receiver == AI && contact.valid) {
        float speed = std::sqrt(vel.x * vel.x + vel.y * vel.y);
        bool fast = contact.volley && speed > C::AI_VOLLEY_FAST;
        float relative = speed * std::sqrt(C::G / acceleration); // pace, not the rally speed-up
        float pace_miss = C::AI_PACE_MISS *
            clamp((relative - C::AI_PACE_FROM) / (C::AI_PACE_TO - C::AI_PACE_FROM), 0, 1);
        ai_miss = random() < miss_chance() + (fast ? C::AI_VOLLEY_MISS : 0.0f) + pace_miss;
    }
}
// With anyone at the net the CPU dinks into the player's kitchen or drives flat at the feet.
Vec Game::ai_shot(Vec pos, bool serving, float acceleration) {
    Vec target;
    float apex;
    float lowest = pos.z + C::APEX_MIN_ABOVE_CONTACT;
    if (random() < C::AI_OUT_CHANCE && !serving) {
        float sign = random() < .5f ? -1.0f : 1.0f;
        float x = sign * uniform(2.6f, 3.4f);
        target = {x, uniform(-7.4f, -4), 0};
        apex = uniform(1.6f, 2.6f);
    } else if (!serving && at_net[PLAYER] && random() < C::AI_DINK_CHANCE) {
        float x = uniform(-2.2f, 2.2f);
        target = {x, uniform(-C::KITCHEN + .3f, -.6f), 0};
        apex = std::max(lowest, uniform(1.1f, 1.4f));
    } else if (!serving && (at_net[AI] || at_net[PLAYER])) {
        float x = uniform(-C::AI_TARGET_X, C::AI_TARGET_X);
        target = {x, uniform(-5.0f, -2.5f), 0};
        apex = std::max(lowest, uniform(1.2f, 1.6f));
    } else {
        float x = uniform(-C::AI_TARGET_X, C::AI_TARGET_X);
        target = {x, uniform(-C::HALF_L + .6f, serving ? -C::KITCHEN - .6f : -3.0f), 0};
        apex = uniform(1.6f, 2.6f);
    }
    Vec velocity = solve_launch(pos, target, apex, acceleration);
    while (!clears(pos, velocity, acceleration) && apex < 5) {
        apex += .25f;
        velocity = solve_launch(pos, target, apex, acceleration);
    }
    return velocity;
}
void Game::serve(float now) {
    rally = 0;
    is_serve = true;
    state = RALLY;
    if (versus2()) { // both players wait to serve their own ball, each in their own frame
        state = SERVE_WAIT;
        for (int f = 1; f >= 0; --f) {
            use_flight(f);
            use_seat(f);
            waiting = true;
            hitter = NONE;
            receiver = PLAYER;
            bounced = 0;
            ball_seat = f;
            ball = {{0, C::PLAYER_Y, C::CONTACT_Z + C::SERVE_DROP_HEIGHT}, {}, C::G, false};
            has_ball = true;
            paddle = ball.pos - Vec{0, C::BALL_R + C::PADDLE_DRAW_HALF_DEPTH, 0};
            contact = {true, now, {0, C::PLAYER_Y, C::CONTACT_Z}};
        }
        return;
    }
    if (serve_by == AI) {
        float x;
        if (team) {
            ball_cpu = serve_seat();
            use_cpu(ball_cpu);
            x = home_x(ball_cpu);
        } else
            x = random() < .5f ? -1.5f : 1.5f;
        Vec pos{x, C::HALF_L - .2f, .8f};
        ai = {x, C::HALF_L - .2f, 0};
        float acceleration = gravity();
        launch(AI, pos, ai_shot(pos, true, acceleration), now, acceleration);
    } else {
        state = SERVE_WAIT;
        waiting = true;
        hitter = NONE;
        receiver = PLAYER;
        bounced = 0;
        ball_seat = serve_seat();
        use_seat(ball_seat);
        float x = home_x(ball_seat);
        ball = {{x, C::PLAYER_Y, C::CONTACT_Z + C::SERVE_DROP_HEIGHT}, {}, C::G, false};
        has_ball = true;
        paddle = ball.pos - Vec{0, C::BALL_R + C::PADDLE_DRAW_HALF_DEPTH, 0};
        contact = {true, now, {x, C::PLAYER_Y, C::CONTACT_Z}};
    }
}
static float early_limit() {
    return C::RESCUE_ENABLED ? C::HIT_EARLY : C::OK_EARLY;
}
static float late_limit() {
    return C::RESCUE_ENABLED ? C::HIT_LATE : C::OK_LATE;
}
// Every swing is a hit candidate: no stroke label is required, and early swings are kept.
void Game::accept(Swing swing, float now) {
    if (!swing.valid || now - swing.time > C::SWING_EVENT_MAX_AGE ||
        swing.time > now + C::PHYSICS_DT)
        return;
    if (waiting) {
        if (pending.valid)
            return;
        error = 0;
        contact.time = now + C::SERVE_DROP_S;
        pending = swing;
        stroke = swing.label == 1 ? 1 : 0; // any swing serves, as a forehand or backhand
        stroke_started = now;
        blend_start = pose;
        stroke_contact = std::max(now + C::MOTION_CONTACT_BLEND_S, contact.time);
        return;
    }
    if (state != RALLY || receiver != PLAYER || !contact.valid || pending.valid ||
        swing.time < launched) // a swing before the opponent's hit is a follow-through
        return;
    if (buffered == C::SWING_BUFFER) {
        std::move(buffer + 1, buffer + buffered, buffer);
        --buffered;
    }
    buffer[buffered++] = swing;
    if (!blending && swing.time - ideal() >= -early_limit()) {
        blending = true;
        stroke_started = now;
        blend_start = pose;
        stroke_contact = std::max(now + C::MOTION_CONTACT_BLEND_S, contact.time);
    }
}
// A takeaway precedes the forward swing, so prefer the latest swing that is nearly the strongest.
// Commit at contact when that swing is Good or better; otherwise wait briefly for a better one.
void Game::choose(float now) {
    if (pending.valid || waiting || state != RALLY || receiver != PLAYER || !contact.valid ||
        !buffered || now < contact.time)
        return;
    float target = ideal(), strongest = 0;
    for (int i = 0; i < buffered; ++i) {
        float offset = buffer[i].time - target;
        if (offset >= -early_limit() && offset <= late_limit())
            strongest = std::max(strongest, buffer[i].peak);
    }
    if (strongest <= 0)
        return;
    int pick = 0;
    for (int i = 0; i < buffered; ++i) {
        float offset = buffer[i].time - target;
        if (offset >= -early_limit() && offset <= late_limit() &&
            buffer[i].peak >= strongest * C::SWING_PREFER_RATIO)
            pick = i;
    }
    float offset = buffer[pick].time - target;
    if (offset < -C::GOOD_WINDOW && now < target + C::SWING_DECISION_WAIT)
        return;
    pending = buffer[pick];
    error = offset;
    stroke = pending.label;
    if (!blending) {
        blending = true;
        stroke_started = now;
        blend_start = pose;
        stroke_contact = std::max(now + C::MOTION_CONTACT_BLEND_S, contact.time);
    }
}
void Game::resolve(float now) {
    choose(now);
    if (!pending.valid || !contact.valid || receiver != PLAYER)
        return;
    if (!waiting && now > contact.time + C::HIT_LATE + C::HIT_DECISION_GRACE) {
        pending = {};
        return;
    }
    // A late volley swing may still play the ball after its (legal) bounce.
    if (now < std::max(contact.time, stroke_contact) || (!waiting && bounced < contact_bounces()))
        return;
    Vec desired = ball.pos - Vec{0, C::BALL_R + C::PADDLE_DRAW_HALF_DEPTH, 0},
        delta = desired - paddle;
    bool reachable =
        std::fabs(delta.y) <= C::CONTACT_REACH &&
        std::fabs(delta.x) <= C::PADDLE_DRAW_HALF_WIDTH + C::BALL_R + C::CONTACT_ASSIST_MARGIN &&
        std::fabs(delta.z) <= C::PADDLE_DRAW_LENGTH / 2 + C::BALL_R + C::CONTACT_ASSIST_MARGIN;
    if (!reachable && !waiting)
        return;
    float offset = waiting ? 0 : delta.x; // ball's lateral distance from the paddle center
    paddle = desired;
    impact = ball.pos;
    pose = {};
    stroke_contact = now;
    // Zones: 0 Perfect, 1 Good (and serves), 2 OK, 3 Rescue. Timing grades the shot, never voids it.
    float size = std::fabs(error);
    int zone = waiting || (size > C::PERFECT_WINDOW && size <= C::GOOD_WINDOW) ? 1
               : size <= C::PERFECT_WINDOW                                   ? 0
               : error >= -C::OK_EARLY && error <= C::OK_LATE                ? 2
                                                                             : 3;
    float power = pending.power, pull = zone == 0 ? 0 : error;
    if (stroke == 1) // Backhand reverses the timing-based placement.
        pull = -pull;
    if (zone == 0) {
        ++perfects;
        power = std::min(1.0f, power + C::PERFECT_POWER_BONUS);
    } else if (zone == 2)
        power *= C::OK_POWER_SCALE;
    int profile = stroke == 2 && ball.pos.z < C::SMASH_MIN_HEIGHT ? 0 : stroke;
    if (contact.volley && stroke != 3) // dinks stay soft; a strong swing on a high ball puts it away
        profile = ball.pos.z >= C::SMASH_MIN_HEIGHT && (stroke == 2 || power >= C::VOLLEY_PUTAWAY_POWER)
                      ? 2
                      : VOLLEY_PROFILE;
    const float *mapping = C::STROKE_PROFILES[profile];
    Vec target{C::STROKE_TARGET_PULL * ball.pos.x + pull * C::STROKE_TIMING_PULL,
               mapping[0] + (mapping[1] - mapping[0]) * power, 0};
    if (waiting)
        target.y = std::max(target.y, C::KITCHEN + C::STROKE_NET_MARGIN);
    float apex = std::max(mapping[2], ball.pos.z + C::APEX_MIN_ABOVE_CONTACT),
          acceleration = gravity();
    float lowest = ball.pos.z + C::APEX_MIN_ABOVE_CONTACT;
    float pace = clamp((pending.accel - C::PACE_MIN_G) / (C::PACE_MAX_G - C::PACE_MIN_G), 0, 1);
    if (stroke != 3) { // pace: a snappier swing lands deeper and flies flatter (desktop shots.add_pace)
        target.y += pace * C::PACE_DEPTH;
        apex = lowest + (apex - lowest) * (1 - pace * C::PACE_FLATTEN);
    }
    if (zone == 3) { // Rescue: a high, soft, central lob
        target = {0, C::RESCUE_TARGET_Y, 0};
        apex = std::max(C::RESCUE_APEX, ball.pos.z + C::APEX_MIN_ABOVE_CONTACT);
    }
    // Mis-hit (desktop shots.spray/mishit): timing past the Good window and an off-center contact
    // push the shot wide or long and flatten early hits. Perfect/Good stay in court.
    bool safe = zone <= 1;
    float edge = error > 0 ? late_limit() : early_limit();
    float timing = safe ? 0 : clamp((std::fabs(error) - C::GOOD_WINDOW) / (edge - C::GOOD_WINDOW), 0, 1);
    float reach = C::PADDLE_DRAW_HALF_WIDTH + C::BALL_R + C::CONTACT_ASSIST_MARGIN;
    float position = clamp((std::fabs(offset) - C::SWEET_SPOT) / (reach - C::SWEET_SPOT), 0, 1);
    float spray = std::max(timing, position);
    float side = timing >= position && pull != 0 ? (pull > 0 ? 1.0f : -1.0f)
                                                 : (offset >= 0 ? 1.0f : -1.0f);
    float longer = std::max(error > 0 ? timing : 0.0f, position), low = error < 0 ? timing : 0.0f;
    target.x += side * spray * C::SPRAY_SIDE;
    target.y += longer * C::SPRAY_LONG;
    apex = lowest + (apex - lowest) * (1 - low);
    if (safe) {
        target.x = clamp(target.x, -C::SAFE_SIDE, C::SAFE_SIDE);
        target.y = std::min(target.y, C::HALF_L - C::SAFE_DEPTH_MARGIN);
    } else {
        float wide = C::COURT_W / 2 + C::SPRAY_SIDE_LIMIT;
        target.x = clamp(target.x, -wide, wide);
        target.y = std::min(target.y, C::HALF_L + C::SPRAY_LONG_LIMIT);
    }
    // A smash from deep swung too hard flies long (desktop shots.overhit); timing alone never nets it.
    if (profile == 2 && zone != 3) {
        float deep = clamp((std::fabs(ball.pos.y) - C::SMASH_SAFE_Y) / (C::SMASH_DEEP_Y - C::SMASH_SAFE_Y), 0, 1);
        target.y += deep * clamp((pace - C::SMASH_OVERHIT_PACE) / (1 - C::SMASH_OVERHIT_PACE), 0, 1) *
                    C::SMASH_OVERHIT_LONG;
    }
    bool assist = safe || spray < C::SPRAY_NET_FROM;
    Vec velocity = solve_launch(ball.pos, target, apex, acceleration);
    while (assist && !clears(ball.pos, velocity, acceleration) && apex < C::APEX_MAX) {
        apex += C::STROKE_NET_MARGIN;
        velocity = solve_launch(ball.pos, target, apex, acceleration);
    }
    last_target = target;
    last_apex = apex;
    last_speed = velocity.norm();
    last_power = power;
    say(waiting     ? "SERVE"
        : zone == 0 ? "PERFECT"
        : zone == 1 ? "GOOD"
        : zone == 3 ? "SAVED!"
        : error < 0 ? "EARLY"
                    : "LATE",
        zone <= 1 ? "good" : "warn", now);
    flash = C::CONTACT_HOLD_S + C::CONTACT_RECOVERY_S;
    ++hits;
    ++rally;
    is_serve = waiting;
    launch(PLAYER, ball.pos, velocity, now, acceleration);
    state = RALLY;
}
void Game::rule(Collision event, float now) {
    if (event.net && hitter != NONE) {
        finish(hitter == PLAYER ? AI : PLAYER, "NET", now);
        return;
    }
    if (!event.bounce)
        return;
    if (!bounced) {
        if (side_of(event.position.y) != receiver)
            finish(receiver, "Fault", now);
        else if (!in_court(event.position.x, event.position.y) ||
                 (is_serve && std::fabs(event.position.y) < C::KITCHEN))
            finish(receiver, "OUT", now);
        else
            bounced = 1;
    } else
        finish(receiver == PLAYER ? AI : PLAYER, receiver == PLAYER ? "MISSED" : "WINNER!", now);
}
// A dead ball. With one ball it ends the point; with two, the point waits for both balls, and only
// a team that won both scores (a split is a tie, replayed).
void Game::finish(Side winner, const char *text, float now) {
    if (balls < 2) {
        end_point(winner, text, now);
        return;
    }
    if (state != RALLY || done || winner == NONE)
        return;
    if (versus2() && ball_seat == 1) // P2's frame: report the winner as P1 (PLAYER) or P2 (AI)
        winner = winner == PLAYER ? AI : PLAYER;
    done = true;
    won = winner;
    has_ball = false;
    contact = {};
    tracking = {};
    pending = {};
    buffered = 0;
    say(text, winner == PLAYER ? "good" : "bad", now);
    settle(now);
}
void Game::settle(float now) {
    if (!done || !spare.done || state != RALLY)
        return;
    if (won == spare.won) {
        end_point(won, versus ? (won == PLAYER ? "P1 TAKES BOTH" : "P2 TAKES BOTH")
                               : (won == PLAYER ? "BOTH BALLS!" : "CPU TAKES BOTH"), now);
        return;
    }
    best_rally = std::max(best_rally, rally);
    say("TIE", "warn", now, C::POINT_PAUSE);
    state = POINT;
    timer = now + C::POINT_PAUSE;
}
// The CPU puts the second ball in play, deep and safe like a serve (it is shot 1 of its ball).
void Game::second_ball(float now) {
    second_at = -1;
    use_flight(1);
    int c = team ? 1 : 0;
    use_cpu(c);
    has_ball = false;
    hitter = receiver = NONE;
    bounced = 0;
    shots = 0;
    is_serve = false;
    ai_miss = false;
    pending = {};
    buffered = 0;
    blending = false;
    contact = {};
    tracking = {};
    done = false;
    won = NONE;
    ball_seat = 0;
    ball_cpu = c;
    Vec pos{ai.x, ai.y, .8f};
    float acceleration = gravity();
    launch(AI, pos, ai_shot(pos, true, acceleration), now, acceleration);
    rest();
}
void Game::ai_contact(float now) {
    if (receiver != AI || !contact.valid || bounced < contact_bounces() || now < contact.time)
        return;
    float target = contact.pos.x;
    contact.valid = false;
    if (ai_miss || std::fabs(ai.x - target) > C::AI_REACH)
        return;
    is_serve = false;
    float acceleration = gravity();
    Vec velocity = ai_shot(ball.pos, false, acceleration);
    ++rally;
    launch(AI, ball.pos, velocity, now, acceleration);
}
static Quat pose_quaternion(Pose pose) {
    Vec side = pose.face.cross(pose.head);
    float matrix[3][3] = {{side.x, pose.face.x, pose.head.x},
                          {side.y, pose.face.y, pose.head.y},
                          {side.z, pose.face.z, pose.head.z}};
    float trace = matrix[0][0] + matrix[1][1] + matrix[2][2];
    if (trace > 0) {
        float scale = std::sqrt(trace + 1) * 2;
        return {scale / 4, (matrix[2][1] - matrix[1][2]) / scale,
                (matrix[0][2] - matrix[2][0]) / scale, (matrix[1][0] - matrix[0][1]) / scale};
    }
    int i = 0;
    for (int index = 1; index < 3; ++index)
        if (matrix[index][index] > matrix[i][i])
            i = index;
    int j = (i + 1) % 3, k = (i + 2) % 3;
    float scale = std::sqrt(std::max(0.0f, 1 + matrix[i][i] - matrix[j][j] - matrix[k][k])) * 2;
    float q[4] = {(matrix[k][j] - matrix[j][k]) / scale, 0, 0, 0};
    q[i + 1] = scale / 4;
    q[j + 1] = (matrix[j][i] + matrix[i][j]) / scale;
    q[k + 1] = (matrix[k][i] + matrix[i][k]) / scale;
    return {q[0], q[1], q[2], q[3]};
}
static Pose blend(Pose from, Pose to, float weight) {
    Quat a = pose_quaternion(from), b = pose_quaternion(to);
    float cosine = a.w * b.w + a.x * b.x + a.y * b.y + a.z * b.z;
    if (cosine < 0) {
        b = {-b.w, -b.x, -b.y, -b.z};
        cosine = -cosine;
    }
    float left = 1 - weight, right = weight;
    if (cosine <= .9995f) {
        float angle = std::acos(clamp(cosine, -1, 1));
        left = std::sin((1 - weight) * angle) / std::sin(angle);
        right = std::sin(weight * angle) / std::sin(angle);
    }
    Quat q = Quat{a.w * left + b.w * right, a.x * left + b.x * right, a.y * left + b.y * right,
                  a.z * left + b.z * right}
                 .unit();
    return {q.rotate({0, 1, 0}), q.rotate({0, 0, 1})};
}
void Game::animate(float now) {
    if (stroke_contact < 0)
        pose = live_pose;
    else if (now < stroke_contact) {
        float weight =
            clamp((now - stroke_started) / std::max(C::PHYSICS_DT, stroke_contact - stroke_started),
                  0, 1);
        pose = blend(blend_start, Pose{}, weight * weight * (3 - 2 * weight));
    } else {
        float weight = clamp((now - stroke_contact - C::CONTACT_HOLD_S) / C::MOTION_RETURN_S, 0, 1);
        pose = blend(Pose{}, live_pose, weight * weight * (3 - 2 * weight));
    }
}
// The active seat's paddle follows its earliest incoming ball (or its landing), else drifts home.
void Game::move_paddle(float now, float dt) {
    int me = seat, pick = -1, kind = 0;
    float best = INFINITY;
    for (int f = 0; f < flights(); ++f) {
        use_flight(f);
        if (ball_seat != me || receiver != PLAYER)
            continue;
        int k = contact.valid ? 2 : state == RALLY && tracking.valid ? 1 : 0;
        float time = contact.valid ? contact.time : INFINITY;
        if (k > kind || (k && k == kind && time < best)) {
            kind = k;
            best = time;
            pick = f;
        }
    }
    Vec goal{paddle.x * .98f + home_x(me) * .02f, at_net[PLAYER] ? -C::NET_Y : C::PLAYER_Y,
             C::CONTACT_Z};
    float speed = C::PADDLE_FOLLOW_SPEED;
    if (pick >= 0) {
        use_flight(pick);
        if (kind == 2) {
            bool follow = !waiting && bounced >= contact_bounces() && now >= contact.time;
            goal = (follow ? ball.pos : contact.pos) - Vec{0, C::BALL_R + C::PADDLE_DRAW_HALF_DEPTH, 0};
            // Keep pace with the ball through the late window, so a late swing is graded and
            // sprayed instead of failing the reach check.
            if (follow)
                speed = std::max(speed, ball.vel.norm());
        } else
            goal = tracking.pos - Vec{0, C::BALL_R + C::PADDLE_DRAW_HALF_DEPTH, 0};
    }
    float step = flash > C::CONTACT_RECOVERY_S ? 0 : speed * dt;
    paddle = {toward(paddle.x, goal.x, step), toward(paddle.y, goal.y, step),
              toward(paddle.z, goal.z, step)};
}
void Game::move_cpu(float dt) {
    int me = cpu, pick = -1;
    float best = INFINITY;
    for (int f = 0; f < flights(); ++f) {
        use_flight(f);
        if (ball_cpu == me && receiver == AI && contact.valid && contact.time < best) {
            best = contact.time;
            pick = f;
        }
    }
    Vec ai_goal{ai.x * .98f + home_x(me) * .02f, at_net[AI] ? C::NET_Y : C::AI_Y, 0};
    if (pick >= 0) {
        use_flight(pick);
        ai_goal = contact.pos;
        if (ai_miss)
            ai_goal.x += std::copysign(C::AI_REACH * 1.6f, ai_goal.x == 0 ? 1.0f : ai_goal.x);
    }
    ai.x = toward(ai.x, ai_goal.x, C::AI_SPEED * dt);
    ai.y = toward(ai.y, ai_goal.y, C::AI_SPEED * dt);
}
// Step the active ball; `clock` (the first live ball) advances the rally clock.
void Game::physics(float now, float dt, bool clock) {
    int steps = std::max(1, static_cast<int>(std::nearbyint(dt / C::PHYSICS_DT)));
    for (int i = 0; i < steps; ++i) {
        if (state == RALLY && clock)
            rally_seconds += dt / steps;
        Collision event = ball_step(ball, dt / steps);
        if (state == RALLY && !done) {
            rule(event, now);
            ai_contact(now);
        }
    }
    if (state == RALLY && !done && ball.rolling)
        rule({false, true, ball.pos}, now);
    if (state == RALLY && !done &&
        (std::fabs(ball.pos.y) > C::HALF_L + 6 || std::fabs(ball.pos.x) > C::COURT_W + 6))
        finish(bounced >= 1 ? (hitter == NONE ? AI : hitter) : receiver,
               bounced >= 1 ? "MISSED" : "OUT", now);
}
void Game::update(float now, float dt, bool ready, Swing swing, Swing swing2) {
    paused = (user_paused || !ready) &&
             (state == SERVE || state == SERVE_WAIT || state == RALLY || state == POINT);
    if (paused) {
        for (int f = flights() - 1; f >= 0; --f) {
            use_flight(f);
            if (contact.valid)
                contact.time += dt;
        }
        timer += dt;
        if (second_at >= 0)
            second_at += dt;
        if (served_at >= 0)
            served_at += dt;
        cancel();
        return;
    }
    if (state == SERVE && now >= timer)
        serve(now);
    else if (state == POINT && now >= timer) {
        if (std::max(score[0], score[1]) >= C::POINTS_TO_WIN &&
            std::abs(score[0] - score[1]) >= 2) {
            state = OVER;
            say(score[0] > score[1] ? "YOU WIN!" : "CPU WINS", score[0] > score[1] ? "good" : "bad",
                now, 60);
        } else
            new_point(server(), now);
    }
    if (second_at >= 0 && now >= second_at && state == RALLY)
        second_ball(now);
    // A player's waiting serve takes their swings before an incoming ball (two-ball versus).
    bool serving[2] = {false, false};
    for (int f = 0; versus2() && f < flights(); ++f) {
        use_flight(f);
        if (waiting)
            serving[ball_seat] = true;
    }
    for (int f = 0; f < flights(); ++f) {
        activate(f);
        if ((f == 0 || has_ball) && (waiting || !serving[ball_seat]))
            accept(ball_seat ? swing2 : swing, now);
    }
    for (int f = 0; versus2() && served_at >= 0 && f < flights(); ++f) {
        activate(f); // a player who has not served is served for
        if (waiting && !pending.valid && now >= served_at + C::SERVE_AUTO_S)
            accept(relayed_swing(0, now, now, C::SERVE_AUTO_POWER, 0), now);
    }
    for (int s = 0; s < seats(); ++s) {
        use_seat(s);
        animate(now);
    }
    for (int s = 0; s < seats(); ++s) {
        use_seat(s);
        move_paddle(now, dt);
    }
    for (int c = 0; c < seats(); ++c) {
        use_cpu(c);
        move_cpu(dt);
    }
    for (int f = 0; f < flights(); ++f) {
        activate(f);
        if (waiting && pending.valid) {
            float progress = clamp((now - stroke_started) / C::SERVE_DROP_S, 0, 1);
            ball.pos.z = C::CONTACT_Z + C::SERVE_DROP_HEIGHT * (1 - progress * progress);
        }
    }
    for (int f = 0; f < flights(); ++f) {
        activate(f);
        resolve(now);
    }
    int clock = -1;
    for (int f = 0; f < flights(); ++f) {
        activate(f);
        if (has_ball && !waiting) {
            if (clock < 0)
                clock = f;
            physics(now, dt, clock == f);
        }
    }
    for (int s = 0; s < seats(); ++s) {
        use_seat(s);
        flash = std::max(0.0f, flash - dt);
    }
    rest();
}
