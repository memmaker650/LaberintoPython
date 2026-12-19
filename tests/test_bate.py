# Bate de béisbol: el arma del jugador cuando se queda sin balas. La barra espaciadora da un batazo
# (un barrido en arco delante del jugador) que golpea a los enemigos que toca.
import pygame
import pytest

import Laberinto
import player
from player import ARCO_BATAZO, DURACION_BATAZO, Bate, Pistola
from test_laberinto import app, ejecutar, enemigos_normales, juego, mover_jugador, teclas  # noqa: F401 (fixtures)


# ---------- El bate ----------

def test_imagen_del_bate():
    Bate()
    assert Bate.imagenBase.get_width() == player.LARGO_BATE
    assert Bate.imagenBase.get_height() < Bate.imagenBase.get_width()     # tumbado, apuntando a la derecha


def test_un_batazo_dura_y_no_se_solapa():
    bate = Bate()
    assert not bate.activo and bate.empezar() and bate.activo
    assert not bate.empezar()                                   # ya está golpeando
    for _ in range(DURACION_BATAZO):
        bate.actualizar()
    assert not bate.activo and bate.empezar()


@pytest.mark.parametrize("orientacion, base", [(0, -90), (1, 0), (2, 90), (3, 180)])
def test_el_batazo_barre_un_arco_hacia_donde_mira(orientacion, base):
    bate = Bate()
    assert bate.angulo(orientacion) == base + player.ANGULO_REPOSO
    bate.empezar()
    angulos = []
    golpes = []
    while bate.activo:
        bate.actualizar()
        if bate.activo:
            angulos.append(bate.angulo(orientacion))
            golpes.append(bate.golpea())
    assert angulos == sorted(angulos)                           # siempre en el mismo sentido
    assert angulos[0] < base < angulos[-1] and angulos[-1] - angulos[0] < ARCO_BATAZO
    assert True in golpes and not golpes[0] and not golpes[-1]  # sólo golpea en la parte central


def test_puntos_del_bate_delante_del_jugador():
    bate = Bate()
    bate.empezar()
    bate.fotogramas = DURACION_BATAZO // 2                      # a mitad: apunta justo delante
    puntos = bate.puntos((100, 100), 1)
    assert all(p.x > 100 and abs(p.y - 100) < 1 for p in puntos)
    assert max(p.x for p in puntos) == 100 + player.SEPARACION_BATE + player.LARGO_BATE


# ---------- En el juego ----------

def test_con_balas_dispara_sin_balas_batazo(juego):
    juego.player.municion = 3
    juego.accionJugador()
    assert juego.player.municion == 2 and len(juego.player.balas) == 1 and not juego.player.bate.activo
    juego.player.municion = 0
    juego.accionJugador()
    assert juego.player.bate.activo and len(juego.player.balas) == 1


def preparar_golpe(juego, separacion=15):
    # Jugador mirando a la derecha en el pasillo de la fila 9 y un perro justo delante.
    mover_jugador(juego, 33 * 32 + 5, 9 * 32 + Laberinto.BIAS + 5)
    juego.player.rect.topleft = (juego.player.x, juego.player.y)
    juego.player.orientacion = 1
    juego.player.municion = 0
    perro = enemigos_normales(juego)[0]
    centro = juego.player.rect.center
    perro.x, perro.y = centro[0] + separacion, centro[1] - 11
    perro.rect.topleft = (perro.x, perro.y)
    for otro in list(juego.EnemigosGroup):
        if otro is not perro:
            otro.kill()
    juego.player.bate.empezar()
    juego.player.bate.fotogramas = DURACION_BATAZO // 2         # en la parte que golpea
    return perro


def test_el_batazo_hiere_una_vez_por_batazo(juego):
    perro = preparar_golpe(juego)
    vida = perro.vida
    assert juego.golpesBate() == [perro] and perro.vida == vida - Laberinto.DANO_BATE
    assert juego.golpesBate() == [] and perro.vida == vida - Laberinto.DANO_BATE


