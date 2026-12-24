import shutil
import subprocess

from backend.app import ROOT, create_app

if __name__ == "__main__":
    frontend = ROOT / "frontend"
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    if not (frontend / "node_modules").exists():
        subprocess.run([npm, "ci"], cwd=frontend, check=True)
    subprocess.run([npm, "run", "build"], cwd=frontend, check=True)
    create_app().run(host="127.0.0.1", port=5000, use_reloader=False)
