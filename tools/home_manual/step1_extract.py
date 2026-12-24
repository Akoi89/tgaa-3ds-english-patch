"""Pull the two contents out of each update CIA; content 1 is the English eManual.

    python step1_extract.py [TGAA1-update.cia TGAA2-update.cia]     (names inside TGAA_ROOT/Final/_CURRENT)

Env: TGAA_ROOT (needed), TGAA_MANUAL_OUT (output folder, default TGAA_ROOT/_manual_build)."""
import os, subprocess, hashlib, struct, sys
R = os.environ['TGAA_ROOT']
CT = os.path.join(R, 'ctrtool.exe')
J = os.environ.get('TGAA_MANUAL_OUT') or os.path.join(R, '_manual_build')
os.makedirs(J + r'\manual', exist_ok=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''):
            h.update(b)
    return h.hexdigest()


CIAS = sys.argv[1:3] if len(sys.argv) == 3 else ['TGAA1-base-3.4.2.cia', 'TGAA2-base-1.0.32.cia']
for g, cia in zip(('TGAA1', 'TGAA2'), CIAS):
    d = J + '\\manual\\' + g
    os.makedirs(d, exist_ok=True)
    r = subprocess.run([CT, '--contents=' + d + '\\c', os.path.join(R, 'Final', '_CURRENT', cia)], capture_output=True, text=True)
    print(g, r.returncode)
    for f in sorted(os.listdir(d)):
        print('  ', f, os.path.getsize(os.path.join(d, f)), sha(os.path.join(d, f)))
