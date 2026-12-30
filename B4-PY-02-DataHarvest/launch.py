"""Cross-platform development launcher; use separate ports for each service."""
import argparse,os,sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path[:0]=[str(root),str(root/"B4-PY-02")]
p=argparse.ArgumentParser(); p.add_argument("project",choices=["dataharvest"],nargs="?",default="dataharvest"); args=p.parse_args()
os.chdir(root)
if args.project=="dataharvest" and not os.environ.get("CHROMIUM_PATH"):
    import shutil
    if shutil.which("chromium"): os.environ["CHROMIUM_PATH"]=shutil.which("chromium")
import uvicorn
uvicorn.run(args.project+".api:create_app",factory=True,host="127.0.0.1",port=8001 if args.project=="pyflow" else 8002)
