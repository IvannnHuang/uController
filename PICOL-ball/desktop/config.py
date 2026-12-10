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
BALL_SPEED_SCALE = 0.70   # 30% slower flight; same spatial arcs and landing targets
G = 9.81 * BALL_SPEED_SCALE ** 2  # arcade gravity; solver and physics share this
BALL_R = 0.037            # 74 mm outdoor ball
RESTITUTION = 0.62        # vertical bounce ratio (rule: 30-34 in rebound from 78 in drop)
BOUNCE_FRICTION = 0.85    # horizontal speed kept per bounce
PHYSICS_DT = 1 / 240

# ---- player / contact ----
PLAYER_Y = -6.2           # where the auto-aligned paddle waits
CONTACT_Z = 0.9           # ideal contact height on the way down after the bounce
CONTACT_MAX_Y = -7.6      # beyond this the ball is out of reach
HIT_EARLY = 0.61          # s before the ideal moment a swing still counts (tune)
HIT_LATE = 0.56           # s after (tune)
PERFECT_WINDOW = 0.045
GOOD_WINDOW = 0.20
TIMING_PULL_DEG_PER_S = 45.0   # off-timing turns the shot by this much per second of error
SWING_LATENCY = 0.03      # event arrives ~one detector drop after the peak (tune)
PADDLE_FOLLOW_SPEED = 5.0 # m/s, how fast the paddle slides to the contact line

# ---- shot mapping (tune) ----
POWER_MIN_DPS = 250.0     # swing peak (perpendicular to the handle) mapped to power 0..1
POWER_MAX_DPS = 900.0
DEPTH_MIN = 2.65           # landing distance past the net at power 0
DEPTH_MAX = 6.0           # at power 1 (baseline is 6.705)
APEX_BASE = 1.8           # apex height at neutral loft
APEX_PER_LOFT_DEG = 0.06  # +10 deg face tilt up -> +0.6 m apex
APEX_MIN_ABOVE_CONTACT = 0.12
APEX_MAX = 6.0
AIM_YAW_LIMIT = 45.0
AIM_SIDELINE_DEG = 22.0    # face turned this far lands on the sideline (tune)
AIM_CENTER_PULL = 0.4      # share of the contact X kept at the target (0 = aim from centre)
AIM_LOFT_LIMIT = 40.0

# ---- paddle model ----
# Sensor axes on the paddle (body frame). See the axis check in docs/ref/hardware.md.
BODY_NORMAL = (0.0, 0.0, -1.0) # hitting face toward screen; +Z points toward player
BODY_HEAD = (-1.0, 0.0, 0.0)   # handle -> head direction
RECENTER_MIN_UP = 0.5         # head must be within 60 degrees of gravity-up
BUTTON_LONG_S = 1.5            # long press = gyro calibration
DEMO_MOUSE_YAW = 35.0
DEMO_MOUSE_LOFT = 30.0
DEMO_AIM_DPS = 80.0
DEMO_ROLL_DPS = 120.0
DEMO_SWING_S = 0.30
DEMO_SWING_DEG = (20.0, 60.0)  # soft and hard forward swing angles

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
AI_MISS_CAP_S = 45.0         # active rally seconds until planned misses reach the cap
AI_MISS_MAX = 0.50            # planned return miss chance at maximum rally intensity
AI_OUT_CHANCE = 0.05

# ---- match ----
POINTS_TO_WIN = 11
SERVE_DELAY = 1.2
SERVE_DROP_S = 0.20
SERVE_DROP_HEIGHT = 0.20
POINT_PAUSE = 1.6

# ---- window / timing ----
WIDTH, HEIGHT = 1280, 720
FPS = 120
CAMERA_POS = (0.0, -14.5, 6.3)
CAMERA_TARGET = (0.0, -1.5, 0.0)
CAMERA_FOV = 54.0
PADDLE_DRAW_HALF_WIDTH = 0.15
PADDLE_DRAW_LENGTH = 0.36
PADDLE_DRAW_HANDLE = 0.18
PADDLE_DRAW_HALF_DEPTH = 0.014
PADDLE_DRAW_CONTACT_OFFSET = PADDLE_DRAW_LENGTH / 2
PADDLE_DRAW_NORMAL_LENGTH = 0.35
PADDLE_VIEW_MARGIN = 20
PADDLE_VIEW_TOP = 75
PADDLE_VIEW_BOTTOM = 78
PICO_USB_VID = 0x2E8A
PICO_MICROPYTHON_PID = 0x0005
PICO_DEBUG_PROBE_PID = 0x000C

