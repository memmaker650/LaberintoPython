# PyInstaller: genera las dos aplicaciones del DMG, OctopusMaze.app (juego) y MazeMapCreator.app (editor).
# Lo lanza build_dmg.sh, que indica con variables de entorno la carpeta del código y la versión.
import os

ORIGEN = os.path.abspath(os.environ["ORIGEN"])
VERSION = os.environ["VERSION"]
CODIGO = os.path.join(ORIGEN, "Code")
EDITOR = os.path.join(ORIGEN, "MazeMapCreator")
ORGANIZACION = "com.SkullWithGasMask"


def en_origen(*partes):
    return os.path.join(ORIGEN, *partes)


# Las dos llevan los niveles originales: la primera que se abre los copia a la carpeta compartida (rutas.py).
# DB/ no se incluye: contiene la partida guardada de quien desarrolla; el juego crea una base de datos vacía.
comunes = [(en_origen("Resources"), "Resources"), (en_origen("Levels"), "Levels")]
imagenes = [(en_origen("Code", "assets", "*.png"), "Code/assets"),
            (en_origen("Code", "assets", "explosions", "images"), "Code/assets/explosions/images")]


def aplicacion(nombre, programa, rutas, datos, ocultos, icono):
    a = Analysis([programa], pathex=rutas, datas=datos, hiddenimports=ocultos,
                 excludes=["tkinter", "pytest", "numpy"])
    exe = EXE(PYZ(a.pure), a.scripts, [], exclude_binaries=True, name=nombre, console=False,
              upx=False, icon=icono)
    return BUNDLE(COLLECT(exe, a.binaries, a.datas, name=nombre, upx=False),
                  name=nombre + ".app", icon=icono, version=VERSION,
                  bundle_identifier=f"{ORGANIZACION}.{nombre}",
                  info_plist={"NSHighResolutionCapable": True, "CFBundleVersion": VERSION,
                              "CFBundleDevelopmentRegion": "es"})


aplicacion("OctopusMaze", os.path.join(CODIGO, "Laberinto.py"), [CODIGO], comunes + imagenes,
           ["plyer.platforms.macosx.notification"],        # plyer lo importa en tiempo de ejecución
           en_origen("Resources", "player.icns"))
aplicacion("MazeMapCreator", os.path.join(EDITOR, "mazeMapCreator.py"), [EDITOR, CODIGO], comunes, [],
           os.path.join(SPECPATH, "editor.icns"))
