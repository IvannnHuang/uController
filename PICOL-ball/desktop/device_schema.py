"""Ordered protocol-v3 state fields; parent: Pico plan; status: shared wire schema."""
MATCH_FIELDS = ('ai_pos', 'best_rally', 'bounced', 'contact', 'contact_flash',
                'display_pose', 'feedback', 'flight_speed_scale', 'impact_position',
                'last_power', 'last_shot', 'paddle_pos', 'paused', 'rally', 'receiver',
                'score', 'state', 'user_paused', 'waiting_serve', 'server',
                'rally_intensity', 'cpu_miss_chance', 'shot_gravity', 'ball', '_pending_swing')


def config_id():
    import hashlib
    import json
    from . import config
    values = {name: getattr(config, name) for name in dir(config) if name.isupper()}
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()
