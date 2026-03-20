import pygame
import math
import random
from enum import Enum

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
TILE_SIZE = 32
MAP_WIDTH = 40
MAP_HEIGHT = 15
FPS = 60

GRAVITY = 0.6
PLAYER_SPEED = 5
JUMP_FORCE = -13
MAX_FALL_SPEED = 15

LEVEL_TIME = 60

COLORS = {
    'sky_top': (25, 25, 112),
    'sky_bottom': (135, 206, 235),
    'brick': (139, 69, 19),
    'brick_dark': (101, 67, 33),
    'brick_light': (160, 82, 45),
    'spike': (192, 192, 192),
    'player_body': (65, 105, 225),
    'player_head': (255, 218, 185),
    'player_hat': (50, 50, 50),
    'key': (255, 215, 0),
    'key_glow': (255, 255, 150),
    'portal_inactive': (128, 128, 128),
    'portal_active': (138, 43, 226),
    'portal_glow': (186, 85, 211),
    'white': (255, 255, 255),
    'black': (0, 0, 0),
    'red': (255, 50, 50),
    'green': (50, 255, 50),
    'gold': (255, 215, 0),
    'dust': (200, 200, 200),
    'fade': (0, 0, 0),
    'ui_bg': (30, 30, 60),
    'ui_border': (100, 100, 150),
    'title_shadow': (20, 20, 50),
    'button_normal': (70, 70, 120),
    'button_hover': (90, 90, 150),
    'star': (255, 255, 200),
}

class GameState(Enum):
    TITLE = 1
    PLAYING = 2
    LEVEL_COMPLETE = 3
    GAME_OVER = 4
    WIN = 5

class Particle:
    def __init__(self, x, y, vx, vy, color, lifetime):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.size = random.randint(2, 5)
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.1
        self.lifetime -= 1
        return self.lifetime > 0
    
    def draw(self, screen, camera_x, camera_y):
        size = int(self.size * (self.lifetime / self.max_lifetime))
        if size > 0:
            pygame.draw.circle(screen, self.color, 
                             (int(self.x - camera_x), int(self.y - camera_y)), size)

