import pygame
import sys
import random
import math

# ==================== 游戏参数设置 ====================
# 窗口设置
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
TILE_SIZE = 32
FPS = 60

# 颜色定义
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (128, 128, 128)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
BROWN = (139, 69, 19)
LIGHT_BLUE = (135, 206, 235)
PURPLE = (128, 0, 128)
ORANGE = (255, 165, 0)
PINK = (255, 192, 203)

# 游戏物理参数
GRAVITY = 0.6
PLAYER_SPEED = 5
JUMP_FORCE = -12
MAX_FALL_SPEED = 12

# 地图参数
MAP_COLS = 40
MAP_ROWS = 15
MAP_WIDTH = MAP_COLS * TILE_SIZE
MAP_HEIGHT = MAP_ROWS * TILE_SIZE

# 游戏状态
class GameState:
    TITLE = 0
    PLAYING = 1
    LEVEL_COMPLETE = 2
    GAME_OVER = 3
    WIN = 4

# ==================== 粒子效果类 ====================
class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.vx = random.uniform(-2, 2)
        self.vy = random.uniform(-1, -3)
        self.life = 30
        self.color = color
        self.size = random.randint(2, 4)
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.1
        self.life -= 1
    
    def draw(self, screen, camera):
        if self.life > 0:
            alpha = int(self.life / 30 * 255)
            s = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*self.color, alpha), (self.size, self.size), self.size)
            screen.blit(s, (self.x - camera.x, self.y - camera.y))

# ==================== 玩家类 ====================
class Player:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, 24, 32)
        self.vx = 0
        self.vy = 0
        self.on_ground = False
        self.particles = []
        self.facing_right = True
    
    def handle_input(self):
        keys = pygame.key.get_pressed()
        self.vx = 0
        
        if keys[pygame.K_LEFT]:
            self.vx = -PLAYER_SPEED
            self.facing_right = False
        if keys[pygame.K_RIGHT]:
            self.vx = PLAYER_SPEED
            self.facing_right = True
        if (keys[pygame.K_UP] or keys[pygame.K_SPACE]) and self.on_ground:
            self.vy = JUMP_FORCE
            self.on_ground = False
            self.create_jump_particles()
    
    def create_jump_particles(self):
        for _ in range(8):
            self.particles.append(Particle(self.rect.centerx, self.rect.bottom, GRAY))
    
    def update(self, tiles):
        self.vy += GRAVITY
        if self.vy > MAX_FALL_SPEED:
            self.vy = MAX_FALL_SPEED
        
        self.rect.x += self.vx
        
        # 左右边界碰撞检测
        if self.rect.left < 0:
            self.rect.left = 0
        if self.rect.right > MAP_WIDTH:
            self.rect.right = MAP_WIDTH
        
        self.handle_collision(tiles, 'horizontal')
        
        self.rect.y += self.vy
        self.handle_collision(tiles, 'vertical')
        
        for p in self.particles[:]:
            p.update()
            if p.life <= 0:
                self.particles.remove(p)
    
    def handle_collision(self, tiles, direction):
        if direction == 'vertical':
            self.on_ground = False
        for tile in tiles:
            if self.rect.colliderect(tile):
                if direction == 'horizontal':
                    if self.vx > 0:
                        self.rect.right = tile.left
                    if self.vx < 0:
                        self.rect.left = tile.right
                else:
                    if self.vy > 0:
                        self.rect.bottom = tile.top
                        self.on_ground = True
                        self.vy = 0
                    if self.vy < 0:
                        self.rect.top = tile.bottom
                        self.vy = 0
    
    def draw(self, screen, camera):
        draw_x = self.rect.x - camera.x
        draw_y = self.rect.y - camera.y
        
        # 先画头部背景（确保不透明）
        head_bg = pygame.Surface((24, 24), pygame.SRCALPHA)
        head_bg.fill((0, 0, 0, 0))
        screen.blit(head_bg, (draw_x, draw_y - 4))
        
        # 头部主体（使用更清晰的肤色）
        pygame.draw.circle(screen, (255, 220, 180), (draw_x + 12, draw_y + 8), 10)
        pygame.draw.circle(screen, (200, 170, 140), (draw_x + 12, draw_y + 8), 8)
        
        # 身体阴影
        body_shadow = pygame.Rect(draw_x + 6, draw_y + 14, 16, 20)
        pygame.draw.rect(screen, (30, 80, 180), body_shadow)
        
        # 身体主体
        body_rect = pygame.Rect(draw_x + 4, draw_y + 12, 16, 20)
        pygame.draw.rect(screen, BLUE, body_rect)
        
        # 身体高光
        body_highlight = pygame.Rect(draw_x + 6, draw_y + 14, 4, 8)
        pygame.draw.rect(screen, (100, 180, 255), body_highlight)
        
        # 头部高光
        pygame.draw.circle(screen, (255, 240, 220), (draw_x + 9, draw_y + 5), 3)
        
        # 帽子阴影
        pygame.draw.rect(screen, (180, 0, 0), (draw_x + 3, draw_y - 1, 20, 6))
        pygame.draw.rect(screen, (180, 0, 0), (draw_x + 7, draw_y - 5, 12, 6))
        
        # 帽子主体
        hat_rect = pygame.Rect(draw_x + 2, draw_y - 2, 20, 6)
        pygame.draw.rect(screen, RED, hat_rect)
        pygame.draw.rect(screen, RED, (draw_x + 6, draw_y - 6, 12, 6))
        
        # 帽子装饰
        pygame.draw.rect(screen, (255, 200, 0), (draw_x + 2, draw_y - 2, 20, 2))
        
        # 眼睛位置
        eye_x = draw_x + 8 if self.facing_right else draw_x + 16
        
        # 眼白（确保覆盖在肤色上）
        pygame.draw.circle(screen, WHITE, (eye_x, draw_y + 6), 4)
        
        # 瞳孔
        pupil_offset = 1 if self.facing_right else -1
        pygame.draw.circle(screen, BLACK, (eye_x + pupil_offset, draw_y + 6), 2)
        
        # 眼睛高光
        pygame.draw.circle(screen, WHITE, (eye_x + 1, draw_y + 5), 1)
        
        # 嘴巴
        if self.on_ground:
            pygame.draw.arc(screen, BLACK, (draw_x + 8, draw_y + 10, 8, 4), 0.2, math.pi - 0.2, 1)
        else:
            pygame.draw.circle(screen, BLACK, (draw_x + 12, draw_y + 12), 2)
        
        for p in self.particles:
            p.draw(screen, camera)

