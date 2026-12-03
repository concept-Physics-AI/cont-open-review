"""reviews.yaml 의 모든 검토 SHA를 cont-open에서 받아 site/ 에 만든다. 항목마다 별도 가상환경."""
from __future__ import annotations
import hashlib, html, json, os, re, subprocess, sys, venv
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
SITE = ROOT / "site"
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


def run(cmd, **kw):
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.run(cmd, check=True, **kw)


def fetch(repo: str, sha: str, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    run(["git", "init", "-q", str(dest)])
    run(["git", "-C", str(dest), "fetch", "--depth", "1", f"https://github.com/{repo}", sha])
    run(["git", "-C", str(dest), "checkout", "-q", "FETCH_HEAD"])
    got = subprocess.check_output(["git", "-C", str(dest), "rev-parse", "HEAD"], text=True).strip()
    if got != sha:
        raise SystemExit(f"받은 SHA가 다릅니다: {got} != {sha}")


def main() -> int:
    cfg = yaml.safe_load((ROOT / "reviews.yaml").read_text(encoding="utf-8"))
    repo = cfg["source_repo"]
    tools_ref = cfg["tools_ref"]
    assert SHA_RE.match(tools_ref)
    WORK.mkdir(exist_ok=True)
    SITE.mkdir(exist_ok=True)
    tools_src = WORK / "tools-src"
    fetch(repo, tools_ref, tools_src)
    manifest_tool = tools_src / "tools" / "bundle_manifest.py"
    cards = []
    for r in cfg["reviews"]:
        sha = r["sha"]
        assert SHA_RE.match(sha), sha
        short = sha[:7]
        src = WORK / f"src-{short}"
        fetch(repo, sha, src)
        env_dir = WORK / f"venv-{short}"
        venv.EnvBuilder(with_pip=True).create(env_dir)
        py = str(env_dir / "bin" / "python")
        run([py, "-m", "pip", "install", "-q", "torch", "--index-url", "https://download.pytorch.org/whl/cpu"])
        run([py, "-m", "pip", "install", "-q", "-e", str(src)])
        out = SITE / short
        env = dict(os.environ, CONT_STUDIO_URL="index.html", CONT_PHYSICS_URL="physics.html", CONT_FAB_URL="fab.html")
        run([py, str(src / "tools" / "build_review_site.py"), "--sha", sha, "--out", str(out)], cwd=str(src), env=env)
        for f in ("index.html", "physics.html", "fab.html", "physics-work.html"):
            if not (out / f).is_file() or (out / f).stat().st_size == 0:
                raise SystemExit(f"빈 산출물: {short}/{f}")
        (out / "SHA.txt").write_text(sha + "\n", encoding="utf-8")
        # MANIFEST.json 은 자기 자신을 포함하지 않도록 임시 위치에 만들고 옮긴다
        tmp = WORK / f"manifest-{short}.json"
        run([sys.executable, str(manifest_tool), "make", str(out), "--out", str(tmp), "--source-kind", "pages_artifact",
             "--source-sha", sha, "--note", "cont-open-review build; MANIFEST.json itself is not listed"])
        (out / "MANIFEST.json").write_text(tmp.read_text(encoding="utf-8"), encoding="utf-8")
        bh = json.loads(tmp.read_text(encoding="utf-8")).get("bundle_sha256", "")
        cards.append((short, sha, r, bh))
    rows = []
    for short, sha, r, bh in cards:
        inc = "".join(f"<li>{html.escape(x)}</li>" for x in r.get("included", []))
        exc = "".join(f"<li>{html.escape(x)}</li>" for x in r.get("not_included", []))
        rows.append(
            f"<section><h2>{html.escape(r['label'])}</h2>"
            f"<p>검토 SHA <code>{sha}</code><br>묶음 해시(MANIFEST.json 제외) <code>{html.escape(bh)}</code><br>{html.escape(r.get('approval',''))}</p>"
            f"<p><a href='{short}/index.html'>Studio</a> · <a href='{short}/physics.html'>Physics</a> · <a href='{short}/fab.html'>FAB</a> · "
            f"<a href='{short}/physics-work.html'>Physics 작업 화면</a> · <a href='{short}/MANIFEST.json'>MANIFEST.json</a></p>"
            f"<h3>이 검토본에 포함된 개발 범위</h3><ul>{inc}</ul><h3>포함되지 않은 것</h3><ul>{exc}</ul></section>")
    (SITE / "index.html").write_text(
        "<!doctype html><meta charset='utf-8'><title>ConT 화면 검토</title>"
        "<style>body{font:15px/1.6 system-ui,sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem;color:#1c2330}"
        "code{font-size:12px;word-break:break-all}section{border-top:1px solid #d5dae3;padding-top:1rem}</style>"
        "<h1>ConT 화면 검토</h1><p>정적 검토 화면입니다. 계산 서버는 연결되어 있지 않고, 서버가 필요한 동작은 '연결 필요'로 표시됩니다. "
        "기존 공개 사이트와는 별개입니다.</p>" + "".join(rows), encoding="utf-8")
    (SITE / ".nojekyll").write_text("", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
