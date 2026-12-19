from plyer import orientation
import mates
import KerberosIA
import Luces

import logging
import statistics
import MazeLab
import Sonido
import random
import os
import sys

import time

import pygame
from pygame.locals import *

import pygame as pg
from pygame.math import Vector2

IMG_DIR = "Resources"
DEBUG_IA = False

# Especificación de la paleta de colores
BLANCO = (255, 255, 255)
GRIS = (155, 155, 155)
NEGRO = (0, 0, 0)
ROJO = (255, 0, 0)
VERDE = (0, 255, 0)
AZUL = (0, 0, 255)
AMARILLO = (255, 255, 0)
AMARILLO_CLARO = (253, 253, 150)
MARRON = (200, 100, 0)
CYAN = (0, 255, 255)
MAGENTA = (255, 0, 255)
HC74225 = (199, 66, 37)
H61CD35 = (97, 205, 53)

SCREEN_WIDTH = 864
SCREEN_HEIGHT = 1000

BIAS = 136

# Directorio de imágenes principal
carpeta_imagenes = os.path.join(IMG_DIR, "imagenes")

IMG_DIR = "./Resources"
DEBUG_IA = False # Flag para controlar los print

# Especificación de la paleta de colores
BLANCO = (255, 255, 255)
NEGRO = (0, 0, 0)
ROJO = (255, 0, 0)
VERDE = (0, 255, 0)
AZUL = (0, 0, 255)
HC74225 = (199, 66, 37)
H61CD35 = (97, 205, 53)

def load_image(nombre, dir_imagen, alpha=False):
    # Encontramos la ruta completa de la imagen
    ruta = os.path.join(dir_imagen, nombre)
    try:
        image = pygame.image.load(ruta)
    except:
        print("Error, no se puede cargar la imagen: " + ruta)
        logging.error("Error, no se puede cargar la imagen: " + ruta)
        sys.exit(1)

    # Comprobar si la imagen tiene "canal alpha" (como los png)
    if alpha is True:
        image = image.convert_alpha()
    else:
        image = image.convert()
    return image

def detectar_colision(rect1, rect2):
    if not rect1.colliderect(rect2):
        return None
    
    dx_izq = abs(rect1.right - rect2.left)
    dx_der = abs(rect1.left - rect2.right)
    dy_arr = abs(rect1.bottom - rect2.top)
    dy_aba = abs(rect1.top - rect2.bottom)
    
    min_col = min(dx_izq, dx_der, dy_arr, dy_aba)
    
    if min_col == dx_izq:
        return "izquierda"
    elif min_col == dx_der:
        return "derecha"
    elif min_col == dy_arr:
        return "arriba"
    elif min_col == dy_aba:
        return "abajo"

class Disparos(pygame.sprite.Sprite):
    x = int
    y = int
    #  0 Arriba 1 Dcha 2 Abajo 3 Izq
    orientacion = int = 4
    isPlayer = False

    def __init__(self, dx, dy, jugador, orient):
        super().__init__()
        logging.info("INIT clase DISPARO.")
        self.isPlayer = jugador
        self.orientacion = orient

        if self.isPlayer:
            self.image = load_image("disparo.png", "./Code/assets/", alpha=True)
            self.image = pygame.transform.scale(self.image, (10, 20))
            self.municion = 10
        else:
            self.image = load_image("disparoEnemigo.png", "./Code/assets/", alpha=True)
            self.image = pygame.transform.scale(self.image, (8, 18))
            self.municion = 100
        
        if self.orientacion == 1 or self.orientacion == 3:
            self.image = pygame.transform.rotate(self.image, 90)
        
        self.rect = self.image.get_rect()
        self.rect.x = dx
        self.rect.y = dy
        self.y = dy
        self.x = dx
        self.municion = 10

    def definirMunicion(self, valor):
        self.municion = valor

    def actualizarMunicion(self, valor, sentido):  # 0 restar y 1 sumar
        if (sentido == 0):
            self.municion -= valor
        elif (sentido == 1):
            self.municion += valor

    def rotarBala(self, angulo):
        return pygame.transform.rotate(self.image, angulo)

    def update(self):
        if self.orientacion == 0: # Arriba
            self.rect.y -= 3
        elif self.orientacion == 1: # Derecha
            self.rect.x += 3
        elif self.orientacion == 2: # Abajo
            self.rect.y += 3
        else:                       # Izquierda
            self.rect.x -= 3

        if self.rect.x < 0:
            self.kill()
        elif self.rect.y < 0:
            self.kill()
        elif self.rect.x > MazeLab.ANCHO_MUNDO:  # el mundo es más ancho que la pantalla (cámara)
            self.kill()
        elif self.rect.y < BIAS:
            self.kill()
        elif self.rect.y > MazeLab.ALTO_MUNDO:  # el mundo puede ser más alto que la pantalla
            self.kill()


