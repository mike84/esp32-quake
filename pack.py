"""Stage the user's classic DOS Quake data for MG24Quake. Never alter the source."""
import argparse, os, shutil, struct, zipfile, subprocess, tempfile
from pathlib import Path


def validate(data,required):
    if len(data)<12 or data[:4]!=b'PACK': raise ValueError('Expected Quake PACK header')
    pos,size=struct.unpack_from('<II',data,4)
    if not size or size%64 or pos<12 or pos+size>len(data): raise ValueError('Invalid PAK directory')
    names=set()
    for raw,start,length in struct.iter_unpack('<56sII',data[pos:pos+size]):
        if start+length>len(data) or b'\0' not in raw: raise ValueError('Invalid PAK entry')
        names.add(raw.split(b'\0')[0].decode('ascii').lower())
    if required-names: raise ValueError('Missing '+str(required-names))
    return len(names)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path',type=Path,help='Classic id1 directory, individual PAK0.PAK or ZIP with one set of PAK files')
    source=parser.parse_args().path
    work=Path('build/converted')
    if source.resolve() == work.resolve() or work.resolve() in source.resolve().parents:
        raise ValueError('Keep your original PAK files outside build/converted')
    work.mkdir(exist_ok=True,parents=True)
    inputs={}
    def add(name,size,read):
        key=Path(name).name.lower()
        if key not in ('pak0.pak','pak1.pak'):return
        if key in inputs or size>100*1024*1024: raise ValueError('Use a single classic id1 directory')
        data=read()
        required={'maps/start.bsp','maps/e1m1.bsp','gfx/palette.lmp','demo1.dem'} if key=='pak0.pak' else {'maps/e2m1.bsp'}
        print(key,validate(data,required),'entries')
        inputs[key]=data
    if source.is_dir():
        for p in source.iterdir():
            if p.is_file():add(p.name,p.stat().st_size,p.read_bytes)
    elif source.name.lower()=='pak0.pak':
        add(source.name,source.stat().st_size,source.read_bytes)
    else:
        with zipfile.ZipFile(source) as z:
            for e in z.infolist():add(e.filename,e.file_size,lambda:z.read(e))
    if 'pak0.pak' not in inputs: raise ValueError('Missing PAK0.PAK')
    converter=build_converter()
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        stage=Path(tmp)
        for name,data in inputs.items():
            (stage/('source_'+name)).write_bytes(data)
        cmd=[converter]+['source_'+key for key in sorted(inputs)]+['converted.tmp']
        with (work/'convert.log').open('wb') as log:
            subprocess.run(cmd,cwd=stage,input=b'\n',stdout=log,stderr=subprocess.STDOUT,check=True,timeout=240)
        out=stage/'converted.tmp'
        data=out.read_bytes()
        required={'skylist.dat','maps/start.bsp','maps/e1m1.bsp','demo1.dem','gfx/palette.lmp'}
        if 'pak1.pak' in inputs:
            required.update({'maps/e2m1.bsp','maps/e3m1.bsp','maps/e4m1.bsp'})
        print('converted',validate(data,required),'entries',len(data),'bytes')
        out.replace(work/'PAK0.PAK')
    print("Copy build/converted/PAK0.PAK to /roms/quake/PAK0.PAK")


def build_converter():
    """Build the 32-bit host tool with the same packing as the tested converter."""
    zig=os.environ.get('ZIG') or shutil.which('zig')
    if not zig:
        raise SystemExit("Set ZIG to the Zig 0.13.0 executable")
    src=Path(os.environ.get('ARCADE_SOURCES','build'))/'quake-src/QuakeESP32S3/tools/MCUPackConverter'
    if not (src/'main.c').is_file():
        raise SystemExit("Run prepare.py first")
    out=Path("build/converter.exe").resolve()
    subprocess.run([zig,'cc','-target','x86-windows-gnu','-mno-ms-bitfields','-std=gnu11',
                    '-O2','-w','main.c','model.c','pakStringGenerator.c','sky.c','wavconverter.c',
                    '-o',out],cwd=src,check=True)
    return out


if __name__=='__main__':
    main()
