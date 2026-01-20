import tkinter as tk
from PIL import Image, ImageTk
import os
import sys
import json
import threading
import traceback
import time
import queue
import math
import random


# ===================================================================
# --- FUNCIÓN DE UTILIDAD PARA GESTIÓN DE RECURSOS (PYINSTALLER FIX) ---
# ===================================================================
def obtener_ruta_recurso(ruta_relativa):
    """
    Obtiene la ruta correcta para los recursos, ya sea ejecutando como
    script (PyCharm) o como ejecutable (PyInstaller --onefile).
    """
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        # Ruta para el ejecutable de PyInstaller
        base_path = sys._MEIPASS
    else:
        # Ruta para el script normal (PyCharm)
        base_path = os.path.dirname(os.path.abspath(__file__))

    # Combina la ruta base con la ruta relativa que estás buscando.
    return os.path.join(base_path, ruta_relativa)


# ===================================================================

# --- Configuración ---

# <<< CORRECCIÓN DEFINITIVA PARA EJECUTABLE: SOLUCIÓN AL ModuleNotFoundError >>>
if getattr(sys, 'frozen', False):
    # Añadimos la ruta a la carpeta 'modulos' dentro del entorno temporal del ejecutable.
    # Esto es crucial, ya que el intérprete del .exe no sabe que 'modulos' existe.
    sys.path.append(obtener_ruta_recurso('modulos'))
    print(f"INFO: Se ha añadido el path de módulos: {obtener_ruta_recurso('modulos')}")

# CORRECCIÓN 1: GESTIÓN DE MÓDULOS PARA DESARROLLO (PYCHARM)
if not getattr(sys, 'frozen', False):
    # Solo agrega 'modulos' al PATH si se ejecuta como script (.py) y no como .exe
    MODULOS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'modulos')
    sys.path.append(MODULOS_PATH)

try:
    # Si la corrección de path funciona, estos imports serán exitosos tanto en PyCharm como en el .exe
    from CabezaAnimada import CabezaAnimada
    from BocaControl import BocaControl
    from pergamino import Pergamino
    from papel_picado import PapelPicado
    from flor import FlorCempasuchil
    from vela import Vela
    from poste import PosteTierra
except ImportError:
    print("\n--- ERROR CRÍTICO AL IMPORTAR MÓDULOS ---")
    traceback.print_exc();
    print("-------------------------------------------\n");
    sys.exit(1)
try:
    from pygame import mixer
except ImportError:
    print("\nADVERTENCIA: No se pudo importar Pygame Mixer.");
    mixer = None;
    pass

# Archivo de configuración en la raíz (ruta resuelta al cargar/guardar)
MOUTH_PARAMS_FILE = 'calavera_params.json'

# --- RUTAS DE ASSETS (APLICANDO EL FIX DE RUTA) ---
# Hemos verificado que los archivos están en la raíz, por lo que la ruta es simple.
AUDIO_CALAVERA_MP3 = obtener_ruta_recurso("Audio-calavera.mp3")
AUDIO_CALAVERA_OGG = obtener_ruta_recurso("Audio-calavera.ogg")  # <-- USaremos este por estabilidad

# Rutas de assets usando la función de utilidad
PAPEL_PICADO_ASSET_PATH = obtener_ruta_recurso(os.path.join('assets', 'papel_picado', 'papel_1.png'))
FLOR_ASSET_PATH = obtener_ruta_recurso(os.path.join('assets', 'flor', 'florcaem.png'))
PETALO_ASSET_PATH = obtener_ruta_recurso(os.path.join('assets', 'flor', 'petalo.png'))
POSTE_ASSET_PATH = obtener_ruta_recurso(os.path.join('assets', 'poste', 'poste.png'))

# --- 1. RUTAS DE BOTONES ---
RUTAS_BOTONES = {
    'iniciar': obtener_ruta_recurso(os.path.join('assets', 'botones', 'iniciar.png')),
    'cerrar': obtener_ruta_recurso(os.path.join('assets', 'botones', 'cerrar.png')),
    'leer': obtener_ruta_recurso(os.path.join('assets', 'botones', 'leer.png')),
    'parar_leer': obtener_ruta_recurso(os.path.join('assets', 'botones', 'parar_leer.png')),
    'hablar': obtener_ruta_recurso(os.path.join('assets', 'botones', 'hablar.png')),
    'parar_hablar': obtener_ruta_recurso(os.path.join('assets', 'botones', 'parar_hablar.png'))
}


# ----------------------------------------


# --- Funciones Utilidad ---
def save_params_to_file(params):
    # Obtener la ruta correcta ANTES de usar
    ruta_guardar = obtener_ruta_recurso(MOUTH_PARAMS_FILE)
    try:
        with open(ruta_guardar, 'w') as f:
            json.dump(params, f, indent=4)
        print(f"INFO: Parámetros guardados en {ruta_guardar}")
    except Exception:
        print(f"\n--- ERROR AL GUARDAR PARÁMETROS ---");
        traceback.print_exc()


def load_all_params():
    params = {};
    # Obtener la ruta correcta ANTES de usar
    ruta_cargar = obtener_ruta_recurso(MOUTH_PARAMS_FILE)
    try:
        if os.path.isfile(ruta_cargar):
            with open(ruta_cargar, 'r') as f:
                params = json.load(f)
            print(f"INFO: Parámetros cargados desde {ruta_cargar}")
        else:
            print(f"INFO: '{ruta_cargar}' no encontrado.")
    except Exception:
        print(f"\n--- ERROR AL CARGAR PARÁMETROS ---");
        traceback.print_exc();
        print("Usando defaults.")
    return params