def test_dos_batazos_matan_a_un_perro_y_dan_puntos(juego):
    perro = preparar_golpe(juego)
    puntos = juego.HeadPuntuacion.puntos
    juego.golpesBate()
    juego.player.bate.fotogramas = 0
    juego.player.bate.empezar()
    juego.player.bate.fotogramas = DURACION_BATAZO // 2
    juego.golpesBate()
    assert not perro.alive() and juego.HeadPuntuacion.puntos == puntos + Laberinto.PUNTOS_ENEMIGO


def test_no_golpea_lejos_ni_fuera_de_tiempo(juego):
    perro = preparar_golpe(juego, separacion=60)
    assert juego.golpesBate() == []
    perro = preparar_golpe(juego)
    juego.player.bate.fotogramas = DURACION_BATAZO              # justo al empezar: aún no golpea
    assert juego.golpesBate() == [] and perro.vida == 100


def test_el_bate_no_atraviesa_paredes(juego):
    perro = preparar_golpe(juego)
    pared = pygame.sprite.Sprite()
    pared.rect = pygame.Rect(juego.player.rect.centerx + 10, juego.player.rect.y - 10, 3, 40)
    juego.maze.MazeParedes.add(pared)
    try:
        assert juego.golpesBate() == [] and perro.vida == 100
    finally:
        pared.kill()


def test_on_loop_anima_el_batazo(juego):
    juego.player.municion = 0
    juego.accionJugador()
    for _ in range(DURACION_BATAZO):
        juego.on_loop()
    assert not juego.player.bate.activo


def test_se_pinta_el_bate_sin_balas(juego):
    juego.player.municion = 5
    juego.on_render()
    assert juego.HeadGunAmmo.textoArma == "Pistola"
    llamadas = []
    original = juego.player.bate.dibujar
    juego.player.bate.dibujar = lambda *a: llamadas.append(a) or original(*a)
    juego.on_render()
    assert llamadas == []
    juego.player.municion = 0
    juego.on_render()
    assert len(llamadas) == 1 and juego.HeadGunAmmo.textoArma == "Bate" and juego.HeadGunAmmo.textoMunicion == "-"


def test_dibujar_el_bate_pinta_junto_al_jugador():
    sup = pygame.Surface((100, 100))
    sup.fill((0, 0, 0))
    Bate().dibujar(sup, (50, 50), 1)
    pintados = [(x, y) for x in range(100) for y in range(100) if sup.get_at((x, y))[:3] != (0, 0, 0)]
    assert pintados and all(abs(x - 50) <= 40 and abs(y - 50) <= 40 for x, y in pintados)


# ---------- Pistola en la mano y cambio de arma (teclas 1 y 2) ----------

def dibujado(funcion, centro=(50, 50), orientacion=1):
    sup = pygame.Surface((100, 100))
    sup.fill((0, 0, 0))
    funcion(sup, centro, orientacion)
    return [(x, y) for x in range(100) for y in range(100) if sup.get_at((x, y))[:3] != (0, 0, 0)]


@pytest.mark.parametrize("orientacion", [0, 1, 2, 3])
def test_la_pistola_va_pegada_al_cuerpo(orientacion):
    pintados = dibujado(Pistola().dibujar, orientacion=orientacion)
    # Dentro (o casi) del jugador de 22x22 centrado en (50, 50).
    assert pintados and all(abs(x - 50) <= 14 and abs(y - 50) <= 14 for x, y in pintados)


@pytest.mark.parametrize("orientacion", [1, 3])
def test_la_pistola_por_debajo_de_los_ojos_y_hacia_donde_mira(orientacion):
    pintados = dibujado(Pistola().dibujar, orientacion=orientacion)
    assert min(y for _, y in pintados) >= 50                    # los ojos están en la mitad de arriba
    xs = [x for x, _ in pintados]
    assert (min(xs) > 45) if orientacion == 1 else (max(xs) < 55)


