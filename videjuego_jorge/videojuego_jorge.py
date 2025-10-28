import pygame
import random
import sys

# Iniciamos Pygame: esto prepara todo para que el juego funcione.
pygame.init()

# --- CONFIGURACIÓN PRINCIPAL ---
# Definimos el tamaño de la ventana y la creamos.
ANCHO = 800
ALTO = 600
PANTALLA = pygame.display.set_mode((ANCHO, ALTO))
pygame.display.set_caption("Avión entre Torres")

# --- COLORES ---
# Aquí guardamos los colores que usaremos en el juego.
BLANCO = (255, 255, 255)
AZUL = (0, 0, 255)
NEGRO = (0, 0, 0)
ROJO = (255, 0, 0)
NARANJA = (255, 165, 0)
AMARILLO = (255, 255, 0)
CELESTE = (135, 206, 235)
GRIS = (100, 100, 100)

# --- JUGADOR (EL AVIÓN) ---
# Intentamos cargar la imagen del avión. Si no existe, usamos un cuadrado azul.
RUTA_IMAGEN_AVION = 'avion.png'
try:
    IMAGEN_AVION = pygame.image.load(RUTA_IMAGEN_AVION).convert_alpha()
    ANCHO_AVION = 50
    ALTO_AVION = 50
    IMAGEN_AVION = pygame.transform.scale(IMAGEN_AVION, (ANCHO_AVION, ALTO_AVION))
except:
    IMAGEN_AVION = pygame.Surface((50, 50))
    IMAGEN_AVION.fill(AZUL)
    ANCHO_AVION = 50
    ALTO_AVION = 50

# Posición y velocidad inicial del avión
pos_x_jugador = ANCHO // 4
pos_y_jugador = ALTO // 2
vel_jugador = 5
MAX_VEL_JUGADOR = 12

# --- OBSTÁCULOS (LAS TORRES) ---
ancho_obstaculo = 40
alto_obstaculo = 120
vel_obstaculo = 4
MAX_VEL_OBSTACULO = 12
obstaculos = []
PUNTUACION = 0
RECORD = 0

# --- BALAS ---
balas = []
vel_bala = 10
cooldown_disparo = 300
ultimo_disparo = 0

# --- ENEMIGOS ---
enemigos = []
vel_enemigo = 6
tiempo_ultimo_enemigo = 0
intervalo_enemigo = 2000

# --- ESTADOS DEL JUEGO ---
jugando = True
game_over = False
en_pantalla_inicio = True
en_creditos = False
modo_infinito = False
nivel_completado = False

# --- EFECTO DE EXPLOSIÓN ---
explosion_activa = False
explosion_radio = 0
explosion_max_radio = int((ANCHO**2 + ALTO**2) ** 0.5)
explosion_pos = (0, 0)
explosion_crecimiento = 15
explosion_tiempo_mantener = 2000
explosion_tiempo_inicio_mantener = 0
explosion_en_mantener = False

# --- CONTROL DE VELOCIDAD ---
ultimo_incremento_avion = 0
mensaje_velocidad_timer = 0

