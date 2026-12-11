"""Download the 4 public standards used as the course corpus into data/raw/."""
from pathlib import Path
import urllib.request

DOCS = {
    "nist_800_53r5.pdf":
        "https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf",
    "nist_800_171r3.pdf":
        "https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-171r3.pdf",
    "nasa_se_handbook.pdf":
        "https://www.nasa.gov/wp-content/uploads/2018/09/nasa_systems_engineering_handbook_0.pdf",
    "owasp_asvs_4.0.3.pdf":
        "https://github.com/OWASP/ASVS/raw/v4.0.3/4.0/OWASP%20Application%20Security%20Verification%20Standard%204.0.3-en.pdf",
}

out_dir = Path("data/raw")
out_dir.mkdir(parents=True, exist_ok=True)

for name, url in DOCS.items():
    target = out_dir / name
    if target.exists():
        print(f"skip  {name} (already downloaded)")
        continue
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            target.write_bytes(r.read())
        size_mb = target.stat().st_size / 1_000_000
        print(f"ok    {name}  {size_mb:.1f} MB")
    except Exception as e:
        print(f"FAIL  {name}: {e}")
        print(f"      download it manually from {url} and save it as data/raw/{name}")