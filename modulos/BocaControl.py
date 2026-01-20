import tkinter as tk
from PIL import Image, ImageTk, ImageDraw
import os
import time
import threading
import traceback

try:
    # Volvemos a importar solo mixer
    from pygame import mixer
except ImportError:
    print("ADVERTENCIA: Pygame no encontrado.");
    mixer = None
import json
import math
import sys

# La función obtener_ruta_recurso está en main.py y resuelve el directorio raíz.
# Aquí, debemos confiar en que las rutas se resuelven antes de la ejecución.

# --- CONFIGURACIÓN ---
# Las rutas absolutas son reemplazadas en main.py, aquí nos enfocamos en las relativas de assets.
# PATHS ya no es necesario para el MP3/OGG en el __init__
ROOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..');
ASSETS_DIR = os.path.join(ROOT_DIR, 'assets')
PATHS = {'BOCAS_DIR': os.path.join(ASSETS_DIR, 'Bocas')}  # Solo dejamos la ruta de las bocas.

# --- MODIFICACIÓN: Duración fija establecida en 61 segundos (59 + 2) ---
AUDIO_DURATION_SECONDS = 61.0
# ----------------------------------------------------------------------

VOCAL_MAP = {'A': 'boca_A_O.png', 'E': 'boca_E_I.png', 'I': 'boca_E_I.png', 'O': 'boca_A_O.png', 'U': 'boca_U.png',
             'N': 'boca_neutral.png', 'S': 'boca_sonrisa.png'}