# ---------- Bate de béisbol: el arma cuando el jugador se queda sin balas ----------
DURACION_BATAZO = 18        # fotogramas que dura un batazo (0,3 s a 60 fps)
ARCO_BATAZO = 130           # grados que barre el bate, centrados en hacia donde mira el jugador
ANGULO_REPOSO = -60         # sin batazo, el bate va levantado (grados respecto a la orientación)
LARGO_BATE = 26             # píxeles
SEPARACION_BATE = 6         # la empuñadura, a esta distancia del centro del jugador
GOLPE_DESDE, GOLPE_HASTA = 0.25, 0.85   # parte del batazo en la que el bate golpea
# Orientación del jugador (0 arriba, 1 derecha, 2 abajo, 3 izquierda) -> ángulo en pantalla
# (0 = derecha, 90 = abajo).
ANGULO_ORIENTACION = {0: -90, 1: 0, 2: 90, 3: 180}


class Bate:
    imagenBase = None       # el bate apuntando a la derecha, con la empuñadura a la izquierda

    def __init__(self):
        if Bate.imagenBase is None:
            imagen = load_image("batebaseball.png", IMG_DIR, alpha=True)
            imagen = pygame.transform.rotate(imagen, -45)          # en el dibujo apunta arriba a la derecha
            imagen = imagen.subsurface(imagen.get_bounding_rect()).copy()
            alto = max(4, round(imagen.get_height() * LARGO_BATE / imagen.get_width()))
            Bate.imagenBase = pygame.transform.smoothscale(imagen, (LARGO_BATE, alto))
        self.fotogramas = 0     # fotogramas que le quedan al batazo (0 = no está golpeando)
        self.golpeados = set()  # enemigos ya golpeados en este batazo (cada uno, una vez)

    @property
    def activo(self):
        return self.fotogramas > 0

    # Empieza un batazo; si ya hay uno en marcha, no (devuelve False).
    def empezar(self):
        if self.activo:
            return False
        self.fotogramas = DURACION_BATAZO
        self.golpeados = set()
        return True

    def actualizar(self):
        if self.fotogramas > 0:
            self.fotogramas -= 1

    # Lo que lleva hecho el batazo, de 0 a 1.
    def progreso(self):
        return (DURACION_BATAZO - self.fotogramas) / DURACION_BATAZO if self.activo else 0.0

    # Ángulo del bate en pantalla: en reposo, levantado; durante el batazo, barre el arco.
    def angulo(self, orientacion):
        base = ANGULO_ORIENTACION.get(orientacion, 0)
        if not self.activo:
            return base + ANGULO_REPOSO
        return base - ARCO_BATAZO / 2 + ARCO_BATAZO * self.progreso()

    def golpea(self):
        return self.activo and GOLPE_DESDE <= self.progreso() <= GOLPE_HASTA

    def _direccion(self, orientacion):
        return pygame.math.Vector2(1, 0).rotate(self.angulo(orientacion))

    # Puntos del bate (de la mitad a la punta) con los que se golpea.
    def puntos(self, centro, orientacion):
        d = self._direccion(orientacion)
        empunadura = pygame.math.Vector2(centro) + d * SEPARACION_BATE
        return [empunadura + d * (LARGO_BATE * t) for t in (0.5, 0.75, 1.0)]

    def dibujar(self, superficie, centro, orientacion):
        d = self._direccion(orientacion)
        imagen = pygame.transform.rotate(self.imagenBase, -self.angulo(orientacion))
        medio = pygame.math.Vector2(centro) + d * (SEPARACION_BATE + LARGO_BATE / 2)
        superficie.blit(imagen, imagen.get_rect(center=(round(medio.x), round(medio.y))))