# ---- assisted contact and gentle response ----
POWER_EXPONENT = 1.8
SOFT_APEX_EXTRA = 0.65
AIM_SMOOTH_S = 0.012
AIM_DEADZONE_DEG = 1.0
CONTACT_REACH = 0.35
CONTACT_HOLD_S = 0.10
CONTACT_RECOVERY_S = 0.25
SWING_EVENT_MAX_AGE = 0.65

# Gesture rules in the calibrated paddle frame; tune with labeled physical trials.
GESTURE_START_DPS = 65.0
GESTURE_IDLE_DPS = 45.0
GESTURE_MIN_S = 0.03
GESTURE_COOLDOWN_MS = 400
GESTURE_QUIET_MS = 80
GESTURE_DROP = 0.72
STROKE_PREPARE_S = 0.18
STROKE_RECOVER_S = 0.32
STROKE_ANGLE_DEG = 42.0
STROKE_PROFILES = {
    'forehand': (3.0, 5.6, 2.4), 'backhand': (3.0, 5.4, 2.5),
    'smash': (3.5, 5.8, 1.8), 'dink': (1.5, 2.8, 2.8),
    'slice': (2.2, 4.0, 2.7), 'neutral': (3.0, 4.8, 2.6),
}
SMASH_MIN_HEIGHT = 1.4
STROKE_TARGET_PULL = 0.2
STROKE_TIMING_PULL = 4.0
STROKE_NET_MARGIN = 0.15

# Recorded motion profiles: bounded early windows keep decision latency visible.
MOTION_POINTS = 20
MOTION_WINDOW_MS = 130
MOTION_LEAD_MS = 40
MOTION_GAP_MS = 50
MOTION_WARP_BAND = 6
MOTION_ACCEL_WEIGHT = 0.35
MOTION_AMPLITUDE_WEIGHT = 0.0  # classify by motion shape and duration; peak speed still sets shot power
MOTION_DURATION_WEIGHT = 0.05
MOTION_DISTANCE_MIN = 0.24
MOTION_DISTANCE_MAX = 0.80
MOTION_DISTANCE_PADDING = 1.98  # allow 10% more shape variation than the original 1.8 padding
MOTION_MARGIN = 0.015
MOTION_EDGE_FOREHAND_SMASH_MARGIN = 0.006
# Native forehand/backhand evidence, evaluated within the existing window.
NATIVE_STROKE_SWEEP_DEG = 12.0
NATIVE_STROKE_ACCEL_G = 0.12
NATIVE_STROKE_ACCEL_MS = 45.0
MOTION_TRAIN_COUNT = 8
MOTION_NEGATIVE_COUNT = 4
MOTION_VALID_COUNT = 2
MOTION_VALID_ACCURACY = 0.8
MOTION_COUNTDOWN_S = 2.0
MOTION_CAPTURE_S = 2.5
MOTION_QUIET_LEAD_S = 0.3
MOTION_MIN_SAMPLES = 180
MOTION_GYRO_CLIP = 1950.0
MOTION_ACCEL_CLIP = 15.5
MOTION_CONTACT_BLEND_S = 0.08
MOTION_RETURN_S = 0.28

# Owner-selected live action database; additional labels remain available for collection.
MOTION_ACTIONS = ("forehand", "backhand", "smash", "dink")

# Bounded allowance for classification/transport plus contact animation.
HIT_DECISION_GRACE = 0.25
CONTACT_ASSIST_MARGIN = 0.12

CONTACT_PREDICTION_S = 6.0  # slower flights need a longer prediction horizon

# Active-rally progression; stationary serves and pauses do not advance it.
RALLY_WARMUP_S = 5.0
RALLY_MAX_DIFFICULTY_S = 45.0
RALLY_SPEED_MAX = 1.10

# Device-authoritative game runtime and transport.
DEVICE_HEARTBEAT_S = 1.0
DEVICE_HEARTBEAT_SEND_S = 0.2
DEVICE_GAME_HZ = 100
DEVICE_STATE_HZ = 20
DEVICE_EVENT_LIMIT = 4
DEVICE_LINE_LIMIT = 16384
DEVICE_INTERPOLATION_S = 1 / DEVICE_STATE_HZ
