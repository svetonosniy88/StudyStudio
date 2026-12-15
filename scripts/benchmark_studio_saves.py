"""Compare full and incremental Studio saves on identical disposable databases."""
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studyqueues.studio_store import StudioStore


def measure(store, make_change):
    """Count SQL separately so trace formatting doesn't distort timings."""
    statements = 0

    def count(_sql):
        nonlocal statements
        statements += 1

    store.db.set_trace_callback(count)
    try:
        store.save_changes(make_change())
    finally:
        store.db.set_trace_callback(None)

    samples = []
    for _ in range(11):
        change = make_change()
        start = perf_counter_ns()
        store.save_changes(change)
        samples.append((perf_counter_ns() - start) / 1_000_000)
    return statements, median(samples)


def run(delta):
    with TemporaryDirectory(prefix="studio-benchmark-") as directory:
        store = StudioStore(directory)
        try:
            with store.db:
                store.db.execute("INSERT INTO topics VALUES ('t','math','Demo',0)")
                store.db.executemany(
                    "INSERT INTO materials(id,topic_id,kind,number,title,question,main,explanation) "
                    "VALUES (?,'t','theory',?,'Demo','?','Answer',?)",
                    [(f'm{i}', i, 'Я' * 4096) for i in range(436)],
                )
            marks = store.state()['marks']
            attempts = [
                dict(id=f'a{i}', material=f'm{i % 436}', grade=1, note='Sample',
                     at='2026-10-01T14:03:58+03:00')
                for i in range(1000)
            ]
            store.save_changes({'attempts': attempts})

            def mark():
                marks['m1']['level'] ^= 1
                return {'marks': {'m1': marks['m1']} if delta else marks}

            def check():
                attempts.insert(0, dict(attempts[0], id=f'a{len(attempts)}'))
                return {'attempts': attempts[:1] if delta else attempts}

            for label, change in [('mark', mark), ('check', check)]:
                statements, elapsed = measure(store, change)
                print(f"{'delta' if delta else 'full':5} {label:5} {statements:5} SQL  {elapsed:7.2f} ms")
            state = store.state()
            assert state['marks'] == marks
            assert len(state['attempts']) == len(attempts)
            assert store.db.execute("SELECT count(*) FROM events WHERE kind='mastery'").fetchone()[0] == 12
            return state['marks'], state['attempts']
        finally:
            store.close()


if __name__ == '__main__':
    full = run(False)
    delta = run(True)
    assert full == delta
