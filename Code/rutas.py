"""
Carpeta de datos del juego (logs y base de datos), fuera del proyecto:

  macOS:   ~/Library/Application Support/com.SkullWithGasMask/OctopusMaze
  iOS:     <contenedor de la app>/Library/Application Support/com.SkullWithGasMask/OctopusMaze
           (en iOS ~ es la carpeta privada de la app, así que la ruta relativa es la misma)
  Windows: %APPDATA%\\com.SkullWithGasMask\\OctopusMaze
  Linux:   ~/.local/share/com.SkullWithGasMask/OctopusMaze  (o $XDG_DATA_HOME)

Con la variable de entorno OCTOPUSMAZE_DATOS se puede usar otra carpeta (p. ej. para pruebas).

Dentro: log/ (un fichero por día, ver registro.py) y la base de datos OctoMaze.db.

Niveles: ejecutando el código se usa la carpeta Levels/ del proyecto. En las aplicaciones empaquetadas
(.app, ver build_dmg.sh) el juego y el editor de niveles comparten <carpeta de datos>/Levels: dentro de la
.app no se puede escribir, y así lo que se guarda en el editor lo ve el juego.
"""

import hashlib
import json
import logging
import os
import shutil
import sys
from pathlib import Path

ID_ORGANIZACION = "com.SkullWithGasMask"
NOMBRE_APP = "OctopusMaze"
VARIABLE_CARPETA = "OCTOPUSMAZE_DATOS"
NOMBRE_BD = "OctoMaze.db"
# Nombre que tenía antes la base de datos: si la carpeta aún la tiene, se renombra (no se pierden partidas).
NOMBRE_BD_ANTIGUO = "tutorial.db"
CARPETA_NIVELES = "Levels"
# Huella de cada nivel tal como se instaló: sirve para saber si el usuario lo ha editado después.
REGISTRO_NIVELES = ".niveles_instalados"      # sin .json: no es un nivel y el editor no debe listarlo


def empaquetado():
    """True si se ejecuta desde una aplicación generada con PyInstaller (.app)."""
    return bool(getattr(sys, "frozen", False)) and hasattr(sys, "_MEIPASS")


def carpeta_proyecto():
    """Carpeta que contiene Resources/, Levels/ y Code/: la raíz del proyecto o el interior de la .app."""
    if empaquetado():
        return Path(sys._MEIPASS)
    return Path(os.path.abspath(__file__)).parent.parent


def carpeta_niveles():
    """Carpeta donde el juego lee los niveles y el editor los guarda (no la crea)."""
    return (carpeta_datos() if empaquetado() else carpeta_proyecto()) / CARPETA_NIVELES


def carpeta_datos(sistema=None, inicio=None, entorno=None):
    """Carpeta de datos según el sistema (no la crea)."""
    sistema = sys.platform if sistema is None else sistema
    inicio = Path.home() if inicio is None else Path(inicio)
    entorno = os.environ if entorno is None else entorno

    if entorno.get(VARIABLE_CARPETA):
        return Path(entorno[VARIABLE_CARPETA])
    if sistema in ("darwin", "ios"):
        base = inicio / "Library" / "Application Support"
    elif sistema.startswith("win"):
        base = Path(entorno.get("APPDATA") or inicio / "AppData" / "Roaming")
    else:
        base = Path(entorno.get("XDG_DATA_HOME") or inicio / ".local" / "share")
    return base / ID_ORGANIZACION / NOMBRE_APP


def preparar_carpeta_datos(carpeta, bd_inicial=None):
    """Crea la carpeta de datos y, si aún no tiene base de datos, copia `bd_inicial` (la que viene con el
    proyecto) para conservar las partidas y estadísticas que hubiera. Devuelve la ruta de la base de datos."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    bd = carpeta / NOMBRE_BD
    antigua = carpeta / NOMBRE_BD_ANTIGUO
    if not bd.exists() and antigua.is_file():
        antigua.rename(bd)
        logging.warning("Base de datos renombrada de %s a %s", antigua, bd)
    if not bd.exists() and bd_inicial is not None and Path(bd_inicial).is_file():
        shutil.copy2(bd_inicial, bd)
        logging.warning("Base de datos copiada de %s a %s", bd_inicial, bd)
    return bd


def _huella(ruta):
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def instalar_niveles(origen, destino):
    """Copia a `destino` los niveles de `origen` que falten y actualiza los que hayan cambiado en una versión
    nueva del juego. Nunca toca un nivel editado o creado por el usuario. Devuelve los nombres copiados."""
    origen, destino = Path(origen), Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    registro = destino / REGISTRO_NIVELES
    try:
        instalados = json.loads(registro.read_text(encoding="utf-8"))
        if not isinstance(instalados, dict):
            instalados = {}
    except (OSError, ValueError):
        instalados = {}
    copiados = []
    for nivel in sorted(origen.glob("*.json")):
        copia, huella = destino / nivel.name, _huella(nivel)
        if copia.exists():
            actual = _huella(copia)
            if actual == huella:
                instalados[nivel.name] = huella
                continue
            if actual != instalados.get(nivel.name):
                continue                      # editado por el usuario: se respeta
        shutil.copyfile(nivel, copia)
        instalados[nivel.name] = huella
        copiados.append(nivel.name)
    registro.write_text(json.dumps(instalados, indent=1, sort_keys=True), encoding="utf-8")
    if copiados:
        logging.warning("Niveles copiados a %s: %s", destino, ", ".join(copiados))
    return copiados


def preparar_niveles():
    """Al arrancar: en las aplicaciones empaquetadas instala los niveles en la carpeta compartida."""
    if empaquetado():
        instalar_niveles(carpeta_proyecto() / CARPETA_NIVELES, carpeta_niveles())
