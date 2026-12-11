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
# Graded timing zones, signed error = swing peak - ideal moment (plan M1-P2-timing-force-hits).
PERFECT_WINDOW = 0.07     # +/- s: fast, deep, centered shot
GOOD_WINDOW = 0.18        # +/- s: normal return, timing pulls placement
OK_EARLY = 0.50           # s early / late still giving a slower, shorter return
OK_LATE = 0.40
HIT_EARLY = 0.80          # outer Rescue window: a soft lob instead of a miss (tune)
HIT_LATE = 0.56           # kept at the old late limit: contact planning reserves this flight time
RESCUE_ENABLED = 1        # 1 = Easy (Rescue lobs), 0 = Normal (OK window is the limit)
SWING_TIMING_OFFSET_S = 0.05  # ideal moment shifted by the estimated display lag (measure, then tune)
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
NET_CLEAR_MARGIN = 0.03   # m: the stepped flight runs ~1 cm below the analytic arc; flat shots need this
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
AUTO_MAXIMIZE = True        # picking a mode on the menu maximizes the window (title bar stays; F11 = full screen)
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

# Native swing detector: hits come from timing + force, never from the template classifier.
# Starting values chosen from replay of the edge-on Motion Lab recordings (not independent data).
SWING_START_DPS = 150.0     # |gyro| that opens a swing
SWING_END_FRACTION = 0.5    # swing closes when |gyro| falls below this share of its peak
SWING_MAX_S = 0.35
SWING_REFRACTORY_S = 0.12   # one physical swing cannot count twice
SWING_MIN_PEAK_DPS = 250.0  # weaker motions (waggles, adjustments) are ignored
SWING_ACCEL_LEAD_SAMPLES = 10  # dynamic-acceleration history included at swing start (50 ms)
SWING_ACCEL_MIN_G = 0.3     # dynamic acceleration |R*a - g| mapped to 0..1 (magnitude only, no integration)
SWING_ACCEL_MAX_G = 2.5
SWING_GYRO_WEIGHT = 0.5     # power blend: gyro share; acceleration gets the rest
# Stroke from the direction at the swing peak: angle = atan2(pitch about court right, yaw about court up).
SWING_SMASH_MIN_DEG = -125.0  # clearly downward swing -> smash (forehand below SMASH_MIN_HEIGHT);
SWING_SMASH_MAX_DEG = -65.0   # narrowed from -135..-55 so a downward forehand at the back stays a forehand
SWING_LIFT_MIN_DEG = 55.0     # upward lift -> dink
SWING_LIFT_MAX_DEG = 113.0
SWING_FOREHAND_YAW_SIGN = 1.0  # right-handed edge-on recordings: forehand forward swing has yaw > 0
# Game-side choice among buffered swings.
SWING_BUFFER = 4
SWING_PREFER_RATIO = 0.75   # latest swing at least this strong wins (a takeaway precedes the forward swing)
SWING_DECISION_WAIT = 0.06  # s past the ideal moment to wait for the forward swing when only a poor one is known
PERFECT_POWER_BONUS = 0.15
OK_POWER_SCALE = 0.6
RESCUE_TARGET_Y = 4.0
RESCUE_APEX = 3.4
TIMING_RING_S = 0.6         # HUD ring closes onto the ball over this lead time

# Mis-hits: spray 0..1 = max(timing error past the Good window, contact offset past the sweet spot).
# Perfect/Good timing stays in court; OK/Rescue can go wide, long or into the net (tune).
SPRAY_SIDE = 3.5            # m of sideways miss at full spray (EARLY/LATE past ~0.3 s go out)
SPRAY_LONG = 3.0            # m of extra length for late or off-center contact at full spray
SPRAY_NET_FROM = 0.5        # the net-clearance assist stops at this spray
SPRAY_SIDE_LIMIT = 1.5      # mis-hits land at most this far outside a sideline
SPRAY_LONG_LIMIT = 2.5      # and this far past the baseline
SAFE_DEPTH_MARGIN = 0.3     # Perfect/Good targets stay this far inside the baseline
SAFE_SIDE = COURT_W / 2 - 0.3  # and within this |x|, so they can angle to near the sideline
SWEET_SPOT = 0.15           # lateral contact offset (m) with no position penalty
# Net play: short balls bring a side to the kitchen line; from the third shot it volleys.
NET_Y = KITCHEN + 0.35      # where a side at the net stands (volley contact plane)
NET_ZONE_Y = KITCHEN + 1.0  # a landing or contact this close to the net counts as short
VOLLEY_MIN_Z = 0.35         # volley contact heights; outside them the ball is played after the bounce
VOLLEY_MAX_Z = 2.0
VOLLEY_FROM_SHOT = 3        # two-bounce rule: the serve and the return must bounce
VOLLEY_PUTAWAY_POWER = 0.7  # strong swing on a high volley uses the smash profile
AI_DINK_CHANCE = 0.5        # CPU dinks into the kitchen when the player is at the net
AI_VOLLEY_FAST = 6.0        # m/s horizontal: faster balls add AI_VOLLEY_MISS to a CPU volley
AI_VOLLEY_MISS = 0.08
AI_TARGET_X = 2.8           # CPU drives and deep shots aim within this |x|

# Pace and deep smashes (plan M1-P2-smash-depth-pace).
# Pace 0..1 from the swing's peak dynamic acceleration |R*a - g| (magnitude only, never integrated).
PACE_MIN_G = 0.6            # (tune with real swings)
PACE_MAX_G = 2.5
PACE_DEPTH = 1.2            # m of extra depth at full pace (Perfect/Good still clamped inside)
PACE_FLATTEN = 0.6          # share of the apex above the lowest arc removed at full pace: a faster flight
AI_PACE_FROM = 8.0          # m/s horizontal, relative to the current rally speed-up
AI_PACE_TO = 11.0
AI_PACE_MISS = 0.15         # extra CPU miss chance at AI_PACE_TO and faster
SMASH_SAFE_Y = 4.5          # |contact y| up to here a smash can never be overhit
SMASH_DEEP_Y = 5.8          # from here a smash swung too hard flies long (partly in between)
SMASH_OVERHIT_PACE = 0.85   # pace above this (about 2.2 g, the top of recorded swings) is too hard
SMASH_OVERHIT_LONG = 2.5    # m past the target at full depth and full pace: well out

# 2v2 against two CPUs and the two-ball option (plan M1-P2-doubles-two-balls).
TEAM_HOME_X = 1.5           # each teammate / CPU waits this far left or right of the center line
BALL2_DELAY = 1.2           # s after the serve until the CPU puts the second ball in play
# Two balls in player vs player (plan M1-P2-versus-two-balls): each player serves their own ball.
SERVE_AUTO_S = 3.0          # a player who has not served this long after the other is served for
SERVE_AUTO_POWER = 0.5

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
    'volley': (2.5, 5.0, 1.3),   # flat reply at the opponent's feet (plan M1-P2-out-shots-net-play)
}
SMASH_MIN_HEIGHT = 1.4
STROKE_TARGET_PULL = 0.2
STROKE_TIMING_PULL = 7.0   # m sideways per s of timing error (angle)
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
