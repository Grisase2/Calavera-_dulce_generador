# --- Archivo: D:\Calavera dulce generador\modulos\vela.py ---
# Módulo para animar una vela intercambiando dos imágenes.
# Se puede ejecutar directamente para probar 4 velas.
# CORREGIDO: Añadido threading.Lock para evitar "race condition" en scale.

import tkinter as tk
from PIL import Image, ImageTk
import os
import sys
import threading
import time
import traceback
import math
import json

# --- Configuración de rutas ---
try:
    # Intenta determinar la ruta base desde el script
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ASSETS_DIR = os.path.join(BASE_DIR, 'assets')
    VELAS_DIR = os.path.join(ASSETS_DIR, 'Velas')
except Exception:
    print("WARN Vela: No se pudo determinar la ruta de assets, usando rutas absolutas.")
    VELAS_DIR = r'D:\Calavera dulce generador\assets\Velas'


# ===================================================================
# --- CLASE DE LA VELA (Para importar en main.py) ---
# ===================================================================
class Vela:
    def __init__(self, canvas, draw_callback, global_scale_factor, base_offset_x, base_offset_y, asset_names,
                 all_params, instance_id="VELA"):
        print(f"DEBUG Vela ({instance_id}): __init__")
        self.canvas = canvas
        self.draw_callback = draw_callback
        self.main_app_scale = global_scale_factor
        self.base_offset_x = base_offset_x
        self.base_offset_y = base_offset_y
        self.asset_names = asset_names
        self.instance_id = instance_id
        self.assets_pil = []
        self.current_asset_pil = None
        self.animation_thread = None
        self.is_animating = False
        self.main_app = None

        # 🟢 CORRECCIÓN 1: Crear el candado
        self.assets_lock = threading.Lock()

        # --- Cargar Parámetros ---
        default_x = 0
        if "1" in self.instance_id:
            default_x = -400
        elif "2" in self.instance_id:
            default_x = 400
        elif "3" in self.instance_id:
            default_x = -200
        elif "4" in self.instance_id:
            default_x = 200

        self.OFFSET_X = all_params.get(f'{self.instance_id}_OFFSET_X', default_x)
        self.OFFSET_Y = all_params.get(f'{self.instance_id}_OFFSET_Y', 250)
        self.VELA_SCALE = all_params.get(f'{self.instance_id}_SCALE', 0.8)
        self.ANIMATION_SPEED_MS = all_params.get(f'{self.instance_id}_SPEED_MS', 250)
        self.current_frame_index = 0

        print(f"DEBUG Vela ({instance_id}): Cargando recursos...")
        self._load_scaled_assets()
        print(f"DEBUG Vela ({instance_id}): Fin __init__")

    def _load_scaled_assets(self):
        """Carga y escala las imágenes de la animación."""
        print(f"DEBUG Vela ({self.instance_id}): _load_scaled_assets (EscalaMod: {self.VELA_SCALE})")

        # Cargar en una lista local temporal para no afectar al hilo de animación
        local_assets_pil = []

        final_scale = self.main_app_scale * self.VELA_SCALE

        for asset_name in self.asset_names:
            path = os.path.join(VELAS_DIR, asset_name)
            if not os.path.isfile(path):
                print(f"ERROR Vela: No se encontró el asset '{path}'")
                continue
            try:
                img_pil = Image.open(path).convert("RGBA")
                original_width, original_height = img_pil.size
                new_width = max(1, int(original_width * final_scale))
                new_height = max(1, int(original_height * final_scale))
                resized_img = img_pil.resize((new_width, new_height), Image.LANCZOS)
                local_assets_pil.append(resized_img)
            except Exception as e:
                print(f"ERROR Vela: No se pudo cargar o escalar '{path}': {e}")
                traceback.print_exc()

        # 🟢 CORRECCIÓN 2: Proteger la "escritura" (reemplazo) de la lista.
        with self.assets_lock:
            self.assets_pil = local_assets_pil  # Reemplaza la lista vieja por la nueva

            current_num_frames = len(self.assets_pil)
            if current_num_frames == 0:
                self.current_asset_pil = None
                self.current_frame_index = 0
            else:
                # Asegurar que el índice sea válido
                if self.current_frame_index >= current_num_frames:
                    self.current_frame_index = 0
                self.current_asset_pil = self.assets_pil[self.current_frame_index]

    def draw(self, base_image):
        """Dibuja la imagen de la vela actual en la imagen base."""
        if not self.current_asset_pil:
            return

        try:
            pos_x = self.base_offset_x + self.OFFSET_X
            pos_y = self.base_offset_y + self.OFFSET_Y
            paste_x = pos_x - self.current_asset_pil.width // 2
            paste_y = pos_y - self.current_asset_pil.height // 2
            base_image.paste(self.current_asset_pil, (paste_x, paste_y), self.current_asset_pil)
        except Exception:
            pass  # Ignorar errores momentáneos de concurrencia

    # --- Métodos de Control ---

    def start_animation(self):
        """Inicia el hilo de animación."""
        if self.is_animating:
            return
        with self.assets_lock:
            if not self.assets_pil or len(self.assets_pil) < 2:
                print(f"WARN Vela ({self.instance_id}): No hay suficientes assets para animar.")
                return

        print(f"DEBUG Vela ({self.instance_id}): start_animation()")
        self.is_animating = True
        self.animation_thread = threading.Thread(target=self._animation_loop, daemon=True)
        self.animation_thread.start()

    def _animation_loop(self):
        """Bucle del hilo que cambia la imagen."""
        sleep_time_sec = self.ANIMATION_SPEED_MS / 1000.0

        while self.is_animating:
            try:
                asset_to_set = None

                # 🟢 CORRECCIÓN 3: Proteger la "lectura" de la lista
                with self.assets_lock:
                    num_frames = len(self.assets_pil)
                    if num_frames >= 2:
                        new_index = (self.current_frame_index + 1) % num_frames
                        asset_to_set = self.assets_pil[new_index]
                        self.current_frame_index = new_index

                if asset_to_set:
                    self.current_asset_pil = asset_to_set

                time.sleep(sleep_time_sec)

            except Exception as e:
                print(f"Error en _animation_loop de Vela: {e}")
                traceback.print_exc()
                self.is_animating = False
                break
        print(f"DEBUG Vela ({self.instance_id}): Hilo de animación detenido.")

    def stop_animation(self):
        """Detiene el hilo de animación."""
        print(f"DEBUG Vela ({self.instance_id}): stop_animation()")
        self.is_animating = False

        # 🟢 CORRECCIÓN 4: Proteger el reseteo al frame 0
        with self.assets_lock:
            if self.assets_pil:
                self.current_frame_index = 0
                self.current_asset_pil = self.assets_pil[0]

    # --- Métodos para Sliders ---

    def update_position(self, new_offset_x, new_offset_y):
        self.OFFSET_X = new_offset_x
        self.OFFSET_Y = new_offset_y

    def update_scale(self, new_scale_mod):
        self.VELA_SCALE = new_scale_mod
        self._load_scaled_assets()

    def update_on_general_scale_change(self, new_main_app_scale):
        self.main_app_scale = new_main_app_scale
        self._load_scaled_assets()

    def get_params(self):
        """Devuelve los parámetros actuales para guardar."""
        return {
            f'{self.instance_id}_OFFSET_X': self.OFFSET_X,
            f'{self.instance_id}_OFFSET_Y': self.OFFSET_Y,
            f'{self.instance_id}_SCALE': self.VELA_SCALE,
            f'{self.instance_id}_SPEED_MS': self.ANIMATION_SPEED_MS,
        }


