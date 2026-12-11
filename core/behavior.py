from datetime import datetime
import random


def choose_action(pet, character, nearby, previous):
    """依据体力、时间、性格和上次动作选择下一状态。"""
    energy, mood, hunger = (pet[k] for k in ('energy', 'mood', 'hunger'))
    night = datetime.now().hour in (0, 1, 2, 3, 4, 5, 23)
    weights = {
        'idle': 5, 'blink': 2, 'walk': 9 * energy * mood / 10000,
        'run': 3 * energy * mood / 10000, 'sit': 2 + (100-energy)/19,
        'sleep': (100-energy)/30 + 5 * night,
        'eat': max(0, hunger-50)/6, 'seek': nearby,
        'special': character.get('drive', 1) * (1 + pet['special'][0]/50),
    }
    if night:
        for key in ('walk', 'run', 'seek', 'special'):
            weights[key] *= .4
    if previous in weights:
        weights[previous] *= .25
    return random.choices(list(weights), list(weights.values()))[0]

