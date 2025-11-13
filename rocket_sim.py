import pygame
import sys
import numpy as np
import matplotlib.pyplot as plt
import time
import tkinter as tk
from tkinter import scrolledtext

WIDTH, HEIGHT = 1000, 700
FPS = 60

# Parámetros físicos por defecto (adaptables)
DEFAULT_THRUST = 3000.0        # Newtons (T)
DEFAULT_MASS0 = 100.0           # kg inicial
DEFAULT_DRY_MASS = 60.0         # kg masa seca
DEFAULT_BURN_TIME = 20.0        # s tiempo de combustión
DEFAULT_DRAG_COEFF_K = 0.1
DEFAULT_GRAVITY = 9.81

BG_FILE = "fondo.png"
ROCKET_FILE = "cohete.png"
CHAR_IDLE_1 = "personaje_quieto1.png"
CHAR_IDLE_2 = "personaje_quieto2.png"
CHAR_TALK_1 = "personaje_hablando1.png"
CHAR_TALK_2 = "personaje_hablando2.png"

class RocketSimulator:
    def __init__(self, T=DEFAULT_THRUST, m0=DEFAULT_MASS0, dry_mass=DEFAULT_DRY_MASS,
                 burn_time=DEFAULT_BURN_TIME, k=DEFAULT_DRAG_COEFF_K, g=DEFAULT_GRAVITY):
        self.set_params(T, m0, dry_mass, burn_time, k, g)
        self.reset()

    def set_params(self, T, m0, dry_mass, burn_time, k, g):
        self.T = float(T)
        self.m0 = float(m0)
        self.dry_mass = float(dry_mass)
        self.burn_time = float(burn_time)
        self.k = float(k)
        self.g = float(g)

    def reset(self):
        self.t = 0.0
        self.v = 0.0
        self.h = 0.0
        self.m = self.m0
        self.running = False
        self.ts = []
        self.vs = []
        self.ms = []
        self.hs = []

    def step(self, dt):
        self.t += dt

        # Masa variable lineal según burn_time
        if self.t < self.burn_time:
            self.m = self.m0 - (self.m0 - self.dry_mass) * (self.t / self.burn_time)
            thrust = self.T
        else:
            self.m = self.dry_mass
            thrust = 0

        drag_force = self.k * (self.v **2) * np.sign(self.v)
        a = (thrust - drag_force - self.m * self.g) / self.m

        self.v += a * dt
        self.h += self.v * dt

        # si toca piso
        if self.h < 0:
            self.h = 0
            if self.v < 0:
                self.v = 0
            

        self.ts.append(self.t)
        self.vs.append(self.v)
        self.ms.append(self.m)
        self.hs.append(self.h)


class LivePlotter:
    def __init__(self):
        plt.ion()
        self.fig, (self.ax_v, self.ax_m, self.ax_h) = plt.subplots(3, 1, figsize=(6,8))

        self.line_v, = self.ax_v.plot([], [], label='v (m/s)')
        self.line_m, = self.ax_m.plot([], [], label='m (kg)')
        self.line_h, = self.ax_h.plot([], [], label='h (m)')

        self.ax_v.set_ylabel('Velocidad (m/s)')
        self.ax_m.set_ylabel('Masa (kg)')
        self.ax_h.set_ylabel('Altura (m)')
        self.ax_h.set_xlabel('Tiempo (s)')
        self.fig.tight_layout()
        self.visible = True

    def update(self, ts, vs, ms, hs):
        if not self.visible:
            return
        try:
            self.line_v.set_data(ts, vs)
            self.line_m.set_data(ts, ms)
            self.line_h.set_data(ts, hs)

            for ax, data in [(self.ax_v, vs), (self.ax_m, ms), (self.ax_h, hs)]:
                if len(data) > 0:
                    ax.relim()
                    ax.autoscale_view()
            self.fig.canvas.draw()
            self.fig.canvas.flush_events()
        except Exception as e:
            print("Error actualización gráfico:", e)
            self.visible = False


