"""Ordered protocol-v3 state fields; parent: Pico plan; status: shared wire schema."""
MATCH_FIELDS = ('ai_pos', 'best_rally', 'bounced', 'contact', 'contact_flash',
                'display_pose', 'feedback', 'flight_speed_scale', 'impact_position',
                'last_power', 'last_shot', 'paddle_pos', 'paused', 'rally', 'receiver',
                'score', 'state', 'user_paused', 'waiting_serve', 'server',
                'rally_intensity', 'cpu_miss_chance', 'shot_gravity', 'ball', '_pending_swing')


def config_id(*, include_stroke_gate=True, edge_on=False, amplitude_weight=None, include_pair_margin=True):
    import hashlib
    import json
    from . import config
    values = {name: getattr(config, name) for name in dir(config) if name.isupper()}
    if not include_stroke_gate:
        # Firmware from before the native stroke gate uses the same wire format.
        for name in ('NATIVE_STROKE_SWEEP_DEG', 'NATIVE_STROKE_ACCEL_G', 'NATIVE_STROKE_ACCEL_MS'):
            del values[name]
    if edge_on:
        values['READY_POSE'] = 'edge-on-face-right'
    if amplitude_weight is not None:
        values['MOTION_AMPLITUDE_WEIGHT'] = amplitude_weight
    if not include_pair_margin:
        del values['MOTION_EDGE_FOREHAND_SMASH_MARGIN']
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


def compatible_config_ids():
    # The previous speed penalty changes recognition scores, with the same wire format.
    return {config_id(), config_id(edge_on=True),
            config_id(include_pair_margin=False), config_id(edge_on=True, include_pair_margin=False),
            config_id(amplitude_weight=0.05, include_pair_margin=False),
            config_id(edge_on=True, amplitude_weight=0.05, include_pair_margin=False),
            config_id(include_stroke_gate=False, amplitude_weight=0.05, include_pair_margin=False)}