# ===================================================================
# ---------- SECUENCIA DE HABLA (ALTA FLUIDEZ) ----------
# ===================================================================
LIP_SYNC_SEQUENCE = [
    # ... (tu secuencia LIP_SYNC_SEQUENCE se queda igual, no la pego por brevedad) ...
    [0.00, 'N'], [0.10, 'E'], [0.20, 'N'], [0.25, 'A'], [0.35, 'I'], [0.45, 'A'],
    [0.60, 'E'], [0.70, 'E'], [0.85, 'N'], [0.90, 'A'], [1.00, 'A'], [1.10, 'A'],
    [1.20, 'A'], [1.30, 'N'], [1.45, 'E'], [1.55, 'N'], [1.60, 'E'], [1.75, 'O'],
    [1.85, 'N'], [1.90, 'A'], [2.10, 'A'], [2.25, 'E'], [2.40, 'I'], [2.50, 'E'],
    [2.60, 'N'], [2.65, 'E'], [2.80, 'N'], [3.15, 'O'], [3.25, 'I'], [3.35, 'A'],
    [3.45, 'I'], [3.55, 'O'], [3.65, 'N'], [3.80, 'E'], [3.90, 'E'], [4.00, 'O'],
    [4.10, 'N'], [4.15, 'A'], [4.30, 'A'], [4.45, 'N'], [4.70, 'A'], [4.85, 'E'],
    [4.95, 'I'], [5.05, 'A'], [5.20, 'A'], [5.40, 'U'], [5.50, 'A'], [5.65, 'I'],
    [5.75, 'O'], [5.85, 'N'], [5.90, 'A'], [6.05, 'E'], [6.25, 'N'], [6.90, 'E'],
    [7.00, 'A'], [7.20, 'A'], [7.30, 'A'], [7.45, 'U'], [7.65, 'N'], [7.75, 'E'],
    [7.85, 'N'], [7.90, 'A'], [8.10, 'O'], [8.25, 'N'], [8.40, 'I'], [8.50, 'E'],
    [8.70, 'E'], [8.80, 'E'], [8.95, 'N'], [9.00, 'A'], [9.20, 'N'], [9.30, 'A'],
    [9.45, 'I'], [9.60, 'A'], [9.80, 'I'], [9.90, 'E'], [10.05, 'E'], [10.25, 'O'],
    [10.40, 'N'], [10.60, 'I'], [10.70, 'E'], [10.85, 'O'], [11.00, 'E'],
    [11.15, 'E'], [11.25, 'O'], [11.50, 'O'], [11.65, 'E'], [11.75, 'A'],
    [11.95, 'A'], [12.10, 'A'], [12.30, 'O'], [12.50, 'N'], [12.70, 'E'],
    [12.85, 'A'], [13.00, 'A'], [13.15, 'E'], [13.25, 'E'], [13.40, 'I'],
    [13.70, 'N'], [14.00, 'I'], [14.10, 'A'], [14.20, 'A'], [14.30, 'E'],
    [14.40, 'E'], [14.55, 'E'], [14.75, 'O'], [15.00, 'N'], [15.20, 'A'],
    [15.35, 'A'], [15.50, 'A'], [15.70, 'A'], [15.85, 'O'], [16.05, 'A'],
    [16.15, 'A'], [16.30, 'O'], [16.40, 'I'], [16.55, 'I'], [16.70, 'A'],
    [16.90, 'N'], [17.10, 'O'], [17.20, 'U'], [17.35, 'I'], [17.45, 'E'],
    [17.60, 'A'], [17.80, 'I'], [17.90, 'U'], [18.05, 'A'], [18.20, 'A'],
    [18.40, 'A'], [18.60, 'N'], [18.80, 'E'], [18.90, 'E'], [19.10, 'N'],
    [19.20, 'A'], [19.35, 'E'], [19.50, 'A'], [19.70, 'E'], [19.80, 'A'],
    [20.00, 'U'], [20.15, 'I'], [20.30, 'A'], [20.50, 'N'], [20.70, 'E'],
    [20.80, 'E'], [20.90, 'E'], [21.10, 'O'], [21.25, 'A'], [21.40, 'A'],
    [21.60, 'E'], [21.70, 'A'], [21.85, 'O'], [21.95, 'N'], [22.00, 'A'],
    [22.20, 'A'], [22.40, 'N'], [22.70, 'E'], [22.80, 'E'], [23.00, 'I'],
    [23.15, 'E'], [23.25, 'A'], [23.40, 'N'], [23.45, 'A'], [23.65, 'A'],
    [23.80, 'I'], [23.95, 'A'], [24.10, 'N'], [24.30, 'O'], [24.40, 'E'],
    [24.55, 'O'], [24.75, 'E'], [24.85, 'O'], [25.00, 'O'], [25.20, 'U'],
    [25.35, 'I'], [25.60, 'N'], [26.20, 'A'], [26.35, 'I'], [26.50, 'A'],
    [26.70, 'O'], [26.90, 'N'], [27.00, 'A'], [27.15, 'I'], [27.30, 'A'],
    [27.50, 'N'], [27.60, 'I'], [27.75, 'A'], [27.90, 'N'], [28.10, 'E'],
    [28.20, 'E'], [28.30, 'O'], [28.50, 'O'], [28.60, 'N'], [28.65, 'A'],
    [28.85, 'O'], [29.00, 'N'], [29.10, 'I'], [29.25, 'A'], [29.40, 'N'],
    [29.80, 'A'], [29.95, 'U'], [30.05, 'E'], [30.25, 'N'], [30.35, 'I'],
    [30.50, 'O'], [30.70, 'E'], [30.80, 'E'], [30.90, 'A'], [31.05, 'E'],
    [31.25, 'O'], [31.40, 'N'], [31.60, 'I'], [31.70, 'E'], [31.90, 'E'],
    [32.05, 'A'], [32.25, 'O'], [32.35, 'N'], [32.40, 'A'], [32.60, 'O'],
    [32.80, 'A'], [33.00, 'N'], [33.20, 'E'], [33.30, 'I'], [33.45, 'O'],
    [33.60, 'U'], [33.80, 'E'], [33.95, 'A'], [34.10, 'E'], [34.25, 'E'],
    [34.45, 'O'], [34.60, 'N'], [34.80, 'A'], [34.90, 'E'], [35.10, 'E'],
    [35.20, 'E'], [35.30, 'E'], [35.45, 'A'], [35.70, 'O'], [35.80, 'N'],
    [35.85, 'A'], [36.00, 'O'], [36.15, 'A'], [36.30, 'N'], [36.80, 'A'],
    [36.95, 'A'], [37.10, 'A'], [37.25, 'E'], [37.35, 'U'], [37.50, 'I'],
    [37.65, 'O'], [37.85, 'O'], [37.95, 'E'], [38.15, 'A'], [38.30, 'N'],
    [38.50, 'I'], [38.65, 'E'], [38.75, 'E'], [39.00, 'E'], [39.10, 'O'],
    [39.25, 'O'], [39.45, 'E'], [39.55, 'A'], [39.70, 'A'], [39.90, 'N'],
    [40.10, 'U'], [40.25, 'E'], [40.35, 'N'], [40.40, 'E'], [40.55, 'A'],
    [40.70, 'O'], [40.90, 'E'], [41.00, 'U'], [41.15, 'O'], [41.40, 'I'],
    [41.50, 'A'], [41.70, 'O'], [41.90, 'N'], [42.10, 'I'], [42.20, 'A'],
    [42.35, 'U'], [42.45, 'E'], [42.65, 'A'], [42.75, 'A'], [42.90, 'U'],
    [43.05, 'O'], [43.15, 'A'], [43.35, 'A'], [43.50, 'N'], [44.20, 'U'],
    [44.30, 'E'], [44.40, 'N'], [44.50, 'E'], [44.60, 'E'], [44.75, 'E'],
    [44.90, 'N'], [45.00, 'I'], [45.15, 'A'], [45.30, 'E'], [45.45, 'U'],
    [45.55, 'E'], [45.70, 'A'], [45.80, 'N'], [45.95, 'A'], [46.05, 'A'],
    [46.20, 'A'], [46.35, 'A'], [46.50, 'O'], [46.60, 'U'], [46.75, 'A'],
    [47.00, 'N'], [47.40, 'E'], [47.50, 'I'], [47.60, 'A'], [47.80, 'O'],
    [47.90, 'N'], [48.00, 'A'], [48.15, 'O'], [48.30, 'I'], [48.40, 'E'],
    [48.55, 'A'], [48.70, 'E'], [48.85, 'A'], [49.00, 'O'], [49.10, 'N'],
    [49.30, 'U'], [49.40, 'E'], [49.50, 'I'], [49.60, 'A'], [49.75, 'U'],
    [49.90, 'E'], [50.00, 'A'], [50.15, 'A'], [50.30, 'A'], [50.40, 'U'],
    [50.60, 'A'], [50.75, 'A'], [50.90, 'N'],
    [58.90, 'N']  # Frame neutral final para cubrir el silencio
]
# ===================================================================

