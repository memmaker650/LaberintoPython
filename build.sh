#!/usr/bin/env bash
# Genera el paquete versionado del juego en dist/.
#
# Uso:
#   ./build.sh v0.3          -> dist/LaberintoPython-0.3.tar.gz y .zip
#   ./build.sh               -> versión sacada de git (git describe), p. ej. 0.2-3-gabc123
#   En un Mac genera también el DMG con el juego y el editor de niveles (ver build_dmg.sh):
#                               dist/LaberintoPython-0.3-arm64.dmg
#   SIN_DMG=1 ./build.sh     -> sin el DMG
#   GIT_REF=v0.2 ./build.sh v0.2   -> empaqueta el código tal como estaba en el tag v0.2
#
# Solo se empaquetan ficheros guardados en git: los cambios sin commit NO entran.
# Lo usan los workflows de .github/workflows/, pero también funciona a mano.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

NAME="LaberintoPython"
# Qué entra en el paquete (carpetas y ficheros de la raíz del repo).
INCLUDE=(Code Resources Levels DB MazeMapCreator requirements.txt README.md)
# Qué se excluye de lo anterior.
EXCLUDE=(Code/Pruebas)

GIT_REF="${GIT_REF:-HEAD}"
PYTHON="${PYTHON:-python3}"

# --- Versión ---------------------------------------------------------------
VERSION="${1:-}"
if [[ -z "$VERSION" ]]; then
  VERSION="$(git describe --tags --always "$GIT_REF" 2>/dev/null || echo "dev")"
fi
VERSION="${VERSION#v}"   # v0.3 -> 0.3
if [[ ! "$VERSION" =~ ^[0-9A-Za-z._-]+$ ]]; then
  echo "Versión no válida: '$VERSION'" >&2
  exit 1
fi
if ! git rev-parse -q --verify "$GIT_REF^{commit}" >/dev/null; then
  echo "No existe en git: '$GIT_REF'" >&2
  exit 1
fi
PKG="$NAME-$VERSION"
echo "Construyendo $PKG (desde $GIT_REF = $(git rev-parse --short "$GIT_REF^{commit}"))"

# --- Extraer los ficheros desde git -----------------------------------------
PATHS=()
for p in "${INCLUDE[@]}"; do
  if git cat-file -e "$GIT_REF:$p" 2>/dev/null; then
    PATHS+=("$p")
  else
    echo "  Aviso: '$p' no existe en $GIT_REF, se omite."
  fi
done
for e in "${EXCLUDE[@]}"; do PATHS+=(":(exclude)$e"); done

OUT="${OUT_DIR:-$DIR/dist}"   # OUT_DIR permite elegir otra carpeta de salida
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$OUT"

git archive --format=tar --prefix="$PKG/" "$GIT_REF" -- "${PATHS[@]}" | tar -x -C "$STAGE"

# --- Comprobación: todo el Python compila -------------------------------------
"$PYTHON" -m compileall -q "$STAGE/$PKG" >/dev/null
find "$STAGE/$PKG" -name "__pycache__" -type d -prune -exec rm -rf {} +

# --- Ficheros extra del paquete -----------------------------------------------
echo "$VERSION" > "$STAGE/$PKG/VERSION"

cat > "$STAGE/$PKG/jugar.sh" <<'EOF'
#!/usr/bin/env bash
# Arranca el juego. La primera vez crea un entorno virtual con las dependencias.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
PY="${PYTHON:-python3.11}"
if [[ ! -x venv/bin/python ]]; then
  echo "Primera ejecución: instalando dependencias con $PY ..."
  "$PY" -m venv venv
  venv/bin/python -m pip install -q -r requirements.txt
fi
exec venv/bin/python Code/Laberinto.py
EOF
chmod +x "$STAGE/$PKG/jugar.sh"

# --- Empaquetado ---------------------------------------------------------------
export COPYFILE_DISABLE=1   # sin ficheros ._* de macOS dentro del tar
rm -f "$OUT/$PKG.tar.gz" "$OUT/$PKG.zip" "$OUT/$PKG.sha256"
tar -czf "$OUT/$PKG.tar.gz" -C "$STAGE" "$PKG"
(cd "$STAGE" && zip -qrX "$OUT/$PKG.zip" "$PKG")
(cd "$OUT" && shasum -a 256 "$PKG.tar.gz" "$PKG.zip" > "$PKG.sha256")

echo "Paquetes generados:"
ls -lh "$OUT/$PKG".tar.gz "$OUT/$PKG".zip "$OUT/$PKG".sha256

# --- DMG (solo macOS) ------------------------------------------------------------
if [[ "$(uname)" == "Darwin" && -z "${SIN_DMG:-}" ]]; then
  if grep -qs "def carpeta_niveles" "$STAGE/$PKG/Code/rutas.py"; then
    OUT_DIR="$OUT" "$DIR/build_dmg.sh" "$VERSION" "$STAGE/$PKG"
  else
    echo "  Aviso: el código de $GIT_REF es anterior a las aplicaciones .app, no se genera el DMG."
  fi
fi
