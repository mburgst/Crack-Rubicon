"""Build Krill r194 twice from the bundled source: PAL (the build 17 loader) and NTSC-capable.

The PAL output must equal inputs/reference_build byte for byte. The NTSC version
is one byte longer; both leave the game the same entry point $0123.
Needs ca65/ld65 (CC65_BIN) and perl (PERL).
"""
from pathlib import Path
import os, re, shutil, subprocess, tempfile

HERE = Path(__file__).resolve().parent
NACHBAU = HERE.parents[2]
SOURCE = NACHBAU / 'third_party/krill-r194'
REFERENCE = NACHBAU / 'inputs/reference_build'
CC65 = Path(os.environ.get('CC65_BIN', r'C:\C64\Source\Crack_Flimbos_Quest\tools\vendor\cc65\snapshot\bin'))
PERL = os.environ.get('PERL', r'C:\msys64\usr\bin\perl.exe')


SAVE_AT = 0x8200


def build(ntsc, out):
    out.mkdir(parents=True, exist_ok=True)
    config, n = re.subn(r'^(\.define NTSC_COMPATIBILITY\s+)\d', rf'\g<1>{int(ntsc)}',
                        (REFERENCE / 'loaderconfig.inc').read_text(), flags=re.M)
    assert n == 1
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copytree(SOURCE, work / 'k'); (work / 'cfg').mkdir()
        (work / 'cfg/loaderconfig.inc').write_text(config)
        src, obj = work / 'k/loader/src', work / 'k/loader/build/intermediate'
        obj.mkdir(parents=True)
        env = os.environ | {'_PLATFORM_': 'c64', 'PLATFORM': 'c64', 'INSTALL': '2400', 'RESIDENT': '0123', 'ZP': '70'}

        def run(*argv):
            p = subprocess.run([str(a) for a in argv], cwd=src, env=env, capture_output=True)
            if p.returncode:
                raise SystemExit((p.stdout + p.stderr).decode(errors='replace'))
            return p.stdout
        common = [CC65 / 'ca65.exe', '--cpu', '6502X', '-g', '-t', 'c64', '-D', 'PLATFORM=64', '-I', '.', '-I',
                  '../../shared', '-I', '../include', '-D', 'EXTCONFIGPATH', '-I', work / 'cfg']
        run(*common, '-D', 'RESIADDR=0x123', '-o', obj / 'r.o', 'resident.s')
        run(*common, '-D', 'INSTADDR=0x2400', '-o', obj / 'i.o', 'install.s')
        (obj / 'link').write_bytes(run(PERL, 'make-linkfile.pl', 'c64', '70', '2400', '123', '4000'))
        run(CC65 / 'ld65.exe', '-C', obj / 'link', '-vm', '-m', obj / 'map', obj / 'r.o', obj / 'i.o')
        result = {}
        if ntsc:                                    # the loader's own save plug-in, run at SAVE_AT from the file HS
            found = dict(re.findall(r'(loadfile\d1)\s+0*([0-9A-F]+)', (obj / 'map').read_text()))
            text = (src / 'save.s').read_text()     # the drive code addresses depend on the configuration
            for label, address in found.items():
                text, n = re.subn(rf'\.org \$[0-9a-f]+; {label}\b', f'.org ${address}; {label}', text); assert n == 1
            # 1581: after an error the save code left the IRQ vector on the loader's watchdog. The restored loader
            # takes the vector it finds for the one of the DOS, so put that back first.
            before = 'saverexit:  lda #CLK_OUT | DATA_OUT\n            sta CIA_PRB\n'; assert text.count(before) == 1
            text = text.replace(before, 'saverexit:  sei\n            jsr initcntr81\n' + before[len('saverexit:'):])
            (src / 'save.s').write_text(text)
            run(*common, '-D', f'TRNSADDR=0x{SAVE_AT:x}', '-o', obj / 's.o', 'save.s')
            run(*common, '-o', obj / 'c.o', 'customdrivecode.s')
            (obj / 'link').write_bytes(run(PERL, 'make-linkfile.pl', 'c64', '70', '2400', '123', f'{SAVE_AT:x}'))
            run(CC65 / 'ld65.exe', '-C', obj / 'link', '-vm', '-m', obj / 'map', obj / 's.o', obj / 'c.o', obj / 'r.o', obj / 'i.o')
            shutil.copyfile(work / 'k/loader/build/transient-c64.prg', out / 'save-c64.prg')
            shutil.copyfile(obj / 'map', out / 'save.map')
        for name in ('loader-c64.prg', 'install-c64.prg'):
            data = (work / 'k/loader/build' / name).read_bytes()
            (out / name).write_bytes(data); result[name] = data
        return result


def main(out=HERE / 'build/krill'):
    pal, ntsc = build(0, out / 'pal'), build(1, out / 'ntsc')
    for name, data in pal.items():
        assert data == (REFERENCE / name).read_bytes(), name + ' differs from the build 17 loader'
    return pal, ntsc


if __name__ == '__main__':
    for kind, files in zip(('pal', 'ntsc'), main()):
        print(kind, {k: len(v) - 2 for k, v in files.items()})