def test_la_pistola_es_mas_pequena_que_el_bate():
    Pistola()
    assert max(Pistola.imagenes[1].get_size()) < player.LARGO_BATE


def test_seleccionar_arma(juego):
    p = juego.player
    assert p.arma == "pistola" and not p.usaBate()
    p.seleccionarArma("bate")
    assert p.usaBate()
    with pytest.raises(ValueError):
        p.seleccionarArma("lanzallamas")


def test_con_el_bate_elegido_no_gasta_balas(juego):
    juego.player.municion = 5
    juego.player.seleccionarArma("bate")
    juego.accionJugador()
    assert juego.player.bate.activo and juego.player.municion == 5 and len(juego.player.balas) == 0
    juego.player.bate.fotogramas = 0
    juego.player.seleccionarArma("pistola")
    juego.accionJugador()
    assert juego.player.municion == 4 and not juego.player.bate.activo


@pytest.mark.parametrize("pulsadas, arma", [
    ([pygame.K_1], "bate"), ([pygame.K_1, pygame.K_2], "pistola"), ([pygame.K_KP2, pygame.K_KP1], "bate")])
def test_teclas_1_y_2(monkeypatch, juego, pulsadas, arma):
    monkeypatch.setattr(juego, "on_init", lambda: True)
    teclas(*[(pygame.KEYDOWN, k) for k in pulsadas])
    ejecutar(juego)
    assert juego.player.arma == arma


def test_sin_balas_aunque_elija_la_pistola_usa_el_bate(juego):
    juego.player.municion = 0
    juego.player.seleccionarArma("pistola")
    assert juego.player.usaBate()


def test_se_pinta_el_arma_elegida(juego):
    llamadas = []
    for arma in (juego.player.bate, juego.player.pistolaMano):
        original = arma.dibujar
        arma.dibujar = (lambda nombre, original: lambda *a: llamadas.append(nombre) or original(*a))(
            type(arma).__name__, original)
    juego.player.municion = 5
    juego.on_render()
    juego.player.seleccionarArma("bate")
    juego.on_render()
    assert llamadas == ["Pistola", "Bate"]
    assert juego.HeadGunAmmo.textoArma == "Bate"


def test_el_arma_elegida_se_guarda_en_la_partida(juego):
    juego.player.seleccionarArma("bate")
    estado = juego.estadoPartida()
    assert estado["jugador"]["arma"] == "bate"
    juego.player.seleccionarArma("pistola")
    juego.restaurarPartida(estado)
    assert juego.player.arma == "bate"
    del estado["jugador"]["arma"]                               # partida guardada antes de esto
    juego.restaurarPartida(estado)
    assert juego.player.arma == "pistola"


@pytest.mark.parametrize("orientacion", [1, 3])
def test_la_bala_horizontal_sale_a_la_altura_de_la_pistola(juego, orientacion):
    p = juego.player
    p.municion, p.orientacion = 5, orientacion
    p.x, p.y = 300, 400
    p.disparo()
    pistola = p.pistolaMano.rectEn((p.x + p.rect.width // 2, p.y + p.rect.height // 2), orientacion)
    assert p.bala.rect.centery == pistola.centery and p.bala.y == p.bala.rect.y
    # Justo delante del cañón: pegada a la pistola pero sin taparla.
    assert not p.bala.rect.colliderect(pistola)
    assert (p.bala.rect.left == pistola.right) if orientacion == 1 else (p.bala.rect.right == pistola.left)


@pytest.mark.parametrize("orientacion", [0, 2])
def test_la_bala_vertical_no_cambia(juego, orientacion):
    p = juego.player
    p.municion, p.orientacion = 5, orientacion
    p.x, p.y = 300, 400
    p.disparo()
    assert p.bala.rect.topleft == (300, 400)
