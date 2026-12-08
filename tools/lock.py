"""One scheduling run at a time, across machines, using the git remote as the referee.

    python3 tools/lock.py acquire <run-name>   # exit 0 = you hold the lock; 2 = someone else holds a fresh one
    python3 tools/lock.py release <run-name>
    python3 tools/lock.py status

The lock is ops/run-lock.json on main. Acquire = pull, check, write, commit, push. If the push is rejected
(someone pushed first), pull and check again, so two runs can never both believe they hold it. A lock older than
3 hours is stale (a run that died) and may be taken over; the takeover is recorded in the file.
"""
import datetime as dt, json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'ops', 'run-lock.json')
STALE = dt.timedelta(hours=3)


def git(*a, check=True):
    return subprocess.run(['git', '-C', ROOT, *a], check=check, capture_output=True, text=True)


def read():
    return json.load(open(P)) if os.path.exists(P) else None


def now():
    return dt.datetime.now(dt.timezone.utc)


def acquire(name):
    for attempt in range(3):
        git('pull', '--rebase', '--quiet')
        cur = read()
        if cur and cur.get('held') and cur['holder'] != name and now() - dt.datetime.fromisoformat(cur['since']) < STALE:
            print(f"held by {cur['holder']} since {cur['since']}"); return 2
        took_over = cur['holder'] if cur and cur.get('held') and cur['holder'] != name else None
        os.makedirs(os.path.dirname(P), exist_ok=True)
        json.dump({'held': True, 'holder': name, 'since': now().isoformat(timespec='seconds'), 'took_over_stale_lock_from': took_over},
                  open(P, 'w'), indent=1)
        git('add', P); git('commit', '-q', '-m', f'lock: {name}')
        if git('push', '-q', check=False).returncode == 0:
            print('acquired'); return 0
        git('reset', '-q', '--hard', 'HEAD~1')  # our lock commit lost the race; drop it and look again
    print('could not acquire after 3 tries'); return 2


def release(name):
    git('pull', '--rebase', '--quiet')
    cur = read()
    if not cur or cur.get('holder') != name:
        print('not ours; leaving it'); return 0
    cur.update(held=False, released=now().isoformat(timespec='seconds'))
    json.dump(cur, open(P, 'w'), indent=1)
    git('add', P); git('commit', '-q', '-m', f'unlock: {name}')
    for _ in range(3):
        if git('push', '-q', check=False).returncode == 0: print('released'); return 0
        git('pull', '--rebase', '--quiet')
    return 1


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'status': print(json.dumps(read(), indent=1)); sys.exit(0)
    sys.exit({'acquire': acquire, 'release': release}[cmd](sys.argv[2]))
