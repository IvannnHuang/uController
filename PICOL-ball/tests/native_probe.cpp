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
