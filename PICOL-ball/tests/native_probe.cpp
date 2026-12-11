// Host executable exposes native kernels for synthetic differential tests.
// Parent: Pico plan. Next: independent physical validation.
#include "game.hpp"
#include <cstdio>
#include <cstring>
int main(int argc, char **argv) {
    if (argc > 1 && !strcmp(argv[1], "fusion")) {
        Motion motion;
        float t, ax, ay, az, gx, gy, gz;
        while (scanf("%f %f %f %f %f %f %f", &t, &ax, &ay, &az, &gx, &gy, &gz) == 7) {
            motion.sample(t, {ax, ay, az}, {gx, gy, gz});
            printf("%.9g %.9g %.9g %.9g %d\n", motion.q.w, motion.q.x, motion.q.y, motion.q.z,
                   motion.calibrated);
        }
    } else if (argc > 1 && !strcmp(argv[1], "edge-ready")) {
        Motion motion;
        motion.q = {.5f, .5f, .5f, -.5f};
        motion.calibrated = true;
        motion.calibrating = false;
        if (!motion.recenter(true))
            return 1;
        printf("%.9g %.9g %.9g %.9g %.9g %.9g\n", motion.pose.face.x, motion.pose.face.y,
               motion.pose.face.z, motion.pose.head.x, motion.pose.head.y, motion.pose.head.z);
        motion.last = 0;
        motion.sample(.005f, {-1, 0, 0}, {});
        printf("%.9g %.9g %.9g\n", motion.pose.face.x, motion.pose.face.y, motion.pose.face.z);
        motion.sample(1, {-1, 0, 0}, {});
        printf("%d\n", motion.centered);
    } else if (argc > 1 && !strcmp(argv[1], "motion")) {
        Motion motion;
        float t, ax, ay, az, gx, gy, gz;
        while (scanf("%f %f %f %f %f %f %f", &t, &gx, &gy, &gz, &ax, &ay, &az) == 7) {
            Swing swing = motion.segment(t / 1000, {ax, ay, az}, {gx, gy, gz});
            while (motion.inference_active)
                swing = motion.recognize_step();
            if (swing.valid)
                printf("%d %.9g %.9g\n", swing.label, swing.time, swing.peak);
        }
    } else if (argc > 1 && !strcmp(argv[1], "detect")) {
        // Rows: t_s gx gy gz ax ay az in an identity (already recentered) frame.
        Motion motion;
        float t, ax, ay, az, gx, gy, gz;
        while (scanf("%f %f %f %f %f %f %f", &t, &gx, &gy, &gz, &ax, &ay, &az) == 7) {
            Swing swing = motion.detect(t, {ax, ay, az}, {gx, gy, gz});
            if (swing.valid)
                printf("%d %.9g %.9g %.9g %.9g\n", swing.label, swing.time, swing.peak,
                       swing.power, swing.accel);
        }
    } else if (argc > 1 && !strcmp(argv[1], "relay")) {
        // A Player 2 swing relayed without and with its peak must still return the ball.
        for (float peak : {0.f, 600.f}) {
            Game g;
            g.state = RALLY;
            g.is_serve = false;
            Vec origin{0, 6, .9f};
            g.launch(AI, origin, solve_launch(origin, {0, -4.5f, 0}, 2.5f, C::G), 0, C::G);
            float time = g.ideal();
            bool sent = false;
            for (int tick = 1; tick < 800 && g.state == RALLY && !g.hits; ++tick) {
                float now = tick * .005f;
                Swing swing;
                if (!sent && now >= time + .1f) {
                    swing = relayed_swing(0, time, now, .5f, peak);
                    sent = true;
                }
                g.update(now, .005f, true, swing);
            }
            printf("%d\n", g.hits);
        }
    } else if (argc > 1 && !strcmp(argv[1], "label")) {
        float yaw, pitch;
        while (scanf("%f %f", &yaw, &pitch) == 2)
            printf("%d\n", swing_label(yaw, pitch));
    } else if (argc > 1 && !strcmp(argv[1], "zones")) {
        // One incoming ball per row: swing peaks relative to the ideal moment, then the result.
        float first, second;
        while (scanf("%f %f", &first, &second) == 2) {
            Game g;
            g.state = RALLY;
            g.is_serve = false;
            Vec origin{0, 6, .9f};
            g.launch(AI, origin, solve_launch(origin, {0, -4.5f, 0}, 2.5f, C::G), 0, C::G);
            float ideal = g.ideal();
            Swing takeaway{first > -9, 1, 400, ideal + first, 0, .2f};
            Swing forward{second > -9, 0, 600, ideal + second, 0, .5f};
            for (int tick = 1; tick < 800 && g.state == RALLY && !g.hits; ++tick) {
                float now = tick * .005f;
                Swing swing;
                for (Swing *s : {&takeaway, &forward})
                    if (s->valid && now >= s->time + .04f) {
                        swing = *s;
                        s->valid = false;
                        break;
                    }
                g.update(now, .005f, true, swing);
            }
            const char *names[] = {"PERFECT", "GOOD", "EARLY", "LATE", "SAVED!", "TOO EARLY", "MISSED"};
            int code = -1;
            for (int i = 0; i < 7; ++i)
                if (!strcmp(g.feedback, names[i]))
                    code = i;
            printf("%d %d %.6f %d\n", g.hits, g.stroke, g.error, code);
        }
    } else if (argc > 1 && !strcmp(argv[1], "shot")) {
        // Rows: contact y, contact z, stroke label, swing accel (g), offset from the ideal moment.
        float y, z, accel, offset;
        int label;
        while (scanf("%f %f %d %f %f", &y, &z, &label, &accel, &offset) == 5) {
            Game g;
            g.state = RALLY;
            g.receiver = PLAYER;
            g.bounced = 1;
            g.ball.pos = {0, y, z};
            g.paddle = g.ball.pos - Vec{0, C::BALL_R + C::PADDLE_DRAW_HALF_DEPTH, 0};
            g.contact = {true, 1, g.ball.pos};
            float time = g.ideal() + offset;
            g.accept({true, label, 500, time, time, .5f, accel}, std::max(1.0f, time));
            g.choose(std::max(time, g.ideal() + C::SWING_DECISION_WAIT));
            g.resolve(std::max(g.stroke_contact, 1.0f));
            printf("%d %.6f %.6f %.6f %.6f %.6f %.6f %.6f %.6f %.6f %.6f %.6f\n", g.hits, g.last_target.x,
                   g.last_target.y, g.last_apex, g.last_speed, g.ball.pos.x, g.ball.pos.y, g.ball.pos.z,
                   g.ball.vel.x, g.ball.vel.y, g.ball.vel.z, g.ball.gravity);
        }
    } else if (argc > 1 && !strcmp(argv[1], "spray")) {
        // One incoming ball per row; a single forward swing at ideal + offset. Prints the shot.
        float offset;
        while (scanf("%f", &offset) == 1) {
            Game g;
            g.state = RALLY;
            g.is_serve = false;
            Vec origin{0, 6, .9f};
            g.launch(AI, origin, solve_launch(origin, {0, -4.5f, 0}, 2.5f, C::G), 0, C::G);
            Swing forward{true, 0, 600, g.ideal() + offset, 0, .5f};
            for (int tick = 1; tick < 800 && g.state == RALLY && !g.hits; ++tick) {
                float now = tick * .005f;
                Swing swing;
                if (forward.valid && now >= forward.time + .04f) {
                    swing = forward;
                    forward.valid = false;
                }
                g.update(now, .005f, true, swing);
            }
            printf("%d %.6f %.6f %.6f %.6f %.6f %.6f %.6f %.6f %.6f %.6f\n", g.hits, g.last_target.x,
                   g.last_target.y, g.last_apex, g.ball.pos.x, g.ball.pos.y, g.ball.pos.z, g.ball.vel.x,
                   g.ball.vel.y, g.ball.vel.z, g.ball.gravity);
        }
    } else if (argc > 1 && !strcmp(argv[1], "volley")) {
        // Rows: earlier shots, player at net, target y, apex, swing (1) or not (0).
        int shots, net, swing_on;
        float target_y, apex;
        while (scanf("%d %d %f %f %d", &shots, &net, &target_y, &apex, &swing_on) == 5) {
            Game g;
            g.state = RALLY;
            g.is_serve = false;
            g.shots = shots;
            g.at_net[PLAYER] = net;
            g.paddle = {.3f, net ? -C::NET_Y : C::PLAYER_Y, C::CONTACT_Z};
            Vec origin{.3f, 2.6f, .9f};
            g.launch(AI, origin, solve_launch(origin, {.3f, target_y, 0}, apex, C::G), 0, C::G);
            Contact plan = g.contact;
            bool planned_net = g.at_net[PLAYER];
            Swing forward{swing_on != 0, 0, 600, g.ideal(), 0, .5f};
            for (int tick = 1; tick < 1200 && g.state == RALLY && !g.hits; ++tick) {
                float now = tick * .005f;
                Swing swing;
                if (forward.valid && now >= forward.time + .04f) {
                    swing = forward;
                    forward.valid = false;
                }
                g.update(now, .005f, true, swing);
            }
            printf("%d %d %.6f %.6f %d %d %d %d %d\n", plan.valid, plan.volley, plan.pos.y, plan.pos.z,
                   planned_net, g.hits, g.score[0], g.score[1], g.at_net[PLAYER]);
        }
    } else if (argc > 1 && !strcmp(argv[1], "ball")) {
        Ball ball{{.2f, -6, .9f}, {.1f, 4, 3}, C::G, false};
        for (int i = 0; i < 1000; ++i) {
            Collision collision = ball_step(ball, .01f);
            printf("%.9g %.9g %.9g %d %d\n", ball.pos.x, ball.pos.y, ball.pos.z, collision.net,
                   collision.bounce);
        }
    } else if (argc > 1 && !strcmp(argv[1], "duel")) {
        Game game;
        game.versus = true;
        game.start(0);
        int best = 0, servers = 0, hitters = 0;
        for (int i = 0; i < 20000 && servers != 3; ++i) {
            float now = i * .01f;
            Swing swing;
            if (game.waiting) servers |= 1 << game.near_is_p2;
            if (game.waiting || (game.rally < 5 && game.contact.valid && now >= game.contact.time))
                swing = {true, 0, 500, now, now, .5f};
            int hits = game.hits;
            bool side = game.near_is_p2;
            game.update(now, .01f, true, swing);
            if (game.hits > hits && game.near_is_p2 != side) hitters |= 1 << side;
            best = std::max(best, game.rally);
        }
        printf("%d %d %d %d\n", best, servers, hitters, game.score[0]+game.score[1]);
    } else if (argc > 1 && (!strcmp(argv[1], "direction") || !strcmp(argv[1], "backhand_direction"))) {
        int stroke = !strcmp(argv[1], "backhand_direction") ? 1 : 0;
        for (bool p2 : {false, true}) {
            for (float error : {-.3f, -.15f, .02f, .15f, .3f}) {
                Game g;
                g.versus = true;
                g.near_is_p2 = p2;
                g.state = RALLY;
                g.receiver = PLAYER;
                g.bounced = 1;
                g.ball.pos = {0, C::PLAYER_Y, C::CONTACT_Z};
                g.contact = {true, 1, g.ball.pos};
                g.accept({true, stroke, 500, 1+error, 1+error, .5f}, 1+error);
                g.choose(std::max(1 + error, g.ideal() + C::SWING_DECISION_WAIT));
                g.resolve(g.stroke_contact);
                // launch rotates to the opponent's frame. Recover the hitter's view.
                printf("%d %.6f %.6f\n", g.hits, g.last_target.x, -g.ball.vel.x);
            }
        }
    } else if (argc > 1 && !strcmp(argv[1], "late_return")) {
        for (float delay : {.53f, .65f}) {
            Game game;
            game.state = RALLY;
            game.is_serve = false;
            Vec origin{0, 6, .9f};
            game.launch(AI, origin, solve_launch(origin, {1, -4.5f, 0}, 2.5f, C::G), 0, C::G);
            float peak = game.contact.time + delay;
            bool sent = false;
            for (int tick = 1; tick < 600 && !game.hits && game.state == RALLY; ++tick) {
                float now = tick * .01f;
                Swing swing;
                if (!sent && now >= peak + .13f) {
                    swing = {true, 1, 500, peak, now, .5f};
                    sent = true;
                }
                game.update(now, .01f, true, swing);
            }
            printf("%d %d\n", game.hits, !strcmp(game.feedback, "SAVED!"));
        }
    } else if (argc > 1 && !strcmp(argv[1], "tracking")) {
        for (Vec target : {Vec{1.5f,-5,0}, Vec{3.2f,-5,0}, Vec{-3.2f,-5,0}, Vec{1.5f,-8,0}}) {
            Game game;
            game.state = RALLY;
            game.is_serve = false;
            Vec origin{0,6,.9f};
            game.launch(AI, origin, solve_launch(origin,target,2.5f,C::G),0,C::G);
            game.update(.05f,.05f,true);
            printf("%d %.9g %.9g %.9g ", game.contact.valid, game.paddle.x,
                   game.tracking.pos.x, game.tracking.pos.y);
            for (int i=2; i<1000 && game.state==RALLY; ++i) {
                float now=i*.01f;
                game.update(now,.01f,true,{true,0,500,now,now,.5f});
            }
            printf("%d %d %d %d\n", game.score[0], game.score[1], game.hits, game.tracking.valid);
        }
    } else if (argc > 1 && !strcmp(argv[1], "miss_rates")) {
        Game game;
        for (float seconds : {0.f, 5.f, 15.f, 25.f, 35.f, 45.f, 100.f}) {
            game.rally_seconds = seconds;
            int misses = 0;
            for (int i = 0; i < 100000; ++i)
                misses += game.random() < game.miss_chance();
            printf("%.9g %.9g %d\n", seconds, game.miss_chance(), misses);
        }
    } else if (argc > 1 && !strcmp(argv[1], "serve")) {
        for (int label = 0; label < 2; ++label) {
            Game game;
            game.start(0);
            game.update(1, 0, true, {true, label, 500, 1, 1, .5f});
            game.update(1 + C::SERVE_DROP_S / 2, 0, true);
            printf("%.9g %d ", game.ball.pos.z, game.hits);
            game.update(1 + C::SERVE_DROP_S * .9f, 0, true);
            printf("%d ", game.hits);
            game.update(2, 0, false);
            game.update(3, 0, true);
            printf("%.9g %d ", game.ball.pos.z, game.hits);
            game.update(4, 0, true, {true, label, 500, 4, 4, .5f});
            game.update(4 + C::SERVE_DROP_S + .001f, 0, true);
            printf("%.9g %d\n", game.ball.pos.z, game.hits);
        }
    } else if (argc > 3 && !strcmp(argv[1], "multi")) {
        // Team, two-ball and two-ball versus autoplay: each seat swings at its own incoming ball
        // (plans M1-P2-doubles, M1-P2-versus-two-balls). Args: team balls [frames] [versus].
        Game game;
        game.versus = argc > 5 && atoi(argv[5]) != 0;
        game.set_mode(atoi(argv[2]) != 0, atoi(argv[3]));
        game.live_pose = {};
        game.set_live(1, {});
        game.start(0);
        int frames = argc > 4 ? atoi(argv[4]) : 3000;
        for (int i = 0; i < frames; ++i) {
            float now = i * .01f;
            Swing swings[2]{};
            for (int f = 0; f < game.flights(); ++f) {
                game.activate(f);
                if (game.waiting ||
                    (game.has_ball && game.receiver == PLAYER && game.contact.valid && now >= game.contact.time))
                    swings[game.ball_seat] = {true, 0, 500, now, now, .5f};
            }
            game.rest();
            game.update(now, .01f, true, swings[0], swings[1]);
            printf("%d %d %d %d %d", game.state, game.score[0], game.score[1], game.hits, game.rally);
            for (int f = 0; f < 2; ++f) {
                if (f < game.flights())
                    game.activate(f);
                bool live = f < game.flights() && game.has_ball;
                printf(" %d %d %d %d %d %.9g %.9g %.9g", live, game.done, game.won, game.ball_seat,
                       game.ball_cpu, live ? game.ball.pos.x : 0.0f, live ? game.ball.pos.y : 0.0f,
                       live ? game.ball.pos.z : 0.0f);
            }
            game.rest();
            printf(" %.9g %.9g %.9g %.9g\n", game.paddle.x, game.other_seat.paddle.x, game.ai.x,
                   game.other_cpu.ai.x);
        }
    } else {
        Game game;
        game.live_pose = {};
        game.start(0);
        for (int i = 0; i < 12000; ++i) {
            float now = i * .01f;
            Swing swing;
            if (game.waiting ||
                (game.receiver == PLAYER && game.contact.valid && now >= game.contact.time))
                swing = {true, 0, 500, now, now, .5f};
            game.update(now, .01f, true, swing);
            printf("%d %d %d %d %d %.9g %.9g %.9g\n", game.state, game.score[0], game.score[1],
                   game.hits, game.rally, game.ball.pos.x, game.ball.pos.y, game.ball.pos.z);
        }
    }
}