# ==================== 瓦片地图类 ====================
class TileMap:
    def __init__(self, level_data):
        self.level_data = level_data
        self.tiles = []
        self.spikes = []
        self._parse_level()
    
    def _parse_level(self):
        self.tiles = []
        self.spikes = []
        for row_idx, row in enumerate(self.level_data):
            for col_idx, tile in enumerate(row):
                if tile == 1:
                    x = col_idx * TILE_SIZE
                    y = row_idx * TILE_SIZE
                    self.tiles.append(pygame.Rect(x, y, TILE_SIZE, TILE_SIZE))
                elif tile == 2:
                    x = col_idx * TILE_SIZE
                    y = row_idx * TILE_SIZE
                    self.spikes.append(pygame.Rect(x, y, TILE_SIZE, TILE_SIZE))
    
    def get_tiles(self):
        return self.tiles
    
    def get_spikes(self):
        return self.spikes
    
    def draw(self, screen, camera):
        for row_idx, row in enumerate(self.level_data):
            for col_idx, tile in enumerate(row):
                x = col_idx * TILE_SIZE - camera.x
                y = row_idx * TILE_SIZE - camera.y
                
                if -TILE_SIZE <= x <= SCREEN_WIDTH and -TILE_SIZE <= y <= SCREEN_HEIGHT:
                    if tile == 1:
                        pygame.draw.rect(screen, BROWN, (x, y, TILE_SIZE, TILE_SIZE))
                        pygame.draw.rect(screen, BLACK, (x, y, TILE_SIZE, TILE_SIZE), 1)
                    elif tile == 2:
                        pygame.draw.polygon(screen, RED, [
                            (x, y + TILE_SIZE),
                            (x + TILE_SIZE // 2, y),
                            (x + TILE_SIZE, y + TILE_SIZE)
                        ])

# ==================== 相机类 ====================
class Camera:
    def __init__(self):
        self.x = 0
        self.y = 0
    
    def update(self, target):
        target_x = target.rect.centerx - SCREEN_WIDTH // 2
        target_y = target.rect.centery - SCREEN_HEIGHT // 2
        
        self.x = max(0, min(target_x, MAP_WIDTH - SCREEN_WIDTH))
        self.y = max(0, min(target_y, MAP_HEIGHT - SCREEN_HEIGHT))

# ==================== 收集物类（钥匙） ====================
class Collectible:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.collected = False
        self.bob_offset = 0
    
    def update(self):
        self.bob_offset = (self.bob_offset + 0.1) % (2 * math.pi)
    
    def draw(self, screen, camera):
        if not self.collected:
            draw_x = self.x - camera.x
            draw_y = self.y - camera.y + int(5 * math.sin(self.bob_offset))
            self.draw_star(screen, YELLOW, (draw_x, draw_y), 5, 12, 6)
    
    def draw_star(self, screen, color, pos, points, outer_radius, inner_radius):
        x, y = pos
        angle = math.pi / points
        points_list = []
        for i in range(2 * points):
            radius = outer_radius if i % 2 == 0 else inner_radius
            current_angle = math.pi / 2 - i * angle
            px = x + radius * math.cos(current_angle)
            py = y + radius * math.sin(current_angle)
            points_list.append((px, py))
        pygame.draw.polygon(screen, color, points_list)
    
    def get_rect(self):
        return pygame.Rect(self.x - 12, self.y - 12, 24, 24)

# ==================== 传送门类 ====================
class Portal:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.active = False
        self.pulse_offset = 0
    
    def update(self):
        self.pulse_offset = (self.pulse_offset + 0.1) % (2 * math.pi)
    
    def draw(self, screen, camera):
        draw_x = self.x - camera.x
        draw_y = self.y - camera.y
        
        # 传送门背景光晕
        if self.active:
            # 外层光晕
            pulse_radius = 35 + int(10 * math.sin(self.pulse_offset))
            s = pygame.Surface((pulse_radius * 2, pulse_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (0, 255, 255, 30), (pulse_radius, pulse_radius), pulse_radius)
            screen.blit(s, (draw_x - pulse_radius, draw_y - pulse_radius))
            
            # 中层光晕
            pulse_radius2 = 28 + int(8 * math.sin(self.pulse_offset + 1))
            s2 = pygame.Surface((pulse_radius2 * 2, pulse_radius2 * 2), pygame.SRCALPHA)
            pygame.draw.circle(s2, (100, 255, 200, 50), (pulse_radius2, pulse_radius2), pulse_radius2)
            screen.blit(s2, (draw_x - pulse_radius2, draw_y - pulse_radius2))
            
            # 内层光晕
            pulse_radius3 = 20 + int(5 * math.sin(self.pulse_offset + 2))
            s3 = pygame.Surface((pulse_radius3 * 2, pulse_radius3 * 2), pygame.SRCALPHA)
            pygame.draw.circle(s3, (200, 255, 255, 70), (pulse_radius3, pulse_radius3), pulse_radius3)
            screen.blit(s3, (draw_x - pulse_radius3, draw_y - pulse_radius3))
            
            # 动态内部效果
            for i in range(8):
                angle = self.pulse_offset + i * math.pi / 4
                radius = 15 + i * 2
                px = draw_x + radius * math.cos(angle)
                py = draw_y - 10 + radius * math.sin(angle) * 0.5
                pygame.draw.circle(screen, (150, 255, 255), (int(px), int(py)), 2)
        
        # 传送门框架颜色
        if self.active:
            outer_color = (0, 255, 200)
            inner_color = (100, 255, 255)
            bg_color = (50, 100, 100, 150)
        else:
            outer_color = (100, 100, 100)
            inner_color = (150, 150, 150)
            bg_color = (50, 50, 50, 150)
        
        # 传送门背景 - 使用实心形状绘制
        bg_surface = pygame.Surface((50, 70), pygame.SRCALPHA)
        
        # 绘制拱门形状背景 - 先画底部矩形，再画上半圆
        # 底部矩形
        pygame.draw.rect(bg_surface, bg_color, (3, 22, 44, 33))
        # 上半圆 - 使用多个小矩形模拟弧形
        for angle in range(0, 181, 3):
            rad = math.radians(angle)
            px = 25 - 22 * math.cos(rad)
            py = 22 - 22 * math.sin(rad)
            pygame.draw.circle(bg_surface, bg_color, (int(px), int(py)), 3)
        # 额外填充中间区域
        pygame.draw.rect(bg_surface, bg_color, (8, 8, 34, 14))
        
        screen.blit(bg_surface, (draw_x - 25, draw_y - 35))
        
        # 传送门外框
        pygame.draw.arc(screen, outer_color, (draw_x - 22, draw_y - 32, 44, 64), 0, math.pi, 6)
        pygame.draw.rect(screen, outer_color, (draw_x - 22, draw_y, 6, 32))
        pygame.draw.rect(screen, outer_color, (draw_x + 16, draw_y, 6, 32))
        
        # 传送门内框
        pygame.draw.arc(screen, inner_color, (draw_x - 18, draw_y - 28, 36, 56), 0, math.pi, 3)
        pygame.draw.rect(screen, inner_color, (draw_x - 18, draw_y + 2, 4, 28))
        pygame.draw.rect(screen, inner_color, (draw_x + 14, draw_y + 2, 4, 28))
        
        # 内部装饰线条
        for i in range(6):
            offset_y = i * 5
            if self.active:
                line_alpha = 150 + int(50 * math.sin(self.pulse_offset + i))
                line_color = (0, 255, 200, line_alpha)
            else:
                line_color = (120, 120, 120)
            
            line_surface = pygame.Surface((30, 3), pygame.SRCALPHA)
            if self.active:
                line_surface.fill((0, 255, 200, line_alpha))
            else:
                line_surface.fill(line_color)
            screen.blit(line_surface, (draw_x - 15, draw_y + offset_y))
    
    def get_rect(self):
        return pygame.Rect(self.x - 20, self.y - 30, 40, 60)

# ==================== 关卡数据 ====================
LEVELS = [
    # 关卡 1 - 教程关卡
    [
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [1]*40,
    ],
    # 关卡 2 - 进阶关卡
    [
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [1]*40,
    ],
    # 关卡 3 - 挑战关卡
    [
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [1]*40,
    ],
    # 关卡 4 - 最终关卡
    [
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [0]*40,
        [1]*40,
    ],
]

# 填充关卡1
def generate_levels():
    # 关卡1 - 简单入门
    LEVELS[0] = [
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
        [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    ]
    
    # 添加平台 - 第一关设计更低的台阶方便跳跃
    for i in range(5, 10):
        LEVELS[0][12][i] = 1  # 第一个平台降低到第12行
    for i in range(15, 20):
        LEVELS[0][10][i] = 1  # 第二个平台
    for i in range(25, 30):
        LEVELS[0][8][i] = 1   # 第三个平台
    for i in range(35, 38):
        LEVELS[0][6][i] = 1   # 第四个平台
    
    # 关卡2 - 加入尖刺
    LEVELS[1] = [row[:] for row in LEVELS[0]]
    for i in range(12, 15):
        LEVELS[1][13][i] = 2
    for i in range(22, 24):
        LEVELS[1][13][i] = 2
    
    # 添加更多平台
    for i in range(8, 12):
        LEVELS[1][9][i] = 1
    for i in range(18, 22):
        LEVELS[1][7][i] = 1
    for i in range(28, 32):
        LEVELS[1][5][i] = 1
    for i in range(35, 38):
        LEVELS[1][3][i] = 1
    
    # 关卡3 - 更复杂的布局
    LEVELS[2] = [row[:] for row in LEVELS[0]]
    for i in range(5, 8):
        LEVELS[2][11][i] = 1
    for i in range(10, 13):
        LEVELS[2][9][i] = 1
    for i in range(15, 18):
        LEVELS[2][7][i] = 1
    for i in range(20, 23):
        LEVELS[2][5][i] = 1
    for i in range(25, 28):
        LEVELS[2][3][i] = 1
    for i in range(30, 33):
        LEVELS[2][5][i] = 1
    for i in range(35, 38):
        LEVELS[2][7][i] = 1
    
    # 添加尖刺
    for i in range(8, 10):
        LEVELS[2][13][i] = 2
    for i in range(18, 20):
        LEVELS[2][13][i] = 2
    for i in range(28, 30):
        LEVELS[2][13][i] = 2
    
    # 关卡4 - 最终挑战
    LEVELS[3] = [row[:] for row in LEVELS[0]]
    for i in range(3, 6):
        LEVELS[3][12][i] = 1
    for i in range(8, 11):
        LEVELS[3][10][i] = 1
    for i in range(13, 16):
        LEVELS[3][8][i] = 1
    for i in range(18, 21):
        LEVELS[3][6][i] = 1
    for i in range(23, 26):
        LEVELS[3][4][i] = 1
    for i in range(28, 31):
        LEVELS[3][6][i] = 1
    for i in range(33, 36):
        LEVELS[3][8][i] = 1
    for i in range(37, 39):
        LEVELS[3][10][i] = 1
    
    # 添加尖刺
    for i in range(6, 8):
        LEVELS[3][13][i] = 2
    for i in range(11, 13):
        LEVELS[3][13][i] = 2
    for i in range(16, 18):
        LEVELS[3][13][i] = 2
    for i in range(21, 23):
        LEVELS[3][13][i] = 2
    for i in range(26, 28):
        LEVELS[3][13][i] = 2
    for i in range(31, 33):
        LEVELS[3][13][i] = 2

# 钥匙和传送门位置（每个瓦片32像素）
KEY_POSITIONS = [
    [(224, 352), (544, 288), (928, 224)],   # 关卡1: 调整到更低的平台位置
    [(320, 256), (640, 128), (1056, 64)],   # 关卡2
    [(192, 320), (512, 192), (832, 64)],    # 关卡3
    [(128, 352), (480, 160), (896, 160)],   # 关卡4
]

PORTAL_POSITIONS = [
    (1200, 416),  # 关卡1: 地面位置
    (1200, 416),  # 关卡2
    (1200, 416),  # 关卡3
    (1200, 416),  # 关卡4
]

# ==================== 主游戏类 ====================
class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Echo Heights")
        self.clock = pygame.time.Clock()
        
        # 尝试使用系统默认字体，避免乱码
        try:
            self.font = pygame.font.SysFont("microsoftyahei, simhei, arial", 36)
            self.small_font = pygame.font.SysFont("microsoftyahei, simhei, arial", 24)
        except:
            self.font = pygame.font.Font(None, 36)
            self.small_font = pygame.font.Font(None, 24)
        
        generate_levels()
        
        self.state = GameState.TITLE
        self.current_level = 0
        self.time_left = 60
        self.keys_collected = 0
        self.total_keys = 3
        
        self.player = None
        self.tile_map = None
        self.camera = Camera()
        self.keys = None
        self.portal = None
        self.fade_surface = None
        self.fade_alpha = 0
        self.transition_timer = 0
        
        self.reset_level()
    
    def reset_level(self):
        self.player = Player(100, 400)
        self.tile_map = TileMap(LEVELS[self.current_level])
        self.camera = Camera()
        
        self.keys = []
        for pos in KEY_POSITIONS[self.current_level]:
            self.keys.append(Collectible(pos[0], pos[1]))
        
        portal_pos = PORTAL_POSITIONS[self.current_level]
        self.portal = Portal(portal_pos[0], portal_pos[1])
        
        self.time_left = 60
        self.keys_collected = 0
        self.fade_alpha = 0
        self.fade_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.fade_surface.fill(BLACK)
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            
            if event.type == pygame.KEYDOWN:
                if self.state == GameState.TITLE:
                    self.state = GameState.PLAYING
                elif self.state == GameState.GAME_OVER:
                    if event.key == pygame.K_r:
                        self.reset_level()
                        self.state = GameState.PLAYING
                    elif event.key == pygame.K_q:
                        pygame.quit()
                        sys.exit()
                elif self.state == GameState.PLAYING:
                    if event.key == pygame.K_r:
                        self.reset_level()
                elif self.state == GameState.WIN:
                    if event.key == pygame.K_r:
                        self.current_level = 0
                        self.reset_level()
                        self.state = GameState.PLAYING
                    elif event.key == pygame.K_q:
                        pygame.quit()
                        sys.exit()
    
    def update(self):
        if self.state == GameState.PLAYING:
            self.player.handle_input()
            self.player.update(self.tile_map.get_tiles())
            self.camera.update(self.player)
            
            for key in self.keys:
                key.update()
                if not key.collected and self.player.rect.colliderect(key.get_rect()):
                    key.collected = True
                    self.keys_collected += 1
            
            self.portal.active = (self.keys_collected == self.total_keys)
            self.portal.update()
            
            for spike in self.tile_map.get_spikes():
                if self.player.rect.colliderect(spike):
                    self.state = GameState.GAME_OVER
            
            if self.player.rect.y > MAP_HEIGHT:
                self.state = GameState.GAME_OVER
            
            if self.portal.active and self.player.rect.colliderect(self.portal.get_rect()):
                self.state = GameState.LEVEL_COMPLETE
                self.transition_timer = 180
            
            self.time_left -= 1 / FPS
            if self.time_left <= 0:
                self.state = GameState.GAME_OVER
        
        elif self.state == GameState.LEVEL_COMPLETE:
            self.transition_timer -= 1
            if self.transition_timer <= 0:
                self.current_level += 1
                if self.current_level >= len(LEVELS):
                    self.state = GameState.WIN
                else:
                    self.reset_level()
                    self.state = GameState.PLAYING
    
    def draw(self):
        self.screen.fill(LIGHT_BLUE)
        
        if self.state == GameState.TITLE:
            self.draw_title_screen()
        elif self.state == GameState.PLAYING:
            self.tile_map.draw(self.screen, self.camera)
            
            for key in self.keys:
                key.draw(self.screen, self.camera)
            
            self.portal.draw(self.screen, self.camera)
            
            self.player.draw(self.screen, self.camera)
            
            self.draw_ui()
        elif self.state == GameState.LEVEL_COMPLETE:
            self.draw_level_complete()
        elif self.state == GameState.GAME_OVER:
            self.draw_game_over()
        elif self.state == GameState.WIN:
            self.draw_win()
        
        pygame.display.flip()
    
    def draw_title_screen(self):
        # 绘制渐变背景
        for i in range(SCREEN_HEIGHT):
            color = (min(255, 20 + i//4), min(255, 40 + i//3), min(255, 80 + i//2))
            pygame.draw.line(self.screen, color, (0, i), (SCREEN_WIDTH, i))
        
        # 绘制装饰性星星
        for i in range(20):
            star_x = (i * 47 + 13) % SCREEN_WIDTH
            star_y = (i * 31 + 7) % (SCREEN_HEIGHT // 2)
            star_size = 2 + (i % 3)
            pygame.draw.circle(self.screen, WHITE, (star_x, star_y), star_size)
        
        # 标题阴影
        title_shadow = self.font.render("Echo Heights", True, (50, 50, 100))
        title_shadow_rect = title_shadow.get_rect(center=(SCREEN_WIDTH//2 + 4, SCREEN_HEIGHT//2 - 50 + 4))
        self.screen.blit(title_shadow, title_shadow_rect)
        
        # 主标题
        title = self.font.render("Echo Heights", True, (255, 220, 100))
        title_rect = title.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 50))
        self.screen.blit(title, title_rect)
        
        # 副标题
        subtitle = self.small_font.render("~ 失落高塔的秘密 ~", True, (200, 200, 255))
        subtitle_rect = subtitle.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2))
        self.screen.blit(subtitle, subtitle_rect)
        
        # 闪烁的开始提示
        if pygame.time.get_ticks() % 1000 < 500:
            start_text = self.small_font.render("Press any key to start", True, WHITE)
            start_rect = start_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 80))
            self.screen.blit(start_text, start_rect)
    
    def draw_ui(self):
        # 左侧面板 - 时间和关卡
        left_panel = pygame.Surface((180, 90), pygame.SRCALPHA)
        left_panel.fill((0, 0, 0, 140))
        # 添加面板边框
        pygame.draw.rect(left_panel, (100, 150, 200, 100), (0, 0, 180, 90), 2)
        self.screen.blit(left_panel, (15, 15))
        
        # 右侧面板 - 钥匙收集
        right_panel_width = 40 + self.total_keys * 35  # 根据钥匙数量动态调整
        right_panel = pygame.Surface((right_panel_width, 70), pygame.SRCALPHA)
        right_panel.fill((0, 0, 0, 140))
        pygame.draw.rect(right_panel, (255, 215, 0, 100), (0, 0, right_panel_width, 70), 2)
        self.screen.blit(right_panel, (SCREEN_WIDTH - right_panel_width - 15, 15))
        
        # 时间显示
        minutes = int(self.time_left // 60)
        seconds = int(self.time_left % 60)
        
        # 根据剩余时间改变颜色
        if self.time_left <= 10:
            time_color = RED
        elif self.time_left <= 20:
            time_color = ORANGE
        else:
            time_color = WHITE
        
        time_label = self.small_font.render("Time", True, (150, 200, 255))
        self.screen.blit(time_label, (25, 22))
        
        time_text = self.font.render(f"{minutes:02d}:{seconds:02d}", True, time_color)
        self.screen.blit(time_text, (25, 42))
        
        # 钥匙收集显示 - 绘制星星图标（更紧凑的布局）
        for i in range(self.total_keys):
            star_x = SCREEN_WIDTH - right_panel_width - 10 + 20 + i * 32
            star_y = 38
            if i < self.keys_collected:
                self.draw_ui_star(star_x, star_y, (255, 215, 0))  # 金色
            else:
                self.draw_ui_star(star_x, star_y, (80, 80, 80))   # 灰色
        
        # 钥匙数量文字（移到星星下方）
        keys_text = self.small_font.render(f"{self.keys_collected}/{self.total_keys}", True, (255, 215, 0))
        keys_rect = keys_text.get_rect(center=(SCREEN_WIDTH - right_panel_width//2 - 15, 65))
        self.screen.blit(keys_text, keys_rect)
        
        # 关卡显示
        level_text = self.small_font.render(f"Level {self.current_level + 1}", True, (200, 220, 255))
        self.screen.blit(level_text, (25, 75))
        
        # 操作提示
        hint_panel = pygame.Surface((350, 25), pygame.SRCALPHA)
        hint_panel.fill((0, 0, 0, 100))
        self.screen.blit(hint_panel, (SCREEN_WIDTH//2 - 175, SCREEN_HEIGHT - 32))
        
        hint_text = self.small_font.render("← → 移动 | ↑/空格 跳跃 | R 重试", True, (200, 200, 200))
        self.screen.blit(hint_text, (SCREEN_WIDTH//2 - 160, SCREEN_HEIGHT - 30))
    
    def draw_ui_star(self, x, y, color):
        points = []
        for i in range(10):
            radius = 10 if i % 2 == 0 else 5
            angle = math.pi / 2 - i * math.pi / 5
            px = x + radius * math.cos(angle)
            py = y + radius * math.sin(angle)
            points.append((px, py))
        pygame.draw.polygon(self.screen, color, points)
        # 添加星星边框使其更清晰
        pygame.draw.polygon(self.screen, (50, 50, 50), points, 1)
    
    def draw_level_complete(self):
        # 渐变背景
        for i in range(SCREEN_HEIGHT):
            color = (min(255, 30 + i//6), min(255, 60 + i//4), min(255, 40 + i//6))
            pygame.draw.line(self.screen, color, (0, i), (SCREEN_WIDTH, i))
        
        self.fade_alpha = min(255, int(255 - self.transition_timer * 255 / 180))
        self.fade_surface.set_alpha(self.fade_alpha)
        self.screen.blit(self.fade_surface, (0, 0))
        
        # 庆祝粒子效果
        if self.transition_timer > 90:
            for i in range(10):
                particle_x = SCREEN_WIDTH//2 + random.randint(-100, 100)
                particle_y = SCREEN_HEIGHT//2 + random.randint(-50, 50)
                pygame.draw.circle(self.screen, (random.randint(100, 255), random.randint(100, 255), random.randint(100, 255)), (particle_x, particle_y), 3)
        
        # 文字阴影
        text_shadow = self.font.render("Level Complete!", True, (0, 100, 0))
        text_shadow_rect = text_shadow.get_rect(center=(SCREEN_WIDTH//2 + 3, SCREEN_HEIGHT//2 + 3))
        self.screen.blit(text_shadow, text_shadow_rect)
        
        text = self.font.render("Level Complete!", True, (100, 255, 100))
        text_rect = text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2))
        self.screen.blit(text, text_rect)
        
        # 下一关提示
        countdown = (self.transition_timer // 60 + 1)
        next_text = self.small_font.render(f"Next level in {countdown}...", True, (200, 255, 200))
        next_rect = next_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 50))
        self.screen.blit(next_text, next_rect)
    
    def draw_game_over(self):
        # 暗色渐变背景
        for i in range(SCREEN_HEIGHT):
            color = (min(255, i//4), min(255, i//6), min(255, i//4))
            pygame.draw.line(self.screen, color, (0, i), (SCREEN_WIDTH, i))
        
        # 标题阴影
        text_shadow = self.font.render("Game Over", True, (100, 0, 0))
        text_shadow_rect = text_shadow.get_rect(center=(SCREEN_WIDTH//2 + 3, SCREEN_HEIGHT//2 - 30 + 3))
        self.screen.blit(text_shadow, text_shadow_rect)
        
        text = self.font.render("Game Over", True, RED)
        text_rect = text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 30))
        self.screen.blit(text, text_rect)
        
        restart_text = self.small_font.render("Press R to restart | Q to quit", True, (200, 200, 200))
        restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 30))
        self.screen.blit(restart_text, restart_rect)
    
    def draw_win(self):
        # 金色庆祝背景
        for i in range(SCREEN_HEIGHT):
            color = (min(255, 50 + i//8), min(255, 50 + i//6), min(255, 20 + i//8))
            pygame.draw.line(self.screen, color, (0, i), (SCREEN_WIDTH, i))
        
        # 庆祝粒子
        for i in range(30):
            particle_x = random.randint(0, SCREEN_WIDTH)
            particle_y = random.randint(0, SCREEN_HEIGHT)
            pygame.draw.circle(self.screen, (random.randint(200, 255), random.randint(150, 255), random.randint(50, 150)), (particle_x, particle_y), 2)
        
        text_shadow = self.font.render("Congratulations!", True, (150, 100, 0))
        text_shadow_rect = text_shadow.get_rect(center=(SCREEN_WIDTH//2 + 3, SCREEN_HEIGHT//2 - 30 + 3))
        self.screen.blit(text_shadow, text_shadow_rect)
        
        text = self.font.render("Congratulations!", True, (255, 215, 0))
        text_rect = text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 50))
        self.screen.blit(text, text_rect)
        
        win_text = self.small_font.render("You've reached the top of Echo Heights!", True, (255, 255, 200))
        win_rect = win_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 10))
        self.screen.blit(win_text, win_rect)
        
        thanks_text = self.small_font.render("Thank you for playing!", True, (200, 200, 200))
        thanks_rect = thanks_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 50))
        self.screen.blit(thanks_text, thanks_rect)
        
        restart_text = self.small_font.render("Press R to restart | Q to quit", True, (255, 255, 150))
        restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 90))
        self.screen.blit(restart_text, restart_rect)
    
    def run(self):
        while True:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)

if __name__ == "__main__":
    game = Game()
    game.run()
