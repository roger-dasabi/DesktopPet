import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from datetime import datetime


class Save:
    def __init__(self, directory=None):
        directory = Path(directory or Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'ChaoYuanDesktopPet')
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / 'diary.sqlite3'
        self.backup = directory / 'diary.backup.sqlite3'
        self.recovery = None

    def read(self, path):
        with closing(sqlite3.connect(path)) as conn:
            if conn.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
                raise sqlite3.DatabaseError('数据库校验失败')
            row = conn.execute('SELECT payload FROM game WHERE id=1').fetchone()
            payload = json.loads(row[0]) if row else {}
            if not isinstance(payload, dict):
                raise ValueError('存档根节点无效')
            return payload

    def load(self):
        if not self.path.exists() and not self.backup.exists():
            return {}
        try:
            return self.read(self.path if self.path.exists() else self.backup)
        except (sqlite3.DatabaseError, ValueError):
            archive = self.path.with_name(f'{self.path.stem}.damaged-{datetime.now():%Y%m%d-%H%M%S-%f}.sqlite3')
            if self.path.exists():
                self.path.rename(archive)
            self.recovery = archive
            if self.backup.exists():
                try:
                    return self.read(self.backup)
                except (sqlite3.DatabaseError, ValueError):
                    self.backup.rename(archive.with_suffix('.backup.sqlite3'))
            return {}

    def write(self, payload):
        # 先保存上一个有效版本，再以事务替换当前游戏状态。
        if self.path.exists() and self.path.stat().st_size:
            temporary = self.backup.with_suffix('.tmp')
            with closing(sqlite3.connect(self.path)) as source, closing(sqlite3.connect(temporary)) as target:
                source.backup(target)
            temporary.replace(self.backup)
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute('CREATE TABLE IF NOT EXISTS game (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)')
            conn.execute('INSERT OR REPLACE INTO game VALUES (1, ?)', (json.dumps(payload, ensure_ascii=False),))


