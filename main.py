import pygame as pg
import sys
from settings import *
from map import *
from player import *
from raycasting import *
from object_renderer import *
from sprite_object import *
from object_handler import *
from weapon import *
from sound import *
from pathfinding import *

# --- States ---
STATE_INTRO = "intro"
STATE_MENU = "menu"
STATE_RULES = "rules"
STATE_GAME = "game"

class Game:
    def __init__(self):
        pg.init()
        pg.mouse.set_visible(True)
        self.WIDTH, self.HEIGHT = RES
        self.screen = pg.display.set_mode(RES)   #Set screen resolution
        pg.display.set_caption("DOOM Style Game")
        pg.event.set_grab(False)
        self.clock = pg.time.Clock()
        self.delta_time = 1
        self.global_trigger = False
        self.global_event = pg.USEREVENT + 0
        pg.time.set_timer(self.global_event, 40)

        # ---------- MENU/INTRO/RULES ASSETS ----------
        # Put your images at: resources/textures/...
        self.intro_img = pg.image.load("resources/textures/intro.png").convert()
        self.menu_bg = pg.image.load("resources/textures/menu.png").convert()
        self.rules_img = pg.image.load("resources/textures/rules_screen.png").convert()

        # Button images (convert_alpha for transparency)
        self.play_img_raw = pg.image.load("resources/textures/PLAY.png").convert_alpha()
        self.rules_img_btn = pg.image.load("resources/textures/RULES.png").convert_alpha()
        self.exit_img_raw = pg.image.load("resources/textures/EXIT.png").convert_alpha()

        # Resize button images and store
        self.BUTTON_WIDTH, self.BUTTON_HEIGHT = 250, 80
        self.play_img = pg.transform.smoothscale(self.play_img_raw, (self.BUTTON_WIDTH, self.BUTTON_HEIGHT))
        self.rules_btn = pg.transform.smoothscale(self.rules_img_btn, (self.BUTTON_WIDTH, self.BUTTON_HEIGHT))
        self.exit_img = pg.transform.smoothscale(self.exit_img_raw, (self.BUTTON_WIDTH, self.BUTTON_HEIGHT))

        # Fonts
        self.font_intro = pg.font.SysFont("arial", 36, bold=True)
        self.font = pg.font.SysFont("arial", 24, bold=True)  # <-- for minimap, score, HP

        # Initial state
        self.state = STATE_INTRO

        self.new_game()

    def new_game(self):
        self.map = Map(self)
        self.player = Player(self)
        self.object_renderer = ObjectRenderer(self)
        self.raycasting = RayCasting(self)
        self.object_handler = ObjectHandler(self)
        self.weapon = Weapon(self)
        self.sound = Sound(self)
        self.pathfinding = PathFinding(self)
        pg.mixer.music.play(-1)

    # ---------- Screens ----------
    def draw_button(self, img, center_x, y):
        """Draw a button centered horizontally at y; return its rect."""
        rect = img.get_rect(center=(center_x, y))
        self.screen.blit(img, rect)
        return rect

    def intro_screen(self):
        clock = pg.time.Clock()
        show_text = True
        blink_timer = 0

        while True:
            self.screen.blit(pg.transform.scale(self.intro_img, (self.WIDTH, self.HEIGHT)), (0, 0))

            # Blinking every 500ms
            blink_timer += clock.get_time()
            if blink_timer >= 500:
                show_text = not show_text
                blink_timer = 0

            if show_text:
                text_surface = self.font_intro.render("Press any key to continue...", True, (255, 255, 255))
                text_rect = text_surface.get_rect(center=(self.WIDTH // 2, self.HEIGHT - 50))
                self.screen.blit(text_surface, text_rect)

            pg.display.flip()

            for event in pg.event.get():
                if event.type == pg.QUIT:
                    pg.quit();
                    sys.exit()
                if event.type in (pg.KEYDOWN, pg.MOUSEBUTTONDOWN):
                    return STATE_MENU

            clock.tick(60)

    def menu_screen(self):
        clock = pg.time.Clock()
        while True:
            self.screen.blit(pg.transform.scale(self.menu_bg, (self.WIDTH, self.HEIGHT)), (0, 0))
            cx = self.WIDTH // 2
            start_y = self.HEIGHT // 2 - 120

            mouse_pos = pg.mouse.get_pos()

            # Hover scale factor
            def button_hover(img, y, hover=False):
                if hover:
                    img = pg.transform.smoothscale(img, (self.BUTTON_WIDTH + 20, self.BUTTON_HEIGHT + 10))
                else:
                    img = pg.transform.smoothscale(img, (self.BUTTON_WIDTH, self.BUTTON_HEIGHT))
                rect = img.get_rect(center=(cx, y))
                self.screen.blit(img, rect)
                return rect

            play_rect = button_hover(self.play_img_raw, start_y,
                                     play_rect.collidepoint(mouse_pos) if 'play_rect' in locals() else False)
            rules_rect = button_hover(self.rules_img_btn, start_y + 120,
                                      rules_rect.collidepoint(mouse_pos) if 'rules_rect' in locals() else False)
            exit_rect = button_hover(self.exit_img_raw, start_y + 240,
                                     exit_rect.collidepoint(mouse_pos) if 'exit_rect' in locals() else False)

            pg.display.flip()

            for event in pg.event.get():
                if event.type == pg.QUIT:
                    pg.quit();
                    sys.exit()
                if event.type == pg.MOUSEBUTTONDOWN:
                    if play_rect.collidepoint(event.pos):
                        return STATE_GAME
                    if rules_rect.collidepoint(event.pos):
                        return STATE_RULES
                    if exit_rect.collidepoint(event.pos):
                        pg.quit();
                        sys.exit()

            clock.tick(60)

    def rules_screen(self):
        self.screen.blit(pg.transform.scale(self.rules_img, (self.WIDTH, self.HEIGHT)), (0, 0))
        pg.display.flip()
        while True:
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    pg.quit();
                    sys.exit()
                if event.type in (pg.KEYDOWN, pg.MOUSEBUTTONDOWN):
                    return STATE_MENU

    def draw_minimap(self):
        # ---- Tunables ----
        MAP_RADIUS = 110  # radar radius in pixels
        TILE_TO_MINI = 8  # pixels per map tile in the minimap
        DIAM = MAP_RADIUS * 2
        CENTER = (MAP_RADIUS, MAP_RADIUS)

        # Transparent surface for the radar
        radar = pg.Surface((DIAM, DIAM), pg.SRCALPHA)

        # Background circle (semi-transparent) and border
        pg.draw.circle(radar, (0, 0, 0, 140), CENTER, MAP_RADIUS)  # soft dark fill
        pg.draw.circle(radar, (0, 255, 0, 220), CENTER, MAP_RADIUS, 2)  # neon border

        # --- Player centered on radar ---
        px, py = CENTER
        player_angle = self.player.angle

        # --- FOV cone (use your global FOV from settings) ---
        fov = FOV
        cone_len = MAP_RADIUS - 12
        lx = px + cone_len * math.cos(player_angle - fov / 2)
        ly = py + cone_len * math.sin(player_angle - fov / 2)
        rx = px + cone_len * math.cos(player_angle + fov / 2)
        ry = py + cone_len * math.sin(player_angle + fov / 2)
        pg.draw.polygon(
            radar,
            (0, 255, 0, 60),  # translucent green
            [(px, py), (int(lx), int(ly)), (int(rx), int(ry))]
        )

        # --- Draw walls ---
        for (mx, my) in self.map.world_map:
            wx = mx * TILE_TO_MINI - self.player.x * TILE_TO_MINI + MAP_RADIUS
            wy = my * TILE_TO_MINI - self.player.y * TILE_TO_MINI + MAP_RADIUS

            cx = wx + TILE_TO_MINI * 0.5
            cy = wy + TILE_TO_MINI * 0.5
            if (cx - MAP_RADIUS) ** 2 + (cy - MAP_RADIUS) ** 2 > (MAP_RADIUS - 2) ** 2:
                continue

            pg.draw.rect(
                radar, (0, 255, 0, 220),
                pg.Rect(wx, wy, TILE_TO_MINI, TILE_TO_MINI),
                1
            )

        # --- Enemy markers (red dots) ---
        for npc in self.object_handler.npc_list:
            if npc.alive:
                ex = npc.x * TILE_TO_MINI - self.player.x * TILE_TO_MINI + MAP_RADIUS
                ey = npc.y * TILE_TO_MINI - self.player.y * TILE_TO_MINI + MAP_RADIUS

                # Only draw if inside radar circle
                if (ex - MAP_RADIUS) ** 2 + (ey - MAP_RADIUS) ** 2 <= (MAP_RADIUS - 2) ** 2:
                    pg.draw.circle(radar, (255, 0, 0), (int(ex), int(ey)), 4)

        # --- Player marker ---
        pg.draw.circle(radar, (255, 255, 0), (px, py), 4)  # yellow dot
        head_len = 10
        hx = px + head_len * math.cos(player_angle)
        hy = py + head_len * math.sin(player_angle)
        pg.draw.line(radar, (255, 255, 0), (px, py), (int(hx), int(hy)), 2)

        # --- HUD inside radar ---
        score_text = self.font.render(f"Score: {self.player.score}", True, (255, 255, 0))
        radar.blit(score_text, (10, 8))

        hp = max(0, min(self.player.health, PLAYER_MAX_HEALTH))
        pct = hp / float(PLAYER_MAX_HEALTH)

        bar_w = DIAM - 40
        bar_h = 14
        bar_x = (DIAM - bar_w) // 2
        bar_y = DIAM - bar_h - 12

        if pct > 0.6:
            bar_color = (0, 220, 0)
        elif pct > 0.3:
            bar_color = (255, 210, 0)
        else:
            bar_color = (255, 40, 40)

        pg.draw.rect(radar, (50, 50, 50, 220), (bar_x, bar_y, bar_w, bar_h), border_radius=6)
        pg.draw.rect(radar, bar_color, (bar_x, bar_y, int(bar_w * pct), bar_h), border_radius=6)
        hp_text = self.font.render(f"HP: {hp}", True, (255, 255, 255))
        radar.blit(hp_text, (bar_x + 6, bar_y - 22))

        # --- Blit radar in bottom-right corner ---
        dest_x = self.WIDTH - DIAM - 20
        dest_y = self.HEIGHT - DIAM - 20
        self.screen.blit(radar, (dest_x, dest_y))

    def update(self):
        self.player.update()
        self.raycasting.update()
        self.object_handler.update()
        self.weapon.update()
        # pg.display.flip()
        self.delta_time = self.clock.tick(FPS)
        # pg.display.set_caption(f'{self.clock.get_fps() :.1f}')

    def draw(self):
        # self.screen.fill('black')
        self.object_renderer.draw()
        self.weapon.draw()
        self.draw_minimap()
        # self.map.draw()
        # self.player.draw()

    def check_events(self):
        self.global_trigger = False
        for event in pg.event.get():
            if event.type == pg.QUIT :
                pg.quit()
                sys.exit()
            elif event.type == self.global_event:
                self.global_trigger = True
            self.player.single_fire_event(event)

    def play_game(self):
        pg.mouse.set_visible(False)
        pg.event.set_grab(True)

        while True:
            self.check_events()  # <-- sets global_trigger correctly

            # handle ESC here (since check_events consumes events):
            keys = pg.key.get_pressed()
            if keys[pg.K_ESCAPE]:
                pg.mouse.set_visible(True)
                pg.event.set_grab(False)
                return STATE_MENU

            self.update()
            self.draw()
            pg.display.flip()

    def run(self):
        # simple state machine
        while True:
            if self.state == STATE_INTRO:
                self.state = self.intro_screen()
            elif self.state == STATE_MENU:
                # show menu with free cursor
                pg.mouse.set_visible(True)
                pg.event.set_grab(False)
                self.state = self.menu_screen()
            elif self.state == STATE_RULES:
                self.state = self.rules_screen()
            elif self.state == STATE_GAME:
                # 🔑 reset the world before starting the game again
                self.new_game()
                self.state = self.play_game()  # <-- capture returned state


if __name__ == '__main__':
    game = Game()
    game.run()
