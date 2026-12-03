"""All desktop tunables in one place. Units: metres, seconds, degrees unless noted.

Court frame: X right, Y toward the opponent, Z up; net at Y = 0, player side Y < 0.
Values marked (tune) are starting points that need real-paddle play tests.
"""

# ---- court (USA Pickleball rulebook dimensions) ----
COURT_W = 6.10            # 20 ft
COURT_L = 13.41           # 44 ft
HALF_L = COURT_L / 2
KITCHEN = 2.13            # 7 ft non-volley zone from the net
NET_H_SIDE = 0.914        # 36 in at the posts
NET_H_CENTER = 0.864      # 34 in at the centre
NET_POST_X = COURT_W / 2 + 0.30

# ---- ball physics ----
G = 9.81
BALL_R = 0.037            # 74 mm outdoor ball
RESTITUTION = 0.62        # vertical bounce ratio (rule: 30-34 in rebound from 78 in drop)
BOUNCE_FRICTION = 0.85    # horizontal speed kept per bounce
PHYSICS_DT = 1 / 240

# ---- player / contact ----
PLAYER_Y = -6.2           # where the auto-aligned paddle waits
CONTACT_Z = 0.9           # ideal contact height on the way down after the bounce
CONTACT_MAX_Y = -7.6      # beyond this the ball is out of reach
HIT_EARLY = 0.22          # s before the ideal moment a swing still counts (tune)
HIT_LATE = 0.16           # s after (tune)
PERFECT_WINDOW = 0.05
GOOD_WINDOW = 0.11
TIMING_PULL_DEG_PER_S = 45.0   # off-timing turns the shot by this much per second of error
SWING_LATENCY = 0.03      # event arrives ~one detector drop after the peak (tune)
PADDLE_FOLLOW_SPEED = 5.0 # m/s, how fast the paddle slides to the contact line

# ---- shot mapping (tune) ----
POWER_MIN_DPS = 250.0     # swing peak (perpendicular to the handle) mapped to power 0..1
POWER_MAX_DPS = 900.0
DEPTH_MIN = 3.0           # landing distance past the net at power 0
DEPTH_MAX = 6.4           # at power 1 (baseline is 6.705)
APEX_BASE = 1.7           # apex height at neutral loft
APEX_PER_LOFT_DEG = 0.06  # +10 deg face tilt up -> +0.6 m apex
APEX_MIN_ABOVE_CONTACT = 0.12
APEX_MAX = 6.0
AIM_YAW_LIMIT = 45.0
AIM_SIDELINE_DEG = 22.0    # face turned this far lands on the sideline (tune)
AIM_CENTER_PULL = 0.4      # share of the contact X kept at the target (0 = aim from centre)
AIM_LOFT_LIMIT = 40.0

# ---- paddle model ----
# Sensor axes on the paddle (body frame). Check after mounting: README "Axis check".
BODY_NORMAL = (0.0, 0.0, 1.0)  # face normal
BODY_HEAD = (0.0, 1.0, 0.0)    # handle -> head direction
YAW_RECENTER_TAU = 25.0        # s; slowly pulls aim back to centre against gyro yaw drift
YAW_RECENTER_MAX_DPS = 30.0    # only while the paddle is nearly still
FORWARD_CHECK = True           # ignore swings whose head moves away from the net (backswing)
BUTTON_LONG_S = 1.5            # long press = gyro calibration

# ---- fusion ----
FUSION_KP = 2.0                # gravity feedback gain
FUSION_GATE_DPS = 120.0        # pause gravity feedback above this rate (swings)
FUSION_GATE_G = 0.15           # and when |accel| differs from rest by more than 15 %
MAX_GAP_S = 0.25

# ---- opponent AI (tune) ----
AI_Y = 6.0
AI_SPEED = 3.6
AI_REACH = 0.9
AI_MISS_BASE = 0.05
AI_MISS_PER_MS = 0.025         # extra miss chance per m/s of ball speed above 11 m/s
AI_OUT_CHANCE = 0.05

# ---- match ----
POINTS_TO_WIN = 11
SERVE_DELAY = 1.2
POINT_PAUSE = 1.6

# ---- window / timing ----
WIDTH, HEIGHT = 1280, 720
FPS = 120
CAMERA_POS = (0.0, -10.4, 5.6)
CAMERA_TARGET = (0.0, 1.6, 0.0)
CAMERA_FOV = 52.0
PICO_USB_VID = 0x2E8A
