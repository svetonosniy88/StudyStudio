"""Validated SQLite restoration with a copy of the current profile retained."""
from datetime import datetime
from contextlib import closing
from pathlib import Path
import os
import sqlite3

from .studio_store import StudioStore, DOMAINS, validate_rows, validate_diary
from .studio_service import StudioService


def prepare_restore(source,directory):
    """Read a consistent source copy; never run migrations against the source file."""
    source=Path(source).resolve()
    if not source.is_file():raise ValueError('Файл резервной копии не найден.')
    target=Path(directory)/'learning.sqlite3'
    with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True,timeout=2)) as src:
        version=src.execute('PRAGMA user_version').fetchone()[0]
        if version not in (1,2,3):raise ValueError('Неподдерживаемая версия резервной копии.')
        if src.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Повреждённая резервная копия.')
        with closing(sqlite3.connect(target)) as dest:src.backup(dest)
    candidate=StudioStore(directory)
    try:
        if candidate.db.execute('PRAGMA foreign_key_check').fetchone():raise ValueError('Нарушены связи в резервной копии.')
        state=candidate.state()
        for domain in DOMAINS:validate_rows(domain,state[domain])
        validate_diary(state['journal'])
        service=StudioService(candidate);service.close()
        with candidate.db:candidate.put_pref('initialized',True)
        candidate.db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        return {'materials':len(candidate.catalogue()['materials']),'sessions':len(state['sessions']),
                'tasks':len(state['tasks']),'workouts':len(state['workouts'])}
    finally:candidate.close()


def replace_database(window,prepared):
    """All validation has finished before the live connection is closed."""
    store=window.store;directory=store.directory
    window.service.close()
    before=directory/('before-restore-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.sqlite3')
    store.backup(before)
    store.db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
    store.close()
    try:os.replace(Path(prepared)/'learning.sqlite3',directory/'learning.sqlite3')
    finally:
        window.store=StudioStore(directory)
        window.service=StudioService(window.store)
    return before
