#!/bin/sh
# Package a built install tree as a Debian package. The tree is already native.
set -eu
TREE=${1:?tree}
OUT=${2:?deb}
STAGE=$(mktemp -d)
VERSION=$(tr -d '[:space:]' < "$TREE/VERSION")
mkdir -p "$STAGE/opt/adlife" "$STAGE/usr/bin" "$STAGE/DEBIAN"
cp -R "$TREE"/. "$STAGE/opt/adlife/"
cat > "$STAGE/usr/bin/adlife" << 'EOF'
#!/bin/sh
exec /opt/adlife/bin/adlife "$@"
EOF
chmod 755 "$STAGE/usr/bin/adlife" "$STAGE/opt/adlife/bin/adlife"
cat > "$STAGE/DEBIAN/control" << EOF
Package: adlife-lab
Version: ${VERSION}
Section: science
Priority: optional
Architecture: amd64
Maintainer: AdLife <mahanfatehian@gmail.com>
Description: AdLife Lab local simulation
 A local-first synthetic audience simulation. This package installs the adlife command.
EOF
dpkg-deb --root-owner-group --build "$STAGE" "$OUT"
rm -rf "$STAGE"
