"""Exchange a standalone Study Studio SQLite snapshot with a private GitHub repository."""

import argparse
import base64
from contextlib import closing
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from PySide6.QtCore import QCoreApplication, QLockFile


OWNER = 'svetonosniy88'
REPO = f'{OWNER}/study-studio-data'
DATABASE = 'learning.sqlite3'
BRANCH = 'main'


class SyncError(Exception):
    pass


class GitHub:
    def __init__(self):
        result = subprocess.run(
            ['git', '-c', f'safe.directory={Path.cwd().as_posix()}', 'credential', 'fill'],
            input=f'protocol=https\nhost=github.com\nusername={OWNER}\n\n',
            env={**os.environ, 'GIT_TERMINAL_PROMPT': '0', 'GCM_INTERACTIVE': 'Never'},
            capture_output=True, text=True, encoding='utf-8',
        )
        credentials = dict(line.split('=', 1) for line in result.stdout.splitlines() if '=' in line)
        if result.returncode or not credentials.get('password'):
            raise SyncError('Войдите в GitHub через Git Credential Manager на этом устройстве.')
        self.headers = {
            'Authorization': 'Bearer ' + credentials['password'],
            'Accept': 'application/vnd.github+json',
            'User-Agent': 'StudyStudio-sync',
            'Content-Type': 'application/json',
        }
        self.check_private()

    def request(self, path='', *, payload=None, missing=False):
        request = Request(f'https://api.github.com/repos/{REPO}{path}',
                          data=None if payload is None else json.dumps(payload).encode(),
                          headers=self.headers, method='GET' if payload is None else 'PUT')
        try:
            with urlopen(request, timeout=60) as response:
                return json.load(response)
        except HTTPError as error:
            if missing and error.code == 404:
                return None
            if error.code in (409, 422) and payload is not None:
                raise SyncError('GitHub отклонил запись. Запустите синхронизацию повторно.') from None
            raise SyncError(f'GitHub вернул HTTP {error.code}.') from None

    def check_private(self):
        repo = self.request()
        if repo.get('full_name') != REPO or repo.get('visibility') != 'private':
            raise SyncError('Не удалось подтвердить, что репозиторий Study Studio приватный.')

    def download(self, target):
        info = self.request(f'/contents/{DATABASE}?ref={BRANCH}', missing=True)
        if info is None:
            return None
        sha = info['sha']
        blob = self.request(f'/git/blobs/{sha}')
        data = base64.b64decode(blob['content'])
        if hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest() != sha:
            raise SyncError('Контрольная сумма полученного снимка не совпала.')
        target.write_bytes(data)
        return sha

    def upload(self, snapshot, previous):
        self.check_private()
        body = {'message': 'Update Study Studio snapshot', 'branch': BRANCH,
                'content': base64.b64encode(snapshot.read_bytes()).decode('ascii')}
        if previous:
            body['sha'] = previous
        self.request(f'/contents/{DATABASE}', payload=body)


def snapshot_database(source, target):
    with closing(sqlite3.connect(source.as_uri() + '?mode=ro', uri=True)) as current:
        with closing(sqlite3.connect(target)) as snapshot:
            current.backup(snapshot)
            snapshot.execute('PRAGMA journal_mode=DELETE')


def fingerprint(path):
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
        version = db.execute('PRAGMA user_version').fetchone()[0]
        studio = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='studio_diary_days'").fetchone()
        if version != 3 or not studio or db.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
            raise SyncError('Снимок не является исправной базой Study Studio версии 3.')
        digest = hashlib.sha256(f'{version}\n'.encode())
        for line in db.iterdump():
            digest.update(line.encode('utf-8') + b'\n')
        return digest.hexdigest()


def install_snapshot(database, incoming, local):
    if database.exists():
        backup = database.with_name(f"before-sync-{datetime.now():%Y%m%d-%H%M%S-%f}.sqlite3")
        snapshot_database(local, backup)
        with closing(sqlite3.connect(database)) as db:
            if db.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()[0]:
                raise SyncError('Закройте Study Studio и повторите синхронизацию.')
        if any(database.with_name(database.name + suffix).exists() for suffix in ('-wal', '-shm')):
            raise SyncError('SQLite всё ещё используется другим процессом.')
    os.replace(incoming, database)


def sync(profile, remote, use_remote=False):
    database = profile / DATABASE
    marker = profile / 'studio-sync.sha256'
    baseline = marker.read_text(encoding='ascii').strip() if marker.exists() else None
    with TemporaryDirectory(prefix='sync-', dir=profile) as directory:
        staging = Path(directory).resolve()
        local, incoming = staging / 'local.sqlite3', staging / 'remote.sqlite3'
        if database.exists():
            snapshot_database(database, local)
        local_hash = fingerprint(local) if local.exists() else None
        remote_sha = remote.download(incoming)
        remote_hash = fingerprint(incoming) if remote_sha else None
        if local_hash == remote_hash:
            if local_hash is None:
                raise SyncError('На устройстве и на GitHub пока нет базы Study Studio.')
            current, message = local_hash, 'База уже синхронизирована.'
        elif remote_hash and (use_remote or local_hash in (None, baseline)):
            install_snapshot(database, incoming, local)
            current, message = remote_hash, 'Снимок с GitHub получен.'
        elif local_hash and not use_remote and (remote_hash == baseline):
            remote.upload(local, remote_sha)
            current, message = local_hash, 'Снимок отправлен в приватный репозиторий.'
        else:
            raise SyncError('Локальная и удалённая базы различаются. Обе сохранены. '
                            'Чтобы взять версию с GitHub и оставить локальную резервную копию, '
                            'запустите SyncStudio.cmd --use-remote.')
        new_marker = staging / marker.name
        new_marker.write_text(current + '\n', encoding='ascii')
        os.replace(new_marker, marker)
        return message


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path,
                        default=Path(os.environ['LOCALAPPDATA']) / 'StudyQueues' / 'studio')
    parser.add_argument('--use-remote', action='store_true',
                        help='Use the GitHub snapshot and retain a local backup.')
    args = parser.parse_args()
    profile = args.data_dir.resolve()
    app = QCoreApplication([])
    app.setApplicationName('StudyQueues')
    profile.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(profile / 'application.lock'))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        raise SyncError('Закройте Study Studio перед синхронизацией.')
    try:
        print(sync(profile, GitHub(), args.use_remote))
    finally:
        lock.unlock()


if __name__ == '__main__':
    try:
        main()
    except (SyncError, sqlite3.Error, OSError, URLError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
