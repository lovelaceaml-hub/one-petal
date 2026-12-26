"""request.py FILE [--show]: starts render.yml with the wishes in FILE, a list of one or two renders. Used by .github/workflows/request.yml.
One render runs at a time and only one more can wait, so more than two would push each other out. GitHub Support's yes cannot be given here: a person ticks that by hand."""
import json, os, re, subprocess, sys
ALLOWED = dict(section='all micro bloom petal world vegas cosmos ending'.split(), size=['960x540', '1920x1080', '3840x2160'], quality=['draft', 'final'], keep=['same', 'any'])
def read(text):
    want = json.loads(text); assert isinstance(want, list) and 1 <= len(want) <= 2, 'The file holds a list of one or two renders.'; out = []
    for w in want:
        assert isinstance(w, dict) and set(w) <= {'section', 'range', 'step', 'size', 'quality', 'keep'}, 'Only section, range, step, size, quality and keep can be asked for.'
        w = dict(dict(range='', step='48', size='960x540', quality='draft', keep='same'), **{k: str(v) for k, v in w.items()})
        for k, v in ALLOWED.items(): assert w.get(k) in v, '%s has to be one of: %s' % (k, ', '.join(v))
        assert re.fullmatch(r'(\d{1,4}-\d{1,4})?', w['range']), 'range looks like 530-671, or is empty for the whole part'; assert re.fullmatch(r'[1-9]\d{0,3}', w['step']), 'step is a whole number'; out.append(w)
    return out
if __name__ == '__main__':
    try: jobs = read(open(sys.argv[1]).read())
    except (AssertionError, ValueError) as e: sys.exit('The request was not started: %s' % e)
    for w in jobs:
        cmd = ['gh', 'workflow', 'run', 'render.yml', '--ref', os.environ.get('BRANCH', 'BRANCH')] + [x for k, v in w.items() for x in ('-f', '%s=%s' % (k, v))]; print(' '.join(cmd), flush=True)
        if '--show' not in sys.argv: subprocess.run(cmd, check=True)