# ---------- Pistola en la mano del jugador ----------
ANCHO_PISTOLA = 13          # píxeles
# Desde el centro del jugador: pegada al cuerpo y por debajo de los ojos, hacia donde mira.
POSICION_PISTOLA = {0: (8, 5), 1: (6, 5), 2: (6, 6), 3: (-6, 5)}


class Pistola:
    imagenes = None         # {orientación: imagen con el cañón hacia donde mira el jugador}

    def __init__(self):
        if Pistola.imagenes is None:
            imagen = load_image("pistola.png", IMG_DIR, alpha=True)            # en el dibujo apunta a la izquierda
            imagen = imagen.subsurface(imagen.get_bounding_rect()).copy()
            alto = max(4, round(imagen.get_height() * ANCHO_PISTOLA / imagen.get_width()))
            izquierda = pygame.transform.smoothscale(imagen, (ANCHO_PISTOLA, alto))
            derecha = pygame.transform.flip(izquierda, True, False)
            Pistola.imagenes = {1: derecha, 3: izquierda,
                                0: pygame.transform.rotate(derecha, 90), 2: pygame.transform.rotate(derecha, -90)}

    # Dónde se pinta la pistola (para un jugador con ese centro, mirando hacia 'orientacion').
    def rectEn(self, centro, orientacion):
        imagen = self.imagenes.get(orientacion, self.imagenes[1])
        dx, dy = POSICION_PISTOLA.get(orientacion, POSICION_PISTOLA[1])
        return imagen.get_rect(center=(centro[0] + dx, centro[1] + dy))

    def dibujar(self, superficie, centro, orientacion):
        imagen = self.imagenes.get(orientacion, self.imagenes[1])
        superficie.blit(imagen, self.rectEn(centro, orientacion))


ARMAS_MANO = ("bate", "pistola")    # tecla 1: bate, tecla 2: pistola