class HelpWindow:
    def __init__(self, root, idle_frames, talk_frames, text):
        self.root = root
        self.win = tk.Toplevel(root)
        self.win.title("Ayuda - Explicación")
        self.canvas = tk.Canvas(self.win, width=300, height=300)
        self.canvas.pack(side=tk.LEFT, padx=10, pady=10)
        txt = scrolledtext.ScrolledText(self.win, width=50, height=18, wrap=tk.WORD)
        txt.insert(tk.END, text)
        txt.configure(state=tk.DISABLED)
        txt.pack(side=tk.RIGHT, padx=10, pady=10)
        self.idle_frames = [tk.PhotoImage(file=f) for f in idle_frames]
        self.talk_frames = [tk.PhotoImage(file=f) for f in talk_frames]
        self.current_frames = self.talk_frames
        self.img_id = self.canvas.create_image(150,150, image=self.current_frames[0])
        self.anim_index = 0
        self.running = True
        self.win.after(200, self.animate)

    def animate(self): #anima el personaje
        if not self.running:
            return
        self.anim_index = (self.anim_index + 1) % len(self.current_frames)
        self.canvas.itemconfig(self.img_id, image=self.current_frames[self.anim_index])
        self.win.after(350, self.animate)

    def close(self):
        self.running = False
        self.win.destroy()


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Simulación: Dinámica de Cohetes")
    clock = pygame.time.Clock()

    try:
        bg = pygame.image.load(BG_FILE).convert()
    except:
        bg = pygame.Surface((WIDTH, HEIGHT))
        bg.fill((20, 20, 60))
        print(f"No se pudo cargar {BG_FILE}, fondo sólido usado.")

    try:
        rocket_img = pygame.image.load(ROCKET_FILE).convert_alpha()
    except:
        rocket_img = pygame.Surface((60,120), pygame.SRCALPHA)
        pygame.draw.polygon(rocket_img, (255,0,0), [(30,0),(60,90),(0,90)])
        print(f"No se pudo cargar {ROCKET_FILE}, cohete sustituto usado.")

    def safe_load(fname, fallback_size=(80,80)):
        try:
            im = pygame.image.load(fname).convert_alpha()
            return im
        except Exception:
            surf = pygame.Surface(fallback_size, pygame.SRCALPHA)
            surf.fill((0,0,0,0))
            pygame.draw.ellipse(surf, (200,200,200), surf.get_rect())
            print(f"No se pudo cargar {fname}, imagen sustituta usada.")
            return surf

    char_idle_1 = safe_load(CHAR_IDLE_1)
    char_idle_2 = safe_load(CHAR_IDLE_2)
    char_talk_1 = safe_load(CHAR_TALK_1)
    char_talk_2 = safe_load(CHAR_TALK_2)

    bg = pygame.transform.scale(bg, (WIDTH, HEIGHT))
    rocket_img = pygame.transform.rotozoom(rocket_img, 0, 0.5)

    sim = RocketSimulator()
    plotter = LivePlotter()

    font = pygame.font.SysFont("Arial", 18)
    bigfont = pygame.font.SysFont("Arial", 24)
    start_button_rect = pygame.Rect(20, HEIGHT-70, 100, 40)
    help_button_rect = pygame.Rect(140, HEIGHT-70, 100, 40)
    reset_button_rect = pygame.Rect(260, HEIGHT-70, 100, 40)
    params_button_rect = pygame.Rect(380, HEIGHT-70, 140, 40)

    ground_y = HEIGHT - 150
    rocket_x = WIDTH // 2
    rocket_y = ground_y

    char_frames_idle = [char_idle_1, char_idle_2]
    char_frames_talk = [char_talk_1, char_talk_2]
    char_anim_idx = 0
    char_anim_timer = 0.0
    char_is_talking = False

    tk_root = tk.Tk()
    tk_root.withdraw()

    help_win_ref = None

    def open_help_window():
        nonlocal help_win_ref, char_is_talking
        if help_win_ref is not None:
            help_win_ref.win.lift()
            return
        help_text = (
            "Explicación:\n\n"
            "Simulación usando masa variable, empuje limitado a tiempo, gravedad y arrastre.\n"
            "Usa Start, Reset, Parámetros (P) para modificar.\n"
        )
        help_win_ref = HelpWindow(tk_root,
                                 idle_frames=[CHAR_IDLE_1, CHAR_IDLE_2],
                                 talk_frames=[CHAR_TALK_1, CHAR_TALK_2],
                                 text=help_text)
        char_is_talking = True

        def on_close():
            nonlocal help_win_ref, char_is_talking
            help_win_ref.close()
            help_win_ref = None
            char_is_talking = False

        help_win_ref.win.protocol("WM_DELETE_WINDOW", on_close)

    def open_params_window():
        def on_ok():
            try:
                T_val = float(entry_T.get())
                m0_val = float(entry_m0.get())
                dry_val = float(entry_dry.get())
                burn_val = float(entry_burn.get())
                k_val = float(entry_k.get())
                g_val = float(entry_g.get())
                sim.set_params(T_val, m0_val, dry_val, burn_val, k_val, g_val)
                print("Parámetros actualizados.")
                win.destroy()
            except Exception as e:
                print("Error al leer parámetros:", e)

        win = tk.Toplevel(tk_root)
        win.title("Parámetros de simulación")
        labels = ["Empuje T (N)", "Masa inicial m0 (kg)", "Masa seca (kg)", "Tiempo combustión (s)", "Coef arrastre k", "Gravedad g (m/s^2)"]
        defaults = [sim.T, sim.m0, sim.dry_mass, sim.burn_time, sim.k, sim.g]
        entries = []
        for i, (lab, d) in enumerate(zip(labels, defaults)):
            l = tk.Label(win, text=lab)
            l.grid(row=i, column=0, padx=6, pady=6, sticky="w")
            e = tk.Entry(win)
            e.insert(0, str(d))
            e.grid(row=i, column=1, padx=6, pady=6)
            entries.append(e)
        entry_T, entry_m0, entry_dry, entry_burn, entry_k, entry_g = entries
        btn = tk.Button(win, text="OK", command=on_ok)
        btn.grid(row=len(entries), column=0, columnspan=2, pady=8)

    def reset_simulation():
        sim.reset()
        plotter.update(sim.ts, sim.vs, sim.ms, sim.hs)

    last_plot_time = time.time()
    plot_interval = 0.25
    dt = 1.0 / FPS

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                try:
                    tk_root.quit()
                except:
                    pass
                pygame.quit()
                plt.close('all')
                sys.exit()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = event.pos
                if start_button_rect.collidepoint(mx, my):
                    sim.running = True
                elif help_button_rect.collidepoint(mx, my):
                    open_help_window()
                elif reset_button_rect.collidepoint(mx, my):
                    sim.reset()
                    rocket_y = ground_y
                    plotter.update(sim.ts, sim.vs, sim.ms, sim.hs)
                elif params_button_rect.collidepoint(mx, my):
                    open_params_window()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p:
                    open_params_window()
                if event.key == pygame.K_SPACE:
                    sim.running = not sim.running

        if sim.running:
            sim.step(dt)
            scale = 2.0
            rocket_y = ground_y - sim.h * scale
            if rocket_y < -200:
                rocket_y = -200

        char_anim_timer += dt
        if char_anim_timer > 0.35:
            char_anim_idx = (char_anim_idx + 1) % 2
            char_anim_timer = 0.0

        screen.blit(bg, (0,0))
        r_rect = rocket_img.get_rect(center=(rocket_x, int(rocket_y)))
        screen.blit(rocket_img, r_rect)
        pygame.draw.rect(screen, (80,40,0), (0, ground_y+60, WIDTH, HEIGHT-ground_y-60))

        hud_x = 20
        hud_y = 20
        lines = [
            f"Tiempo: {sim.t:.1f} s",
            f"Velocidad: {sim.v:.2f} m/s",
            f"Altura: {sim.h:.2f} m",
            f"Masa: {sim.m:.2f} kg",
            f"Empuje (T): {sim.T:.1f} N",
            f"T combustión: {sim.burn_time:.1f} s",
            f"Coef arrastre (k): {sim.k:.3f}",
            f"Gravedad (g): {sim.g:.2f} m/s²"
        ]
        for i, line in enumerate(lines):
            txt = font.render(line, True, (255,255,255))
            screen.blit(txt, (hud_x, hud_y + 22*i))

        char_img = char_frames_talk[char_anim_idx] if char_is_talking else char_frames_idle[char_anim_idx]
        screen.blit(char_img, (20, HEIGHT-200))

        pygame.draw.rect(screen, (50,150,50), start_button_rect)
        screen.blit(bigfont.render("Start", True, (255,255,255)), (start_button_rect.x+10, start_button_rect.y+8))
        pygame.draw.rect(screen, (50,50,150), help_button_rect)
        screen.blit(bigfont.render("Ayuda", True, (255,255,255)), (help_button_rect.x+10, help_button_rect.y+8))
        pygame.draw.rect(screen, (150,50,50), reset_button_rect)
        screen.blit(bigfont.render("Reset", True, (255,255,255)), (reset_button_rect.x+10, reset_button_rect.y+8))
        pygame.draw.rect(screen, (120,120,20), params_button_rect)
        screen.blit(font.render("Parámetros (P)", True, (255,255,255)), (params_button_rect.x+8, params_button_rect.y+10))

        pygame.display.flip()
        clock.tick(FPS)

        if time.time() - last_plot_time > plot_interval:
            plotter.update(sim.ts, sim.vs, sim.ms, sim.hs)
            last_plot_time = time.time()

        try:
            tk_root.update()
        except tk.TclError:
            pass


if __name__ == "__main__":
    main()
