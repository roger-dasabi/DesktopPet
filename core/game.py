from datetime import date, datetime
from itertools import combinations
import json
import random
import time


def clamp(value):
    return max(0, min(100, value))


class Game:
    def __init__(self, root, save):
        self.save = save
        for name in ('characters','settings','animations','interactions','dialogues','items','events','achievements'):
            with (root / 'data' / f'{name}.json').open(encoding='utf-8-sig') as file:
                setattr(self, name, json.load(file))
        self.state = save.load()
        defaults = dict(coins=40, pets={}, relations={}, bag={}, skins=['default'], events=[],
                        achievements=[], history=[], last_claim='', tasks={}, rewards={},
                        settings=dict(top=True, size=140, speed=100, frequency=100, ledges=False, paused=False),
                        seconds=0, total=0)
        for key, value in defaults.items():
            self.state.setdefault(key, value)
        for key, value in defaults['settings'].items():
            self.state['settings'].setdefault(key, value)
        for key, info in self.characters.items():
            pet = self.state['pets'].setdefault(key, {})
            defaults = dict(unlocked=info['cost']==0, visible=info['cost']==0, xp=0, mood=75,
                            energy=85, hunger=15, skin='default', seconds=0, count=0,
                            special=[0, 40] if key=='lingxiao' else [30, 0], action='idle')
            for field, value in defaults.items():
                pet.setdefault(field, value)
        self.pets = {key: self.state['pets'][key] for key in self.characters}
        self.options = self.state['settings']
        self.cooldowns = {}

    def write(self):
        self.save.write(self.state)

    def affection(self, first, second):
        return self.state['relations'].get(f'{first}>{second}', 0)

    def stage(self, first, second):
        score = min(self.affection(first, second), self.affection(second, first))
        if not self.romantic(first, second):
            score = min(score, 69)
        return [(n, title) for n,title in self.settings['relationship'] if n <= score][-1]

    def romantic(self, first, second):
        return any({first,second} == set(pair) for pair in self.settings['romance'])

    def allow(self, first, second, action):
        info = self.interactions.get(action)
        if info is None:
            return False
        if first == second or not all(self.pets[p]['unlocked'] and self.pets[p]['visible'] for p in (first, second)):
            return False
        if info['pair'] and {first,second} != {'lingxiao','baixian'}:
            return False
        if info['initiator'] and first != info['initiator']:
            return False
        if action in ('kiss','hold','nap','sneak_kiss') and not self.romantic(first, second):
            return False
        if self.stage(first, second)[0] < info['min']:
            return False
        token = self.token(first, second, action)
        return time.monotonic() >= self.cooldowns.get(token, 0)

    def token(self, first, second, action):
        return '/'.join([*sorted((first,second)), action])

    def interaction_item(self, action, gift_item=None):
        item = self.interactions[action]['item']
        if gift_item is None:
            return item
        if action == 'gift' and (gift_item == item or self.items.get(gift_item, {}).get('giftable')):
            return gift_item
        raise ValueError('不支持的赠送道具')

    def interact(self, first, second, action, automatic=False, gift_item=None):
        if not self.allow(first, second, action):
            return False
        info = self.interactions[action]
        item = self.interaction_item(action,gift_item)
        if item and not automatic:
            if not self.spend_item(item):
                return False
        token = self.token(first, second, action)
        self.cooldowns[token] = time.monotonic() + info['cooldown']
        for p, q, delta in zip((first,second),(second,first),info['delta']):
            self.state['relations'][f'{p}>{q}'] = clamp(self.affection(p,q)+delta)
            pet = self.pets[p]
            pet['mood'] = clamp(pet['mood'] + info['mood'])
            pet['energy'] = clamp(pet['energy'] - info['energy'])
            if action=='meal':
                pet['hunger'] = clamp(pet['hunger']-24)
            pet['count'] += 1
            pet['xp'] += 8
        if action in ('prank','duel'):
            self.pets['lingxiao']['special'][0] = clamp(self.pets['lingxiao']['special'][0]+8)
            self.pets['baixian']['special'][1] = clamp(self.pets['baixian']['special'][1]+5)
        if action=='duel':
            self.pets['lingxiao']['special'][1] = clamp(self.pets['lingxiao']['special'][1]+2)
        if action=='prank':
            self.pets['baixian']['special'][0] = clamp(self.pets['baixian']['special'][0]+4)
        now = int(time.time())
        if now >= self.state['rewards'].get('interaction', 0):
            self.state['coins'] += 3
            self.state['rewards']['interaction'] = now + 30
        self.task('interactions')
        self.state['total'] += 1
        self.state['history'] = [[first,second,action,now], *self.state['history']][:200]
        self.check_achievements()
        return True

    def take_coins(self, price):
        if self.state['coins'] < price:
            return False
        self.state['coins'] -= price
        return True

    def unlock(self, key):
        pet = self.pets[key]
        if pet['unlocked'] or not self.take_coins(self.characters[key]['cost']):
            return False
        pet.update(unlocked=True, visible=True)
        self.check_achievements()
        return True

    def buy(self, item):
        info = self.items.get(item)
        if info is None or not info.get('for_sale', True):
            return False
        if info['type']=='skin' and item in self.state['skins']:
            return False
        if not self.take_coins(info['price']):
            return False
        if info['type']=='skin':
            self.state['skins'].append(item)
        else:
            bag = self.state['bag']
            bag[item] = bag.get(item,0)+1
        return True

    def spend_item(self, item):
        if self.state['bag'].get(item,0) <= 0:
            return False
        self.state['bag'][item] -= 1
        return True

    def use(self, key, item):
        pet = self.pets[key]
        if not pet['unlocked'] or item=='gift' or not self.spend_item(item):
            return False
        info = self.items[item]
        if info['type']=='food':
            pet['hunger'] = clamp(pet['hunger']-30)
            pet['energy'] = clamp(pet['energy']+8)
            self.state['coins'] += info.get('reward_coins',0)
        else:
            pet['mood'] = clamp(pet['mood']+20)
        return True

    def claim(self):
        today = date.today().isoformat()
        if self.state['last_claim'] == today:
            return False
        self.state.update(last_claim=today, coins=self.state['coins']+25)
        return True

    def task(self, key, amount=1):
        today = date.today().isoformat()
        if self.state['tasks'].get('day') != today:
            self.state['tasks'] = dict(day=today, interactions=0, seconds=0, claimed=[])
        self.state['tasks'][key] += amount

    def claim_task(self, key):
        self.task(key,0)
        tasks = self.state['tasks']
        if key in tasks['claimed'] or tasks[key] < {'interactions':3,'seconds':180}[key]:
            return False
        tasks['claimed'].append(key)
        self.state['coins'] += 20
        return True

    def minute(self, active):
        if not active:
            return
        self.state['seconds'] += 60
        self.state['coins'] += 2
        self.task('seconds',60)
        for key in active:
            pet = self.pets[key]
            pet['seconds'] += 60
            pet['hunger'] = clamp(pet['hunger']+3)
            pet['energy'] = clamp(pet['energy'] + (8 if pet['action'] in ('sleep','sit') else -2))
            pet['mood'] = clamp(pet['mood']-(pet['hunger']>=75))
        self.check_achievements()

    def check_achievements(self):
        values = self.state | dict(unlocked=sum(p['unlocked'] for p in self.pets.values()), stories=len(self.state['events']))
        for info in self.achievements:
            if values[info['field']] >= info['goal'] and info['id'] not in self.state['achievements']:
                self.state['achievements'].append(info['id'])
                self.state['coins'] += 15

    def event(self, visible):
        pair = ('lingxiao','baixian')
        if not set(pair) <= set(visible):
            return None
        for event in self.events:
            if (event['id'] in self.state['events'] or
                event['after'] and event['after'] not in self.state['events'] or
                self.stage(*pair)[0] < event['min'] or
                min(self.pets[key]['count'] for key in pair) < event['count'] or
                self.pets[pair[0]]['special'][0] < event['special'] or
                event['night'] and datetime.now().hour not in (22,23,0,1,2,3,4,5)):
                continue
            if random.random() < .5:
                self.state['events'].append(event['id'])
                self.state['coins'] += event['reward']
                self.check_achievements()
                return event
        return None

