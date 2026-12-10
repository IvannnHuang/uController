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
            printf("%d %d\n", game.hits, !strcmp(game.feedback, "LATE"));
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
