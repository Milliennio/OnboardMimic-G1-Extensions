"""Generate an isolated patched checkout, without starting services."""
from pathlib import Path
import argparse, hashlib, ipaddress, json, shutil, subprocess, sys, ast
ROOT=Path(__file__).resolve().parent
BASE="282bd26bfbb8926e8cd0ac6c5f7a7381445e4b11"
def git(*args):
    return subprocess.check_output(["git","-c","core.autocrlf=false",*map(str,args)]).decode().strip()
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("upstream",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--g1",type=ipaddress.IPv4Address,required=True)
    parser.add_argument("--pico",type=ipaddress.IPv4Address,required=True)
    args=parser.parse_args()
    if args.g1==args.pico:parser.error("G1 and PICO need different addresses")
    src=args.upstream.resolve()
    if git("-C",src,"rev-parse","HEAD")!=BASE:parser.error("Expected official v0.2.0 commit "+BASE)
    out=args.output.resolve()
    if out.exists() or ROOT in out.parents or src in out.parents:parser.error("Use a new directory outside both repositories")
    out.mkdir(parents=True)
    tree=out/"vr3pt-retest"
    git("clone","--no-local","--no-checkout",src,tree)
    git("-C",tree,"checkout","--detach",BASE)
    git("-C",tree,"apply","--check",ROOT/"g1.patch")
    git("-C",tree,"apply","--whitespace=nowarn",ROOT/"g1.patch")
    manifest=json.loads((ROOT/"sha256.json").read_text())
    for name,expected in manifest.items():
        if hashlib.sha256((tree/name).read_bytes()).hexdigest()!=expected:
            raise RuntimeError("Mismatch: "+name)
    for p in (ROOT/"overlay").rglob("*"):
        if not p.is_file():continue
        target=out/p.relative_to(ROOT/"overlay")
        target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():raise FileExistsError(target)
        text=p.read_text(encoding="utf8").replace("G1_IP_REGEX_HERE",str(args.g1).replace(".",r"\."))
        target.write_bytes(text.replace("G1_IP_HERE",str(args.g1)).replace("PICO_IP_HERE",str(args.pico)).encode())
    for p in out.rglob("*.py"):
        if ".git" not in p.parts:ast.parse(p.read_bytes(),filename=str(p))
    subprocess.run([sys.executable,"-B","-c","import runpy,sys;sys.path.insert(0,sys.argv[1]);runpy.run_path(sys.argv[2])",str(tree/"onboardmimic/backends/sonic"),str(ROOT/"test_both.py")],check=True)
    print("Verified",len(manifest),"files. Staging only. No services started.")
if __name__=="__main__":main()