MOUTH_PARAMS_FILE = 'calavera_params.json'


# ===================================================================
# ---------- CLASE BOCA RENDERER (Lógica de Dibujo) ----------
# ===================================================================
class BocaRenderer:
    def __init__(self, main_app, cabeza_instance, draw_callback, initial_params, final_callback=None):
        print("DEBUG BocaRenderer: __init__")
        self.main_app = main_app
        self.cabeza = cabeza_instance
        self.draw_callback = draw_callback
        self.final_callback = final_callback
        self.offset_x = initial_params.get('MOUTH_OFFSET_X', 0)
        self.offset_y = initial_params.get('MOUTH_OFFSET_Y', 100)
        self.scale_mod = initial_params.get('MOUTH_INDIVIDUAL_SCALE_MOD', 1.0)
        self.sync_speed_mod = initial_params.get('LIP_SYNC_SEQUENCE_MOD', 1.0)
        self.current_mouth_key = 'N'
        self.assets = {}
        self.assets_lock = threading.Lock()
        self.current_mouth_asset = None
        self.is_speaking = False
        self.lip_sync_index = 0
        self.start_time = 0.0
        self.canvas = None
        # self.mp3_path = PATHS.get('MP3') # ELIMINADO: La ruta se pasa en start_speaking
        self.audio_loaded = False
        self.stop_requested = False

        print("DEBUG BocaRenderer: Cargando assets visuales...");
        t_vis = time.time();
        self.load_assets();
        print(f"DEBUG BocaRenderer: Assets visuales cargados en {time.time() - t_vis:.3f}s")

        # ELIMINADO: Carga e inicialización de mixer en __init__ (Ahora se hace en start_speaking para evitar problemas de hilos/ejecutable)
        if mixer:
            print("DEBUG BR: Mixer disponible. Inicialización diferida.")
        else:
            print("ERROR: Pygame Mixer no disponible.")
        print("DEBUG BocaRenderer: Fin __init__")

    # ... (el resto de las funciones de BocaRenderer como set_canvas, update_sync_speed, load_assets, etc. NO CAMBIAN) ...
    def set_canvas(self, canvas_instance):
        print("DEBUG BR: set_canvas");
        self.canvas = canvas_instance
        self.root = self.canvas.winfo_toplevel()  # Referencia a root

    def update_sync_speed(self, speed_mod):
        self.sync_speed_mod = speed_mod

    def load_assets(self):
        print("DEBUG BR: load_assets");
        assets = {};
        dir_path = PATHS.get('BOCAS_DIR');
        if not dir_path or not os.path.isdir(dir_path): print(
            "ERROR: Dir bocas no encontrado."); self.assets = {}; self.current_mouth_asset = None; return
        final_scale = 1.0
        if hasattr(self, 'cabeza') and hasattr(self.cabeza, 'scale_factor'):
            final_scale = self.cabeza.scale_factor * self.scale_mod
        else:
            print("WARN: No se pudo obtener scale_factor.");
        for key, filename in VOCAL_MAP.items():
            path = os.path.join(dir_path, filename);
            if not os.path.isfile(path): continue
            try:
                img = Image.open(path).convert("RGBA");
                w = max(1, int(img.width * final_scale));
                h = max(1,
                        int(img.height * final_scale));
                resized = img.resize(
                    (w, h), Image.LANCZOS);
                assets[filename] = resized;
            except Exception as e:
                print(f"Error load/resize {filename}: {e}");
                traceback.print_exc()

        with self.assets_lock:
            self.assets = assets;
            self.current_mouth_asset = self.assets.get(VOCAL_MAP.get(self.current_mouth_key))

        if not self.current_mouth_asset: print("ERROR CRÍTICO: Asset neutral no cargado.")

    def update_offsets(self, x, y):
        self.offset_x = x;
        self.offset_y = y;
        self.draw_callback()

    def update_individual_scale(self, scale_mod_individual):
        self.scale_mod = scale_mod_individual;
        self.load_assets();
        self.draw_callback()

    def update_on_general_scale_change(self):
        self.load_assets();
        self.draw_callback()

    def draw_mouth(self, base_comp, cabeza_abs_x, cabeza_abs_y, head_angle_rad, paste_rotated_func):
        asset = self.current_mouth_asset;
        offset = (self.offset_x, self.offset_y);
        if asset and paste_rotated_func:
            try:
                paste_rotated_func(asset, math.degrees(head_angle_rad), (cabeza_abs_x, cabeza_abs_y), offset, base_comp)
            except Exception:
                print("Error draw_mouth");
                traceback.print_exc()

    # <<< CORRECCIÓN CRÍTICA 2: El método ahora acepta la ruta del archivo >>>
    def start_speaking(self, control_button, audio_file):
        """
        Esta función AHORA se ejecuta en un HILO SECUNDARIO (llamado por bg_runner)
        y carga el audio de forma local.
        """

        print(f"DEBUG BR (Hilo): start_speaking solicitado con archivo: {audio_file}")
        if self.is_speaking: print("DEBUG BR (Hilo): Ignorado (ya hablando)."); return
        if not mixer:
            print(f"ERROR (Hilo): Pygame Mixer no disponible (ImportError).")
            if hasattr(self, 'main_app'):
                if self.main_app:
                    self.main_app.worker_queue.put(self._call_finish_safely)
                else:
                    print("ERROR (Hilo): main_app es None, no se puede usar worker_queue.")
            return

        # --- CARGA E INICIALIZACIÓN DEL AUDIO EN EL HILO ---
        try:
            if not mixer.get_init():
                mixer.init()
                print("DEBUG BR: mixer.init() OK.")

            # Carga el archivo de audio usando la ruta corregida
            mixer.music.load(audio_file)
            self.audio_loaded = True
            print(f"INFO: Audio '{audio_file}' cargado y listo.")
        except Exception as e:
            print("\n--- ERROR AUDIO PYGAME INIT/LOAD EN HILO ---")
            print(f"Error específico: {e}");
            traceback.print_exc()
            self.audio_loaded = False
            self.main_app.worker_queue.put(self._call_finish_safely)
            return
        # --- FIN CARGA E INICIALIZACIÓN ---

        self.is_speaking = True
        self.stop_requested = False

        if control_button and hasattr(self, 'main_app') and self.main_app:
            self.main_app.worker_queue.put(lambda: control_button.config(state=tk.DISABLED))
        elif not self.main_app:
            print("ERROR (Hilo): main_app es None, no se puede deshabilitar botón.")

        self.lip_sync_index = 0
        self.start_time = time.time()
        print(f"DEBUG BR (Hilo): Iniciando secuencia a t={self.start_time:.2f}")

        try:
            mixer.music.play()
            print("DEBUG BR (Hilo): Audio play() llamado.")

            # --- Bucle principal del HILO (no bloquea la GUI) ---

            # --- MODIFICACIÓN: Usar la duración fija de AUDIO_DURATION_SECONDS (61.0s) ---
            print(f"DEBUG BR (Hilo): Bucle se ejecutará por ~{AUDIO_DURATION_SECONDS:.2f} segundos.")
            elapsed = 0.0
            while elapsed < AUDIO_DURATION_SECONDS and self.is_speaking:
                # -------------------------------------------------------------------------

                # --- INICIO BLOQUE PARA PARAR ---
                if self.stop_requested:
                    print("INFO: BocaRenderer stop requested, deteniendo audio y bucle.")
                    if mixer:
                        mixer.music.stop()
                    break
                # --- FIN BLOQUE PARA PARAR ---

                # Actualizamos el tiempo transcurrido en cada iteración
                elapsed = time.time() - self.start_time

                if self.lip_sync_index < len(LIP_SYNC_SEQUENCE):
                    next_time_base, next_key = LIP_SYNC_SEQUENCE[self.lip_sync_index]
                    next_time_adjusted = next_time_base * (1.0 / self.sync_speed_mod)

                    if elapsed >= next_time_adjusted:
                        if next_key != self.current_mouth_key:
                            self.current_mouth_key = next_key
                            mouth_filename = VOCAL_MAP.get(next_key)

                            with self.assets_lock:
                                asset_to_set = self.assets.get(mouth_filename) if mouth_filename else None

                            if asset_to_set:
                                self.current_mouth_asset = asset_to_set
                            else:
                                print(f"WARN (Hilo): Asset ('{next_key}') no encontrado")
                        self.lip_sync_index += 1

                time.sleep(0.01)  # Duerme 10ms para no saturar el CPU

            print(f"DEBUG BR (Hilo): Bucle de timer terminado (elapsed={elapsed:.2f}s).")

        except Exception as e:
            print(f"ERROR en Hilo Boca: {e}");
            traceback.print_exc()
        finally:
            self.is_speaking = False
            if mixer:
                # Detenemos y rebobinamos manualmente para asegurar
                mixer.music.stop()
                mixer.music.rewind()

            if hasattr(self, 'main_app') and self.main_app:
                self.main_app.worker_queue.put(self._call_finish_safely)
            else:
                print("WARN (Hilo): main_app no disponible. Llamando _call_finish_safely directamente.")
                self._call_finish_safely()

    def _call_finish_safely(self):
        """Llama a _finish_speaking_visuals. Se asume que esto es llamado DESDE LA COLA (hilo principal)."""
        if not self.root or not self.root.winfo_exists(): return
        self._finish_speaking_visuals()

    def _finish_speaking_visuals(self):
        """Esto se ejecuta en el HILO PRINCIPAL (llamado por la cola)."""
        print("DEBUG BR (Main): Ejecutando _finish_speaking_visuals...")
        self.is_speaking = False
        self.current_mouth_key = 'N'

        with self.assets_lock:
            self.current_mouth_asset = self.assets.get(VOCAL_MAP.get('N'))

        button_to_enable = getattr(self.cabeza, 'control_button', None)
        if button_to_enable and isinstance(button_to_enable, tk.Button) and button_to_enable.winfo_exists():
            button_to_enable.config(state=tk.NORMAL)

        if self.final_callback:
            print("DEBUG BR: Llamando final_callback (on_sequence_finish)...")
            self.final_callback()

        print("DEBUG BR: Fin _finish_speaking_visuals.")

    def stop_speaking(self):
        """Método público para detener la secuencia de habla."""
        print("INFO: BocaRenderer.stop_speaking() llamada.")
        self.stop_requested = True


