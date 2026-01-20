# /modulos/botones.py

import tkinter as tk
from PIL import Image
import traceback
import os


class BotonesManager:
    def __init__(self, main_app, canvas, all_params, asset_paths):
        """
        Inicializa el gestor de botones.
        :param main_app: La instancia principal de MainApp.
        :param canvas: El canvas principal donde se dibuja.
        :param all_params: El diccionario de parámetros cargados.
        :param asset_paths: Un dict con las 6 rutas de assets ('iniciar', 'cerrar', 'leer', etc.)
        """
        print("INFO: Iniciando BotonesManager...")
        self.main_app = main_app
        self.root = main_app.root
        self.canvas = canvas
        self.asset_paths = asset_paths

        self.boton_assets = {}  # Guardará las imágenes base (PIL)
        self.boton_renders = {}  # Guardará las imágenes re-escaladas (PIL)
        self.boton_params = {}  # Guardará {id: {'x': 0, 'y': 0, 'scale': 1.0}}
        self.boton_rects = {}  # Guardará {id: (x1, y1, x2, y2)} para clics

        # --- Gestión de Estado ---
        self.is_leer_visible = True  # True: muestra 'leer', False: muestra 'parar_leer'
        self.is_hablar_visible = True  # True: muestra 'hablar', False: muestra 'parar_hablar'
        self.are_all_visible = True  # False: oculta todo (usado por 'iniciar')
        # -------------------------

        try:
            self._load_button_assets()
            self._load_button_params(all_params)

            # Asignar el manejador de clics (reemplaza al de main.py)
            self.canvas.bind("<Button-1>", self.on_canvas_click)
            print("INFO: BotonesManager inicializado y click_handler asignado.")

        except Exception:
            print("\n--- ERROR INICIALIZANDO BOTONESMANAGER ---")
            traceback.print_exc()

    def _load_button_assets(self):
        """Carga las 6 imágenes base de los botones."""
        for boton_id, path in self.asset_paths.items():
            try:
                if os.path.exists(path):
                    self.boton_assets[boton_id] = Image.open(path).convert('RGBA')
                    print(f"INFO: Botón '{boton_id}' cargado desde {path}.")
                else:
                    print(f"ERROR: No se pudo cargar '{path}'. El archivo no existe.")
                    self.boton_assets[boton_id] = None
            except Exception as e:
                print(f"ERROR: Excepción al cargar '{path}'. {e}")
                self.boton_assets[boton_id] = None

        self.boton_renders = self.boton_assets.copy()

    def _load_button_params(self, all_params):
        """Carga los parámetros de posición y escala desde el JSON o usa defaults."""

        default_x = self.main_app.canvas_width - 200
        default_y_start = 150
        default_scale = 0.5

        # --- Posiciones Default ---
        # (Asumimos que los botones de 'parar' usan la misma pos que sus contrapartes)

        # Iniciar
        params_iniciar = {
            'x': all_params.get('BTN_INICIAR_X', default_x),
            'y': all_params.get('BTN_INICIAR_Y', default_y_start),
            'scale': all_params.get('BTN_INICIAR_SCALE', default_scale)
        }
        # Leer / Parar Leer
        params_leer = {
            'x': all_params.get('BTN_LEER_X', default_x),
            'y': all_params.get('BTN_LEER_Y', default_y_start + 100),
            'scale': all_params.get('BTN_LEER_SCALE', default_scale)
        }
        params_parar_leer = {
            'x': all_params.get('BTN_PARAR_LEER_X', params_leer['x']),
            'y': all_params.get('BTN_PARAR_LEER_Y', params_leer['y']),
            'scale': all_params.get('BTN_PARAR_LEER_SCALE', params_leer['scale'])
        }
        # Hablar / Parar Hablar
        params_hablar = {
            'x': all_params.get('BTN_HABLAR_X', default_x),
            'y': all_params.get('BTN_HABLAR_Y', default_y_start + 200),
            'scale': all_params.get('BTN_HABLAR_SCALE', default_scale)
        }
        params_parar_hablar = {
            'x': all_params.get('BTN_PARAR_HABLAR_X', params_hablar['x']),
            'y': all_params.get('BTN_PARAR_HABLAR_Y', params_hablar['y']),
            'scale': all_params.get('BTN_PARAR_HABLAR_SCALE', params_hablar['scale'])
        }
        # Cerrar
        params_cerrar = {
            'x': all_params.get('BTN_CERRAR_X', default_x),
            'y': all_params.get('BTN_CERRAR_Y', default_y_start + 300),
            'scale': all_params.get('BTN_CERRAR_SCALE', default_scale)
        }

        self.boton_params = {
            'iniciar': params_iniciar,
            'leer': params_leer,
            'parar_leer': params_parar_leer,
            'hablar': params_hablar,
            'parar_hablar': params_parar_hablar,
            'cerrar': params_cerrar
        }

        # Generar renders iniciales
        for boton_id in self.boton_params:
            self.update_boton_scale(boton_id, self.boton_params[boton_id]['scale'], force_heavy=True)

    def on_canvas_click(self, event):
        """Manejador de clics en la escena principal."""
        if not self.main_app.ui_ready or not self.are_all_visible: return

        x, y = event.x, event.y
        # print(f"DEBUG: Clic en canvas en ({x}, {y}) [BotonesManager]")

        # Iteramos en orden inverso
        for boton_id in reversed(self.boton_rects.keys()):
            rect = self.boton_rects.get(boton_id)
            if rect:
                x1, y1, x2, y2 = rect
                if x1 <= x <= x2 and y1 <= y <= y2:
                    print(f"¡HIT! Clic detectado en botón: {boton_id}")
                    self.handle_boton_press(boton_id)
                    return

    def handle_boton_press(self, boton_id):
        """Ejecuta la acción correspondiente al botón presionado."""
        if boton_id == 'iniciar':
            self.main_app.start_reading()  # MainApp se encargará de ocultarnos

        elif boton_id == 'cerrar':
            self.main_app.root.destroy()

        elif boton_id == 'leer':
            self.main_app.toggle_pergamino_test()
            self.is_leer_visible = False  # Cambia el estado para mostrar 'parar_leer'

        elif boton_id == 'parar_leer':
            self.main_app.toggle_pergamino_test()
            self.is_leer_visible = True  # Cambia el estado para mostrar 'leer'

        elif boton_id == 'hablar':
            self.main_app.start_speaking_only()  # MainApp se encargará de ocultarnos
            self.is_hablar_visible = False  # Cambia el estado

        elif boton_id == 'parar_hablar':
            self.main_app.stop_speaking_only()  # MainApp nos dirá cuándo reaparecer
            self.is_hablar_visible = True  # Cambia el estado

    def set_all_visible(self, is_visible):
        """Función llamada por MainApp para ocultar/mostrar todos los botones."""
        print(f"INFO: BotonesManager.set_all_visible({is_visible})")
        self.are_all_visible = is_visible

    def draw(self, base_image):
        """Dibuja los botones correctos en la imagen base."""

        self.boton_rects.clear()

        # Si 'Iniciar' o 'Hablar' están activos, no dibujamos nada
        if not self.are_all_visible:
            return

        # Definimos qué botones dibujar según el estado
        botones_a_dibujar = ['iniciar', 'cerrar']

        if self.is_leer_visible:
            botones_a_dibujar.append('leer')
        else:
            botones_a_dibujar.append('parar_leer')

        if self.is_hablar_visible:
            botones_a_dibujar.append('hablar')
        else:
            botones_a_dibujar.append('parar_hablar')

        # Dibujamos solo los botones de esa lista
        for boton_id in botones_a_dibujar:
            params = self.boton_params.get(boton_id)
            img = self.boton_renders.get(boton_id)

            if img and params:
                try:
                    pos_x = int(params['x'] - img.width / 2)
                    pos_y = int(params['y'] - img.height / 2)
                    base_image.paste(img, (pos_x, pos_y), img)
                    self.boton_rects[boton_id] = (pos_x, pos_y, pos_x + img.width, pos_y + img.height)
                except Exception:
                    print(f"Error dibujando boton {boton_id}");
                    traceback.print_exc()

    def get_params(self):
        """Recolecta los parámetros de los 6 botones para guardarlos en JSON."""
        params_botones = {}
        for boton_id, params in self.boton_params.items():
            id_upper = boton_id.upper().replace('_', '-')  # ej: BTN_PARAR-LEER_X
            params_botones[f'BTN_{id_upper}_X'] = params['x']
            params_botones[f'BTN_{id_upper}_Y'] = params['y']
            params_botones[f'BTN_{id_upper}_SCALE'] = params['scale']
        return params_botones

    # --- Métodos para el Panel de Control (UI) ---

    def _crear_sliders_para_boton(self, parent_frame, boton_id, initial_w, initial_h):
        """Función helper para no repetir código de sliders."""
        nombre_label = boton_id.replace('_', ' ').title()

        tk.Label(parent_frame, text=f"Escala {nombre_label}", bg='#2C3E50', fg='white').pack()
        scale_slider = tk.Scale(parent_frame, from_=0.1, to=2.0, resolution=0.01,
                                orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573')
        scale_slider.pack(pady=5, padx=20, fill='x')

        tk.Label(parent_frame, text=f"Pos X {nombre_label}", bg='#2C3E50', fg='white').pack()
        x_slider = tk.Scale(parent_frame, from_=0, to=initial_w, resolution=1,
                            orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573')
        x_slider.pack(pady=5, padx=20, fill='x')

        tk.Label(parent_frame, text=f"Pos Y {nombre_label}", bg='#2C3E50', fg='white').pack()
        y_slider = tk.Scale(parent_frame, from_=0, to=initial_h, resolution=1,
                            orient=tk.HORIZONTAL, bg='#34495E', fg='white', troughcolor='#566573')
        y_slider.pack(pady=(5, 15), padx=20, fill='x')

        # Guardamos referencias a los sliders
        setattr(self, f'btn_{boton_id}_scale', scale_slider)
        setattr(self, f'btn_{boton_id}_x', x_slider)
        setattr(self, f'btn_{boton_id}_y', y_slider)

    def setup_ui(self, parent_frame, initial_w, initial_h):
        """Crea los widgets de sliders para TODOS los botones."""
        self._crear_sliders_para_boton(parent_frame, 'iniciar', initial_w, initial_h)
        self._crear_sliders_para_boton(parent_frame, 'leer', initial_w, initial_h)
        self._crear_sliders_para_boton(parent_frame, 'parar_leer', initial_w, initial_h)
        self._crear_sliders_para_boton(parent_frame, 'hablar', initial_w, initial_h)
        self._crear_sliders_para_boton(parent_frame, 'parar_hablar', initial_w, initial_h)
        self._crear_sliders_para_boton(parent_frame, 'cerrar', initial_w, initial_h)

    def set_slider_initial_values(self):
        """Establece los valores iniciales de los 6x3 sliders."""
        for boton_id, params in self.boton_params.items():
            if hasattr(self, f'btn_{boton_id}_scale'):
                getattr(self, f'btn_{boton_id}_scale').set(params['scale'])
            if hasattr(self, f'btn_{boton_id}_x'):
                getattr(self, f'btn_{boton_id}_x').set(params['x'])
            if hasattr(self, f'btn_{boton_id}_y'):
                getattr(self, f'btn_{boton_id}_y').set(params['y'])

    def activate_slider_commands(self):
        """Activa los callbacks de los 6x3 sliders."""
        debounce_scale = lambda boton_id, value: self.main_app._debounce_and_run(
            f"btn_{boton_id}_scale", 150, self.update_boton_scale, boton_id, value
        )

        for boton_id in self.boton_params:
            if hasattr(self, f'btn_{boton_id}_scale'):
                getattr(self, f'btn_{boton_id}_scale').config(command=lambda v, b=boton_id: debounce_scale(b, v))
            if hasattr(self, f'btn_{boton_id}_x'):
                getattr(self, f'btn_{boton_id}_x').config(
                    command=lambda v, b=boton_id: self.update_boton_pos(b, 'x', v))
            if hasattr(self, f'btn_{boton_id}_y'):
                getattr(self, f'btn_{boton_id}_y').config(
                    command=lambda v, b=boton_id: self.update_boton_pos(b, 'y', v))

    def update_slider_ranges(self, canvas_w, canvas_h):
        """Actualiza los rangos 'to' de los sliders X/Y."""
        for boton_id, params in self.boton_params.items():
            if hasattr(self, f'btn_{boton_id}_x'):
                slider_x = getattr(self, f'btn_{boton_id}_x')
                slider_x.config(to=canvas_w)
                slider_x.set(params['x'])
            if hasattr(self, f'btn_{boton_id}_y'):
                slider_y = getattr(self, f'btn_{boton_id}_y')
                slider_y.config(to=canvas_h)
                slider_y.set(params['y'])

    # --- Callbacks para sliders (usados por activate_slider_commands) ---

    def update_boton_pos(self, boton_id, axis, value):
        if not self.main_app.ui_ready: return
        if boton_id in self.boton_params:
            try:
                self.boton_params[boton_id][axis] = int(value)
            except Exception:
                print(f"Error update_boton_pos {boton_id}");
                traceback.print_exc()

    def update_boton_scale(self, boton_id, value, force_heavy=False):
        if not self.main_app.ui_ready and not force_heavy: return

        if boton_id in self.boton_params and boton_id in self.boton_assets:
            try:
                scale = float(value)
                self.boton_params[boton_id]['scale'] = scale
                base_img = self.boton_assets[boton_id]

                if base_img:
                    w, h = base_img.size
                    new_w = max(1, int(w * scale))
                    new_h = max(1, int(h * scale))
                    self.boton_renders[boton_id] = base_img.resize((new_w, new_h), Image.Resampling.LANCZOS)
                else:
                    self.boton_renders[boton_id] = None
            except Exception:
                print(f"Error update_boton_scale {boton_id}");
                traceback.print_exc()