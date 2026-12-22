"""Build a local runtime from the already tested DocSearch environment."""
from pathlib import Path
from shutil import copytree, copy2, ignore_patterns
import sys

source = Path(__file__).resolve().parent
repo = source.parent
dest = repo / "outputs" / "DocSearch"
app = dest / "app"
py = dest / "runtime"
skip = ignore_patterns("__pycache__", "*.pyc", "*.whl", ".cache", "tests", "*.pdb")
def tree(src, dst, ignore=skip):
    copytree(src, dst, dirs_exist_ok=True, ignore=ignore)
def copy(src,dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    copy2(src,dst)

if dest.exists():
    raise SystemExit("请使用干净的 outputs/DocSearch 输出目录")
base = Path(sys.base_prefix)
for name in ["python.exe", "python3.dll", "python311.dll", "vcruntime140.dll",
             "vcruntime140_1.dll", "LICENSE.txt"]:
    copy(base/name,py/name)
tree(base/"DLLs",py/"DLLs")
tree(base/"Lib",py/"Lib",ignore_patterns("site-packages", "__pycache__", "*.pyc", "test", "idlelib"))
site = Path(sys.prefix)/"Lib"/"site-packages"
exclude = {"pip","pytest","_pytest","pyarrow","pyarrow.libs","streamlit","pydeck","watchdog",
           "altair","git","gitdb","tornado","smmap","pygments","iniconfig","pluggy"}
for item in site.iterdir():
    key = item.name.split("-")[0] if item.name.endswith(".dist-info") else item.name
    if key in exclude or item.name in skip(site,[item.name]): continue
    out = py/"Lib"/"site-packages"/item.name
    if item.is_dir():
        tree(item,out,ignore_patterns("__pycache__","*.pyc", "*.pdb", "direct_url.json"))
    elif item.suffix in [".py", ".pyd", ".dll"]: copy(item,out)
tree(repo/"backend",app/"backend")
tree(repo/".models"/"bge-small-zh-v1.5",app/"model")
for n in ["index.pdf","database.txt"]: copy(repo/"fixtures"/n,dest/"fixtures"/n)
copy(source/"README.md",dest/"README.md")
for name in ["contracts.py","compose.yaml"]: copy(repo/name,app/name)
copy(source/"server.py",app/"server.py")
print("Runtime prepared",dest)