class Player:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = 24
        self.height = 40
        self.vx = 0
        self.vy = 0
        self.on_ground = False
        self.facing_right = True
        self.particles = []
    
    def update(self, tilemap, keys_collected, total_keys):
        self.vx = 0
        
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.vx = -PLAYER_SPEED
            self.facing_right = False
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.vx = PLAYER_SPEED
            self.facing_right = True
        
        if (keys[pygame.K_UP] or keys[pygame.K_w] or keys[pygame.K_SPACE]) and self.on_ground:
            self.vy = JUMP_FORCE
            self.on_ground = False
            self.spawn_dust_particles()
        
        self.vy += GRAVITY
        if self.vy > MAX_FALL_SPEED:
            self.vy = MAX_FALL_SPEED
        
        self.x += self.vx
        self.handle_horizontal_collision(tilemap)
        
        self.y += self.vy
        self.handle_vertical_collision(tilemap)
        
        self.x = max(0, min(self.x, MAP_WIDTH * TILE_SIZE - self.width))
        
        if self.vy < 0 and not self.on_ground:
            if random.random() < 0.3:
                self.particles.append(Particle(
                    self.x + self.width // 2,
                    self.y + self.height,
                    random.uniform(-1, 1),
                    random.uniform(-0.5, 0.5),
                    COLORS['dust'],
                    20
                ))
        
        self.particles = [p for p in self.particles if p.update()]
        
        if self.y > MAP_HEIGHT * TILE_SIZE:
            return 'dead'
        
        return 'alive'
    
    def spawn_dust_particles(self):
        for _ in range(5):
            self.particles.append(Particle(
                self.x + self.width // 2 + random.uniform(-10, 10),
                self.y + self.height,
                random.uniform(-2, 2),
                random.uniform(-1, 0),
                COLORS['dust'],
                30
            ))
    
    def handle_horizontal_collision(self, tilemap):
        player_rect = pygame.Rect(self.x, self.y, self.width, self.height)
        
        for y in range(max(0, int(self.y // TILE_SIZE) - 1),
                      min(MAP_HEIGHT, int((self.y + self.height) // TILE_SIZE) + 2)):
            for x in range(max(0, int(self.x // TILE_SIZE) - 1),
                          min(MAP_WIDTH, int((self.x + self.width) // TILE_SIZE) + 2)):
                if tilemap[y][x] == 1:
                    tile_rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                    if player_rect.colliderect(tile_rect):
                        if self.vx > 0:
                            self.x = tile_rect.left - self.width
                        elif self.vx < 0:
                            self.x = tile_rect.right
                        player_rect.x = self.x
    
    def handle_vertical_collision(self, tilemap):
        player_rect = pygame.Rect(self.x, self.y, self.width, self.height)
        self.on_ground = False
        
        for y in range(max(0, int(self.y // TILE_SIZE) - 1),
                      min(MAP_HEIGHT, int((self.y + self.height) // TILE_SIZE) + 2)):
            for x in range(max(0, int(self.x // TILE_SIZE) - 1),
                          min(MAP_WIDTH, int((self.x + self.width) // TILE_SIZE) + 2)):
                if tilemap[y][x] == 1:
                    tile_rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                    if player_rect.colliderect(tile_rect):
                        if self.vy > 0:
                            self.y = tile_rect.top - self.height
                            self.vy = 0
                            self.on_ground = True
                        elif self.vy < 0:
                            self.y = tile_rect.bottom
                            self.vy = 0
                        player_rect.y = self.y
    
    def draw(self, screen, camera_x, camera_y):
        for particle in self.particles:
            particle.draw(screen, camera_x, camera_y)
        
        draw_x = self.x - camera_x
        draw_y = self.y - camera_y
        
        body_rect = pygame.Rect(draw_x + 2, draw_y + 15, self.width - 4, self.height - 15)
        pygame.draw.rect(screen, COLORS['player_body'], body_rect, border_radius=3)
        pygame.draw.rect(screen, COLORS['black'], body_rect, 1, border_radius=3)
        
        head_x = draw_x + self.width // 2
        head_y = draw_y + 10
        pygame.draw.circle(screen, COLORS['player_head'], (int(head_x), int(head_y)), 10)
        pygame.draw.circle(screen, COLORS['black'], (int(head_x), int(head_y)), 10, 1)
        
        hat_points = [
            (head_x - 12, head_y - 5),
            (head_x, head_y - 20),
            (head_x + 12, head_y - 5),
        ]
        pygame.draw.polygon(screen, COLORS['player_hat'], hat_points)
        pygame.draw.polygon(screen, COLORS['black'], hat_points, 1)
        
        eye_offset = 3 if self.facing_right else -3
        pygame.draw.circle(screen, COLORS['black'], (int(head_x + eye_offset - 3), int(head_y - 2)), 2)
        pygame.draw.circle(screen, COLORS['black'], (int(head_x + eye_offset + 3), int(head_y - 2)), 2)
    
    def get_rect(self):
        return pygame.Rect(self.x, self.y, self.width, self.height)

class Collectible:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.collected = False
        self.animation_offset = random.uniform(0, math.pi * 2)
        self.size = 12
        self.rotation = 0
    
    def update(self, time):
        self.rotation += 0.05
    
    def draw(self, screen, camera_x, camera_y, time):
        if self.collected:
            return
        
        float_offset = math.sin(time * 0.005 + self.animation_offset) * 5
        draw_x = self.x - camera_x
        draw_y = self.y - camera_y + float_offset
        
        glow_size = self.size + 5 + math.sin(time * 0.01) * 3
        glow_surface = pygame.Surface((int(glow_size * 3), int(glow_size * 3)), pygame.SRCALPHA)
        glow_color = (*COLORS['key_glow'], 50)
        pygame.draw.circle(glow_surface, glow_color, (int(glow_size * 1.5), int(glow_size * 1.5)), int(glow_size))
        screen.blit(glow_surface, (draw_x - glow_size * 1.5, draw_y - glow_size * 1.5))
        
        self.draw_star(screen, draw_x, draw_y, self.size, COLORS['key'])
    
    def draw_star(self, screen, cx, cy, size, color):
        points = []
        for i in range(10):
            angle = math.pi / 2 + i * math.pi / 5 + self.rotation
            r = size if i % 2 == 0 else size / 2
            x = cx + r * math.cos(angle)
            y = cy - r * math.sin(angle)
            points.append((x, y))
        pygame.draw.polygon(screen, color, points)
        pygame.draw.polygon(screen, COLORS['black'], points, 1)
    
    def get_rect(self):
        return pygame.Rect(self.x - self.size, self.y - self.size, self.size * 2, self.size * 2)

class Portal:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = 48
        self.height = 64
        self.active = False
        self.pulse_time = 0
        self.particles = []
        self.ring_rotation = 0
    
    def update(self, active):
        self.active = active
        if self.active:
            self.pulse_time += 0.1
            self.ring_rotation += 0.03
            if random.random() < 0.3:
                angle = random.uniform(0, math.pi * 2)
                dist = random.uniform(20, 35)
                self.particles.append({
                    'x': self.width // 2 + math.cos(angle) * dist,
                    'y': self.height // 2 + math.sin(angle) * dist * 0.7,
                    'vx': math.cos(angle) * 0.5,
                    'vy': math.sin(angle) * 0.5 - 0.5,
                    'life': 30,
                    'size': random.randint(2, 4)
                })
        
        self.particles = [p for p in self.particles if p['life'] > 0]
        for p in self.particles:
            p['x'] += p['vx']
            p['y'] += p['vy']
            p['life'] -= 1
    
    def draw(self, screen, camera_x, camera_y):
        draw_x = self.x - camera_x
        draw_y = self.y - camera_y
        
        if self.active:
            for p in self.particles:
                alpha = int(255 * (p['life'] / 30))
                size = int(p['size'] * (p['life'] / 30))
                if size > 0:
                    particle_surf = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
                    pygame.draw.circle(particle_surf, (*COLORS['portal_glow'], alpha), (size, size), size)
                    screen.blit(particle_surf, (draw_x + p['x'] - size, draw_y + p['y'] - size))
            
            pulse = abs(math.sin(self.pulse_time)) * 30
            for i in range(4):
                glow_size = self.width + 40 + i * 15 + pulse * (1 - i * 0.2)
                glow_surface = pygame.Surface((int(glow_size), int(glow_size * 1.3)), pygame.SRCALPHA)
                alpha = int((60 - i * 15) + pulse * 0.5)
                glow_color = (*COLORS['portal_glow'], max(0, min(255, alpha)))
                pygame.draw.ellipse(glow_surface, glow_color, (0, 0, int(glow_size), int(glow_size * 1.3)))
                screen.blit(glow_surface, (draw_x + self.width // 2 - glow_size // 2, 
                                          draw_y + self.height // 2 - glow_size * 0.65))
        
        base_color = COLORS['portal_active'] if self.active else COLORS['portal_inactive']
        frame_color = (100, 50, 150) if self.active else (80, 80, 80)
        
        pygame.draw.rect(screen, frame_color, (draw_x + 2, draw_y + 18, 12, self.height - 16), border_radius=4)
        pygame.draw.rect(screen, frame_color, (draw_x + self.width - 14, draw_y + 18, 12, self.height - 16), border_radius=4)
        
        pygame.draw.rect(screen, base_color, (draw_x + 4, draw_y + 20, 8, self.height - 20), border_radius=3)
        pygame.draw.rect(screen, base_color, (draw_x + self.width - 12, draw_y + 20, 8, self.height - 20), border_radius=3)
        
        arch_points = []
        for i in range(25):
            angle = math.pi + i * math.pi / 24
            x = draw_x + self.width // 2 + (self.width // 2 - 2) * math.cos(angle)
            y = draw_y + 18 + 22 * math.sin(angle)
            arch_points.append((x, y))
        pygame.draw.polygon(screen, frame_color, arch_points)
        
        inner_arch = []
        for i in range(25):
            angle = math.pi + i * math.pi / 24
            x = draw_x + self.width // 2 + (self.width // 2 - 8) * math.cos(angle)
            y = draw_y + 22 + 16 * math.sin(angle)
            inner_arch.append((x, y))
        inner_arch.append((draw_x + self.width - 8, draw_y + 22))
        inner_arch.append((draw_x + 8, draw_y + 22))
        pygame.draw.polygon(screen, base_color, inner_arch)
        
        if self.active:
            inner_surface = pygame.Surface((self.width - 16, self.height - 28), pygame.SRCALPHA)
            
            for y in range(self.height - 28):
                wave = math.sin(y * 0.1 + self.pulse_time * 2) * 3
                alpha = int(150 + 50 * math.sin(y * 0.05 + self.pulse_time))
                color = (138 + int(wave * 5), 43 + int(wave * 3), 226, alpha)
                pygame.draw.line(inner_surface, color, (0, y), (self.width - 16, y))
            
            for i in range(3):
                ring_y = (self.pulse_time * 30 + i * 20) % (self.height - 28)
                ring_alpha = int(100 * (1 - abs(ring_y - (self.height - 28) / 2) / ((self.height - 28) / 2)))
                ring_surf = pygame.Surface((self.width - 20, 6), pygame.SRCALPHA)
                pygame.draw.ellipse(ring_surf, (*COLORS['portal_glow'], ring_alpha), (0, 0, self.width - 20, 6))
                inner_surface.blit(ring_surf, (2, int(ring_y)))
            
            screen.blit(inner_surface, (draw_x + 8, draw_y + 22))
            
            for i in range(4):
                ring_x = draw_x + self.width // 2
                ring_y = draw_y + 35 + i * 8
                ring_size = 8 + i * 2
                ring_alpha = int(100 + 50 * math.sin(self.pulse_time + i))
                ring_surf = pygame.Surface((ring_size * 2, ring_size), pygame.SRCALPHA)
                pygame.draw.ellipse(ring_surf, (*COLORS['portal_glow'], ring_alpha), (0, 0, ring_size * 2, ring_size), 2)
                rotated = pygame.transform.rotate(ring_surf, math.sin(self.ring_rotation + i) * 20)
                screen.blit(rotated, (ring_x - rotated.get_width() // 2, ring_y - rotated.get_height() // 2))
        else:
            inner_surface = pygame.Surface((self.width - 16, self.height - 28), pygame.SRCALPHA)
            inner_surface.fill((50, 50, 50, 150))
            screen.blit(inner_surface, (draw_x + 8, draw_y + 22))
            
            lock_x = draw_x + self.width // 2
            lock_y = draw_y + self.height // 2
            pygame.draw.rect(screen, (80, 80, 80), (lock_x - 8, lock_y - 5, 16, 14), border_radius=2)
            pygame.draw.arc(screen, (80, 80, 80), (lock_x - 6, lock_y - 15, 12, 14), 0, math.pi, 3)
        
        pygame.draw.rect(screen, (60, 30, 90) if self.active else (60, 60, 60), 
                        (draw_x, draw_y + self.height - 8, self.width, 8), border_radius=2)
        pygame.draw.rect(screen, (60, 30, 90) if self.active else (60, 60, 60), 
                        (draw_x, draw_y + 10, self.width, 8), border_radius=2)
    
    def get_rect(self):
        return pygame.Rect(self.x, self.y, self.width, self.height)

class Camera:
    def __init__(self):
        self.x = 0
        self.y = 0
    
    def update(self, target_x, target_y, target_width, target_height):
        target_center_x = target_x + target_width // 2
        target_center_y = target_y + target_height // 2
        
        self.x = target_center_x - SCREEN_WIDTH // 2
        self.y = target_center_y - SCREEN_HEIGHT // 2
        
        map_pixel_width = MAP_WIDTH * TILE_SIZE
        map_pixel_height = MAP_HEIGHT * TILE_SIZE
        
        self.x = max(0, min(self.x, map_pixel_width - SCREEN_WIDTH))
        self.y = max(0, min(self.y, map_pixel_height - SCREEN_HEIGHT))

class Level:
    def __init__(self, tilemap, player_start, keys, portal_pos):
        self.tilemap = tilemap
        self.player_start = player_start
        self.keys = keys
        self.portal_pos = portal_pos

LEVELS = [
    Level(
        tilemap=[
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,0,0,0,0,0,0,0,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
        ],
        player_start=(64, 384),
        keys=[(200, 320), (400, 288), (600, 320)],
        portal_pos=(1100, 384)
    ),
    Level(
        tilemap=[
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
        ],
        player_start=(64, 384),
        keys=[(280, 256), (500, 192), (800, 256)],
        portal_pos=(1100, 384)
    ),
    Level(
        tilemap=[
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
        ],
        player_start=(64, 384),
        keys=[(250, 256), (500, 192), (750, 256)],
        portal_pos=(1100, 384)
    ),
    Level(
        tilemap=[
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,1,1,1,1,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
        ],
        player_start=(64, 384),
        keys=[(300, 192), (550, 128), (850, 192)],
        portal_pos=(1150, 384)
    ),
]

class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Echo Heights")
        self.clock = pygame.time.Clock()
        
        chinese_fonts = ['SimHei', 'Microsoft YaHei', 'SimSun', 'NSimSun', 'FangSong', 'KaiTi', 
                        'Arial Unicode MS', 'STHeiti', 'Hiragino Sans GB', 'WenQuanYi Micro Hei']
        
        font_name = None
        for font in chinese_fonts:
            try:
                test_font = pygame.font.SysFont(font, 24)
                if test_font:
                    font_name = font
                    break
            except:
                continue
        
        if font_name:
            self.font = pygame.font.SysFont(font_name, 36)
            self.large_font = pygame.font.SysFont(font_name, 72)
            self.small_font = pygame.font.SysFont(font_name, 24)
            self.title_font = pygame.font.SysFont(font_name, 80)
        else:
            self.font = pygame.font.Font(None, 36)
            self.large_font = pygame.font.Font(None, 72)
            self.small_font = pygame.font.Font(None, 24)
            self.title_font = pygame.font.Font(None, 80)
        
        self.state = GameState.TITLE
        self.current_level = 0
        self.time_remaining = LEVEL_TIME
        self.keys_collected = 0
        self.total_keys = 0
        self.fade_alpha = 0
        self.fade_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.fade_surface.fill(COLORS['fade'])
        
        self.player = None
        self.camera = Camera()
        self.collectibles = []
        self.portal = None
        self.tilemap = None
        
        self.running = True
        self.time_counter = 0
        self.bg_stars = [(random.randint(0, SCREEN_WIDTH), random.randint(0, SCREEN_HEIGHT), 
                         random.randint(1, 3), random.uniform(0, math.pi * 2)) for _ in range(50)]
    
    def load_level(self, level_index):
        if level_index >= len(LEVELS):
            self.state = GameState.WIN
            return
        
        level = LEVELS[level_index]
        self.tilemap = [row[:] for row in level.tilemap]
        self.player = Player(level.player_start[0], level.player_start[1])
        self.collectibles = [Collectible(k[0], k[1]) for k in level.keys]
        self.portal = Portal(level.portal_pos[0], level.portal_pos[1])
        self.total_keys = len(self.collectibles)
        self.keys_collected = 0
        self.time_remaining = LEVEL_TIME
        self.fade_alpha = 0
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            if event.type == pygame.KEYDOWN:
                if self.state == GameState.TITLE:
                    self.state = GameState.PLAYING
                    self.current_level = 0
                    self.load_level(0)
                
                elif self.state == GameState.PLAYING:
                    if event.key == pygame.K_r:
                        self.load_level(self.current_level)
                
                elif self.state == GameState.GAME_OVER:
                    if event.key == pygame.K_r:
                        self.state = GameState.PLAYING
                        self.load_level(self.current_level)
                    elif event.key == pygame.K_q:
                        self.state = GameState.TITLE
                
                elif self.state == GameState.WIN:
                    if event.key == pygame.K_SPACE:
                        self.state = GameState.TITLE
    
    def update(self):
        self.time_counter += 1
        
        if self.state == GameState.PLAYING:
            self.time_remaining -= 1 / FPS
            if self.time_remaining <= 0:
                self.state = GameState.GAME_OVER
                return
            
            result = self.player.update(self.tilemap, self.keys_collected, self.total_keys)
            if result == 'dead':
                self.state = GameState.GAME_OVER
                return
            
            self.camera.update(self.player.x, self.player.y, 
                             self.player.width, self.player.height)
            
            player_rect = self.player.get_rect()
            for collectible in self.collectibles:
                if not collectible.collected and player_rect.colliderect(collectible.get_rect()):
                    collectible.collected = True
                    self.keys_collected += 1
            
            all_collected = self.keys_collected >= self.total_keys
            self.portal.update(all_collected)
            
            if all_collected and player_rect.colliderect(self.portal.get_rect()):
                self.state = GameState.LEVEL_COMPLETE
                self.fade_alpha = 0
        
        elif self.state == GameState.LEVEL_COMPLETE:
            self.fade_alpha = min(255, self.fade_alpha + 5)
            if self.fade_alpha >= 255:
                self.current_level += 1
                if self.current_level >= len(LEVELS):
                    self.state = GameState.WIN
                else:
                    self.state = GameState.PLAYING
                    self.load_level(self.current_level)
    
    def draw_gradient_bg(self, color1, color2):
        for y in range(SCREEN_HEIGHT):
            ratio = y / SCREEN_HEIGHT
            r = int(color1[0] * (1 - ratio) + color2[0] * ratio)
            g = int(color1[1] * (1 - ratio) + color2[1] * ratio)
            b = int(color1[2] * (1 - ratio) + color2[2] * ratio)
            pygame.draw.line(self.screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))
    
    def draw_stars(self):
        for i, (x, y, size, phase) in enumerate(self.bg_stars):
            brightness = int(150 + 100 * math.sin(self.time_counter * 0.02 + phase))
            color = (brightness, brightness, min(255, brightness + 50))
            pygame.draw.circle(self.screen, color, (int(x), int(y)), size)
    
    def draw_tilemap(self):
        start_x = max(0, int(self.camera.x // TILE_SIZE))
        end_x = min(MAP_WIDTH, int((self.camera.x + SCREEN_WIDTH) // TILE_SIZE) + 1)
        start_y = max(0, int(self.camera.y // TILE_SIZE))
        end_y = min(MAP_HEIGHT, int((self.camera.y + SCREEN_HEIGHT) // TILE_SIZE) + 1)
        
        for y in range(start_y, end_y):
            for x in range(start_x, end_x):
                tile = self.tilemap[y][x]
                draw_x = x * TILE_SIZE - self.camera.x
                draw_y = y * TILE_SIZE - self.camera.y
                
                if tile == 1:
                    pygame.draw.rect(self.screen, COLORS['brick'],
                                   (draw_x, draw_y, TILE_SIZE, TILE_SIZE))
                    pygame.draw.rect(self.screen, COLORS['brick_light'],
                                   (draw_x + 2, draw_y + 2, TILE_SIZE - 4, 4))
                    pygame.draw.rect(self.screen, COLORS['brick_dark'],
                                   (draw_x, draw_y, TILE_SIZE, TILE_SIZE), 2)
    
    def draw_ui_panel(self, x, y, width, height, text, icon_color=None):
        panel_surface = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.rect(panel_surface, (*COLORS['ui_bg'], 200), (0, 0, width, height), border_radius=8)
        pygame.draw.rect(panel_surface, COLORS['ui_border'], (0, 0, width, height), 2, border_radius=8)
        self.screen.blit(panel_surface, (x, y))
        
        if icon_color:
            pygame.draw.circle(self.screen, icon_color, (x + 20, y + height // 2), 8)
            text_surface = self.font.render(text, True, COLORS['white'])
            self.screen.blit(text_surface, (x + 35, y + (height - text_surface.get_height()) // 2))
        else:
            text_surface = self.font.render(text, True, COLORS['white'])
            self.screen.blit(text_surface, (x + 15, y + (height - text_surface.get_height()) // 2))
    
    def draw_ui(self):
        minutes = int(self.time_remaining) // 60
        seconds = int(self.time_remaining) % 60
        
        time_color = COLORS['red'] if self.time_remaining < 10 else COLORS['white']
        time_text = f"{minutes}:{seconds:02d}"
        self.draw_ui_panel(15, 15, 100, 40, time_text)
        
        time_surface = self.font.render(time_text, True, time_color)
        self.screen.blit(time_surface, (30, 22))
        
        keys_text = f"{self.keys_collected}/{self.total_keys}"
        keys_width = 110
        self.draw_ui_panel(SCREEN_WIDTH - keys_width - 15, 15, keys_width, 40, keys_text, COLORS['gold'])
        
        level_text = f"Level {self.current_level + 1}"
        level_surface = self.font.render(level_text, True, COLORS['white'])
        level_x = SCREEN_WIDTH // 2 - level_surface.get_width() // 2
        self.draw_ui_panel(level_x - 15, 15, level_surface.get_width() + 30, 40, level_text)
    
    def draw_title_screen(self):
        self.draw_gradient_bg(COLORS['sky_top'], COLORS['sky_bottom'])
        self.draw_stars()
        
        title_shadow = self.title_font.render("Echo Heights", True, COLORS['title_shadow'])
        self.screen.blit(title_shadow, (SCREEN_WIDTH // 2 - title_shadow.get_width() // 2 + 4, 104))
        
        title = self.title_font.render("Echo Heights", True, COLORS['gold'])
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 100))
        
        for i in range(3):
            star_x = SCREEN_WIDTH // 2 - 120 + i * 120
            star_y = 180
            self.draw_small_star(star_x, star_y, 8 + math.sin(self.time_counter * 0.05 + i) * 2)
        
        subtitle = self.font.render("A Mysterious Tower Adventure", True, COLORS['white'])
        self.screen.blit(subtitle, (SCREEN_WIDTH // 2 - subtitle.get_width() // 2, 230))
        
        prompt_alpha = int(128 + 127 * math.sin(self.time_counter * 0.05))
        prompt = self.font.render("Press any key to start", True, (*COLORS['white'][:3],))
        prompt_rect = prompt.get_rect(center=(SCREEN_WIDTH // 2, 350))
        
        prompt_bg = pygame.Surface((prompt.get_width() + 40, prompt.get_height() + 20), pygame.SRCALPHA)
        pygame.draw.rect(prompt_bg, (*COLORS['ui_bg'], min(255, prompt_alpha)), 
                        (0, 0, prompt.get_width() + 40, prompt.get_height() + 20), border_radius=10)
        self.screen.blit(prompt_bg, (prompt_rect.x - 20, prompt_rect.y - 10))
        self.screen.blit(prompt, prompt_rect)
        
        instructions = [
            ("← → or A D", "Move"),
            ("↑ or Space", "Jump"),
            ("R", "Restart Level"),
        ]
        
        inst_y = 420
        for key, action in instructions:
            key_surface = self.small_font.render(key, True, COLORS['gold'])
            action_surface = self.small_font.render(f" - {action}", True, COLORS['white'])
            total_width = key_surface.get_width() + action_surface.get_width()
            self.screen.blit(key_surface, (SCREEN_WIDTH // 2 - total_width // 2, inst_y))
            self.screen.blit(action_surface, (SCREEN_WIDTH // 2 - total_width // 2 + key_surface.get_width(), inst_y))
            inst_y += 25
        
        hint = self.small_font.render("Collect all keys to activate the portal!", True, COLORS['white'])
        self.screen.blit(hint, (SCREEN_WIDTH // 2 - hint.get_width() // 2, 530))
    
    def draw_small_star(self, x, y, size):
        points = []
        for i in range(10):
            angle = math.pi / 2 + i * math.pi / 5
            r = size if i % 2 == 0 else size / 2
            points.append((x + r * math.cos(angle), y - r * math.sin(angle)))
        pygame.draw.polygon(self.screen, COLORS['star'], points)
    
    def draw_game_over_screen(self):
        self.draw_gradient_bg((40, 20, 20), (80, 40, 40))
        
        game_over_shadow = self.large_font.render("Game Over", True, (50, 0, 0))
        self.screen.blit(game_over_shadow, (SCREEN_WIDTH // 2 - game_over_shadow.get_width() // 2 + 3, 153))
        
        game_over = self.large_font.render("Game Over", True, COLORS['red'])
        self.screen.blit(game_over, (SCREEN_WIDTH // 2 - game_over.get_width() // 2, 150))
        
        restart = self.font.render("Press R to Restart", True, COLORS['white'])
        restart_rect = restart.get_rect(center=(SCREEN_WIDTH // 2, 300))
        self.screen.blit(restart, restart_rect)
        
        quit_text = self.font.render("Press Q to Quit to Title", True, COLORS['white'])
        quit_rect = quit_text.get_rect(center=(SCREEN_WIDTH // 2, 350))
        self.screen.blit(quit_text, quit_rect)
    
    def draw_level_complete_screen(self):
        self.draw_gradient_bg(COLORS['sky_top'], COLORS['sky_bottom'])
        
        complete_shadow = self.large_font.render("Level Complete!", True, (0, 50, 0))
        self.screen.blit(complete_shadow, (SCREEN_WIDTH // 2 - complete_shadow.get_width() // 2 + 3, 203))
        
        complete = self.large_font.render("Level Complete!", True, COLORS['green'])
        self.screen.blit(complete, (SCREEN_WIDTH // 2 - complete.get_width() // 2, 200))
        
        next_level = self.font.render("Loading next level...", True, COLORS['white'])
        self.screen.blit(next_level, (SCREEN_WIDTH // 2 - next_level.get_width() // 2, 350))
        
        self.fade_surface.set_alpha(self.fade_alpha)
        self.screen.blit(self.fade_surface, (0, 0))
    
    def draw_win_screen(self):
        self.draw_gradient_bg((20, 40, 60), (40, 80, 120))
        self.draw_stars()
        
        win_shadow = self.large_font.render("Victory!", True, (0, 50, 0))
        self.screen.blit(win_shadow, (SCREEN_WIDTH // 2 - win_shadow.get_width() // 2 + 3, 153))
        
        win_text = self.large_font.render("Victory!", True, COLORS['gold'])
        self.screen.blit(win_text, (SCREEN_WIDTH // 2 - win_text.get_width() // 2, 150))
        
        congrats = self.font.render("You have conquered Echo Heights!", True, COLORS['white'])
        self.screen.blit(congrats, (SCREEN_WIDTH // 2 - congrats.get_width() // 2, 280))
        
        for i in range(5):
            star_x = SCREEN_WIDTH // 2 - 160 + i * 80
            star_y = 350
            self.draw_small_star(star_x, star_y, 12 + math.sin(self.time_counter * 0.05 + i) * 3)
        
        prompt_alpha = int(128 + 127 * math.sin(self.time_counter * 0.05))
        prompt = self.font.render("Press Space to return to title", True, COLORS['white'])
        prompt_rect = prompt.get_rect(center=(SCREEN_WIDTH // 2, 450))
        self.screen.blit(prompt, prompt_rect)
    
    def draw(self):
        if self.state == GameState.TITLE:
            self.draw_title_screen()
        elif self.state == GameState.PLAYING:
            self.draw_gradient_bg(COLORS['sky_top'], COLORS['sky_bottom'])
            self.draw_tilemap()
            
            for collectible in self.collectibles:
                collectible.draw(self.screen, self.camera.x, self.camera.y, self.time_counter)
            
            self.portal.draw(self.screen, self.camera.x, self.camera.y)
            self.player.draw(self.screen, self.camera.x, self.camera.y)
            self.draw_ui()
        elif self.state == GameState.LEVEL_COMPLETE:
            self.draw_level_complete_screen()
        elif self.state == GameState.GAME_OVER:
            self.draw_game_over_screen()
        elif self.state == GameState.WIN:
            self.draw_win_screen()
        
        pygame.display.flip()
    
    def run(self):
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        
        pygame.quit()

if __name__ == "__main__":
    game = Game()
    game.run()
