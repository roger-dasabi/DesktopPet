from pathlib import Path

import pytest

from core.game import Game
from core.save import Save
from core.behavior import choose_action

ROOT = Path(__file__).resolve().parents[1]
PAIR = ('lingxiao','baixian')


@pytest.fixture
def game(tmp_path):
    return Game(ROOT,Save(tmp_path))


def test_asymmetric_affection_and_cooldown(game):
    assert game.interact(*PAIR,'chat')
    assert game.affection(*PAIR)==4
    assert game.affection(*reversed(PAIR))==3
    assert not game.interact(*reversed(PAIR),'chat')
    assert game.pets[PAIR[0]]['xp']==8


def test_relationship_gate(game):
    game.state['relations']['lingxiao>baixian']=100
    assert not game.allow(*PAIR,'kiss')
    game.state['relations']['baixian>lingxiao']=90
    assert game.stage(*PAIR)==(90,'恋人')
    assert game.allow(*PAIR,'kiss')
    assert game.allow(*PAIR,'hug')
    assert not game.allow(*PAIR,'prank')
    assert game.allow(*reversed(PAIR),'prank')


def test_legacy_characters_are_not_in_current_roster(tmp_path):
    save = Save(tmp_path)
    save.write({'pets': {'moyun': {'unlocked': True, 'visible': True}}})
    game = Game(ROOT, save)
    assert tuple(game.characters) == PAIR
    assert set(game.pets) == set(PAIR)
    game.write()
    assert save.load()['pets']['moyun']['unlocked']


def test_shop_consumption_and_reward_cap(game):
    assert not game.interact(*PAIR,'gift')
    assert game.buy('gift')
    assert game.interact(*PAIR,'gift')
    assert game.state['bag']['gift']==0
    balance = game.state['coins']
    assert game.interact(*PAIR,'hi')
    assert game.state['coins']==balance
    assert game.buy('food')
    assert game.use(PAIR[0],'food')
    assert game.pets[PAIR[0]]['hunger']==0


def test_daily_tasks(game):
    assert game.claim()
    assert not game.claim()
    for _ in range(3):
        game.minute(PAIR)
    assert game.claim_task('seconds')
    assert not game.claim_task('seconds')
    assert game.pets[PAIR[0]]['seconds']==180


def test_event_conditions(game,monkeypatch):
    monkeypatch.setattr('core.game.random.random',lambda:0)
    assert game.event(PAIR) is None
    assert game.interact(*PAIR,'duel')
    assert game.event([PAIR[0]]) is None
    assert game.event(PAIR)['id']=='first'
    assert game.event(PAIR) is None


def test_save_restore_and_archive(game):
    assert game.interact(*PAIR,'hi')
    game.write()
    game.claim()
    game.write()
    assert Game(ROOT,game.save).state==game.state
    game.save.path.write_bytes(b'broken')
    restored = Game(ROOT,game.save)
    assert restored.affection(*PAIR)==4
    assert restored.state['last_claim']==''
    assert game.save.recovery.read_bytes()==b'broken'


def test_bad_backup_without_main(tmp_path):
    save = Save(tmp_path)
    save.backup.write_bytes(b'broken')
    assert save.load()=={}
    assert list(tmp_path.glob('*.backup.sqlite3'))


def test_behavior_weight(game,monkeypatch):
    def choose(keys, weights):
        values = dict(zip(keys,weights))
        assert values['sleep']>values['run']
        assert values['eat']>0
        return ['sleep']
    monkeypatch.setattr('core.behavior.random.choices',choose)
    p = game.pets[PAIR[0]]
    p.update(energy=3,hunger=95)
    assert choose_action(p,game.characters[PAIR[0]],0,'walk')=='sleep'


def test_dialogue_coverage(game):
    assert all(len(set(game.dialogues[p]))>=30 for p in PAIR)
    assert set(game.interactions)==set(game.dialogues['pairs'])
    assert all(info['animation'] in game.animations for info in game.interactions.values())



def test_retired_shop_item_and_interactions(game):
    removed = {'embrace', 'confess', 'jealous', 'comfort', 'argue', 'calm', 'spar'}
    assert not (removed & game.interactions.keys())
    assert not any(game.interact(*PAIR, action) for action in removed)
    assert set(game.interactions) >= {'hug', 'kiss', 'duel'}
    balance = game.state['coins']
    assert not game.buy('dye')
    assert game.state['coins'] == balance
    game.state['skins'].append('dye')
    game.write()
    restored = Game(ROOT, game.save)
    assert 'dye' in restored.state['skins']
    assert restored.items['dye']['type'] == 'skin'