class Player(pygame.sprite.Sprite):
    x = 23
    y = 23
    prev_x = 23
    prev_y = 23
    casilla = 0

    vida = int

    flagDisparo = False
    orientacion = 1  # 1 arriba, 2 derecha, 3 abajo y 4 izquierda.
    speedV = 2
    speedH = 2
    image = None
    rect = None
    arma = int = 2
    municion = int = 10
    bala = Disparos
    balas = pygame.sprite.Group()
    MazeParedes = pygame.sprite.Group

    llavePuerta = bool = False
    llaveFinNivel = bool = False
    champi = bool = False
    pistola = bool = True
    granada = bool = False
    laser = bool = False

    gestionSonidoFX = Sonido.Sonido()
    sonidoDisparo = None
    canalDisparo = pygame.mixer.Channel(1)

    def __init__(self):
        logging.info("Init Player")
        super().__init__()
        self.flagDisparo = False
        self.image = load_image("player_modif.png", IMG_DIR, alpha=True)
        self.image = pygame.transform.scale(self.image, (22, 22))
        self.rect = self.image.get_rect()
        self.mask = pygame.mask.from_surface(self.image)
        
        self.sonidoDisparo = pygame.mixer.Sound("./Resources/Sonidos/gunshot.mp3")
        self.bate = Bate()
        self.pistolaMano = Pistola()
        self.arma = "pistola"       # arma elegida (teclas 1 y 2)

    def seleccionarArma(self, arma):
        if arma not in ARMAS_MANO:
            raise ValueError(f"Arma desconocida: {arma}")
        self.arma = arma

    # El bate se usa si está elegido o si no quedan balas.
    def usaBate(self):
        return self.arma == "bate" or self.municion <= 0

    # Barra espaciadora sin balas: batazo (False si ya está dando uno).
    def batazo(self):
        return self.usaBate() and self.bate.empezar()

    def inicio(self, vx, vy):
        self.x = random.randint(0, vx)
        self.y = random.randint(BIAS, vy)
        self.prev_x = self.x
        self.prev_y = self.y

    def stop(self):
        self.speedH = 0
        self.speedV = 0

    def andar(self):
        if(self.speedH < 6):
            self.speedH = self.speedH + 1
        else:
            self.speedH = 2

        if (self.speedV < 6):
            self.speedV = self.speedV + 1
        else:
            self.speedV = 2

    def guardarPosicionPrevia(self):
        self.prev_x = self.x
        self.prev_y = self.y

    def moveRight(self):
        self.andar()
        self.guardarPosicionPrevia()

        self.x = self.x + self.speedH
        self.logMovimiento("Derecha", self.x, self.y)
        self.orientacion = 1

    def moveLeft(self):
        self.andar()
        self.guardarPosicionPrevia()

        self.x = self.x - self.speedH
        
        # self.logMovimiento('Izquierda', self.x, self.y)
        self.orientacion = 3

    def moveUp(self):
        self.andar()
        self.guardarPosicionPrevia()

        self.y = self.y - self.speedV
        # self.logMovimiento('Arriba', self.x, self.y)
        self.orientacion = 0

    def moveDown(self):
        self.andar()
        self.guardarPosicionPrevia()

        self.y = self.y + self.speedV
        # self.logMovimiento('Abajo', self.x, self.y)
        self.orientacion = 2

    def asignarVida(self, valor):
        self.vida = valor

    def cambiarVida(self, valor):
        self.vida += valor

    def getPosicion(self):
        return self.casilla

    def logMovimiento(self, direccion, finalx, finaly):
        logging.info('Movimiento %s hasta x: %s, y %s', direccion, finalx, finaly)

    def pintarJugador(self):
        logging.info("Pintamos Jugador")

    def update(self):
        # Actualizar el rectángulo de colisión con la posición actual
        self.rect.x = self.x
        self.rect.y = self.y
        # logging.info("Player INFO: Velocidad V %s y VeloH %s", self.speedV, self.speedH)

    def rotar(self, angulo):
        return pygame.transform.rotate(self.image, angulo)

    def escalaGrises(self):
        return pygame.transform.grayscale(self.image)

    def disparo(self):
        if self.municion > 0:
            # logging.info("Player DISPARO: Hay munición.")
            self.bala = Disparos(self.x, self.y, True, self.orientacion)
            if self.orientacion in (1, 3):
                # En horizontal la bala sale justo delante del cañón de la pistola (a su altura, por
                # debajo de los ojos), sin taparla.
                pistola = self.pistolaMano.rectEn(
                    (self.x + self.rect.width // 2, self.y + self.rect.height // 2), self.orientacion)
                self.bala.rect.centery = pistola.centery
                if self.orientacion == 1:
                    self.bala.rect.left = pistola.right
                else:
                    self.bala.rect.right = pistola.left
                self.bala.x, self.bala.y = self.bala.rect.x, self.bala.rect.y
            self.balas.add(self.bala)
            self.flagDisparo = True
            self.municion -= 1
            if self.canalDisparo.get_busy():
                self.canalDisparo.stop()
            self.canalDisparo.play(self.sonidoDisparo)
            return True
        return False  # sin munición: no sale ninguna bala

    def dibujaDañoPlayer(self) -> pygame.Surface:
        imagen_roja = self.image.copy()
        
        mascara_roja = pygame.Surface(
            imagen_roja.get_size(),
            pygame.SRCALPHA
        )

        mascara_roja.fill((255, 0, 0, 180))  # 180 ≈ 70% opacidad

        imagen_roja.blit(
            mascara_roja,
            (0, 0),
            special_flags=pygame.BLEND_RGBA_MULT
        )

        return imagen_roja

class Enemigo(pygame.sprite.Sprite):
    x = 12
    y = 12
    prev_x = None
    prev_y = None
    casilla = int = 0

    vida = int
    flagDisparo = bool = False
    isJefeEnemigo = bool = False
    isColision = bool = False

    alarma = bool = False
    # bocadilloTexto vars
    bubble_start_time = pygame.time.get_ticks()
    bubble_duration = 10000  # 10 segundos
    fade_duration = 2000     # últimos 2 segundos para desvanecerse
    fontBocadillo = None
    avisoAlerta_ms = None  # momento en que se puso en alerta (para el bocadillo "¿ ? ?")
    alarmaDestino = None   # Luces.LuzAlarma que va a encender (tras ver al jugador)
    casillaVuelta = None   # casilla de su zona a la que vuelve después

    posicionesRecorridas = []
    tiempoOlvido = 5

    orientacion = int  # 0 Arriba 1 Derecha 2 Abajo 3 Izquierda

    visionImage = None
    velocidadVisionRotacion = float = 1.5
    visionPos = Vector2
    speedV = 1
    speedH = 1
    angle = int
    imageEnemigo = None
    imageJefeEnemigo = None
    rect = None
    bala = Disparos
    balas = pygame.sprite.Group()
    MazeInfo = []
    conexiones = None
    balasArray = []
    kia = None

    gestionSonidoFX = Sonido.Sonido()
    sonidoDisparoEnemigo = None
    canalDisparo = pygame.mixer.Channel(0)

    def __init__(self):
        super().__init__()
        self.orientacion = 2  # Abajo

        # Lista propia de cada enemigo (no compartida a nivel de clase).
        self.posicionesRecorridas = []

        # Inicio IA enemigos
        self.kia = KerberosIA.KerberosIA()
        # Cono de visión (se corta en las paredes). El del jefe lo configura el juego.
        self.conoVision = KerberosIA.VisionEnemigo()
        self.kia.KasRecorridas = self.posicionesRecorridas

        self.vida = 100
        self.municion = 100

        self.visionPos = Vector2 (0, 0)
        self.angle = 2
        self.flagDisparo = False
        # Imágenes y sonido se leen del disco una sola vez y los comparten todos los enemigos
        # (nadie los modifica: el parpadeo rojo trabaja sobre una copia).
        recursos = Enemigo.recursosCompartidos()
        self.imageEnemigo = recursos["enemigo"]
        self.imageJefeEnemigo = recursos["jefe"]
        self.rect = self.imageJefeEnemigo.get_rect()
        # self.visionImage = load_image("linterna.png", "Code/assets", alpha=True)
        # self.visionImage = pygame.transform.scale(self.visionImage, (60, 60))
        self.visionImage = pygame.Surface((40, 60), pygame.SRCALPHA)
        # Coordenadas del triángulo (vértice arriba, base abajo)
        # Vértice cerca del planeta, base en el exterior
        p1 = (20, 5)   # vértice
        p2 = (5, 70)   # esquina izquierda base
        p3 = (35, 70)  # esquina derecha base
        # Dibujamos triángulo amarillo con alpha 50%
        color = (199,180,70, 128)  # RGBA → alpha=128 (50%)
        pygame.draw.polygon(self.visionImage, color, [p1, p2, p3])        
        self.visionImage.set_alpha(128)

        self.isJefeEnemigo = False
        self.visionPos = Vector2([Enemigo.x, Enemigo.y])
        self.offset = Vector2(200, 0)
        self.angle = 0
        self.sonidoDisparoEnemigo = recursos["disparo"]

    _recursos = None

    @classmethod
    def recursosCompartidos(cls):
        if cls._recursos is None:
            cls._recursos = {
                "enemigo": pygame.transform.scale(load_image("Chainsaw.png", IMG_DIR, alpha=True), (22, 22)),
                "jefe": pygame.transform.scale(load_image("wilber-eeek.png", IMG_DIR, alpha=True), (22, 22)),
                "disparo": pygame.mixer.Sound("./Resources/Sonidos/gunfire.mp3"),
            }
        return cls._recursos

    def inicio(self, vx, vy):
        # logging.info("Inicio Enemigos")
        self.x = random.randint(0, vx)
        self.y = random.randint(BIAS, vy)
        self.prev_x = self.x
        self.prev_y = self.y

    def definirJefeEnemigo(self):
        self.isJefeEnemigo = True

    def pasarConexionesIA(self):
        self.kia.conexiones = self.conexiones
    
    def guardarPosicionPrevia(self):
        self.prev_x = self.x
        self.prev_y = self.y

    def inicioCelda(self, cell):
        self.casilla = cell

    def logPosicionEnemigo(self):
        logging.info('Posición Enemigo: x: %s e y: %s con casilla --> %s', self.x, self.y, self.casilla)

    def moveRight(self):
        self.guardarPosicionPrevia()
        self.x = self.x + self.speedH
        self.orientacion = 1
        # self.logMovimiento('Derecha', self.x, self.y)

    def moveLeft(self):
        self.guardarPosicionPrevia()
        self.x = self.x - self.speedH
        self.orientacion = 3
        # self.logMovimiento('Izquierda', self.x, self.y)

    def moveUp(self):
        self.guardarPosicionPrevia()
        self.y = self.y - self.speedV
        self.orientacion = 0
        # self.logMovimiento('Arriba', self.x, self.y)

    def moveDown(self):
        self.guardarPosicionPrevia()
        self.y = self.y + self.speedV
        self.orientacion = 2
        # self.logMovimiento('Abajo', self.x, self.y)

    def moveStop(self):
        self.guardarPosicionPrevia()

    def getPosicion(self):
        return self.casilla

    def vision(self, pos):
        logging.info("Pintamos cono de visión")
        
    # Hacia dónde mira el cono de visión: los enemigos normales, hacia donde caminan;
    # el jefe barre a su alrededor girando (visionRotar).
    def anguloVision(self):
        if self.isJefeEnemigo:
            return self.angle
        return Luces.ANGULO_ORIENTACION.get(self.orientacion, 90)

    def visionRotar(self):
        # logging.info("visión Rotar")
        self.angle = (self.angle + self.velocidadVisionRotacion) % 360
        # Add the rotated offset vector to the pos vector to get the rect.center.
        # self.visionImage = pygame.transform.rotate(self.visionImage, self.angle)

    # MÉTODO UPDATE.
    #----------------------
    def update(self):
        # logging.debug('Dentro Update ENEMIGOS.')

        if self.isJefeEnemigo:
            self.updateJefe()
        else:
            # Guardar posición previa
            self.prev_x = self.x
            self.prev_y = self.y

            # Actualizar el rectángulo de colisión con la posición actual
            self.rect.x = self.x
            self.rect.y = self.y

            self.patrullar()

            # Actualizar rect tras mover
            self.rect.x = self.x
            self.rect.y = self.y

            self.borrarRecorridosAntiguos()

    # Enemigo normal: patrulla su zona (habitación o pasillo). La IA decide la dirección al pasar
    # por el centro de cada casilla; entre medias sigue recto. Sin zonas asignadas sigue en su dirección.
    def patrullar(self):
        cx = self.x + self.rect.width // 2
        cy = self.y + self.rect.height // 2
        if self.kia.rumbo is not None and MazeLab.Maze.estaCentroCasilla(cx, cy):
            # Va a una casilla concreta (a encender una alarma o de vuelta a su zona).
            self.kia.casilla = MazeLab.Maze.calcularCasilla(cx, cy)
            direccion = self.kia.direccionHacia(self.kia.rumbo)
            if direccion is None:
                return  # ha llegado (o no hay camino): espera a que Laberinto le dé otro rumbo
            self.orientacion = direccion
        elif self.kia.zonas is not None and MazeLab.Maze.estaCentroCasilla(cx, cy):
            self.kia.casilla = MazeLab.Maze.calcularCasilla(cx, cy)
            self.kia.orientacion = self.orientacion
            direccion = self.kia.direccionPatrulla()
            if direccion is None:
                return  # no tiene adónde ir dentro de su zona
            self.orientacion = direccion
        if self.orientacion in (0, 1, 2, 3):
            self.elegirDireccion(self.orientacion)

    # MÉTODO UPDATE JEFE JEFE BOSS.
    #---------------------------------
    def updateJefe(self):
        # logging.debug('Dentro Update JEFE BOSS.')
        # print('Dentro Update JEFE BOSS.')
        # Guardar posición previa
        self.prev_x = self.x
        self.prev_y = self.y

        self.kia.definirPosicion(
            self.x + (self.rect.width // 2),
            self.y + (self.rect.height // 2)
        )

        # Actualizar el rectángulo de colisión con la posición actual
        self.rect.x = self.x
        self.rect.y = self.y
        
        self.visionRotar()

        cx = self.x + self.rect.width // 2
        cy = self.y + self.rect.height // 2

        # Sölo usar la IA al pasar el centro de la casilla actual.
        if MazeLab.Maze.estaCentroCasilla(cx, cy):
            # print("Dentro ZENTRO Centro Kasiya - cálculo IA.")
            self.kia.casilla = MazeLab.Maze.calcularCasilla(cx, cy)
            self.kia.definirPosicion(cx, cy)

            dir = self.kia.update()
            # print("Dir = ", dir)
        
            self.elegirDireccion(dir)
        else: # Seguimos moviendo misma dirección de antes
            self.elegirDireccion(self.orientacion)

        self.borrarRecorridosAntiguos()

    def elegirDireccion(self, dir):
        # print("Dentro Elección dirección.")
        # Arriba
        if dir == 0:
            # print("Arriba")
            self.moveUp()
        # Derecha
        elif dir == 1:
            self.moveRight()
        # Abajo
        elif dir == 2:
            self.moveDown()
        # Izquierda
        elif dir == 3:
            self.moveLeft()
        # Caso extraño    
        else:
            self.moveDown()
            logging.debug("Jefe Enemigo mueve abajo")

    def revertir_movimiento(self):
        # Revertir a la posición previa tras colisión
        if hasattr(self, 'prev_x') and hasattr(self, 'prev_y'):
            self.x = self.prev_x
            self.y = self.prev_y

    def cambiar_direccion(self):
        if self.isJefeEnemigo:
            if self.kia is not None:
                self.kia.colisionParedes = True
            return

        # Media vuelta (sin tocar la velocidad: el sentido lo da la orientación).
        # Arriba
        if self.orientacion == 0:
            self.orientacion = 2
        # Abajo    
        elif self.orientacion == 2:
            self.orientacion = 0
        # Derecha     
        elif self.orientacion == 1:
            self.orientacion = 3
        # Izquierda
        elif self.orientacion == 3:
            self.orientacion = 1

        self.kia.orientacion = self.orientacion
        # Pequeño desplazamiento para evitar quedarse pegado
        #self.rect.y = self.y

    def logMovimiento(self, direccion, finalx, finaly):
        logging.info('Movimiento %s hasta x: %s, y %s', direccion, finalx, finaly)

    def detectarColision(self):
        # print("Dentro colision en ENEMIGO. <-- ")
        pass

        # self.isColision = True
        # self.kia.colisionParedes = True
        # 
        # self.kia.orientacion = self.orientacion
        # dir = self.kia.update()
        # self.elegirDireccion(dir)
        # 
        # self.isColision = False
        
    def imagenActual(self):
        return self.imageJefeEnemigo if self.isJefeEnemigo else self.imageEnemigo

    def rotar(self, angulo):
        return pygame.transform.rotate(self.imagenActual(), angulo)

    def escalaGrises(self):
        return pygame.transform.grayscale(self.imagenActual())

    # Aquí guardamos la posición donde está el enemigo donde no está el jugador.
    def cargarCasillaRecorrido(self, casilla):
        existe = any(v == casilla for v, t in self.posicionesRecorridas)
        # Sólo cargamos posiciones que no hayamos recorrido.
        if not existe:
            self.posicionesRecorridas.append((casilla, time.time()))

    def borrarRecorridosAntiguos(self):
        ahora = time.time()
        # Se modifica la lista en sitio para que kia.KasRecorridas siga apuntando a ella.
        self.posicionesRecorridas[:] = [(v, t) for (v, t) in self.posicionesRecorridas if ahora - t < self.tiempoOlvido]
        
    def bocadilloTexto(self, surface, text, posx, posy, alpha, color=(255, 255, 255), text_color=(0, 0, 0)):
        # Dibuja un bocadillo de texto con transparencia controlada por alpha.
        # La fuente se crea una sola vez y se reutiliza.
        if Enemigo.fontBocadillo is None:
            Enemigo.fontBocadillo = pygame.font.SysFont("arial", 20)
        text_surf = Enemigo.fontBocadillo.render(text, True, text_color)
        text_rect = text_surf.get_rect()

        padding = 10
        bubble_width = text_rect.width + padding * 2
        bubble_height = text_rect.height + padding * 2

        bubble_rect = pygame.Rect(0, 0, bubble_width, bubble_height)
        bubble_rect.midbottom = (posx, posy - 10)

        # Superficie con canal alfa
        bubble_surf = pygame.Surface((bubble_width, bubble_height + 10), pygame.SRCALPHA)

        # Color con opacidad (alpha)
        bubble_color = (*color[:3], alpha)

        # Cuerpo del bocadillo
        pygame.draw.rect(bubble_surf, bubble_color, (0, 0, bubble_width, bubble_height), border_radius=10)

        # Punta
        pygame.draw.polygon(bubble_surf, bubble_color, [
            (bubble_width // 2 - 8, bubble_height),
            (bubble_width // 2 + 8, bubble_height),
            (bubble_width // 2, bubble_height + 10)
        ])

        # Texto (se aplica opacidad igual al bocadillo)
        text_with_alpha = text_surf.copy()
        text_with_alpha.fill((255, 255, 255, alpha), special_flags=pygame.BLEND_RGBA_MULT)

        bubble_surf.blit(text_with_alpha, (padding, padding))
        surface.blit(bubble_surf, bubble_rect.topleft)

    def restarRelojBocadilloTexto(self):
        self.bubble_start_time = pygame.time.get_ticks()

    def disparo(self):
        if self.municion > 0:
            self.bala = Disparos(self.rect.centerx, self.rect.top, False, self.orientacion)
            self.balas.add(self.bala)
            self.flagDisparo = True
            self.municion -= 1
            if self.canalDisparo.get_busy():
                self.canalDisparo.stop()
            self.canalDisparo.play(self.sonidoDisparoEnemigo)

    # Una bala del jugador alcanza al enemigo. Devuelve True si muere (y lo quita de sus grupos).
    def recibirDisparo(self, dano):
        if not self.alive():
            return False
        self.vida -= dano
        if self.vida <= 0:
            self.vida = 0
            self.kill()
            return True
        return False

    def dibujaDaño(self, Jefe) -> pygame.Surface:
        if Jefe:
            imagen_roja = self.imageJefeEnemigo.copy()
        else:
            imagen_roja = self.imageEnemigo.copy()
        
        mascara_roja = pygame.Surface(
            imagen_roja.get_size(),
            pygame.SRCALPHA
        )

        mascara_roja.fill((255, 0, 0, 180))  # 180 ≈ 70% opacidad

        imagen_roja.blit(
            mascara_roja,
            (0, 0),
            special_flags=pygame.BLEND_RGBA_MULT
        )

        return imagen_roja
