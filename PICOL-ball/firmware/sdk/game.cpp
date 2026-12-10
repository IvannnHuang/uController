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
Contact plan_contact(Ball ball, Side side) {
    bool bounced = false;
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
            bounced = true;
            if (side == PLAYER) {
                // Leave flight time for the swing peak, recognition and assisted contact.
                float airborne = 2 * ball.vel.z / ball.gravity;
                latest_ideal = time + std::max(C::PHYSICS_DT,
                    airborne - C::HIT_LATE - C::HIT_DECISION_GRACE);
            }
        }
        if (bounced && (time >= latest_ideal || (ball.vel.z <= 0 && ball.pos.z <= C::CONTACT_Z) ||
                        (side == PLAYER ? -ball.pos.y : ball.pos.y) > std::fabs(C::CONTACT_MAX_Y)))
            return {true, time, ball.pos};
    }
    return {};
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
    return pos.z + vel.z * time - .5f * gravity * time * time - C::BALL_R >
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
void Game::cancel() {
    if (waiting && has_ball)
        ball.pos.z = C::CONTACT_Z + C::SERVE_DROP_HEIGHT;
    pending = {};
    stroke_contact = -1;
    flash = 0;
    pose = live_pose;
}
static Vec opposite_view(Vec value) {
    return {-value.x, -value.y, value.z};
}
void Game::turn_court() {
    near_is_p2 = !near_is_p2;
    std::swap(score[0], score[1]);
    Vec former_paddle = paddle;
    paddle = opposite_view(ai);
    paddle.z = C::CONTACT_Z;
    ai = opposite_view(former_paddle);
    flash = 0;
    stroke_contact = -1;
}
void Game::new_point(Side side, float now) {
    if (versus && side == AI) {
        turn_court();
        side = PLAYER;
    }
    state = SERVE;
    timer = now + C::SERVE_DELAY;
    has_ball = false;
    hitter = receiver = NONE;
    bounced = 0;
    is_serve = true;
    waiting = false;
    rally = 0;
    rally_seconds = 0;
    flight_scale = C::BALL_SPEED_SCALE;
    pending = {};
    stroke_contact = -1;
    contact = {};
    tracking = {};
    ai_miss = false;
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
    contact = plan_contact(ball, receiver);
    tracking = receiver == PLAYER && !contact.valid ? plan_player_tracking(ball) : Contact{};
    if (contact.valid)
        contact.time += now;
    if (receiver == AI && contact.valid)
        ai_miss = random() < miss_chance();
}
Vec Game::ai_shot(Vec pos, bool serving, float acceleration) {
    Vec target;
    if (random() < C::AI_OUT_CHANCE && !serving)
        target = {(random() < .5f ? -1.0f : 1.0f) * uniform(2.6f, 3.4f), uniform(-7.4f, -4), 0};
    else
        target = {uniform(-2.4f, 2.4f),
                  uniform(-C::HALF_L + .6f, serving ? -C::KITCHEN - .6f : -3.0f), 0};
    float apex = uniform(1.6f, 2.6f);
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
    if (serve_by == AI) {
        float x = random() < .5f ? -1.5f : 1.5f;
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
        ball = {{0, C::PLAYER_Y, C::CONTACT_Z + C::SERVE_DROP_HEIGHT}, {}, C::G, false};
        has_ball = true;
        paddle = ball.pos - Vec{0, C::BALL_R + C::PADDLE_DRAW_HALF_DEPTH, 0};
        contact = {true, now, {0, C::PLAYER_Y, C::CONTACT_Z}};
    }
}
void Game::accept(Swing swing, float now) {
    if (!swing.valid || pending.valid || now - swing.time > C::SWING_EVENT_MAX_AGE ||
        swing.time > now + C::PHYSICS_DT)
        return;
    if (waiting) {
        if (swing.label > 1) {
            say("Serve with a forehand or backhand", "warn", now);
            return;
        }
        error = 0;
        contact.time = now + C::SERVE_DROP_S;
    } else {
        if (state != RALLY || receiver != PLAYER || !contact.valid)
            return;
        error = swing.time - contact.time;
        if (error < -C::HIT_EARLY) {
            say("Too early", "warn", now, .7f);
            return;
        }
        if (error > C::HIT_LATE)
            return;
    }
    pending = swing;
    stroke = swing.label;
    stroke_started = now;
    blend_start = pose;
    stroke_contact = std::max(now + C::MOTION_CONTACT_BLEND_S, contact.time);
}
void Game::resolve(float now) {
    if (!pending.valid || !contact.valid || receiver != PLAYER)
        return;
    if (!waiting && now > contact.time + C::HIT_LATE + C::HIT_DECISION_GRACE) {
        pending = {};
        return;
    }
    if (now < std::max(contact.time, stroke_contact) || (!waiting && bounced != 1))
        return;
    Vec desired = ball.pos - Vec{0, C::BALL_R + C::PADDLE_DRAW_HALF_DEPTH, 0},
        delta = desired - paddle;
    bool reachable =
        std::fabs(delta.y) <= C::CONTACT_REACH &&
        std::fabs(delta.x) <= C::PADDLE_DRAW_HALF_WIDTH + C::BALL_R + C::CONTACT_ASSIST_MARGIN &&
        std::fabs(delta.z) <= C::PADDLE_DRAW_LENGTH / 2 + C::BALL_R + C::CONTACT_ASSIST_MARGIN;
    if (!reachable && !waiting)
        return;
    paddle = desired;
    impact = ball.pos;
    pose = {};
    stroke_contact = now;
    float pull = std::fabs(error) <= C::PERFECT_WINDOW ? 0 : error;
    if (stroke == 1) // Backhand reverses the timing-based placement.
        pull = -pull;
    if (!waiting && std::fabs(error) <= C::PERFECT_WINDOW)
        ++perfects;
    int profile = stroke == 2 && ball.pos.z < C::SMASH_MIN_HEIGHT ? 0 : stroke;
    const float *mapping = C::STROKE_PROFILES[profile];
    Vec target{clamp(C::STROKE_TARGET_PULL * ball.pos.x + pull * C::STROKE_TIMING_PULL,
                     -C::COURT_W / 3, C::COURT_W / 3),
               mapping[0] + (mapping[1] - mapping[0]) * pending.power, 0};
    if (waiting)
        target.y = std::max(target.y, C::KITCHEN + C::STROKE_NET_MARGIN);
    float apex = std::max(mapping[2], ball.pos.z + C::APEX_MIN_ABOVE_CONTACT),
          acceleration = gravity();
    Vec velocity = solve_launch(ball.pos, target, apex, acceleration);
    while (!clears(ball.pos, velocity, acceleration) && apex < C::APEX_MAX) {
        apex += C::STROKE_NET_MARGIN;
        velocity = solve_launch(ball.pos, target, apex, acceleration);
    }
    last_target = target;
    last_apex = apex;
    last_speed = velocity.norm();
    last_power = pending.power;
    say(waiting ? "SERVE"
        : std::fabs(error) <= C::PERFECT_WINDOW ? "PERFECT"
        : std::fabs(error) <= C::GOOD_WINDOW  ? "GOOD"
        : error < 0                           ? "EARLY"
                                              : "LATE",
        std::fabs(error) <= C::GOOD_WINDOW ? "good" : "warn", now);
    flash = C::CONTACT_HOLD_S + C::CONTACT_RECOVERY_S;
    ++hits;
    ++rally;
    is_serve = waiting;
    launch(PLAYER, ball.pos, velocity, now, acceleration);
    state = RALLY;
}
void Game::rule(Collision event, float now) {
    if (event.net && hitter != NONE) {
        end_point(hitter == PLAYER ? AI : PLAYER, "NET", now);
        return;
    }
    if (!event.bounce)
        return;
    if (!bounced) {
        if (side_of(event.position.y) != receiver)
            end_point(receiver, "Fault", now);
        else if (!in_court(event.position.x, event.position.y) ||
                 (is_serve && std::fabs(event.position.y) < C::KITCHEN))
            end_point(receiver, "OUT", now);
        else
            bounced = 1;
    } else
        end_point(receiver == PLAYER ? AI : PLAYER, receiver == PLAYER ? "MISSED" : "WINNER!", now);
}
void Game::ai_contact(float now) {
    if (receiver != AI || !contact.valid || bounced != 1 || now < contact.time)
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
void Game::update(float now, float dt, bool ready, Swing swing) {
    paused = (user_paused || !ready) &&
             (state == SERVE || state == SERVE_WAIT || state == RALLY || state == POINT);
    if (paused) {
        if (contact.valid)
            contact.time += dt;
        timer += dt;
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
    accept(swing, now);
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
    Vec goal{paddle.x * .98f, C::PLAYER_Y, C::CONTACT_Z};
    if (receiver == PLAYER && contact.valid)
        goal = (!waiting && bounced == 1 && now >= contact.time ? ball.pos : contact.pos) -
               Vec{0, C::BALL_R + C::PADDLE_DRAW_HALF_DEPTH, 0};
    else if (state == RALLY && receiver == PLAYER && tracking.valid)
        goal = tracking.pos - Vec{0, C::BALL_R + C::PADDLE_DRAW_HALF_DEPTH, 0};
    float step = flash > C::CONTACT_RECOVERY_S ? 0 : C::PADDLE_FOLLOW_SPEED * dt;
    paddle = {toward(paddle.x, goal.x, step), toward(paddle.y, goal.y, step),
              toward(paddle.z, goal.z, step)};
    Vec ai_goal{ai.x * .98f, C::AI_Y, 0};
    if (receiver == AI && contact.valid) {
        ai_goal = contact.pos;
        if (ai_miss)
            ai_goal.x += std::copysign(C::AI_REACH * 1.6f, ai_goal.x == 0 ? 1.0f : ai_goal.x);
    }
    ai.x = toward(ai.x, ai_goal.x, C::AI_SPEED * dt);
    ai.y = toward(ai.y, ai_goal.y, C::AI_SPEED * dt);
    if (waiting && pending.valid) {
        float progress = clamp((now - stroke_started) / C::SERVE_DROP_S, 0, 1);
        ball.pos.z = C::CONTACT_Z + C::SERVE_DROP_HEIGHT * (1 - progress * progress);
    }
    resolve(now);
    if (has_ball && !waiting) {
        int steps = std::max(1, static_cast<int>(std::nearbyint(dt / C::PHYSICS_DT)));
        for (int i = 0; i < steps; ++i) {
            if (state == RALLY)
                rally_seconds += dt / steps;
            Collision event = ball_step(ball, dt / steps);
            if (state == RALLY) {
                rule(event, now);
                ai_contact(now);
            }
        }
        if (state == RALLY && ball.rolling)
            rule({false, true, ball.pos}, now);
        if (state == RALLY &&
            (std::fabs(ball.pos.y) > C::HALF_L + 6 || std::fabs(ball.pos.x) > C::COURT_W + 6))
            end_point(bounced >= 1 ? (hitter == NONE ? AI : hitter) : receiver,
                      bounced >= 1 ? "MISSED" : "OUT", now);
    }
    flash = std::max(0.0f, flash - dt);
}
