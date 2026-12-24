#!/usr/bin/env bash
# Genera el DMG para macOS con dos aplicaciones: OctopusMaze.app (el juego) y MazeMapCreator.app
# (el editor de niveles). Las dos comparten la carpeta de niveles (ver Code/rutas.py).
#
# Uso (normalmente lo llama build.sh, que le pasa el código tal como está en git):
#   ./build_dmg.sh 0.3 [carpeta con el código]   -> dist/LaberintoPython-0.3-arm64.dmg
#
# Sin carpeta usa este mismo proyecto, con los cambios que no tengan commit: útil para probar.
# Hace falta un Mac con Python 3.11. El DMG vale para la arquitectura del Mac donde se genera.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VERSION="${1:?Falta la versión, p. ej. ./build_dmg.sh 0.3}"
VERSION="${VERSION#v}"
ORIGEN="$(cd "${2:-$DIR}" && pwd)"
OUT="${OUT_DIR:-$DIR/dist}"
VENV="${VENV_DMG:-$DIR/.venv-dmg}"

if [[ "$(uname)" != "Darwin" ]]; then
  echo "El DMG solo se puede generar en macOS." >&2
  exit 1
fi
if [[ ! "$VERSION" =~ ^[0-9A-Za-z._-]+$ ]]; then
  echo "Versión no válida: '$VERSION'" >&2
  exit 1
fi

# Arquitectura real del Mac: con un bash de Intel (Rosetta) `uname -m` dice x86_64 en un Mac arm64.
ARQ="$(uname -m)"
[[ "$(sysctl -n hw.optional.arm64 2>/dev/null || true)" == 1 ]] && ARQ=arm64

# --- Entorno de empaquetado ----------------------------------------------------
if [[ ! -x "$VENV/bin/python" ]]; then
  echo "Creando el entorno de empaquetado en $VENV ..."
  arch "-$ARQ" "${PYTHON_DMG:-python3.11}" -m venv "$VENV"
fi
arch "-$ARQ" "$VENV/bin/python" -m pip install -q --disable-pip-version-check -r "$DIR/empaquetado/requirements.txt"

# --- Aplicaciones --------------------------------------------------------------
TRABAJO="$(mktemp -d)"
trap 'rm -rf "${TRABAJO:?}"' EXIT
echo "Generando OctopusMaze.app y MazeMapCreator.app $VERSION (desde $ORIGEN)"
ORIGEN="$ORIGEN" VERSION="$VERSION" arch "-$ARQ" "$VENV/bin/python" -m PyInstaller --noconfirm --log-level WARN \
  --distpath "$TRABAJO/dist" --workpath "$TRABAJO/build" "$DIR/empaquetado/apps.spec"

mkdir "$TRABAJO/dmg"
for app in OctopusMaze MazeMapCreator; do
  codesign --verify --deep --strict "$TRABAJO/dist/$app.app"
  ditto "$TRABAJO/dist/$app.app" "$TRABAJO/dmg/$app.app"
done
ln -s /Applications "$TRABAJO/dmg/Applications"

# --- DMG -----------------------------------------------------------------------
mkdir -p "$OUT"
DMG="LaberintoPython-$VERSION-$ARQ.dmg"
for intento in 1 2 3; do      # hdiutil falla a veces con "Resource busy"
  hdiutil create -quiet -volname "OctopusMaze $VERSION" -srcfolder "$TRABAJO/dmg" -fs HFS+ \
    -format UDZO -ov "$OUT/$DMG" && break
  [[ $intento == 3 ]] && { echo "No se pudo crear el DMG." >&2; exit 1; }
  sleep 3
done
(cd "$OUT" && shasum -a 256 "$DMG" > "$DMG.sha256")

echo "DMG generado:"
ls -lh "$OUT/$DMG"
