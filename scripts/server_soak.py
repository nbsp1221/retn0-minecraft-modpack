"""Bounded Chunky workload inside the smoke runner's owned fresh lifecycle."""
import json
import hashlib
import re
import shutil
import time


class SoakFailure(ValueError):
    pass


def partition_soak_log(before, after):
    """Keep raw evidence; separate only the approved, workload-local lag metric."""
    if not before.endswith('\n') or not after.startswith(before):
        raise SoakFailure('soak log boundary changed or was truncated')
    ansi = re.compile(r'\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\))')
    pattern = re.compile(
        r"\[\d{2}:\d{2}:\d{2}(?:\.\d+)?\] \[Server thread/WARN\] "
        r"\[minecraft/MinecraftServer\]: Can't keep up! Is the server overloaded\? "
        r'Running (\d+)ms or (\d+) ticks behind')
    warnings, retained = [], []
    for raw in after[len(before):].splitlines(keepends=True):
        text = ansi.sub('', raw).strip()
        text = re.sub(r'^minecraft-server-\d+\s+\|\s+', '', text)
        match = pattern.fullmatch(text) if raw.endswith('\n') else None
        if match:
            warnings.append({'message': text, 'behind_ms': int(match[1]), 'behind_ticks': int(match[2])})
        else:
            retained.append(raw)
    return before + ''.join(retained), {
        'policy': 'User-approved: pre-generation lag is a separate performance result, not player-load qualification.',
        'before_sha256': hashlib.sha256(before.encode()).hexdigest(),
        'after_sha256': hashlib.sha256(after.encode()).hexdigest(),
        'warnings': warnings,
        'max_behind_ms': max((w['behind_ms'] for w in warnings), default=0),
        'player_performance': 'unmeasured',
    }


def exercise(*, duration, radius, poll, save_interval, evidence, command,
             check_alive, check_abort, disk_roots, minimum_disk_gib,
             clock=time.monotonic, sleep=time.sleep):
    """Require observed ongoing work; an early-finished task is not a soak."""
    samples = []
    started = None
    passed = False
    try:
        for text, expected in (
            ('chunky world minecraft:overworld', r'World changed to '),
            ('chunky center 100000 100000', r'Center changed to '),
            (f'chunky radius {radius}', r'Radius changed to '),
            ('chunky shape square', r'Shape changed to square'),
            ('chunky start', r'Task started in '),
        ):
            check_abort()
            output = command(text)
            if not re.search(expected, output):
                raise SoakFailure(f'Chunky rejected {text}: {output}')
        started = clock()
        next_poll = started
        next_save = started + save_interval
        def sample(now):
            check_alive()
            for root in disk_roots:
                if shutil.disk_usage(root).free < minimum_disk_gib * 1024**3:
                    raise SoakFailure(f'soak disk reserve exhausted: {root}')
            output = command('chunky progress')
            match = re.search(r'Processed: ([\d,]+) chunks', output)
            if not match or 'Task running for ' not in output:
                raise SoakFailure(f'no ongoing Chunky load for the requested duration: {output}')
            samples.append({'elapsed_seconds': now - started,
                            'processed_chunks': int(match[1].replace(',', '')),
                            'progress': output})
            print(f'soak elapsed={now - started:.1f}s {output}', flush=True)
        while clock() - started < duration:
            check_abort()
            now = clock()
            if now >= next_poll:
                sample(now)
                next_poll = now + poll
            if now >= next_save:
                command('save-all flush')
                next_save = now + save_interval
            sleep(min(1, max(0, started + duration - clock())))
        check_abort()
        sample(clock())
        if len(samples) < 2 or samples[-1]['processed_chunks'] <= samples[0]['processed_chunks']:
            raise SoakFailure('no observed chunk-generation progress during soak')
        output = command('chunky pause')
        if 'Task paused for ' not in output:
            raise SoakFailure(f'Chunky pause was not acknowledged: {output}')
        command('save-all flush')
        passed = True
    finally:
        report = {'passed': passed, 'requested_seconds': duration, 'radius_blocks': radius,
                  'elapsed_seconds': clock() - started if started is not None else 0,
                  'center': [100000, 100000], 'samples': samples,
                  'scope': 'fresh overworld generation, not player or multiplayer load'}
        evidence.write_text(json.dumps(report, indent=2) + '\n')
    return report
