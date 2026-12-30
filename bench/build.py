"""Build bench/driver.txt against the working tree and return the program's path."""
import os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get("BLOODSTREAM_BENCH_DIR", os.path.join(os.path.expanduser("~"), ".cache", "bloodstream-bench"))


def driver():
    """A Git dependency needs a tagged commit, so this copies the working tree to a throwaway repository."""
    repo, app, out = (os.path.join(WORK, d) for d in ("repo", "driver", "driver-bin"))
    for d in (repo, app):
        shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(os.path.dirname(HERE), repo, ignore=shutil.ignore_patterns(".git", ".blood", "bench"))
    os.makedirs(app)
    # Kept as .txt, since Blood takes every .blood file here for a part of the bloodstream package.
    shutil.copy(os.path.join(HERE, "driver.txt"), os.path.join(app, "main.blood"))
    with open(os.path.join(app, "package.blood"), "w") as f:
        f.write('Package {\n    name: "driver"\n    version: "0.1.0"\n    entry: "driver.main"\n'
                '    deps: [Dep { name: "arrow", source: .Blood }]\n}\n')

    def run(cwd, *cmd):
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env={**os.environ, "BLOOD_PKG_ALLOW_LOCAL": "1"})
        if r.returncode:
            sys.exit(f"{' '.join(cmd)} failed:\n{(r.stdout + r.stderr)[:3000]}")

    run(repo, "git", "init", "-q")
    run(repo, "git", "add", "-A")
    run(repo, "git", "-c", "user.name=bench", "-c", "user.email=bench@example.invalid", "commit", "-qm", "bench")
    tag = f"v0.1.{int(os.times().elapsed * 100)}"
    run(repo, "git", "tag", tag)
    run(app, "blood", "pkg", "add", f"file://{repo}", "--tag", tag, "--name", "bloodstream", "--caps=Fs,Scheduler", "--allow-ffi")
    run(app, "blood", "build", "driver.main", "-o", out)
    return out