# ===================================================================
# --- CLASE PRINCIPAL ---
# ===================================================================
class MainApp:
    def __init__(self, root):
        print("INFO: Iniciando MainApp...")
        self.root = root
        self.root.title("Proyecto Interactivo Charro - Full Screen")
        self.BASE_HEAD_HEIGHT = 700
        self.root.attributes('-fullscreen', True);
        self.root.bind('<Escape>', self.salir_fullscreen)
        self.root.update_idletasks()

        # Ajuste: Hacemos que el panel de control sea muy delgado (1px)
        # para que la vista principal (canvas) ocupe casi todo el espacio.
        self.screen_width = self.root.winfo_screenwidth();
        self.screen_height = self.root.winfo_screenheight()
        self.canvas_width = self.screen_width - 1;  # Dejamos solo 1px para el panel
        self.panel_width = 1  # Panel de 1 pixel de ancho

        print(
            f"DEBUG: Dimensiones - Screen: {self.screen_width}x{self.screen_height}, Canvas: {self.canvas_width}x{self.screen_height}")
        self.canvas = tk.Canvas(self.root, width=self.canvas_width, height=self.screen_height, bg='black',
                                highlightthickness=0);
        self.canvas.pack(expand=True, fill='both', side=tk.LEFT)
        self.canvas_img_tk = None;
        self.image_on_canvas = self.canvas.create_image(0, 0, anchor="nw")

        # El setup_control_panel se mantiene, pero el panel es de 1px
        self.control_frame, self.inner_control_frame = self.setup_control_panel(self.panel_width, self.screen_height)

        all_params = load_all_params()
        default_offset_x = self.canvas_width // 2;
        default_offset_y = self.screen_height // 2
        default_scale = max(0.1, (self.screen_height * 0.5) / self.BASE_HEAD_HEIGHT);
        default_smoothing = 0.08
        self.offset_x = all_params.get('OFFSET_X', default_offset_x);
        self.offset_y = all_params.get('OFFSET_Y', default_offset_y)
        self.current_scale_factor = all_params.get('MOUTH_GENERAL_SCALE_MOD', default_scale);
        self.current_smoothing = all_params.get('SMOOTHING', default_smoothing)
        self.is_tracking_enabled = True;
        self.sequence_running = False;  # Indica si 'full_sequence' o 'speaking' están activos
        self._start_boca_job = None
        self._debounce_jobs = {};
        self.pergamino_test_visible = False;  # Solo para el modo 'reading'
        self.ui_ready = False

        # --- NUEVA GESTIÓN DE ESTADO DE BOTONES ---
        self.current_mode = 'idle'  # Posibles: 'idle', 'reading', 'speaking', 'full_sequence'
        # ---------------------------------------------

        self.petalo_img_base = None
        self.petalos = []
        self.NUM_PETALOS = 75

        # --- 2. GESTIÓN DE BOTONES ---
        self.boton_assets = {}
        self.boton_renders = {}
        self.boton_params = {}
        self.boton_rects = {}
        # -----------------------------

        self.worker_queue = queue.Queue();
        self.root.after(50, self._process_worker_queue)

        # ... (inicialización de módulos cabeza, pergamino, boca, etc. sin cambios) ...
        self.cabeza = None;
        self.pergamino = None;
        self.boca_control = None;
        self.papel_picado = None;
        self.flor_cempasuchil = None
        self.vela_1 = None;
        self.vela_2 = None;
        self.vela_3 = None;
        self.vela_4 = None
        self.poste = None
        try:
            print("INFO: Creando CabezaAnimada...");
            self.cabeza = CabezaAnimada(self.canvas, self.draw_scene, self.current_scale_factor, self.offset_x,
                                        self.offset_y, initial_params={'SMOOTHING': self.current_smoothing})
            print("INFO: Creando Pergamino...");
            self.pergamino = Pergamino(self.canvas, self.draw_scene, self.current_scale_factor, self.offset_x,
                                       self.offset_y, all_params);
            self.pergamino.main_app = self
            print("INFO: Creando BocaControl...");
            self.boca_control = BocaControl(self, self.cabeza, all_params, self.draw_scene, self.on_sequence_finish);
            self.boca_control.set_canvas_to_renderer(self.canvas);
            print("INFO: Creando PapelPicado...");
            self.papel_picado = PapelPicado(self.canvas, self.draw_scene, self.current_scale_factor, self.offset_x,
                                            self.offset_y, PAPEL_PICADO_ASSET_PATH, all_params);
            self.papel_picado.main_app = self;
            self.papel_picado.start_animation()
            print("INFO: Creando FlorCempasuchil...");
            self.flor_cempasuchil = FlorCempasuchil(self.canvas, self.draw_scene, self.current_scale_factor,
                                                    self.offset_x, self.offset_y, FLOR_ASSET_PATH, all_params);
            self.flor_cempasuchil.main_app = self;
            self.flor_cempasuchil.start_animation()
            print("INFO: Creando Vela 1...");
            vela_assets = ['vela_uno.png', 'vela_dos.png']
            self.vela_1 = Vela(self.canvas, self.draw_scene, self.current_scale_factor, self.offset_x, self.offset_y,
                               vela_assets, all_params, instance_id="VELA_1");
            self.vela_1.main_app = self;
            self.vela_1.start_animation()
            print("INFO: Creando Vela 2...");
            self.vela_2 = Vela(self.canvas, self.draw_scene, self.current_scale_factor, self.offset_x, self.offset_y,
                               vela_assets, all_params, instance_id="VELA_2");
            self.vela_2.main_app = self;
            self.vela_2.start_animation()
            print("INFO: Creando Vela 3...");
            self.vela_3 = Vela(self.canvas, self.draw_scene, self.current_scale_factor, self.offset_x, self.offset_y,
                               vela_assets, all_params, instance_id="VELA_3");
            self.vela_3.main_app = self;
            self.vela_3.start_animation()
            print("INFO: Creando Vela 4...");
            self.vela_4 = Vela(self.canvas, self.draw_scene, self.current_scale_factor, self.offset_x, self.offset_y,
                               vela_assets, all_params, instance_id="VELA_4");
            self.vela_4.main_app = self;
            self.vela_4.start_animation()
            print("INFO: Creando PosteTierra...");
            self.poste = PosteTierra(self.canvas, self.draw_scene, self.current_scale_factor, self.offset_x,
                                     self.offset_y, POSTE_ASSET_PATH, all_params);
            self.poste.main_app = self;
            self.poste.start_animation()

            # --- 3. CARGAR ASSETS DE BOTONES ---
            print("INFO: Cargando assets de botones...")
            self._load_button_assets()
            self._load_button_params(all_params)
            # ----------------------------------

            # ... (Carga de pétalo sin cambios, usa PETALO_ASSET_PATH que ya fue corregido) ...
            print("INFO: Cargando pétalo...")
            try:
                self.petalo_img_base = Image.open(PETALO_ASSET_PATH).convert('RGBA');
                print(
                    f"INFO: Imagen de pétalo '{PETALO_ASSET_PATH}' cargada.")
            except Exception as e:
                print(f"ERROR: No se pudo cargar la imagen del pétalo en '{PETALO_ASSET_PATH}'. {e}")

            print("INFO: Módulos creados.")
        except Exception as e:
            print("\n--- ERROR INIT MÓDULOS ---");
            traceback.print_exc();
            print(f"Error: {e}");

        self._create_panel_widgets()
        self.root.bind("<Motion>", self.on_mouse_move)

        # --- 4. BIND CLICK EN CANVAS ---
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        # -------------------------------

        print("INFO: Iniciando bucle redibujo...");
        self.root.after(30, self.redraw_loop)
        self.root.after(50, self.set_slider_initial_values)
        self.root.after(150, self.update_slider_ranges)
        self.root.after(200, self.activate_slider_commands)
        self.root.after(500, self.inicializar_petalos)
        print("INFO: MainApp inicializada.")

    # --- 5. FUNCIONES PARA BOTONES (sin cambios respecto a v14.2) ---
    def _load_button_assets(self):
        print("INFO: Cargando assets de 6 botones...")
        for boton_id, path in RUTAS_BOTONES.items():
            try:
                # 'path' ya está resuelto por obtener_ruta_recurso
                if os.path.exists(path):
                    self.boton_assets[boton_id] = Image.open(path).convert('RGBA');
                    print(
                        f"INFO: Botón '{boton_id}' cargado.")
                else:
                    print(f"ERROR: No se pudo cargar '{path}'. El archivo no existe.");
                    self.boton_assets[
                        boton_id] = None
            except Exception as e:
                print(f"ERROR: Excepción al cargar '{path}'. {e}");
                self.boton_assets[boton_id] = None
        self.boton_renders = self.boton_assets.copy()

    def _load_button_params(self, all_params):
        default_x = self.canvas_width - 200;
        default_y_start = 150;
        default_scale = 0.5
        # --- (MODIFICADO) ---
        # Ahora 'parar_leer' carga los params de 'leer' como default
        # si los suyos propios no existen.
        params_leer = {'x': all_params.get('BTN_LEER_X', default_x),
                       'y': all_params.get('BTN_LEER_Y', default_y_start + 100),
                       'scale': all_params.get('BTN_LEER_SCALE', default_scale)}
        params_hablar = {'x': all_params.get('BTN_HABLAR_X', default_x),
                         'y': all_params.get('BTN_HABLAR_Y', default_y_start + 200),
                         'scale': all_params.get('BTN_HABLAR_SCALE', default_scale)}

        self.boton_params = {
            'iniciar': {'x': all_params.get('BTN_INICIAR_X', default_x),
                        'y': all_params.get('BTN_INICIAR_Y', default_y_start),
                        'scale': all_params.get('BTN_INICIAR_SCALE', default_scale)},
            'leer': params_leer,
            # (MODIFICADO) Usar params_leer como fallback
            'parar_leer': {'x': all_params.get('BTN_PARAR-LEER_X', params_leer['x']),
                           'y': all_params.get('BTN_PARAR-LEER_Y', params_leer['y']),
                           'scale': all_params.get('BTN_PARAR-LEER_SCALE', params_leer['scale'])},
            'hablar': params_hablar,
            # (MODIFICADO) Usar params_hablar como fallback
            'parar_hablar': {'x': all_params.get('BTN_PARAR-HABLAR_X', params_hablar['x']),
                             'y': all_params.get('BTN_PARAR-HABLAR_Y', params_hablar['y']),
                             'scale': all_params.get('BTN_PARAR-HABLAR_SCALE', params_hablar['scale'])},
            'cerrar': {'x': all_params.get('BTN_CERRAR_X', default_x),
                       'y': all_params.get('BTN_CERRAR_Y', default_y_start + 300),
                       'scale': all_params.get('BTN_CERRAR_SCALE', default_scale)}
        }
        for boton_id in self.boton_params: self.update_boton_scale(boton_id, self.boton_params[boton_id]['scale'],
                                                                   force_heavy=True)

    # --- ======================================================= ---
    # --- FUNCIÓN on_canvas_click (ACTUALIZADA CON PIXEL-PERFECT) ---
    # --- ======================================================= ---
    def on_canvas_click(self, event):
        if not self.ui_ready: return

        # Determinar qué botones son clickeables según el modo
        botones_activos = []
        if self.current_mode == 'idle':
            botones_activos = ['iniciar', 'cerrar', 'leer', 'hablar']
        elif self.current_mode == 'reading':
            botones_activos = ['parar_leer']
        elif self.current_mode == 'speaking':
            botones_activos = ['parar_hablar']
        # En 'full_sequence', ningún botón es activo

        x, y = event.x, event.y

        # Iteramos en reverso (como lo corregimos antes)
        # para checar los botones de ARRIBA primero
        for boton_id in reversed(self.boton_rects.keys()):

            # Solo comprobar si el botón está en la lista de activos para este modo
            if boton_id in botones_activos:
                rect = self.boton_rects.get(boton_id)
                if rect:
                    x1, y1, x2, y2 = rect

                    # --- 1. CHEQUEO RECTANGULAR (Rápido) ---
                    # Vemos si el clic cayó DENTRO del rectángulo del botón
                    if x1 <= x <= x2 and y1 <= y <= y2:

                        # --- 2. ¡NUEVO! CHEQUEO PIXEL-PERFECT (Preciso) ---
                        try:
                            # Obtenemos la imagen PIL que se dibujó
                            img = self.boton_renders.get(boton_id)
                            if not img:
                                continue  # No debería pasar, pero por si acaso

                            # Calculamos la posición del clic DENTRO de la imagen
                            # (ej. si el botón está en x=100 y el clic fue en x=105, local_x es 5)
                            local_x = x - x1
                            local_y = y - y1

                            # Obtenemos el valor ALPHA (transparencia) de ese píxel
                            # .getpixel() devuelve (R, G, B, A)
                            # El [3] es el valor Alpha (A)
                            alpha = img.getpixel((local_x, local_y))[3]

                            # --- 3. DECISIÓN FINAL ---
                            # Si el alpha es mayor a 50 (no es transparente)...
                            if alpha > 50:
                                # ¡Es un clic válido!
                                print(f"¡HIT PERFECTO! Clic en {boton_id} (Alpha: {alpha})")
                                self.handle_boton_press(boton_id)
                                return  # Encontramos el botón, salimos del bucle
                            else:
                                # El clic fue en el rectángulo, pero en una zona transparente.
                                # Lo ignoramos y dejamos que el bucle continúe
                                # para ver si hay OTRO botón debajo.
                                print(f"DEBUG: Clic en parte transparente de {boton_id} (Alpha: {alpha}). Ignorando.")
                                pass

                        except Exception as e:
                            print(f"ERROR: Falló el chequeo de alpha para {boton_id}: {e}")
                            # Si algo muy raro pasa, mejor ignorar el clic
                            pass

    # --- ======================================================= ---
    # --- FIN DE LA FUNCIÓN ACTUALIZADA                           ---
    # --- ======================================================= ---

    def handle_boton_press(self, boton_id):
        # --- (ACTUALIZADO) --- Cambia 'self.current_mode'
        if boton_id == 'iniciar':
            self.start_reading()
        elif boton_id == 'cerrar':
            self.root.destroy()
        elif boton_id == 'leer':
            self.current_mode = 'reading'
            self.toggle_pergamino_test()  # Muestra el pergamino
        elif boton_id == 'parar_leer':
            self.current_mode = 'idle'
            self.toggle_pergamino_test()  # Oculta el pergamino
        elif boton_id == 'hablar':
            self.current_mode = 'speaking'
            self.start_speaking_only()
        elif boton_id == 'parar_hablar':
            # stop_speaking_only ahora se encarga de volver a 'idle' via _finish_actions
            self.stop_speaking_only()

    # -----------------------------------------------------

    def _debounce_and_run(self, job_name, delay_ms, func_to_run, *args):
        # ... (sin cambios) ...
        if not self.ui_ready: return
        if job_name in self._debounce_jobs and self._debounce_jobs[job_name]:
            try:
                self.root.after_cancel(self._debounce_jobs[job_name])
            except Exception:
                pass
        self._debounce_jobs[job_name] = self.root.after(delay_ms, lambda: func_to_run(*args))

    def update_position(self, axis, value):
        # ... (sin cambios) ...
        if not self.ui_ready: return
        try:
            value = int(value)
            if axis == 'x':
                self.offset_x = value
            elif axis == 'y':
                self.offset_y = value
            # Actualizar offsets de todos los módulos...
            if self.cabeza: self.cabeza.base_offset_x = self.offset_x; self.cabeza.base_offset_y = self.offset_y
            if self.pergamino: self.pergamino.base_offset_x = self.offset_x; self.pergamino.base_offset_y = self.offset_y
            if self.papel_picado: self.papel_picado.base_offset_x = self.offset_x; self.papel_picado.base_offset_y = self.offset_y
            if self.flor_cempasuchil: self.flor_cempasuchil.base_offset_x = self.offset_x; self.flor_cempasuchil.base_offset_y = self.offset_y
            if self.vela_1: self.vela_1.base_offset_x = self.offset_x; self.vela_1.base_offset_y = self.offset_y
            if self.vela_2: self.vela_2.base_offset_x = self.offset_x; self.vela_2.base_offset_y = self.offset_y
            if self.vela_3: self.vela_3.base_offset_x = self.offset_x; self.vela_3.base_offset_y = self.offset_y
            if self.vela_4: self.vela_4.base_offset_x = self.offset_x; self.vela_4.base_offset_y = self.offset_y
            if self.poste: self.poste.base_offset_x = self.offset_x; self.poste.base_offset_y = self.offset_y
        except Exception:
            print("Error update_position");
            traceback.print_exc()

    # ... (funciones de update_*_position sin cambios) ...
    def update_pergamino_position_x(self, value):
        if not self.ui_ready: return
        if self.pergamino and hasattr(self, 'pergamino_y_slider'):
            try:
                self.pergamino.update_position(int(value), self.pergamino_y_slider.get())
            except Exception:
                print("Error update_perg_pos_x");
                traceback.print_exc()

    def update_pergamino_position_y(self, value):
        if not self.ui_ready: return
        if self.pergamino and hasattr(self, 'pergamino_x_slider'):
            try:
                self.pergamino.update_position(self.pergamino_x_slider.get(), int(value))
            except Exception:
                print("Error update_perg_pos_y");
                traceback.print_exc()

    def update_smoothing(self, new_smoothing):
        if not self.ui_ready: return
        try:
            new_smoothing_float = float(new_smoothing);
            self.current_smoothing = new_smoothing_float
            if self.cabeza and hasattr(self.cabeza, 'set_smoothing'): self.cabeza.set_smoothing(self.current_smoothing)
            if self.boca_control and hasattr(self.boca_control,
                                             'smoothing'): self.boca_control.smoothing = self.current_smoothing
        except Exception:
            print("Error update_smoothing");
            traceback.print_exc()

    def update_pergamino_text_pos_ratio(self, _=None):
        if not self.ui_ready: return
        if self.pergamino and hasattr(self, 'pergamino_text_x_ratio_slider') and hasattr(self,
                                                                                         'pergamino_text_y_ratio_slider'):
            try:
                x_ratio = self.pergamino_text_x_ratio_slider.get();
                y_ratio = self.pergamino_text_y_ratio_slider.get()
                self.pergamino.set_text_position_ratio(x_ratio, y_ratio)
            except Exception:
                print("Error update_text_pos_ratio");
                traceback.print_exc()

    def update_papel_position_x(self, value):
        if not self.ui_ready: return
        if self.papel_picado and hasattr(self, 'papel_y_slider'):
            try:
                self.papel_picado.update_position(int(value), self.papel_y_slider.get())
            except Exception:
                print("Error update_papel_pos_x");
                traceback.print_exc()

    def update_papel_position_y(self, value):
        if not self.ui_ready: return
        if self.papel_picado and hasattr(self, 'papel_x_slider'):
            try:
                self.papel_picado.update_position(self.papel_x_slider.get(), int(value))
            except Exception:
                print("Error update_papel_pos_y");
                traceback.print_exc()

    def update_flor_position_x(self, value):
        if not self.ui_ready: return
        if self.flor_cempasuchil and hasattr(self, 'flor_y_slider'):
            try:
                self.flor_cempasuchil.update_position(int(value), self.flor_y_slider.get())
            except Exception:
                print("Error update_flor_pos_x");
                traceback.print_exc()

    def update_flor_position_y(self, value):
        if not self.ui_ready: return
        if self.flor_cempasuchil and hasattr(self, 'flor_x_slider'):
            try:
                self.flor_cempasuchil.update_position(self.flor_x_slider.get(), int(value))
            except Exception:
                print("Error update_flor_pos_y");
                traceback.print_exc()

    def update_vela_1_position_x(self, value):
        if not self.ui_ready: return
        if self.vela_1 and hasattr(self, 'vela_1_y_slider'):
            try:
                self.vela_1.update_position(int(value), self.vela_1_y_slider.get())
            except Exception:
                print("Error update_vela_1_pos_x");
                traceback.print_exc()

    def update_vela_1_position_y(self, value):
        if not self.ui_ready: return
        if self.vela_1 and hasattr(self, 'vela_1_x_slider'):
            try:
                self.vela_1.update_position(self.vela_1_x_slider.get(), int(value))
            except Exception:
                print("Error update_vela_1_pos_y");
                traceback.print_exc()

    def update_vela_2_position_x(self, value):
        if not self.ui_ready: return
        if self.vela_2 and hasattr(self, 'vela_2_y_slider'):
            try:
                self.vela_2.update_position(int(value), self.vela_2_y_slider.get())
            except Exception:
                print("Error update_vela_2_pos_x");
                traceback.print_exc()

    def update_vela_2_position_y(self, value):
        if not self.ui_ready: return
        if self.vela_2 and hasattr(self, 'vela_2_x_slider'):
            try:
                self.vela_2.update_position(self.vela_2_x_slider.get(), int(value))
            except Exception:
                print("Error update_vela_2_pos_y");
                traceback.print_exc()

    def update_vela_3_position_x(self, value):
        if not self.ui_ready: return
        if self.vela_3 and hasattr(self, 'vela_3_y_slider'):
            try:
                self.vela_3.update_position(int(value), self.vela_3_y_slider.get())
            except Exception:
                print("Error update_vela_3_pos_x");
                traceback.print_exc()

    def update_vela_3_position_y(self, value):
        if not self.ui_ready: return
        if self.vela_3 and hasattr(self, 'vela_3_x_slider'):
            try:
                self.vela_3.update_position(self.vela_3_x_slider.get(), int(value))
            except Exception:
                print("Error update_vela_3_pos_y");
                traceback.print_exc()

    def update_vela_4_position_x(self, value):
        if not self.ui_ready: return
        if self.vela_4 and hasattr(self, 'vela_4_y_slider'):
            try:
                self.vela_4.update_position(int(value), self.vela_4_y_slider.get())
            except Exception:
                print("Error update_vela_4_pos_x");
                traceback.print_exc()

    def update_vela_4_position_y(self, value):
        if not self.ui_ready: return
        if self.vela_4 and hasattr(self, 'vela_4_x_slider'):
            try:
                self.vela_4.update_position(self.vela_4_x_slider.get(), int(value))
            except Exception:
                print("Error update_vela_4_pos_y");
                traceback.print_exc()

    def update_poste_position_x(self, value):
        if not self.ui_ready: return
        if self.poste and hasattr(self, 'poste_y_slider'):
            try:
                self.poste.update_position(int(value), self.poste_y_slider.get())
            except Exception:
                print("Error update_poste_pos_x");
                traceback.print_exc()

    def update_poste_position_y(self, value):
        if not self.ui_ready: return
        if self.poste and hasattr(self, 'poste_x_slider'):
            try:
                self.poste.update_position(self.poste_x_slider.get(), int(value))
            except Exception:
                print("Error update_poste_pos_y");
                traceback.print_exc()

    # --- 6. (NUEVAS) FUNCIONES PARA SLIDERS SINCRONIZADOS ---
    def update_synced_button_pos(self, main_btn_id, synced_btn_id, axis, value):
        """Actualiza la posición del botón principal Y su botón sincronizado."""
        if not self.ui_ready: return
        try:
            val_int = int(value)
            # Actualiza el botón principal (ej. 'leer')
            if main_btn_id in self.boton_params:
                self.boton_params[main_btn_id][axis] = val_int
            # Actualiza el botón sincronizado (ej. 'parar_leer')
            if synced_btn_id in self.boton_params:
                self.boton_params[synced_btn_id][axis] = val_int
        except Exception:
            print(f"Error update_synced_button_pos {main_btn_id}/{synced_btn_id}");
            traceback.print_exc()

    def update_synced_button_scale(self, main_btn_id, synced_btn_id, value):
        """Actualiza la escala del botón principal Y su botón sincronizado."""
        # self.update_boton_scale ya es una operación pesada,
        # la llamamos para ambos botones y su lógica interna se encarga.
        if not self.ui_ready: return
        self.update_boton_scale(main_btn_id, value)
        self.update_boton_scale(synced_btn_id, value)

    # --- (Función existente) ---
    def update_boton_pos(self, boton_id, axis, value):
        if not self.ui_ready: return
        if boton_id in self.boton_params:
            try:
                self.boton_params[boton_id][axis] = int(value)
            except Exception:
                print(f"Error update_boton_pos {boton_id}");
                traceback.print_exc()

    def update_boton_scale(self, boton_id, value, force_heavy=False):
        if not self.ui_ready and not force_heavy: return
        if boton_id in self.boton_params and boton_id in self.boton_assets:
            try:
                scale = float(value);
                self.boton_params[boton_id]['scale'] = scale
                base_img = self.boton_assets[boton_id]
                if base_img:
                    w, h = base_img.size;
                    new_w = max(1, int(w * scale));
                    new_h = max(1, int(h * scale))
                    self.boton_renders[boton_id] = base_img.resize((new_w, new_h), Image.Resampling.LANCZOS)
                else:
                    self.boton_renders[boton_id] = None
            except Exception:
                print(f"Error update_boton_scale {boton_id}");
                traceback.print_exc()

    # -------------------------------------------------

    def update_scale_heavy(self, new_scale):
        # ... (sin cambios) ...
        if not self.ui_ready: return
        print(f"DEBUG: Ejecutando update_scale_heavy({new_scale})")
        try:
            new_scale_float = float(new_scale)
            if 0.1 <= new_scale_float <= 2.0:
                self.current_scale_factor = new_scale_float
                if self.cabeza: self.cabeza.scale_factor = self.current_scale_factor; self.cabeza.assets = self.cabeza._load_assets(); self.cabeza._recalculate_eye_geometry()
                if self.boca_control: self.boca_control.update_on_general_scale_change()
                if self.pergamino: self.pergamino.update_on_general_scale_change(self.current_scale_factor)
                if self.papel_picado: self.papel_picado.update_on_general_scale_change(self.current_scale_factor)
                if self.flor_cempasuchil: self.flor_cempasuchil.update_on_general_scale_change(
                    self.current_scale_factor)
                if self.vela_1: self.vela_1.update_on_general_scale_change(self.current_scale_factor)
                if self.vela_2: self.vela_2.update_on_general_scale_change(self.current_scale_factor)
                if self.vela_3: self.vela_3.update_on_general_scale_change(self.current_scale_factor)
                if self.vela_4: self.vela_4.update_on_general_scale_change(self.current_scale_factor)
                if self.poste: self.poste.update_on_general_scale_change(self.current_scale_factor)
        except Exception:
            print("Error update_scale_heavy");
            traceback.print_exc()

    # ... (funciones de update_*_scale_heavy sin cambios) ...
    def update_pergamino_scale_heavy(self, value):
        if not self.ui_ready: return
        if self.pergamino:
            try:
                self.pergamino.update_scale(float(value))
            except Exception:
                print("Error update_perg_scale_heavy");
                traceback.print_exc()

    def update_papel_scale_heavy(self, value):
        if not self.ui_ready: return
        if self.papel_picado:
            try:
                self.papel_picado.update_scale(float(value))
            except Exception:
                print("Error update_papel_scale_heavy");
                traceback.print_exc()

    def update_flor_scale_heavy(self, value):
        if not self.ui_ready: return
        if self.flor_cempasuchil:
            try:
                self.flor_cempasuchil.update_scale(float(value))
            except Exception:
                print("Error update_flor_scale_heavy");
                traceback.print_exc()

    def update_pergamino_font_size_heavy(self, value):
        if not self.ui_ready: return
        if self.pergamino and hasattr(self.pergamino, 'set_font_size'):
            try:
                self.pergamino.set_font_size(int(value))
            except Exception:
                print("Error update_font_size_heavy");
                traceback.print_exc()

    def update_pergamino_text_width_heavy(self, value):
        if not self.ui_ready: return
        if self.pergamino and hasattr(self.pergamino, 'set_text_width'):
            try:
                self.pergamino.set_text_width(int(value))
            except Exception:
                print("Error update_text_width_heavy");
                traceback.print_exc()

    def update_vela_1_scale_heavy(self, value):
        if not self.ui_ready: return
        if self.vela_1:
            try:
                self.vela_1.update_scale(float(value))
            except Exception:
                print("Error update_vela_1_scale_heavy");
                traceback.print_exc()

    def update_vela_2_scale_heavy(self, value):
        if not self.ui_ready: return
        if self.vela_2:
            try:
                self.vela_2.update_scale(float(value))
            except Exception:
                print("Error update_vela_2_scale_heavy");
                traceback.print_exc()

    def update_vela_3_scale_heavy(self, value):
        if not self.ui_ready: return
        if self.vela_3:
            try:
                self.vela_3.update_scale(float(value))
            except Exception:
                print("Error update_vela_3_scale_heavy");
                traceback.print_exc()

    def update_vela_4_scale_heavy(self, value):
        if not self.ui_ready: return
        if self.vela_4:
            try:
                self.vela_4.update_scale(float(value))
            except Exception:
                print("Error update_vela_4_scale_heavy");
                traceback.print_exc()

    def update_poste_scale_heavy(self, value):
        if not self.ui_ready: return
        if self.poste:
            try:
                self.poste.update_scale(float(value))
            except Exception:
                print("Error update_poste_scale_heavy");
                traceback.print_exc()

    def update_poste_opacity_heavy(self, value):
        if not self.ui_ready: return
        if self.poste and hasattr(self.poste, 'set_opacity'):
            try:
                self.poste.set_opacity(int(value))
            except Exception:
                print("Error update_poste_opacity_heavy");
                traceback.print_exc()

    def guardar_parametros(self):
        # ... (sin cambios) ...
        print("INFO: Guardando params...");
        params_finales = {};
        try:
            params_boca = self.boca_control.collect_params() if self.boca_control else {}
            params_pergamino = self.pergamino.get_params() if self.pergamino else {}
            params_papel = self.papel_picado.get_params() if self.papel_picado else {}
            params_flor = self.flor_cempasuchil.get_params() if self.flor_cempasuchil else {}
            params_vela_1 = self.vela_1.get_params() if self.vela_1 else {}
            params_vela_2 = self.vela_2.get_params() if self.vela_2 else {}
            params_vela_3 = self.vela_3.get_params() if self.vela_3 else {}
            params_vela_4 = self.vela_4.get_params() if self.vela_4 else {}
            params_poste = self.poste.get_params() if self.poste else {}
            params_generales = {'OFFSET_X': self.offset_x, 'OFFSET_Y': self.offset_y,
                                'MOUTH_GENERAL_SCALE_MOD': self.current_scale_factor,
                                'SMOOTHING': self.current_smoothing}
            params_botones = {}
            for boton_id, params in self.boton_params.items():
                id_upper = boton_id.upper().replace('_', '-');
                params_botones[f'BTN_{id_upper}_X'] = params['x'];
                params_botones[f'BTN_{id_upper}_Y'] = params['y'];
                params_botones[f'BTN_{id_upper}_SCALE'] = params['scale']
            params_finales = {**params_generales, **params_boca, **params_pergamino, **params_papel, **params_flor,
                              **params_vela_1, **params_vela_2, **params_vela_3, **params_vela_4, **params_poste,
                              **params_botones}
            print(f"DEBUG: Guardando: {json.dumps(params_finales, indent=2)}")
        except Exception:
            print("Error recolectar params");
            traceback.print_exc();
            return
        save_params_to_file(params_finales)

    def on_sequence_finish(self):
        # ... (sin cambios) ...
        print("INFO Main: Recibido callback on_sequence_finish.")
        if self.root.winfo_exists():
            print("INFO Main: Audio terminado. Esperando 2000ms...");
            # Llama a _finish_actions después de la pausa
            self.worker_queue.put(lambda: self.root.after(2000, lambda: self._finish_actions(from_sequence_end=True)))

    def _finish_actions(self, from_sequence_end=False):
        # --- (ACTUALIZADO) --- Vuelve siempre a modo 'idle'
        print("INFO Main: Ejecutando _finish_actions...")

        # Resetear estado de secuencia si estaba corriendo
        if self.sequence_running:
            self.sequence_running = False
            if self._start_boca_job:
                try:
                    self.root.after_cancel(self._start_boca_job);
                    print("INFO Main: Inicio de boca cancelado (finish).")
                except Exception:
                    pass
                self._start_boca_job = None
            # Solo ocultar pergamino si venimos del final de una secuencia (no de stop_speaking)
            if from_sequence_end and self.pergamino:
                try:
                    self.pergamino.hide_text();
                    print("INFO Main: Orden hide_text() enviada (finish).")
                except Exception:
                    print("Error detener pergamino (finish)");
                    traceback.print_exc()

        # Resetear flags visuales
        self.pergamino_test_visible = False  # Asegura que si se interrumpe 'reading', quede oculto

        print("INFO Main: Reanudando animaciones de fondo...")
        self.is_tracking_enabled = True
        if self.papel_picado: self.papel_picado.start_animation()
        if self.flor_cempasuchil: self.flor_cempasuchil.start_animation()
        if self.vela_1: self.vela_1.start_animation()
        if self.vela_2: self.vela_2.start_animation()
        if self.vela_3: self.vela_3.start_animation()
        if self.vela_4: self.vela_4.start_animation()
        if self.poste: self.poste.start_animation()

        # --- VOLVER A MODO IDLE --- (ACTUALIZADO)
        print("INFO Main: Volviendo a modo 'idle'.")
        self.current_mode = 'idle'
        # ---------------------------

        print("INFO Main: Fin _finish_actions.")

    def start_reading(self):
        # --- (ACTUALIZADO) --- Establece modo 'full_sequence'
        print("\n▶️ INFO Main: BOTÓN 'Iniciar' PRESIONADO.")
        if self.sequence_running or self.current_mode != 'idle':
            print("WARN Main: Otra acción ya en progreso.");
            return

        self.current_mode = 'full_sequence'  # <-- Cambiar modo
        print(f"INFO Main: Cambiado a modo '{self.current_mode}'")

        # Si el pergamino de test estaba visible, lo ocultamos
        if self.pergamino_test_visible: self.toggle_pergamino_test()  # Esto pondrá self.pergamino_test_visible = False

        self.sequence_running = True  # Mantenemos este flag para la lógica interna de audio/boca
        print("INFO Main: Pausando animaciones de fondo...")
        self.is_tracking_enabled = False
        # ... (resto igual: parar animaciones, lanzar hilo pergamino, programar boca) ...
        if self.papel_picado: self.papel_picado.stop_animation()
        if self.flor_cempasuchil: self.flor_cempasuchil.stop_animation()
        if self.vela_1: self.vela_1.stop_animation()
        if self.vela_2: self.vela_2.stop_animation()
        if self.vela_3: self.vela_3.stop_animation()
        if self.vela_4: self.vela_4.stop_animation()
        if self.poste: self.poste.stop_animation()
        try:
            if self.pergamino:
                print("INFO Main: Lanzando show_text() del Pergamino en hilo...");
                threading.Thread(target=self._safe_show_pergamino, daemon=True).start()
            else:
                print("WARN Main: Pergamino no disponible.")
        except Exception:
            print("Error iniciar hilo pergamino");
            traceback.print_exc()
        print("INFO Main: Programando inicio de Audio/Boca en 3000ms...")
        self._start_boca_job = self.root.after(3000, self._start_boca_audio)
        print("INFO Main: Función start_reading completada (hilos en proceso).")

    def _safe_show_pergamino(self):
        # ... (sin cambios) ...
        try:
            self.pergamino.show_text()
        except Exception:
            print("WARN: show_text() en hilo falló; reencolando...");
            traceback.print_exc();
            if self.root.winfo_exists(): self.worker_queue.put(lambda: self.pergamino.show_text())

    def _start_boca_audio(self):
        # ... (sin cambios) ...
        print("INFO Main: 3 segundos pasados. Iniciando hilo Audio/Boca AHORA...");
        self._start_boca_job = None
        # Quitamos la verificación de sequence_running aquí, ya que el modo lo controla
        # if not self.sequence_running: print("INFO Main: Secuencia cancelada."); return
        if self.current_mode not in ['full_sequence', 'speaking']:
            print(f"INFO Main: Modo '{self.current_mode}' no requiere boca. Abortando _start_boca_audio.");
            return
        if not self.boca_control: print("WARN Main: BocaControl no disponible."); self.worker_queue.put(
            lambda: self._call_finish_safely_main()); return

        def bg_runner():
            print("INFO Main (Hilo Boca): bg_runner iniciado.")

            # CORRECCIÓN 3: FORZAR INICIALIZACIÓN Y USAR OGG
            if mixer and not mixer.get_init():
                try:
                    mixer.init()
                    print("INFO Main (Hilo Boca): Pygame Mixer inicializado forzado.")
                except Exception as e:
                    print(f"ERROR: Falló la inicialización de Pygame Mixer: {e}")

            try:
                # Usar el archivo OGG por mayor estabilidad en ejecutables
                self.boca_control.start_speaking_action(audio_file=AUDIO_CALAVERA_OGG)
            except Exception:
                print("ERROR en start_speaking_action (en hilo):");
                traceback.print_exc();
                if self.root.winfo_exists(): self.worker_queue.put(lambda: self._call_finish_safely_main())

        audio_thread = threading.Thread(target=bg_runner, daemon=True);
        audio_thread.start()
        print("INFO Main: Hilo de audio/boca (bg_runner) iniciado.")

    def _call_finish_safely_main(self):
        # ... (sin cambios) ...
        if self.root.winfo_exists(): self.root.after(10, lambda: self._finish_actions(
            from_sequence_end=True))  # Aseguramos que se llame con el flag

    # --- FUNCIONES PARA BOTÓN "HABLAR" (ACTUALIZADAS) ---
    def start_speaking_only(self):
        print("\n▶️ INFO Main: BOTÓN 'Hablar' PRESIONADO.")
        # Ya estamos en modo 'speaking' (cambiado en handle_boton_press)
        if self.sequence_running: print("WARN Main: Secuencia ya en ejecución."); return

        # Si el pergamino de test estaba visible, lo ocultamos
        if self.pergamino_test_visible: self.toggle_pergamino_test()

        self.sequence_running = True  # Usamos el flag para la lógica interna
        print("INFO Main: Pausando animaciones de fondo...")
        self.is_tracking_enabled = False
        # ... (resto igual: parar animaciones) ...
        if self.papel_picado: self.papel_picado.stop_animation()
        if self.flor_cempasuchil: self.flor_cempasuchil.stop_animation()
        if self.vela_1: self.vela_1.stop_animation()
        if self.vela_2: self.vela_2.stop_animation()
        if self.vela_3: self.vela_3.stop_animation()
        if self.vela_4: self.vela_4.stop_animation()
        if self.poste: self.poste.stop_animation()

        print("INFO Main: Programando inicio de Audio/Boca (solo hablar) en 100ms...")
        self._start_boca_job = self.root.after(100, self._start_boca_audio)
        print("INFO Main: Función start_speaking_only completada.")

    def stop_speaking_only(self):
        print("\n⏹️ INFO Main: BOTÓN 'Parar de Hablar' PRESIONADO.")
        if not self.sequence_running or self.current_mode != 'speaking':
            print("WARN Main: No hay secuencia 'speaking' activa.");
            return

        # Cancelar inicio programado
        if self._start_boca_job:
            try:
                self.root.after_cancel(self._start_boca_job);
                print("INFO Main: Inicio de boca cancelado (stop).")
            except Exception:
                pass
            self._start_boca_job = None

        # Detener BocaControl
        if self.boca_control and hasattr(self.boca_control, 'stop_speaking_action'):
            self.boca_control.stop_speaking_action()

        # Ejecutar _finish_actions para resetear todo y volver a 'idle'
        print("INFO Main: Forzando _finish_actions para resetear estado.")
        # Llamamos sin 'from_sequence_end=True' para que no oculte pergamino
        self._finish_actions(from_sequence_end=False)

    # -----------------------------------------------------

    def _process_worker_queue(self):
        # ... (sin cambios) ...
        try:
            while not self.worker_queue.empty():
                cb = self.worker_queue.get_nowait()
                try:
                    cb()
                except Exception:
                    print("Error ejecutando callback de worker_queue");
                    traceback.print_exc()
        except queue.Empty:
            pass
        except Exception:
            print("Error procesando worker queue");
            traceback.print_exc()
        finally:
            if self.root.winfo_exists(): self.root.after(50, self._process_worker_queue)

    def toggle_pergamino_test(self):
        # --- (ACTUALIZADO) --- Ya no comprueba 'sequence_running', el modo lo controla
        print("DEBUG Main: toggle_pergamino_test llamado.")
        if not self.pergamino: print("ERROR Main: Pergamino no cargado."); return
        # Permitido solo en modos 'idle' o 'reading'
        if self.current_mode not in ['idle', 'reading']:
            print(f"WARN Main: No se puede mostrar/ocultar pergamino en modo '{self.current_mode}'.");
            return

        if self.pergamino_test_visible:
            self.pergamino.hide_text()
            print("INFO Main: Pergamino ocultado.")
        else:
            self.pergamino.show_text()
            print("INFO Main: Pergamino mostrado.")
        self.pergamino_test_visible = not self.pergamino_test_visible

    def setup_control_panel(self, panel_width, screen_height):
        # ... (sin cambios) ...
        print("INFO: Configurando panel...");
        control_frame = tk.Frame(self.root, width=panel_width, height=screen_height, bg='#2C3E50');
        control_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True);
        control_frame.pack_propagate(False);
        scroll_canvas = tk.Canvas(control_frame, bg='#2C3E50', highlightthickness=0);
        scrollbar = tk.Scrollbar(control_frame, orient="vertical", command=scroll_canvas.yview);
        scroll_canvas.configure(yscrollcommand=scrollbar.set);
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y);
        # Ajuste para panel de 1px: Solo empaquetamos el scrollbar, no el canvas principal del scroll.
        # Esto hace que el área de control sea prácticamente invisible.
        # scroll_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True); # Comentamos el pack del canvas para minimizar el panel
        inner_control_frame = tk.Frame(scroll_canvas, bg='#2C3E50');
        inner_frame_id = scroll_canvas.create_window((0, 0), window=inner_control_frame, anchor="nw")

        def _configure_inner_frame(event):
            scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all"))

        def _configure_scroll_canvas(event):
            scroll_canvas.itemconfigure(inner_frame_id, width=event.width);
            self.root.after_idle(
                lambda: scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all")))

        inner_control_frame.bind("<Configure>", _configure_inner_frame);
        scroll_canvas.bind("<Configure>", _configure_scroll_canvas)

        def _on_mousewheel(event):
            delta = 0;
            if event.num == 4:
                delta = -1
            elif event.num == 5:
                delta = 1
            elif hasattr(event, 'delta') and event.delta:
                delta = -1 * (event.delta // 120)
            if delta: scroll_canvas.yview_scroll(delta, "units")

        for widget in [scroll_canvas, inner_control_frame]: widget.bind("<MouseWheel>", _on_mousewheel); widget.bind(
            "<Button-4>", _on_mousewheel); widget.bind("<Button-5>", _on_mousewheel)
        inner_control_frame.bind_all("<MouseWheel>", _on_mousewheel, add='+');
        inner_control_frame.bind_all("<Button-4>", _on_mousewheel, add='+');
        inner_control_frame.bind_all("<Button-5>", _on_mousewheel, add='+')
        return control_frame, inner_control_frame

    def _create_panel_widgets(self):
        # --- (MODIFICADO: Se crean todos los widgets pero NINGUNO se empaqueta) ---
        print("INFO: Creando widgets panel (INVISIBLE TOTAL)...");
        initial_w = self.canvas_width;
        initial_h = self.screen_height

        # --- BOTONES GRÁFICOS ---
        tk.Frame(self.inner_control_frame, height=2, bg='cyan');  # .pack() <- Oculto
        tk.Label(self.inner_control_frame, text="--- Botones Gráficos ---", bg='#2C3E50', fg='cyan',
                 font=('Arial', 14));  # .pack() <- Oculto

        # Sliders para los 6 botones... (INICIAR)
        tk.Label(self.inner_control_frame, text="Escala Botón Iniciar", bg='#2C3E50', fg='white');
        self.btn_iniciar_scale = tk.Scale(self.inner_control_frame, from_=0.1, to=2.0, resolution=0.01,
                                          orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
        tk.Label(self.inner_control_frame, text="Pos X Botón Iniciar", bg='#2C3E50', fg='white');
        self.btn_iniciar_x = tk.Scale(self.inner_control_frame, from_=0, to=initial_w, resolution=1,
                                      orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
        tk.Label(self.inner_control_frame, text="Pos Y Botón Iniciar", bg='#2C3E50', fg='white');
        self.btn_iniciar_y = tk.Scale(self.inner_control_frame, from_=0, to=initial_h, resolution=1,
                                      orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');

        # Sliders para los 6 botones... (LEER / PARAR LEER)
        tk.Label(self.inner_control_frame, text="Escala Botón Leer / Parar Leer", bg='#2C3E50',
                 fg='white');
        self.btn_leer_scale = tk.Scale(self.inner_control_frame, from_=0.1, to=2.0, resolution=0.01,
                                       orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
        tk.Label(self.inner_control_frame, text="Pos X Botón Leer / Parar Leer", bg='#2C3E50',
                 fg='white');
        self.btn_leer_x = tk.Scale(self.inner_control_frame, from_=0, to=initial_w, resolution=1, orient=tk.HORIZONTAL,
                                   bg='#34495E', fg='white', troughcolor='#566573');
        tk.Label(self.inner_control_frame, text="Pos Y Botón Leer / Parar Leer", bg='#2C3E50',
                 fg='white');
        self.btn_leer_y = tk.Scale(self.inner_control_frame, from_=0, to=initial_h, resolution=1, orient=tk.HORIZONTAL,
                                   bg='#34495E', fg='white', troughcolor='#566573');

        # Sliders para los 6 botones... (HABLAR / PARAR HABLAR)
        tk.Label(self.inner_control_frame, text="Escala Botón Hablar / Parar Hablar", bg='#2C3E50',
                 fg='white');
        self.btn_hablar_scale = tk.Scale(self.inner_control_frame, from_=0.1, to=2.0, resolution=0.01,
                                         orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
        tk.Label(self.inner_control_frame, text="Pos X Botón Hablar / Parar Hablar", bg='#2C3E50',
                 fg='white');
        self.btn_hablar_x = tk.Scale(self.inner_control_frame, from_=0, to=initial_w, resolution=1,
                                     orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
        tk.Label(self.inner_control_frame, text="Pos Y Botón Hablar / Parar Hablar", bg='#2C3E50',
                 fg='white');
        self.btn_hablar_y = tk.Scale(self.inner_control_frame, from_=0, to=initial_h, resolution=1,
                                     orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');

        # Sliders para los 6 botones... (CERRAR)
        tk.Label(self.inner_control_frame, text="Escala Botón Cerrar", bg='#2C3E50', fg='white');
        self.btn_cerrar_scale = tk.Scale(self.inner_control_frame, from_=0.1, to=2.0, resolution=0.01,
                                         orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
        tk.Label(self.inner_control_frame, text="Pos X Botón Cerrar", bg='#2C3E50', fg='white');
        self.btn_cerrar_x = tk.Scale(self.inner_control_frame, from_=0, to=initial_w, resolution=1,
                                     orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
        tk.Label(self.inner_control_frame, text="Pos Y Botón Cerrar", bg='#2C3E50', fg='white');
        self.btn_cerrar_y = tk.Scale(self.inner_control_frame, from_=0, to=initial_h, resolution=1,
                                     orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
        # --- FIN BOTONES GRÁFICOS ---

        # --- Global ---
        if self.cabeza:
            tk.Frame(self.inner_control_frame, height=2, bg='gray');
            tk.Label(self.inner_control_frame, text="--- Global ---", bg='#2C3E50', fg='lightblue',
                     font=('Arial', 14));
            tk.Label(self.inner_control_frame, text="Escala", bg='#2C3E50', fg='white');
            self.scale_slider = tk.Scale(self.inner_control_frame, from_=0.1, to=2.0, resolution=0.01,
                                         orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Suavizado", bg='#2C3E50', fg='white');
            self.smoothing_slider = tk.Scale(self.inner_control_frame, from_=0.01, to=0.5, resolution=0.01,
                                             orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Pos X Global", bg='#2C3E50', fg='white');
            self.x_slider = tk.Scale(self.inner_control_frame, from_=0, to=initial_w, resolution=1,
                                     orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Pos Y Global", bg='#2C3E50', fg='white');
            self.y_slider = tk.Scale(self.inner_control_frame, from_=0, to=initial_h, resolution=1,
                                     orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');

            # --- Papel Picado ---
        if self.papel_picado:
            tk.Frame(self.inner_control_frame, height=2, bg='gray');
            tk.Label(self.inner_control_frame, text="--- Papel Picado ---", bg='#2C3E50', fg='lightblue',
                     font=('Arial', 14));
            tk.Label(self.inner_control_frame, text="Escala Papel", bg='#2C3E50', fg='white');
            self.papel_scale_slider = tk.Scale(self.inner_control_frame, from_=0.1, to=3.0, resolution=0.01,
                                               orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Offset X Papel", bg='#2C3E50', fg='white');
            self.papel_x_slider = tk.Scale(self.inner_control_frame, from_=-(initial_w), to=initial_w, resolution=1,
                                           orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Offset Y Papel", bg='#2C3E50', fg='white');
            self.papel_y_slider = tk.Scale(self.inner_control_frame, from_=-(initial_h), to=initial_h, resolution=1,
                                           orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');

            # --- Flor Cempasúchil ---
        if self.flor_cempasuchil:
            tk.Frame(self.inner_control_frame, height=2, bg='gray');
            tk.Label(self.inner_control_frame, text="--- Flor Cempasúchil ---", bg='#2C3E50', fg='lightblue',
                     font=('Arial', 14));
            tk.Label(self.inner_control_frame, text="Escala Flor", bg='#2C3E50', fg='white');
            self.flor_scale_slider = tk.Scale(self.inner_control_frame, from_=0.1, to=3.0, resolution=0.01,
                                              orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Offset X Flor", bg='#2C3E50', fg='white');
            self.flor_x_slider = tk.Scale(self.inner_control_frame, from_=-(initial_w), to=initial_w, resolution=1,
                                          orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Offset Y Flor", bg='#2C3E50', fg='white');
            self.flor_y_slider = tk.Scale(self.inner_control_frame, from_=-(initial_h), to=initial_h, resolution=1,
                                          orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');

            # --- Poste ---
        if self.poste:
            tk.Frame(self.inner_control_frame, height=2, bg='gray');
            tk.Label(self.inner_control_frame, text="--- Poste ---", bg='#2C3E50', fg='lightblue',
                     font=('Arial', 14));
            tk.Label(self.inner_control_frame, text="Escala Poste", bg='#2C3E50', fg='white');
            self.poste_scale_slider = tk.Scale(self.inner_control_frame, from_=0.1, to=3.0, resolution=0.01,
                                               orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Offset X Poste", bg='#2C3E50', fg='white');
            self.poste_x_slider = tk.Scale(self.inner_control_frame, from_=-(initial_w), to=initial_w, resolution=1,
                                           orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Offset Y Poste", bg='#2C3E50', fg='white');
            self.poste_y_slider = tk.Scale(self.inner_control_frame, from_=-(initial_h), to=initial_h, resolution=1,
                                           orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Opacidad Partículas", bg='#2C3E50', fg='white');
            self.poste_opacity_slider = tk.Scale(self.inner_control_frame, from_=0, to=255, resolution=1,
                                                 orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');

            # --- Pergamino ---
        if self.pergamino:
            tk.Frame(self.inner_control_frame, height=2, bg='gray');
            tk.Label(self.inner_control_frame, text="--- Pergamino ---", bg='#2C3E50', fg='lightblue',
                     font=('Arial', 14));
            tk.Label(self.inner_control_frame, text="Escala P.", bg='#2C3E50', fg='white');
            self.pergamino_scale_slider = tk.Scale(self.inner_control_frame, from_=0.1, to=3.0, resolution=0.01,
                                                   orient=tk.HORIZONTAL, bg='#34495E', fg='white',
                                                   troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Offset X P.", bg='#2C3E50', fg='white');
            self.pergamino_x_slider = tk.Scale(self.inner_control_frame, from_=-(initial_w), to=initial_w, resolution=1,
                                               orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Offset Y P.", bg='#2C3E50', fg='white');
            self.pergamino_y_slider = tk.Scale(self.inner_control_frame, from_=-(initial_h), to=initial_h, resolution=1,
                                               orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Tamaño Fuente P.", bg='#2C3E50', fg='white');
            self.pergamino_font_size_slider = tk.Scale(self.inner_control_frame, from_=8, to=40, resolution=1,
                                                       orient=tk.HORIZONTAL, bg='#34495E', fg='white',
                                                       troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Ancho Texto P. (car)", bg='#2C3E50', fg='white');
            self.pergamino_text_width_slider = tk.Scale(self.inner_control_frame, from_=10, to=60, resolution=1,
                                                        orient=tk.HORIZONTAL, bg='#34495E', fg='white',
                                                        troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Pos X Texto P. (%)", bg='#2C3E50', fg='white');
            self.pergamino_text_x_ratio_slider = tk.Scale(self.inner_control_frame, from_=0.0, to=1.0, resolution=0.01,
                                                          orient=tk.HORIZONTAL, bg='#34495E', fg='white',
                                                          troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Pos Y Texto P. (%)", bg='#2C3E50', fg='white');
            self.pergamino_text_y_ratio_slider = tk.Scale(self.inner_control_frame, from_=0.0, to=1.0, resolution=0.01,
                                                          orient=tk.HORIZONTAL, bg='#34495E', fg='white',
                                                          troughcolor='#566573');

            # --- BOCA CONTROL ---
        if self.boca_control and hasattr(self.boca_control, 'setup_ui'):
            tk.Frame(self.inner_control_frame, height=2, bg='gray');
            # Nota: La llamada a setup_ui se omite para no dibujar los widgets internos de BocaControl
            # si estos hacen .pack() internamente.
            # self.boca_control.setup_ui(self.inner_control_frame)
            pass

        # --- Velas ---
        if self.vela_1:
            tk.Frame(self.inner_control_frame, height=2, bg='gray');
            tk.Label(self.inner_control_frame, text="--- Vela 1 ---", bg='#2C3E50', fg='lightblue',
                     font=('Arial', 14));
            tk.Label(self.inner_control_frame, text="Escala", bg='#2C3E50', fg='white');
            self.vela_1_scale_slider = tk.Scale(self.inner_control_frame, from_=0.1, to=3.0, resolution=0.01,
                                                orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Offset X", bg='#2C3E50', fg='white');
            self.vela_1_x_slider = tk.Scale(self.inner_control_frame, from_=-(initial_w), to=initial_w, resolution=1,
                                            orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Offset Y", bg='#2C3E50', fg='white');
            self.vela_1_y_slider = tk.Scale(self.inner_control_frame, from_=-(initial_h), to=initial_h, resolution=1,
                                            orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
        if self.vela_2:
            tk.Frame(self.inner_control_frame, height=2, bg='gray');
            tk.Label(self.inner_control_frame, text="--- Vela 2 ---", bg='#2C3E50', fg='lightblue',
                     font=('Arial', 14));
            tk.Label(self.inner_control_frame, text="Escala", bg='#2C3E50', fg='white');
            self.vela_2_scale_slider = tk.Scale(self.inner_control_frame, from_=0.1, to=3.0, resolution=0.01,
                                                orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Offset X", bg='#2C3E50', fg='white');
            self.vela_2_x_slider = tk.Scale(self.inner_control_frame, from_=-(initial_w), to=initial_w, resolution=1,
                                            orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Offset Y", bg='#2C3E50', fg='white');
            self.vela_2_y_slider = tk.Scale(self.inner_control_frame, from_=-(initial_h), to=initial_h, resolution=1,
                                            orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
        if self.vela_3:
            tk.Frame(self.inner_control_frame, height=2, bg='gray');
            tk.Label(self.inner_control_frame, text="--- Vela 3 ---", bg='#2C3E50', fg='lightblue',
                     font=('Arial', 14));
            tk.Label(self.inner_control_frame, text="Escala", bg='#2C3E50', fg='white');
            self.vela_3_scale_slider = tk.Scale(self.inner_control_frame, from_=0.1, to=3.0, resolution=0.01,
                                                orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Offset X", bg='#2C3E50', fg='white');
            self.vela_3_x_slider = tk.Scale(self.inner_control_frame, from_=-(initial_w), to=initial_w, resolution=1,
                                            orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Offset Y", bg='#2C3E50', fg='white');
            self.vela_3_y_slider = tk.Scale(self.inner_control_frame, from_=-(initial_h), to=initial_h, resolution=1,
                                            orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
        if self.vela_4:
            tk.Frame(self.inner_control_frame, height=2, bg='gray');
            tk.Label(self.inner_control_frame, text="--- Vela 4 ---", bg='#2C3E50', fg='lightblue',
                     font=('Arial', 14));
            tk.Label(self.inner_control_frame, text="Escala", bg='#2C3E50', fg='white');
            self.vela_4_scale_slider = tk.Scale(self.inner_control_frame, from_=0.1, to=3.0, resolution=0.01,
                                                orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Offset X", bg='#2C3E50', fg='white');
            self.vela_4_x_slider = tk.Scale(self.inner_control_frame, from_=-(initial_w), to=initial_w, resolution=1,
                                            orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');
            tk.Label(self.inner_control_frame, text="Offset Y", bg='#2C3E50', fg='white');
            self.vela_4_y_slider = tk.Scale(self.inner_control_frame, from_=-(initial_h), to=initial_h, resolution=1,
                                            orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573');

            # --- Acciones (Debug) --- (AHORA OCULTO)
        tk.Frame(self.inner_control_frame, height=2, bg='gray');
        tk.Label(self.inner_control_frame, text="--- Acciones (Debug) ---", bg='#2C3E50', fg='lightgray',
                 font=('Arial', 14));
        btn_save = tk.Button(self.inner_control_frame, text="💾 Guardar Parámetros", command=self.guardar_parametros,
                             bg='#1ABC9C', fg='white', font=('Arial', 14, 'bold'));

        if self.cabeza and hasattr(self.cabeza, 'set_control_button'): self.cabeza.set_control_button(None)

    def set_slider_initial_values(self):
        # ... (Lógica de asignación de valores a sliders se mantiene, pero son invisibles) ...
        print("INFO: Estableciendo valores iniciales de sliders...")
        try:
            # Botones
            if hasattr(self, 'btn_iniciar_scale'): self.btn_iniciar_scale.set(self.boton_params['iniciar']['scale'])
            if hasattr(self, 'btn_iniciar_x'): self.btn_iniciar_x.set(self.boton_params['iniciar']['x'])
            if hasattr(self, 'btn_iniciar_y'): self.btn_iniciar_y.set(self.boton_params['iniciar']['y'])

            if hasattr(self, 'btn_leer_scale'): self.btn_leer_scale.set(self.boton_params['leer']['scale'])
            if hasattr(self, 'btn_leer_x'): self.btn_leer_x.set(self.boton_params['leer']['x'])
            if hasattr(self, 'btn_leer_y'): self.btn_leer_y.set(self.boton_params['leer']['y'])

            if hasattr(self, 'btn_hablar_scale'): self.btn_hablar_scale.set(self.boton_params['hablar']['scale'])
            if hasattr(self, 'btn_hablar_x'): self.btn_hablar_x.set(self.boton_params['hablar']['x'])
            if hasattr(self, 'btn_hablar_y'): self.btn_hablar_y.set(self.boton_params['hablar']['y'])

            if hasattr(self, 'btn_cerrar_scale'): self.btn_cerrar_scale.set(self.boton_params['cerrar']['scale'])
            if hasattr(self, 'btn_cerrar_x'): self.btn_cerrar_x.set(self.boton_params['cerrar']['x'])
            if hasattr(self, 'btn_cerrar_y'): self.btn_cerrar_y.set(self.boton_params['cerrar']['y'])

            # Resto (sin cambios)
            if hasattr(self, 'scale_slider'): self.scale_slider.set(self.current_scale_factor)
            if hasattr(self, 'smoothing_slider'): self.smoothing_slider.set(self.current_smoothing)
            if hasattr(self, 'x_slider'): self.x_slider.set(self.offset_x)
            if hasattr(self, 'y_slider'): self.y_slider.set(self.offset_y)
            if self.pergamino:
                if hasattr(self, 'pergamino_scale_slider'): self.pergamino_scale_slider.set(
                    self.pergamino.PERGAMINO_SCALE)
                if hasattr(self, 'pergamino_x_slider'): self.pergamino_x_slider.set(self.pergamino.OFFSET_X)
                if hasattr(self, 'pergamino_y_slider'): self.pergamino_y_slider.set(self.pergamino.OFFSET_Y)
                if hasattr(self, 'pergamino_font_size_slider'): self.pergamino_font_size_slider.set(
                    self.pergamino.FONT_SIZE)
                if hasattr(self, 'pergamino_text_width_slider'): self.pergamino_text_width_slider.set(
                    self.pergamino.TEXT_WIDTH_CHARS)
                if hasattr(self, 'pergamino_text_x_ratio_slider'): self.pergamino_text_x_ratio_slider.set(
                    self.pergamino.OFFSET_X_RATIO)
                if hasattr(self, 'pergamino_text_y_ratio_slider'): self.pergamino_text_y_ratio_slider.set(
                    self.pergamino.OFFSET_Y_RATIO)
            if self.papel_picado:
                if hasattr(self, 'papel_scale_slider'): self.papel_scale_slider.set(self.papel_picado.PAPEL_SCALE)
                if hasattr(self, 'papel_x_slider'): self.papel_x_slider.set(self.papel_picado.OFFSET_X)
                if hasattr(self, 'papel_y_slider'): self.papel_y_slider.set(self.papel_picado.OFFSET_Y)
            if self.flor_cempasuchil:
                if hasattr(self, 'flor_scale_slider'): self.flor_scale_slider.set(self.flor_cempasuchil.FLOR_SCALE)
                if hasattr(self, 'flor_x_slider'): self.flor_x_slider.set(self.flor_cempasuchil.OFFSET_X)
                if hasattr(self, 'flor_y_slider'): self.flor_y_slider.set(self.flor_cempasuchil.OFFSET_Y)
            if self.poste:
                if hasattr(self, 'poste_scale_slider'): self.poste_scale_slider.set(self.poste.POSTE_SCALE)
                if hasattr(self, 'poste_x_slider'): self.poste_x_slider.set(self.poste.OFFSET_X)
                if hasattr(self, 'poste_y_slider'): self.poste_y_slider.set(self.poste.OFFSET_Y)

                if hasattr(self, 'poste_opacity_slider') and hasattr(self.poste, 'PARTICLE_OPACITY'):
                    self.poste_opacity_slider.set(self.poste.PARTICLE_OPACITY)

            if self.vela_1:
                if hasattr(self, 'vela_1_scale_slider'): self.vela_1_scale_slider.set(self.vela_1.VELA_SCALE)
                if hasattr(self, 'vela_1_x_slider'): self.vela_1_x_slider.set(self.vela_1.OFFSET_X)
                if hasattr(self, 'vela_1_y_slider'): self.vela_1_y_slider.set(self.vela_1.OFFSET_Y)
            if self.vela_2:
                if hasattr(self, 'vela_2_scale_slider'): self.vela_2_scale_slider.set(self.vela_2.VELA_SCALE)
                if hasattr(self, 'vela_2_x_slider'): self.vela_2_x_slider.set(self.vela_2.OFFSET_X)
                if hasattr(self, 'vela_2_y_slider'): self.vela_2_y_slider.set(self.vela_2.OFFSET_Y)
            if hasattr(self, 'vela_3_scale_slider'): self.vela_3_scale_slider.set(self.vela_3.VELA_SCALE)
            if hasattr(self, 'vela_3_x_slider'): self.vela_3_x_slider.set(self.vela_3.OFFSET_X)
            if hasattr(self, 'vela_3_y_slider'): self.vela_3_y_slider.set(self.vela_3.OFFSET_Y)
            if hasattr(self, 'vela_4_scale_slider'): self.vela_4_scale_slider.set(self.vela_4.VELA_SCALE)
            if hasattr(self, 'vela_4_x_slider'): self.vela_4_x_slider.set(self.vela_4.OFFSET_X)
            if hasattr(self, 'vela_4_y_slider'): self.vela_4_y_slider.set(self.vela_4.OFFSET_Y)
        except Exception:
            print("Error set sliders");
            traceback.print_exc()

    def activate_slider_commands(self):
        # ... (Lógica de asignación de comandos a sliders se mantiene, pero son invisibles) ...
        print("INFO: Activando comandos de sliders...")
        # Botones
        if hasattr(self, 'btn_iniciar_scale'): self.btn_iniciar_scale.config(
            command=lambda v: self._debounce_and_run("btn_iniciar_scale", 150, self.update_boton_scale, 'iniciar', v))
        if hasattr(self, 'btn_iniciar_x'): self.btn_iniciar_x.config(
            command=lambda v: self.update_boton_pos('iniciar', 'x', v))
        if hasattr(self, 'btn_iniciar_y'): self.btn_iniciar_y.config(
            command=lambda v: self.update_boton_pos('iniciar', 'y', v))

        if hasattr(self, 'btn_leer_scale'): self.btn_leer_scale.config(
            command=lambda v: self._debounce_and_run("btn_leer_scale", 150, self.update_synced_button_scale, 'leer',
                                                     'parar_leer', v))
        if hasattr(self, 'btn_leer_x'): self.btn_leer_x.config(
            command=lambda v: self.update_synced_button_pos('leer', 'parar_leer', 'x', v))
        if hasattr(self, 'btn_leer_y'): self.btn_leer_y.config(
            command=lambda v: self.update_synced_button_pos('leer', 'parar_leer', 'y', v))

        if hasattr(self, 'btn_hablar_scale'): self.btn_hablar_scale.config(
            command=lambda v: self._debounce_and_run("btn_hablar_scale", 150, self.update_synced_button_scale, 'hablar',
                                                     'parar_hablar', v))
        if hasattr(self, 'btn_hablar_x'): self.btn_hablar_x.config(
            command=lambda v: self.update_synced_button_pos('hablar', 'parar_hablar', 'x', v))
        if hasattr(self, 'btn_hablar_y'): self.btn_hablar_y.config(
            command=lambda v: self.update_synced_button_pos('hablar', 'parar_hablar', 'y', v))

        if hasattr(self, 'btn_cerrar_scale'): self.btn_cerrar_scale.config(
            command=lambda v: self._debounce_and_run("btn_cerrar_scale", 150, self.update_boton_scale, 'cerrar', v))
        if hasattr(self, 'btn_cerrar_x'): self.btn_cerrar_x.config(
            command=lambda v: self.update_boton_pos('cerrar', 'x', v))
        if hasattr(self, 'btn_cerrar_y'): self.btn_cerrar_y.config(
            command=lambda v: self.update_boton_pos('cerrar', 'y', v))

        # Resto (sin cambios)
        if hasattr(self, 'scale_slider'): self.scale_slider.config(
            command=lambda v: self._debounce_and_run("scale", 150, self.update_scale_heavy, v))
        if hasattr(self, 'smoothing_slider'): self.smoothing_slider.config(command=self.update_smoothing)
        if hasattr(self, 'x_slider'): self.x_slider.config(command=lambda v: self.update_position('x', v))
        if hasattr(self, 'y_slider'): self.y_slider.config(command=lambda v: self.update_position('y', v))
        if hasattr(self, 'papel_scale_slider'): self.papel_scale_slider.config(
            command=lambda v: self._debounce_and_run("papel_scale", 150, self.update_papel_scale_heavy, v))
        if hasattr(self, 'papel_x_slider'): self.papel_x_slider.config(command=self.update_papel_position_x)
        if hasattr(self, 'papel_y_slider'): self.papel_y_slider.config(command=self.update_papel_position_y)
        if hasattr(self, 'flor_scale_slider'): self.flor_scale_slider.config(
            command=lambda v: self._debounce_and_run("flor_scale", 150, self.update_flor_scale_heavy, v))
        if hasattr(self, 'flor_x_slider'): self.flor_x_slider.config(command=self.update_flor_position_x)
        if hasattr(self, 'flor_y_slider'): self.flor_y_slider.config(command=self.update_flor_position_y)
        if hasattr(self, 'poste_scale_slider'): self.poste_scale_slider.config(
            command=lambda v: self._debounce_and_run("poste_scale", 150, self.update_poste_scale_heavy, v))
        if hasattr(self, 'poste_x_slider'): self.poste_x_slider.config(command=self.update_poste_position_x)
        if hasattr(self, 'poste_y_slider'): self.poste_y_slider.config(command=self.update_poste_position_y)
        if hasattr(self, 'poste_opacity_slider'): self.poste_opacity_slider.config(
            command=lambda v: self._debounce_and_run("poste_opacity", 50, self.update_poste_opacity_heavy, v))
        if hasattr(self, 'pergamino_scale_slider'): self.pergamino_scale_slider.config(
            command=lambda v: self._debounce_and_run("perg_scale", 150, self.update_pergamino_scale_heavy, v))
        if hasattr(self, 'pergamino_x_slider'): self.pergamino_x_slider.config(command=self.update_pergamino_position_x)
        if hasattr(self, 'pergamino_y_slider'): self.pergamino_y_slider.config(command=self.update_pergamino_position_y)
        if hasattr(self, 'pergamino_font_size_slider'): self.pergamino_font_size_slider.config(
            command=lambda v: self._debounce_and_run("font_size", 150, self.update_pergamino_font_size_heavy, v))
        if hasattr(self, 'pergamino_text_width_slider'): self.pergamino_text_width_slider.config(
            command=lambda v: self._debounce_and_run("text_width", 150, self.update_pergamino_text_width_heavy, v))
        if hasattr(self, 'pergamino_text_x_ratio_slider'): self.pergamino_text_x_ratio_slider.config(
            command=self.update_pergamino_text_pos_ratio)
        if hasattr(self, 'pergamino_text_y_ratio_slider'): self.pergamino_text_y_ratio_slider.config(
            command=self.update_pergamino_text_pos_ratio)
        if hasattr(self, 'vela_1_scale_slider'): self.vela_1_scale_slider.config(
            command=lambda v: self._debounce_and_run("vela_1_scale", 150, self.update_vela_1_scale_heavy, v))
        if hasattr(self, 'vela_1_x_slider'): self.vela_1_x_slider.config(command=self.update_vela_1_position_x)
        if hasattr(self, 'vela_1_y_slider'): self.vela_1_y_slider.config(command=self.update_vela_1_position_y)
        if hasattr(self, 'vela_2_scale_slider'): self.vela_2_scale_slider.config(
            command=lambda v: self._debounce_and_run("vela_2_scale", 150, self.update_vela_2_scale_heavy, v))
        if hasattr(self, 'vela_2_x_slider'): self.vela_2_x_slider.config(command=self.update_vela_2_position_x)
        if hasattr(self, 'vela_2_y_slider'): self.vela_2_y_slider.config(command=self.update_vela_2_position_y)
        if hasattr(self, 'vela_3_scale_slider'): self.vela_3_scale_slider.config(
            command=lambda v: self._debounce_and_run("vela_3_scale", 150, self.update_vela_3_scale_heavy, v))
        if hasattr(self, 'vela_3_x_slider'): self.vela_3_x_slider.config(command=self.update_vela_3_position_x)
        if hasattr(self, 'vela_3_y_slider'): self.vela_3_y_slider.config(command=self.update_vela_3_position_y)
        if hasattr(self, 'vela_4_scale_slider'): self.vela_4_scale_slider.config(
            command=lambda v: self._debounce_and_run("vela_4_scale", 150, self.update_vela_4_scale_heavy, v))
        if hasattr(self, 'vela_4_x_slider'): self.vela_4_x_slider.config(command=self.update_vela_4_position_x)
        if hasattr(self, 'vela_4_y_slider'): self.vela_4_y_slider.config(command=self.update_vela_4_position_y)
        self.ui_ready = True;
        print("INFO: Comandos de sliders activados.")

    def update_slider_ranges(self):
        # ... (Lógica de ajuste de rangos se mantiene, pero son invisibles) ...
        print("INFO: Actualizando rangos sliders...")
        try:
            if not self.root.winfo_exists() or self.canvas.winfo_width() < 10: self.root.after(100,
                                                                                               self.update_slider_ranges); return
            canvas_w = self.canvas.winfo_width();
            canvas_h = self.canvas.winfo_height()
            # Botones
            if hasattr(self, 'btn_iniciar_x'): self.btn_iniciar_x.config(to=canvas_w); self.btn_iniciar_x.set(
                self.boton_params['iniciar']['x'])
            if hasattr(self, 'btn_iniciar_y'): self.btn_iniciar_y.config(to=canvas_h); self.btn_iniciar_y.set(
                self.boton_params['iniciar']['y'])
            if hasattr(self, 'btn_leer_x'): self.btn_leer_x.config(to=canvas_w); self.btn_leer_x.set(
                self.boton_params['leer']['x'])
            if hasattr(self, 'btn_leer_y'): self.btn_leer_y.config(to=canvas_h); self.btn_leer_y.set(
                self.boton_params['leer']['y'])

            if hasattr(self, 'btn_hablar_x'): self.btn_hablar_x.config(to=canvas_w); self.btn_hablar_x.set(
                self.boton_params['hablar']['x'])
            if hasattr(self, 'btn_hablar_y'): self.btn_hablar_y.config(to=canvas_h); self.btn_hablar_y.set(
                self.boton_params['hablar']['y'])

            if hasattr(self, 'btn_cerrar_x'): self.btn_cerrar_x.config(to=canvas_w); self.btn_cerrar_x.set(
                self.boton_params['cerrar']['x'])
            if hasattr(self, 'btn_cerrar_y'): self.btn_cerrar_y.config(to=canvas_h); self.btn_cerrar_y.set(
                self.boton_params['cerrar']['y'])

            # Resto (sin cambios)
            if hasattr(self, 'x_slider'): self.x_slider.config(to=canvas_w); self.x_slider.set(self.offset_x)
            if hasattr(self, 'y_slider'): self.y_slider.config(to=canvas_h); self.y_slider.set(self.offset_y)
            if hasattr(self, 'pergamino_x_slider'): self.pergamino_x_slider.config(from_=-(canvas_w),
                                                                                   to=canvas_w); self.pergamino_x_slider.set(
                self.pergamino.OFFSET_X)
            if hasattr(self, 'pergamino_y_slider'): self.pergamino_y_slider.config(from_=-(canvas_h),
                                                                                   to=canvas_h); self.pergamino_y_slider.set(
                self.pergamino.OFFSET_Y)
            if hasattr(self, 'papel_x_slider'): self.papel_x_slider.config(from_=-(canvas_w),
                                                                           to=canvas_w); self.papel_x_slider.set(
                self.papel_picado.OFFSET_X)
            if hasattr(self, 'papel_y_slider'): self.papel_y_slider.config(from_=-(canvas_h),
                                                                           to=canvas_h); self.papel_y_slider.set(
                self.papel_picado.OFFSET_Y)
            if hasattr(self, 'flor_x_slider'): self.flor_x_slider.config(from_=-(canvas_w),
                                                                         to=canvas_w); self.flor_x_slider.set(
                self.flor_cempasuchil.OFFSET_X)
            if hasattr(self, 'flor_y_slider'): self.flor_y_slider.config(from_=-(canvas_h),
                                                                         to=canvas_h); self.flor_y_slider.set(
                self.flor_cempasuchil.OFFSET_Y)
            if hasattr(self, 'poste_x_slider'): self.poste_x_slider.config(from_=-(canvas_w),
                                                                           to=canvas_w); self.poste_x_slider.set(
                self.poste.OFFSET_X)
            if hasattr(self, 'poste_y_slider'): self.poste_y_slider.config(from_=-(canvas_h),
                                                                           to=canvas_h); self.poste_y_slider.set(
                self.poste.OFFSET_Y)
            if hasattr(self, 'vela_1_x_slider'): self.vela_1_x_slider.config(from_=-(canvas_w),
                                                                             to=canvas_w); self.vela_1_x_slider.set(
                self.vela_1.OFFSET_X)
            if hasattr(self, 'vela_1_y_slider'): self.vela_1_y_slider.config(from_=-(canvas_h),
                                                                             to=canvas_h); self.vela_1_y_slider.set(
                self.vela_1.OFFSET_Y)
            if hasattr(self, 'vela_2_x_slider'): self.vela_2_x_slider.config(from_=-(canvas_w),
                                                                             to=canvas_w); self.vela_2_x_slider.set(
                self.vela_2.OFFSET_X)
            if hasattr(self, 'vela_2_y_slider'): self.vela_2_y_slider.config(from_=-(canvas_h),
                                                                             to=canvas_h); self.vela_2_y_slider.set(
                self.vela_2.OFFSET_Y)
            if hasattr(self, 'vela_3_x_slider'): self.vela_3_x_slider.config(from_=-(canvas_w),
                                                                             to=canvas_w); self.vela_3_x_slider.set(
                self.vela_3.OFFSET_X)
            if hasattr(self, 'vela_3_y_slider'): self.vela_3_y_slider.config(from_=-(canvas_h),
                                                                             to=canvas_h); self.vela_3_y_slider.set(
                self.vela_3.OFFSET_Y)
            if hasattr(self, 'vela_4_x_slider'): self.vela_4_x_slider.config(from_=-(canvas_w),
                                                                             to=canvas_w); self.vela_4_x_slider.set(
                self.vela_4.OFFSET_X)
            if hasattr(self, 'vela_4_y_slider'): self.vela_4_y_slider.config(from_=-(canvas_h),
                                                                             to=canvas_h); self.vela_4_y_slider.set(
                self.vela_4.OFFSET_Y)
            if self.boca_control and hasattr(self.boca_control,
                                             'update_slider_ranges'): self.boca_control.update_slider_ranges(canvas_w,
                                                                                                             canvas_h)
        except tk.TclError:
            pass
        except Exception:
            print("Error update ranges");
            traceback.print_exc()

    def on_mouse_move(self, event):
        # ... (sin cambios) ...
        if self.cabeza and self.is_tracking_enabled:
            try:
                head_pivot_abs = (self.offset_x, self.offset_y);
                self.cabeza.update_movements(event.x, event.y,
                                             head_pivot_abs)
            except Exception:
                pass

    def draw_scene(self):
        # --- (ACTUALIZADO) --- Dibuja botones según self.current_mode
        try:
            if not self.root.winfo_exists(): return
            w = self.canvas.winfo_width();
            h = self.canvas.winfo_height();
            if w < 10 or h < 10: return
            base = Image.new('RGBA', (w, h), (68, 0, 68, 255));
            pivot = (self.offset_x, self.offset_y);
            x, y, rad, paste = (0, 0, 0, None)
            self.boton_rects.clear()

            # --- ORDEN DE DIBUJADO (Elementos base) ---
            if self.poste: self.poste.draw(base)
            if self.papel_picado: self.papel_picado.draw(base)
            if self.flor_cempasuchil: self.flor_cempasuchil.draw(base)
            if self.cabeza: x, y, rad, paste = self.cabeza.draw_head(base, pivot)
            if self.boca_control and paste: self.boca_control.renderer.draw_mouth(base, x, y, rad, paste)
            if self.pergamino: self.pergamino.draw(base)
            if self.petalo_img_base and self.is_tracking_enabled:
                for p in self.petalos:
                    try:
                        rotated_petal = p['img_scaled'].rotate(p['rotation'], expand=True,
                                                               resample=Image.Resampling.BICUBIC)
                        pos_x = int(p['x'] - rotated_petal.width / 2);
                        pos_y = int(p['y'] - rotated_petal.height / 2)
                        base.paste(rotated_petal, (pos_x, pos_y), rotated_petal)
                    except Exception:
                        pass
            if self.vela_1: self.vela_1.draw(base)
            if self.vela_2: self.vela_2.draw(base)
            if self.vela_3: self.vela_3.draw(base)
            if self.vela_4: self.vela_4.draw(base)

            # --- 14. DIBUJAR BOTONES SEGÚN MODO ---
            botones_a_dibujar = []
            if self.current_mode == 'idle':
                # El orden aquí es importante para la prioridad de clic
                # Los últimos de la lista se dibujan ENCIMA.
                botones_a_dibujar = ['iniciar', 'cerrar', 'leer', 'hablar']
            elif self.current_mode == 'reading':
                botones_a_dibujar = ['parar_leer']
            elif self.current_mode == 'speaking':
                botones_a_dibujar = ['parar_hablar']
            # En 'full_sequence', la lista queda vacía y no se dibuja nada

            for boton_id in botones_a_dibujar:
                params = self.boton_params.get(boton_id)
                img = self.boton_renders.get(boton_id)
                if img and params:
                    try:
                        pos_x = int(params['x'] - img.width / 2)
                        pos_y = int(params['y'] - img.height / 2)
                        base.paste(img, (pos_x, pos_y), img)
                        # Se añaden al diccionario en el orden de dibujado
                        # 'iniciar' -> 'cerrar' -> 'leer' -> 'hablar'
                        self.boton_rects[boton_id] = (pos_x, pos_y, pos_x + img.width, pos_y + img.height)
                    except Exception:
                        print(f"Error dibujando boton {boton_id}");
                        traceback.print_exc()
            # ----------------------------------------

            self.canvas_img_tk = ImageTk.PhotoImage(base);
            self.canvas.itemconfig(self.image_on_canvas, image=self.canvas_img_tk)
        except tk.TclError:
            pass
        except Exception:
            print("Error draw_scene");
            traceback.print_exc()

    def redraw_loop(self):
        # ... (sin cambios) ...
        if self.root.winfo_exists():
            if self.is_tracking_enabled: self.actualizar_petalos()
            self.draw_scene();
            self.root.after(30, self.redraw_loop)

    def salir_fullscreen(self, event):
        # ... (sin cambios) ...
        print("INFO: Saliendo fullscreen.");
        self.root.attributes("-fullscreen", False)

    # --- MÉTODOS PARA PÉTALOS (sin cambios) ---
    def inicializar_petalos(self):
        # ... (sin cambios) ...
        if not self.petalo_img_base: print("WARN: No se cargó la imagen del pétalo, no se crearán pétalos."); return
        w = self.canvas.winfo_width();
        h = self.canvas.winfo_height()
        if w < 10 or h < 10: w = self.canvas_width; h = self.screen_height
        print(f"INFO: Inicializando {self.NUM_PETALOS} pétalos en {w}x{h}...")
        for _ in range(self.NUM_PETALOS): self.petalos.append(self.crear_petalo(es_inicial=True, max_x=w, max_y=h))

    def crear_petalo(self, es_inicial=False, max_x=None, max_y=None):
        # ... (sin cambios) ...
        if max_x is None: max_x = self.canvas.winfo_width()
        if max_y is None: max_y = self.canvas.winfo_height()
        if max_x <= 0: max_x = self.canvas_width
        x = random.randint(0, max_x);
        y = random.randint(0, max_y) if es_inicial else random.randint(-100, -20)
        scale = random.uniform(0.3, 1.0) * self.current_scale_factor * 0.5
        w, h = self.petalo_img_base.size;
        new_w = int(w * scale);
        new_h = int(h * scale)
        try:
            # self.petalo_img_base ya está cargado correctamente con obtener_ruta_recurso
            img_scaled = self.petalo_img_base.resize((new_w, new_h), Image.Resampling.LANCZOS)
        except ValueError:
            img_scaled = self.petalo_img_base
        return {'base_x': x, 'x': x, 'y': y, 'speed': random.uniform(0.5, 3.0), 'scale': scale,
                'img_scaled': img_scaled, 'rotation': random.randint(0, 360),
                'rotation_speed': random.uniform(-1.5, 1.5), 'drift_amplitude': random.uniform(5.0, 15.0),
                'drift_frequency': random.uniform(0.01, 0.05), 'drift_offset': random.uniform(0, 2 * math.pi)}

    def actualizar_petalos(self):
        # ... (sin cambios) ...
        if not self.petalo_img_base or not self.root.winfo_exists(): return
        screen_h = self.canvas.winfo_height();
        screen_w = self.canvas.winfo_width()
        if screen_h < 10 or screen_w < 10: return
        for i in range(len(self.petalos)):
            p = self.petalos[i];
            p['y'] += p['speed'];
            p['drift_offset'] += p['drift_frequency'];
            p['x'] = p['base_x'] + (p['drift_amplitude'] * math.sin(p['drift_offset']));
            p['rotation'] += p['rotation_speed']
            if p['y'] > screen_h + 50: self.petalos[i] = self.crear_petalo(max_x=screen_w, max_y=screen_h)


# --- Punto de Entrada ---
if __name__ == "__main__":
    import tkinter as tk  # Aseguramos que tkinter esté disponible para el messagebox
    from tkinter import messagebox

    print("INFO: Iniciando aplicación...");
    root = None
    app = None

    try:
        root = tk.Tk();
        app = MainApp(root);
        print("INFO: Entrando mainloop...");
        root.mainloop()
    except Exception as e:
        # --- BLOQUE CRÍTICO DE DIAGNÓSTICO ---
        print("\n--- ERROR FATAL ---");
        traceback.print_exc();
        print("-------------------\n")

        # Muestra el error en una ventana emergente
        error_message = f"ERROR CRÍTICO: El programa falló al iniciar. Ver consola para detalles.\n\nDetalle:\n{e}"
        print(error_message)

        # Muestra un mensaje en pantalla que se queda hasta que se cierre
        if root:
            # Despues del fallo puede que root ya no exista o de error, asi que lo intentamos
            try:
                root.withdraw()  # Oculta la ventana principal
                messagebox.showerror("ERROR CRÍTICO DEL SISTEMA", error_message)
            except Exception:
                pass

        # Pausa la terminal (CMD/PowerShell) hasta que se presione ENTER
        if sys.platform.startswith('win'):
            input("Presione ENTER para cerrar la terminal...")  # Se queda esperando input
        # --- FIN BLOQUE CRÍTICO ---

    finally:
        # CORRECCIÓN 4: Asegurar que mixer se detenga al final
        if mixer and mixer.get_init():
            print("INFO: Deteniendo Pygame Mixer...");
            try:
                mixer.music.stop();
                mixer.quit();
                print("INFO: Pygame Mixer detenido.")
            except Exception:
                print("WARN: Error al detener Mixer.");
                traceback.print_exc()
        try:
            if root and root.winfo_exists(): print("INFO: Destruyendo ventana Tk..."); root.destroy()
        except Exception:
            pass
        print("INFO: Aplicación terminada.")