# ===================================================================
# --- "MAIN INTERNO" PARA PRUEBAS (4 VELAS) ---
#
# Ejecuta este archivo directamente para probar:
# python modulos/vela.py
# ===================================================================
if __name__ == "__main__":

    print("--- MODO DE PRUEBA DE VELA (4 VELAS) ---")
    print("Ejecutando 'main interno' para visualizar y ajustar...")

    # --- 1. Configuración del Entorno de Prueba ---
    CANVAS_WIDTH = 1440
    CANVAS_HEIGHT = 1080
    BASE_OFFSET_X = CANVAS_WIDTH // 2
    BASE_OFFSET_Y = CANVAS_HEIGHT // 2
    GLOBAL_SCALE = 1.0
    initial_params = {}

    # --- 2. Creación de la App de Prueba ---
    print("INFO: Creando ventana de prueba...")
    root = tk.Tk()
    root.title("Previo y Ajuste de 4 Velas (vela.py)")

    # --- 3. Canvas y Panel con Scrollbar ---
    panel_width = 400
    main_frame = tk.Frame(root)
    main_frame.pack(fill=tk.BOTH, expand=True)

    canvas = tk.Canvas(main_frame, width=CANVAS_WIDTH, height=CANVAS_HEIGHT, bg='black')
    canvas.pack(side=tk.LEFT, fill="both", expand=True)
    canvas_img_tk = None
    image_on_canvas = canvas.create_image(0, 0, anchor="nw")

    scroll_canvas = tk.Canvas(main_frame, width=panel_width, bg='#2C3E50', highlightthickness=0)
    scrollbar = tk.Scrollbar(main_frame, orient="vertical", command=scroll_canvas.yview)
    scroll_canvas.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    scroll_canvas.pack(side=tk.LEFT, fill=tk.Y)

    panel = tk.Frame(scroll_canvas, bg='#2C3E50')
    panel_window = scroll_canvas.create_window((0, 0), window=panel, anchor="nw")


    def configure_scroll_region(event):
        scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all"))


    def configure_panel_width(event):
        scroll_canvas.itemconfig(panel_window, width=event.width)


    panel.bind("<Configure>", configure_scroll_region)
    scroll_canvas.bind("<Configure>", configure_panel_width)


    def _on_mousewheel(event):
        delta = 0
        if event.num == 4:
            delta = -1
        elif event.num == 5:
            delta = 1
        elif event.delta:
            delta = -1 * (event.delta // 120)
        scroll_canvas.yview_scroll(delta, "units")


    root.bind_all("<MouseWheel>", _on_mousewheel)
    root.bind_all("<Button-4>", _on_mousewheel)
    root.bind_all("<Button-5>", _on_mousewheel)

    # --- 4. Crear 4 Instancias de Vela ---
    print("INFO: Creando 4 instancias de Vela...")
    vela_assets = ['vela_uno.png', 'vela_dos.png']

    vela_1 = Vela(canvas, lambda: None, GLOBAL_SCALE, BASE_OFFSET_X, BASE_OFFSET_Y, vela_assets, initial_params,
                  "VELA_1")
    vela_1.start_animation()
    vela_2 = Vela(canvas, lambda: None, GLOBAL_SCALE, BASE_OFFSET_X, BASE_OFFSET_Y, vela_assets, initial_params,
                  "VELA_2")
    vela_2.start_animation()
    vela_3 = Vela(canvas, lambda: None, GLOBAL_SCALE, BASE_OFFSET_X, BASE_OFFSET_Y, vela_assets, initial_params,
                  "VELA_3")
    vela_3.start_animation()
    vela_4 = Vela(canvas, lambda: None, GLOBAL_SCALE, BASE_OFFSET_X, BASE_OFFSET_Y, vela_assets, initial_params,
                  "VELA_4")
    vela_4.start_animation()


    # --- 5. Callbacks para Sliders ---
    def update_v1_x(val):
        vela_1.update_position(int(val), vela_1.OFFSET_Y)


    def update_v1_y(val):
        vela_1.update_position(vela_1.OFFSET_X, int(val))


    def update_v1_scale(val):
        vela_1.update_scale(float(val))


    def update_v2_x(val):
        vela_2.update_position(int(val), vela_2.OFFSET_Y)


    def update_v2_y(val):
        vela_2.update_position(vela_2.OFFSET_X, int(val))


    def update_v2_scale(val):
        vela_2.update_scale(float(val))


    def update_v3_x(val):
        vela_3.update_position(int(val), vela_3.OFFSET_Y)


    def update_v3_y(val):
        vela_3.update_position(vela_3.OFFSET_X, int(val))


    def update_v3_scale(val):
        vela_3.update_scale(float(val))


    def update_v4_x(val):
        vela_4.update_position(int(val), vela_4.OFFSET_Y)


    def update_v4_y(val):
        vela_4.update_position(vela_4.OFFSET_X, int(val))


    def update_v4_scale(val):
        vela_4.update_scale(float(val))


    # --- 6. Crear Sliders ---
    print("INFO: Creando sliders...")
    slider_length = panel_width - 40

    # --- Sliders Vela 1 ---
    tk.Label(panel, text="--- Vela 1 ---", bg='#2C3E50', fg='lightblue', font=('Arial', 14)).pack(pady=(15, 5),
                                                                                                  fill="x", padx=10)
    tk.Label(panel, text="Offset X", bg='#2C3E50', fg='white').pack()
    s_v1_x = tk.Scale(panel, from_=-CANVAS_WIDTH // 2, to=CANVAS_WIDTH // 2, orient="horizontal", command=update_v1_x,
                      bg='#34495E', fg='white', troughcolor='#566573', length=slider_length)
    s_v1_x.set(vela_1.OFFSET_X)
    s_v1_x.pack(fill="x", padx=10)
    tk.Label(panel, text="Offset Y", bg='#2C3E50', fg='white').pack()
    s_v1_y = tk.Scale(panel, from_=-CANVAS_HEIGHT // 2, to=CANVAS_HEIGHT // 2, orient="horizontal", command=update_v1_y,
                      bg='#34495E', fg='white', troughcolor='#566573', length=slider_length)
    s_v1_y.set(vela_1.OFFSET_Y)
    s_v1_y.pack(fill="x", padx=10)
    tk.Label(panel, text="Escala", bg='#2C3E50', fg='white').pack()
    s_v1_s = tk.Scale(panel, from_=0.1, to=3.0, resolution=0.05, orient="horizontal", command=update_v1_scale,
                      bg='#34495E', fg='white', troughcolor='#566573', length=slider_length)
    s_v1_s.set(vela_1.VELA_SCALE)
    s_v1_s.pack(fill="x", padx=10)

    # --- Sliders Vela 2 ---
    tk.Label(panel, text="--- Vela 2 ---", bg='#2C3E50', fg='lightblue', font=('Arial', 14)).pack(pady=(15, 5),
                                                                                                  fill="x", padx=10)
    tk.Label(panel, text="Offset X", bg='#2C3E50', fg='white').pack()
    s_v2_x = tk.Scale(panel, from_=-CANVAS_WIDTH // 2, to=CANVAS_WIDTH // 2, orient="horizontal", command=update_v2_x,
                      bg='#34495E', fg='white', troughcolor='#566573', length=slider_length)
    s_v2_x.set(vela_2.OFFSET_X)
    s_v2_x.pack(fill="x", padx=10)
    tk.Label(panel, text="Offset Y", bg='#2C3E50', fg='white').pack()
    s_v2_y = tk.Scale(panel, from_=-CANVAS_HEIGHT // 2, to=CANVAS_HEIGHT // 2, orient="horizontal", command=update_v2_y,
                      bg='#34495E', fg='white', troughcolor='#566573', length=slider_length)
    s_v2_y.set(vela_2.OFFSET_Y)
    s_v2_y.pack(fill="x", padx=10)
    tk.Label(panel, text="Escala", bg='#2C3E50', fg='white').pack()
    s_v2_s = tk.Scale(panel, from_=0.1, to=3.0, resolution=0.05, orient="horizontal", command=update_v2_scale,
                      bg='#34495E', fg='white', troughcolor='#566573', length=slider_length)
    s_v2_s.set(vela_2.VELA_SCALE)
    s_v2_s.pack(fill="x", padx=10)

    # --- Sliders Vela 3 ---
    tk.Label(panel, text="--- Vela 3 ---", bg='#2C3E50', fg='lightblue', font=('Arial', 14)).pack(pady=(15, 5),
                                                                                                  fill="x", padx=10)
    tk.Label(panel, text="Offset X", bg='#2C3E50', fg='white').pack()
    s_v3_x = tk.Scale(panel, from_=-CANVAS_WIDTH // 2, to=CANVAS_WIDTH // 2, orient="horizontal", command=update_v3_x,
                      bg='#34495E', fg='white', troughcolor='#566573', length=slider_length)
    s_v3_x.set(vela_3.OFFSET_X)
    s_v3_x.pack(fill="x", padx=10)
    tk.Label(panel, text="Offset Y", bg='#2C3E50', fg='white').pack()
    s_v3_y = tk.Scale(panel, from_=-CANVAS_HEIGHT // 2, to=CANVAS_HEIGHT // 2, orient="horizontal", command=update_v3_y,
                      bg='#34495E', fg='white', troughcolor='#566573', length=slider_length)
    s_v3_y.set(vela_3.OFFSET_Y)
    s_v3_y.pack(fill="x", padx=10)
    tk.Label(panel, text="Escala", bg='#2C3E50', fg='white').pack()
    s_v3_s = tk.Scale(panel, from_=0.1, to=3.0, resolution=0.05, orient="horizontal", command=update_v3_scale,
                      bg='#34495E', fg='white', troughcolor='#566573', length=slider_length)
    s_v3_s.set(vela_3.VELA_SCALE)
    s_v3_s.pack(fill="x", padx=10)

    # --- Sliders Vela 4 ---
    tk.Label(panel, text="--- Vela 4 ---", bg='#2C3E50', fg='lightblue', font=('Arial', 14)).pack(pady=(15, 5),
                                                                                                  fill="x", padx=10)
    tk.Label(panel, text="Offset X", bg='#2C3E50', fg='white').pack()
    s_v4_x = tk.Scale(panel, from_=-CANVAS_WIDTH // 2, to=CANVAS_WIDTH // 2, orient="horizontal", command=update_v4_x,
                      bg='#34495E', fg='white', troughcolor='#566573', length=slider_length)
    s_v4_x.set(vela_4.OFFSET_X)
    s_v4_x.pack(fill="x", padx=10)
    tk.Label(panel, text="Offset Y", bg='#2C3E50', fg='white').pack()
    s_v4_y = tk.Scale(panel, from_=-CANVAS_HEIGHT // 2, to=CANVAS_HEIGHT // 2, orient="horizontal", command=update_v4_y,
                      bg='#34495E', fg='white', troughcolor='#566573', length=slider_length)
    s_v4_y.set(vela_4.OFFSET_Y)
    s_v4_y.pack(fill="x", padx=10)
    tk.Label(panel, text="Escala", bg='#2C3E50', fg='white').pack()
    s_v4_s = tk.Scale(panel, from_=0.1, to=3.0, resolution=0.05, orient="horizontal", command=update_v4_scale,
                      bg='#34495E', fg='white', troughcolor='#566573', length=slider_length)
    s_v4_s.set(vela_4.VELA_SCALE)
    s_v4_s.pack(fill="x", padx=10)


    # --- 7. Botón para Imprimir Parámetros ---
    def print_params():
        params = {
            **vela_1.get_params(),
            **vela_2.get_params(),
            **vela_3.get_params(),
            **vela_4.get_params()
        }
        print("\n" + "=" * 40)
        print("¡LISTO! Copia estas líneas en tu archivo")
        print("   'calavera_params.json'   ")
        print("=" * 40)
        print(json.dumps(params, indent=4))
        print("=" * 40 + "\n")


    tk.Button(panel, text="💾 Imprimir Parámetros (en consola)", command=print_params, bg='#1ABC9C', fg='white',
              font=('Arial', 12, 'bold')).pack(pady=30, fill="x", padx=10)


    # --- 8. Bucle de Dibujo de Prueba ---
    def draw_loop_test():
        global canvas_img_tk
        try:
            if not root.winfo_exists(): return
            base_image = Image.new('RGBA', (CANVAS_WIDTH, CANVAS_HEIGHT), (0, 0, 0, 255))

            vela_1.draw(base_image)
            vela_2.draw(base_image)
            vela_3.draw(base_image)
            vela_4.draw(base_image)

            canvas_img_tk = ImageTk.PhotoImage(base_image)
            canvas.itemconfig(image_on_canvas, image=canvas_img_tk)
            root.after(33, draw_loop_test)
        except Exception as e:
            print(f"ERROR en draw_loop_test: {e}")
            traceback.print_exc()
            root.destroy()


    # --- 9. Iniciar la aplicación de prueba ---
    print("INFO: Iniciando bucle de prueba...")
    root.after(100, draw_loop_test)
    root.mainloop()

    print("INFO: Aplicación de prueba cerrada.")