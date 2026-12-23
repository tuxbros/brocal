#!/usr/bin/env bash
# Build brocal_<ver>_all.deb with dpkg-deb (no debhelper needed).
set -euo pipefail
cd "$(dirname "$0")"
VER=1.0.0
PKG=brocal
R=build/${PKG}_${VER}_all
rm -rf build
mkdir -p "$R/DEBIAN" "$R/usr/bin" "$R/usr/share/applications" \
  "$R/usr/share/icons/hicolor/scalable/apps" \
  "$R/usr/share/icons/hicolor/48x48/apps" \
  "$R/usr/share/icons/hicolor/128x128/apps" \
  "$R/usr/share/doc/$PKG" \
  "$R/usr/share/man/man1" "$R/usr/share/metainfo"

install -m755 src/brocal "$R/usr/bin/brocal"
sed -i "1s|.*|#!/usr/bin/python3|" "$R/usr/bin/brocal"
install -m644 data/org.tuxbros.BroCal.metainfo.xml "$R/usr/share/metainfo/org.tuxbros.BroCal.metainfo.xml"
install -m644 data/brocal.desktop "$R/usr/share/applications/brocal.desktop"
install -m644 data/brocal.svg "$R/usr/share/icons/hicolor/scalable/apps/brocal.svg"
install -m644 data/brocal-48.png "$R/usr/share/icons/hicolor/48x48/apps/brocal.png"
install -m644 data/brocal-128.png "$R/usr/share/icons/hicolor/128x128/apps/brocal.png"
install -m644 debian/copyright "$R/usr/share/doc/$PKG/copyright"
install -m644 README.md "$R/usr/share/doc/$PKG/README.md"
gzip -9nc debian/changelog > "$R/usr/share/doc/$PKG/changelog.Debian.gz"
chmod 644 "$R/usr/share/doc/$PKG/changelog.Debian.gz"
gzip -9nc data/brocal.1 > "$R/usr/share/man/man1/brocal.1.gz"
chmod 644 "$R/usr/share/man/man1/brocal.1.gz"

install -D -m644 debian/brocal.lintian-overrides "$R/usr/share/lintian/overrides/brocal"

SIZE=$(du -sk --exclude=DEBIAN "$R" | cut -f1)

python3 - "$VER-1" "$SIZE" <<'PY' > "$R/DEBIAN/control"
import sys
ver, size = sys.argv[1], sys.argv[2]
text = open("debian/control", encoding="utf-8").read().strip()
stanzas = [s.strip().splitlines() for s in text.split("\n\n") if s.strip()]
src = {}
for line in stanzas[0]:
    if ":" in line and not line.startswith(" "):
        k, v = line.split(":", 1)
        src[k.strip()] = v.strip()

out = []
for line in stanzas[1]:
    if line.startswith("Package:"):
        out.append(line)
        out.append(f"Version: {ver}")
        out.append(f"Section: {src['Section']}")
        out.append(f"Priority: {src['Priority']}")
    elif line.startswith("Depends:"):
        deps = line.split(":", 1)[1].replace("${misc:Depends},", "").replace("${misc:Depends}", "").strip(" ,")
        out.append(f"Depends: {deps}")
    elif line.startswith("Description:"):
        out.append(f"Installed-Size: {size}")
        out.append(f"Maintainer: {src['Maintainer']}")
        out.append(f"Homepage: {src['Homepage']}")
        out.append(line)
    else:
        out.append(line)
print("\n".join(out))
PY
chmod 644 "$R/DEBIAN/control"

(cd "$R" && find usr -type f -exec md5sum {} + | sort -k2 > DEBIAN/md5sums)
chmod 644 "$R/DEBIAN/md5sums"
find "$R" -name __pycache__ -prune -exec rm -rf {} +
dpkg-deb --root-owner-group -Zxz --build "$R" "../${PKG}_${VER}_all.deb"