# --- FUNCIONES DEL JUEGO ---
def dibujar_jugador(x, y):
    # Dibuja el avión centrado en su posición actual
    PANTALLA.blit(IMAGEN_AVION, (x - ANCHO_AVION // 2, y - ALTO_AVION // 2))

def generar_obstaculo():
    # Crea dos torres (una arriba y otra abajo) dejando un hueco en el medio.
    hueco_y = random.randint(alto_obstaculo, ALTO - alto_obstaculo)
    obs_sup = pygame.Rect(ANCHO, 0, ancho_obstaculo, hueco_y - alto_obstaculo // 2)
    obs_inf = pygame.Rect(ANCHO, hueco_y + alto_obstaculo // 2, ancho_obstaculo, ALTO - (hueco_y + alto_obstaculo // 2))
    obstaculos.append(obs_sup)
    obstaculos.append(obs_inf)

def generar_enemigo():
    # Genera un enemigo en una posición aleatoria del lado derecho
    y = random.randint(50, ALTO - 50)
    enemigo = pygame.Rect(ANCHO, y, 40, 30)
    enemigos.append(enemigo)

def mover_obstaculos():
    # Mueve las torres hacia la izquierda y aumenta la velocidad cada 5 puntos.
    global vel_obstaculo, PUNTUACION
    for obs in obstaculos:
        obs.x -= vel_obstaculo
    if len(obstaculos) >= 2 and obstaculos[0].right < 0:
        obstaculos.pop(0)
        obstaculos.pop(0)
        PUNTUACION += 1
        if PUNTUACION % 5 == 0 and vel_obstaculo < MAX_VEL_OBSTACULO:
            vel_obstaculo += 0.5

def mover_balas():
    # Mueve las balas hacia adelante y elimina las que salen de la pantalla
    for bala in balas[:]:
        bala.x += vel_bala
        if bala.left > ANCHO:
            balas.remove(bala)

def mover_enemigos():
    # Los enemigos se mueven hacia la izquierda y desaparecen al salir de la pantalla
    for enemigo in enemigos[:]:
        enemigo.x -= vel_enemigo
        if enemigo.right < 0:
            enemigos.remove(enemigo)

def dibujar_obstaculos():
    # Dibuja las torres con pequeñas "ventanas" blancas
    for obs in obstaculos:
        pygame.draw.rect(PANTALLA, AZUL, obs)
        ventana_ancho = 6
        ventana_alto = 8
        espacio_x = 4
        espacio_y = 6
        columnas = (obs.width - espacio_x) // (ventana_ancho + espacio_x)
        filas = (obs.height - espacio_y) // (ventana_alto + espacio_y)
        for i in range(filas):
            for j in range(columnas):
                ventana_x = obs.x + espacio_x + j * (ventana_ancho + espacio_x)
                ventana_y = obs.y + espacio_y + i * (ventana_alto + espacio_y)
                pygame.draw.rect(PANTALLA, BLANCO, (ventana_x, ventana_y, ventana_ancho, ventana_alto))

def verificar_colision(jugador_x, jugador_y):
    # Verifica si el avión choca con una torre, enemigo o el borde de la pantalla
    margen_colision = 0.75
    hitbox = pygame.Rect(
        jugador_x - (ANCHO_AVION * margen_colision) // 2,
        jugador_y - (ALTO_AVION * margen_colision) // 2,
        int(ANCHO_AVION * margen_colision),
        int(ALTO_AVION * margen_colision)
    )
    for obs in obstaculos:
        if hitbox.colliderect(obs):
            return True
    for enemigo in enemigos:
        if hitbox.colliderect(enemigo):
            return True
    if hitbox.top < 0 or hitbox.bottom > ALTO:
        return True
    return False

def mostrar_texto(texto, tamaño, x, y, color=NEGRO):
    # Dibuja un texto centrado en pantalla
    fuente = pygame.font.Font(None, tamaño)
    superficie = fuente.render(texto, True, color)
    rect = superficie.get_rect(center=(x, y))
    PANTALLA.blit(superficie, rect)

def dibujar_explosion_expandida(pos, radio):
    # Dibuja un efecto de explosión que se agranda poco a poco
    colores = [AMARILLO, NARANJA, ROJO]
    radios = [radio, int(radio * 0.66), int(radio * 0.33)]
    for i, color in enumerate(colores):
        pygame.draw.circle(PANTALLA, color, pos, max(radios[i], 1))

def mostrar_creditos():
    # Pantalla final con agradecimientos y créditos
    PANTALLA.fill(NEGRO)
    mostrar_texto("🎬 CRÉDITOS 🎬", 64, ANCHO // 2, 100, AMARILLO)
    mostrar_texto("Creado por: Jorge Roldán Ocaña", 42, ANCHO // 2, 220, BLANCO)
    mostrar_texto("Dibujos: Jorge Roldán Ocaña y Fernando Vázquez", 36, ANCHO // 2, 280, BLANCO)
    mostrar_texto("Código: ChatGPT, Jorge Roldán Ocaña y Antonio Cortés", 36, ANCHO // 2, 340, BLANCO)
    mostrar_texto("Gracias por jugar ❤️", 48, ANCHO // 2, 450, ROJO)
    mostrar_texto("Presiona ESC para salir", 32, ANCHO // 2, ALTO - 80, GRIS)
    pygame.display.flip()

# --- BUCLE PRINCIPAL DEL JUEGO ---
reloj = pygame.time.Clock()
tiempo_ultimo_obstaculo = pygame.time.get_ticks()

while jugando:
    tiempo_actual = pygame.time.get_ticks()

    # --- EVENTOS DEL JUGADOR ---
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            en_creditos = True
            en_pantalla_inicio = False
            game_over = False

        # Si estamos en la pantalla de créditos, solo se puede salir con ESC
        if en_creditos:
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
                pygame.quit()
                sys.exit()

        # En la pantalla de inicio: presionar espacio para comenzar
        elif en_pantalla_inicio:
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_SPACE:
                en_pantalla_inicio = False
                game_over = False
                PUNTUACION = 0
                obstaculos = []
                enemigos = []
                balas = []
                vel_obstaculo = 4
                vel_jugador = 5
                pos_y_jugador = ALTO // 2
                explosion_activa = False
                explosion_radio = 0
                explosion_en_mantener = False
                tiempo_ultimo_obstaculo = pygame.time.get_ticks()

        # Disparo durante el juego
        elif not en_pantalla_inicio and not game_over and not en_creditos:
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_SPACE:
                if tiempo_actual - ultimo_disparo > cooldown_disparo:
                    bala = pygame.Rect(pos_x_jugador + ANCHO_AVION // 2, pos_y_jugador - 2, 10, 4)
                    balas.append(bala)
                    ultimo_disparo = tiempo_actual

        # Opciones después del Game Over
        elif game_over:
            if evento.type == pygame.KEYDOWN:
                if nivel_completado and evento.key == pygame.K_i:
                    modo_infinito = True
                    nivel_completado = False
                    game_over = False
                    PUNTUACION = 0
                    obstaculos = []
                    enemigos = []
                    balas = []
                    vel_obstaculo = 4
                    vel_jugador = 5
                    pos_y_jugador = ALTO // 2
                    explosion_activa = False
                    explosion_radio = 0
                    explosion_en_mantener = False
                    tiempo_ultimo_obstaculo = pygame.time.get_ticks()
                elif evento.key == pygame.K_SPACE and not nivel_completado:
                    en_pantalla_inicio = True
                elif evento.key == pygame.K_ESCAPE:
                    en_creditos = True
                    game_over = False

    # --- PANTALLAS ---
    if en_creditos:
        mostrar_creditos()

    elif en_pantalla_inicio:
        # Pantalla principal de bienvenida
        PANTALLA.fill(CELESTE)
        mostrar_texto("✈️ AVIÓN ENTRE TORRES ✈️", 72, ANCHO // 2, ALTO // 2 - 140, AZUL)
        mostrar_texto("Usa ↑ y ↓ para moverte", 40, ANCHO // 2, ALTO // 2 - 30, NEGRO)
        mostrar_texto("Presiona ESPACIO para disparar", 40, ANCHO // 2, ALTO // 2 + 20, NEGRO)
        mostrar_texto("Evita las torres y destruye enemigos", 36, ANCHO // 2, ALTO // 2 + 70, NEGRO)
        mostrar_texto("Presiona ESPACIO para comenzar", 40, ANCHO // 2, ALTO // 2 + 150, ROJO)
        mostrar_texto(f"Récord actual: {RECORD}", 32, ANCHO // 2, ALTO - 60, NEGRO)

    else:
        # --- LÓGICA DEL JUEGO PRINCIPAL ---
        if not game_over and not explosion_activa:
            teclas = pygame.key.get_pressed()
            if teclas[pygame.K_UP]:
                pos_y_jugador -= vel_jugador
            if teclas[pygame.K_DOWN]:
                pos_y_jugador += vel_jugador

            # Generar torres cada cierto tiempo
            intervalo = max(700, 1500 - (PUNTUACION * 20))
            if tiempo_actual - tiempo_ultimo_obstaculo > intervalo:
                generar_obstaculo()
                tiempo_ultimo_obstaculo = tiempo_actual

            mover_obstaculos()
            mover_balas()
            mover_enemigos()

            # Generar enemigos a partir de cierto puntaje
            if PUNTUACION >= 20 and tiempo_actual - tiempo_ultimo_enemigo > intervalo_enemigo:
                generar_enemigo()
                tiempo_ultimo_enemigo = tiempo_actual

            # Comprobar si una bala golpea un enemigo
            for bala in balas[:]:
                for enemigo in enemigos[:]:
                    if bala.colliderect(enemigo):
                        enemigos.remove(enemigo)
                        if bala in balas:
                            balas.remove(bala)
                        PUNTUACION += 2
                        break

            # Aumentar velocidad del avión cada 10 puntos
            if PUNTUACION % 10 == 0 and PUNTUACION != 0 and PUNTUACION != ultimo_incremento_avion:
                if vel_jugador < MAX_VEL_JUGADOR:
                    vel_jugador += 1
                    ultimo_incremento_avion = PUNTUACION
                    mensaje_velocidad_timer = tiempo_actual

            # Completamos el nivel con 40 puntos
            if not modo_infinito and PUNTUACION >= 40:
                nivel_completado = True
                game_over = True
                if PUNTUACION > RECORD:
                    RECORD = PUNTUACION

            # Si el avión choca, explota
            if verificar_colision(pos_x_jugador, pos_y_jugador):
                explosion_activa = True
                explosion_radio = 1
                explosion_pos = (pos_x_jugador, pos_y_jugador)
                if PUNTUACION > RECORD:
                    RECORD = PUNTUACION

            # Evita que el avión salga del cielo o del suelo
            pos_y_jugador = max(ALTO_AVION // 2, min(pos_y_jugador, ALTO - ALTO_AVION // 2))

        # --- EXPLOSIÓN ---
        if explosion_activa:
            PANTALLA.fill(NEGRO)
            dibujar_explosion_expandida(explosion_pos, explosion_radio)
            if explosion_radio < explosion_max_radio:
                explosion_radio += explosion_crecimiento
            else:
                if not explosion_en_mantener:
                    explosion_en_mantener = True
                    explosion_tiempo_inicio_mantener = tiempo_actual
                elif tiempo_actual - explosion_tiempo_inicio_mantener > explosion_tiempo_mantener:
                    explosion_activa = False
                    game_over = True
        else:
            # Dibujamos todo lo que se ve durante el juego
            PANTALLA.fill(CELESTE)
            dibujar_jugador(pos_x_jugador, pos_y_jugador)
            dibujar_obstaculos()
            for bala in balas:
                pygame.draw.rect(PANTALLA, AMARILLO, bala)
            for enemigo in enemigos:
                pygame.draw.polygon(PANTALLA, GRIS, [
                    (enemigo.x, enemigo.y + enemigo.height // 2),
                    (enemigo.x + enemigo.width, enemigo.y),
                    (enemigo.x + enemigo.width, enemigo.y + enemigo.height)
                ])

        # --- PUNTUACIÓN Y MENSAJES ---
        mostrar_texto(f"Puntuación: {PUNTUACION}", 36, ANCHO // 2, 30)
        if mensaje_velocidad_timer and tiempo_actual - mensaje_velocidad_timer < 1500:
            mostrar_texto("¡Velocidad aumentada!", 48, ANCHO // 2, ALTO // 2 - 100, ROJO)

    pygame.display.flip()
    reloj.tick(60)
