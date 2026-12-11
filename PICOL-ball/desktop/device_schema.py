"""Ordered protocol-v3 state fields; parent: Pico plan; status: shared wire schema."""
MATCH_FIELDS = ('ai_pos', 'best_rally', 'bounced', 'contact', 'contact_flash',
                'display_pose', 'feedback', 'flight_speed_scale', 'impact_position',
                'last_power', 'last_shot', 'paddle_pos', 'paused', 'rally', 'receiver',
                'score', 'state', 'user_paused', 'waiting_serve', 'server',
                'rally_intensity', 'cpu_miss_chance', 'shot_gravity', 'ball', '_pending_swing')


# Fingerprints of earlier firmware with the same wire format (classifier-gated hits, up to
# the 2026-12-10 edge-on install, the timing-and-force build, the net-play and pace builds).
# They still render; hits follow their own firmware rules.
LEGACY_CONFIG_IDS = frozenset((
    '28e0b25293ec69250a8f489288070a7c01b92ee5dc29ab3dad74a0b642d26b95',
    '45c8f2f3e3b4a7939977325de8faacea2292c7e69d17b29d1bd64e93c47fec79',
    '73962a37ec7a976a762e72df293dfe31104d02cf7e0a4717925dcc6fe7d0bc59',
    '870aaf73090c4376c7eb3357e40e81e079173be35e9795852cd159302c3ec306',
    '9be876e4b65d0b6ce89a8974cb6652022af1d0cb8584083e2dbbc88e0e935800',
    'b33720f391e0dc0174226c8968aafeebe4c1d5ba38324c1a601b65cb9db7135f',
    'd50e93d6c03cafef553dc75323424e6e13c04cb75c728264d712f0c27ac7d3a0',
    '8225f9b692a62f1c506a651ea3a2037382911b4502d1a4d517aa7ace646455a2',
    '1222d6caa10a33eb9887017e25113678974f6a4106430943d2b04385881759a6',
    '152c86e421740c203be60eed5aba34d1bf534e0a625c3c99ac6150f399d9b0f4',
    '9b4e81d13c5e5bdf2ca2032f63b3ace39e0d0b1e402f7633a57d0c4c63e558dc',
    '4f4d007990f0311083ff3a5ed3220d3cb23f6e6f918a643ec38913a5250b4f3e',
    '50d986afc2fd3e2d46f0ad09694b7c3b4ad4617d42b94d30cc7e5cf4f9ab1f25',
    '9d8f38031193457c7bdcd2d00aad415b0c9401919c0092d7ec89ba3d8fbcdff2',
    '048c8f4838ed8d277fdb5c4934f7697f03e29b2d0c2c3e4d0b6b02813c91ed60'))


def config_id(*, edge_on=False):
    import hashlib
    import json
    from . import config
    values = {name: getattr(config, name) for name in dir(config) if name.isupper()}
    if edge_on:
        values['READY_POSE'] = 'edge-on-face-right'
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


def compatible_config_ids():
    return {config_id(), config_id(edge_on=True)} | LEGACY_CONFIG_IDS