# ===================================================================
# ---------- CLASE BOCA CONTROL (Controlador UI) ----------
# ===================================================================
class BocaControl:
    # --- __INIT__ SIN CAMBIOS IMPORTANTES ---
    def __init__(self, main_app, cabeza_instance, initial_params, draw_callback, final_callback=None):
        print("DEBUG BocaControl: __init__")
        self.main_app = main_app
        self.cabeza = cabeza_instance
        self.draw_callback = draw_callback
        self.renderer = BocaRenderer(self.main_app, cabeza_instance, draw_callback, initial_params, final_callback)
        self.mouth_offset_x = self.renderer.offset_x
        self.mouth_offset_y = self.renderer.offset_y
        self.mouth_individual_scale = self.renderer.scale_mod
        self.smoothing = initial_params.get('SMOOTHING', 0.12)
        self.sync_speed_mod = self.renderer.sync_speed_mod
        self.speak_button = None
        self.master_frame = None

        print("DEBUG BocaControl: Fin __init__")

    def set_canvas_to_renderer(self, canvas_instance):
        print("DEBUG BC: set_canvas_to_renderer")
        self.renderer.set_canvas(canvas_instance)
        if hasattr(self, 'main_app'):
            self.renderer.main_app = self.main_app

    # --- SETUP_UI SIN CAMBIOS ---
    def setup_ui(self, master_frame):
        print("DEBUG BC: Creando widgets UI...")
        self.master_frame = master_frame

        tk.Label(self.master_frame, text="👄 EDICIÓN BOCA Y ANIMACIÓN 👄", bg='#2C3E50', fg='lightgreen',
                 font=('Arial', 16, 'bold')).pack(pady=(20, 10), padx=10, fill='x')
        tk.Label(self.master_frame, text="Offset Boca X", bg='#2C3E50', fg='white').pack(pady=(5, 0))
        self.offset_x_slider = tk.Scale(self.master_frame, from_=-500, to=500, resolution=1, orient=tk.HORIZONTAL,
                                        command=self.update_mouth_offset_x, bg='#34495E', fg='white',
                                        troughcolor='#566573')
        self.offset_x_slider.set(self.mouth_offset_x)
        self.offset_x_slider.pack(pady=5, padx=20, fill='x')
        tk.Label(self.master_frame, text="Offset Boca Y", bg='#2C3E50', fg='white').pack(pady=(5, 0))
        self.offset_y_slider = tk.Scale(self.master_frame, from_=-500, to=500, resolution=1, orient=tk.HORIZONTAL,
                                        command=self.update_mouth_offset_y, bg='#34495E', fg='white',
                                        troughcolor='#566573')
        self.offset_y_slider.set(self.mouth_offset_y)
        self.offset_y_slider.pack(pady=5, padx=20, fill='x')
        tk.Label(self.master_frame, text="Escala Boca Individual", bg='#2C3E50', fg='white').pack(pady=(5, 0))
        self.scale_individual_slider = tk.Scale(self.master_frame, from_=0.1, to=5.0, resolution=0.01,
                                                orient=tk.HORIZONTAL, command=self.update_mouth_individual_scale,
                                                bg='#34495E', fg='white', troughcolor='#566573')
        self.scale_individual_slider.set(self.mouth_individual_scale)
        self.scale_individual_slider.pack(pady=5, padx=20, fill='x')
        tk.Label(self.master_frame, text="⚙️ CONTROL DE ANIMACIÓN ⚙️", bg='#2C3E50', fg='lightblue',
                 font=('Arial', 14, 'bold')).pack(pady=(15, 5), padx=10, fill='x')
        tk.Label(self.master_frame, text="Fluidez (Mouse Tracking) 🐢/🐇", bg='#2C3E50', fg='white').pack(pady=(5, 0))
        self.smoothing_slider = tk.Scale(self.master_frame, from_=0.01, to=1.0, resolution=0.01, orient=tk.HORIZONTAL,
                                         command=self.update_smoothing, bg='#34495E', fg='white', troughcolor='#566573')
        self.smoothing_slider.set(self.smoothing)
        self.smoothing_slider.pack(pady=5, padx=20, fill='x')
        tk.Label(self.master_frame, text="Velocidad de Habla (Sync) 🐌/⚡", bg='#2C3E50', fg='white').pack(pady=(5, 0))
        self.sync_speed_slider = tk.Scale(self.master_frame, from_=0.5, to=2.0, resolution=0.05, orient=tk.HORIZONTAL,
                                          command=self.update_sync_speed, bg='#34495E', fg='white',
                                          troughcolor='#566573')
        self.sync_speed_slider.set(self.sync_speed_mod)
        self.sync_speed_slider.pack(pady=5, padx=20, fill='x')
        self.speak_button = tk.Button(self.master_frame, text="🗣️ Prueba Habla",
                                      command=lambda: threading.Thread(target=self.start_speaking_action,
                                                                       daemon=True).start(), bg='#008CBA', fg='white',
                                      font=('Arial', 14))
        self.speak_button.pack(pady=15, padx=20)
        print("DEBUG BC: Widgets UI creados.")

    def update_mouth_offset_x(self, value):
        self.mouth_offset_x = int(value);
        self.renderer.update_offsets(self.mouth_offset_x, self.mouth_offset_y)

    def update_mouth_offset_y(self, value):
        self.mouth_offset_y = int(value);
        self.renderer.update_offsets(self.mouth_offset_x, self.mouth_offset_y)

    def update_mouth_individual_scale(self, value):
        self.mouth_individual_scale = float(value);
        self.renderer.update_individual_scale(self.mouth_individual_scale)

    def update_smoothing(self, value):
        self.smoothing = float(value)
        if hasattr(self.cabeza, 'SMOOTHING'): self.cabeza.SMOOTHING = self.smoothing
        if hasattr(self.cabeza, 'set_smoothing'): self.cabeza.set_smoothing(self.smoothing)

    def update_sync_speed(self, value):
        print(f"DEBUG BC: update_sync_speed({value})");
        self.sync_speed_mod = float(
            value);
        self.renderer.update_sync_speed(self.sync_speed_mod)

    # El método que llama main.py debe pasarnos el archivo
    def start_speaking_action(self, audio_file=None):
        """Función que se ejecuta en el HILO. Llama al renderer."""
        print("DEBUG BC (Hilo): start_speaking_action llamada.")
        main_button = getattr(self.cabeza, 'control_button', None)
        button_to_use = self.speak_button if main_button is None else main_button

        try:
            print("DEBUG BC (Hilo): Llamando renderer.start_speaking...")
            # Aquí llamamos al renderer pasando el archivo. Si es llamada desde el botón de debug
            # de UI, audio_file es None y no se hace nada (asumimos que la lógica de main.py
            # solo llama a este método con audio_file cuando es necesario).
            if audio_file:
                # CORRECCIÓN FINAL: Pasamos el archivo de audio.
                self.renderer.start_speaking(button_to_use, audio_file)
            else:
                print("WARN: start_speaking_action llamado sin archivo de audio. Abortando.")
        except Exception:
            print("\n--- ERROR CALL start_speaking (Hilo) ---");
            traceback.print_exc()
            if button_to_use and isinstance(button_to_use, tk.Button) and hasattr(self, 'main_app') and self.main_app:
                self.main_app.worker_queue.put(lambda: button_to_use.config(state=tk.NORMAL))

    def update_on_general_scale_change(self):
        print("DEBUG BC: update_on_general_scale_change");
        self.renderer.update_on_general_scale_change();
        if hasattr(self, 'scale_individual_slider'): self.scale_individual_slider.set(self.renderer.scale_mod)

    def update_slider_ranges(self, canvas_w, canvas_h):
        limit_x = canvas_w // 2;
        limit_y = canvas_h // 2
        if hasattr(self, 'offset_x_slider'): self.offset_x_slider.config(from_=-limit_x,
                                                                         to=limit_x); self.offset_x_slider.set(
            self.mouth_offset_x)
        if hasattr(self, 'offset_y_slider'): self.offset_y_slider.config(from_=-limit_y,
                                                                         to=limit_y); self.offset_y_slider.set(
            self.mouth_offset_y)

    def collect_params(self):
        current_key = 'N';
        if hasattr(self, 'renderer'): current_key = self.renderer.current_mouth_key
        return {"MOUTH_OFFSET_X": self.mouth_offset_x, "MOUTH_OFFSET_Y": self.mouth_offset_y,
                "MOUTH_INDIVIDUAL_SCALE_MOD": self.mouth_individual_scale, "LIP_SYNC_SEQUENCE_MOD": self.sync_speed_mod,
                "SMOOTHING": self.smoothing, "current_mouth_key": current_key}

    # --- NUEVA FUNCIÓN PARA PARAR ---
    def stop_speaking_action(self):
        """Llama al método stop del renderer."""
        print("INFO: BocaControl.stop_speaking_action() llamada.")
        if self.renderer:
            self.renderer.stop_speaking()