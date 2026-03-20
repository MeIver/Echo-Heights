"""
Echo Heights - 2D Platformer Adventure Game
一个具有重力物理、平台碰撞、动态镜头和关卡推进的平台跳跃游戏

作者：AI Assistant
日期：2022026-03-20
"""

import pygame
import math
import random
import os
from enum import Enum, auto
from typing import List, Tuple, Optional

# =============================================================================
# 游戏配置参数
# =============================================================================

# 窗口设置
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

# 地图设置
TILE_SIZE = 32
MAP_WIDTH = 40
MAP_HEIGHT = 15

# 物理参数
GRAVITY = 0.6
PLAYER_SPEED = 5
JUMP_STRENGTH = -14
FRICTION = 0.8
AIR_RESISTANCE = 0.95

# 时间限制（秒）
LEVEL_TIME = 60

# 颜色定义
COLOR_SKY_TOP = (25, 25, 112)
COLOR_SKY_BOTTOM = (135, 206, 235)
COLOR_GROUND = (101, 67, 33)
COLOR_BRICK = (139, 69, 19)
COLOR_BRICK_HIGHLIGHT = (160, 82, 45)
COLOR_BRICK_DARK = (100, 50, 15)
COLOR_SPIKE = (200, 50, 50)
COLOR_SPIKE_HIGHLIGHT = (255, 80, 80)
COLOR_PLAYER_BODY = (70, 130, 180)
COLOR_PLAYER_HEAD = (255, 220, 177)
COLOR_PLAYER_HAT = (139, 0, 0)
COLOR_KEY = (255, 215, 0)
COLOR_KEY_GLOW = (255, 255, 150)
COLOR_PORTAL_INACTIVE = (80, 80, 80)
COLOR_PORTAL_ACTIVE = (100, 200, 255)
COLOR_PORTAL_GLOW = (150, 230, 255)
COLOR_TEXT = (255, 255, 255)
COLOR_TEXT_SHADOW = (0, 0, 0)
COLOR_PARTICLE = (200, 200, 200)
COLOR_UI_BG = (0, 0, 0, 128)
COLOR_UI_BORDER = (200, 200, 200)

# 瓦片类型
TILE_EMPTY = 0
TILE_BRICK = 1
TILE_SPIKE = 2


# =============================================================================
# 字体工具函数
# =============================================================================

def get_font(size: int) -> pygame.font.Font:
    """获取支持中文的字体"""
    font_paths = [
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/simsun.ttc",
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/msyhbd.ttc",
    ]
    
    for font_path in font_paths:
        if os.path.exists(font_path):
            try:
                return pygame.font.Font(font_path, size)
            except:
                pass
    
    return pygame.font.SysFont("simhei", size)


# =============================================================================
# 游戏状态枚举
# =============================================================================

class GameState(Enum):
    TITLE = auto()
    PLAYING = auto()
    LEVEL_COMPLETE = auto()
    GAME_OVER = auto()
    WIN = auto()


# =============================================================================
# 粒子效果类
# =============================================================================

class Particle:
    def __init__(self, x: float, y: float, vx: float, vy: float, 
                 lifetime: int, color: Tuple[int, int, int], size: int = 3):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.color = color
        self.size = size
        self.alpha = 255
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.1
        self.lifetime -= 1
        self.alpha = int(255 * (self.lifetime / self.max_lifetime))
    
    def draw(self, screen: pygame.Surface, camera_x: int, camera_y: int):
        if self.lifetime > 0:
            surface = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
            color_with_alpha = (*self.color, self.alpha)
            pygame.draw.circle(surface, color_with_alpha, (self.size, self.size), self.size)
            screen.blit(surface, (int(self.x - camera_x - self.size), 
                                  int(self.y - camera_y - self.size)))
    
    def is_alive(self) -> bool:
        return self.lifetime > 0


# =============================================================================
# 玩家类
# =============================================================================

class Player:
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
        self.width = 24
        self.height = 40
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.facing_right = True
        self.jump_cooldown = 0
        self.anim_frame = 0
        
    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(self.x, self.y, self.width, self.height)
    
    def update(self, tilemap: 'TileMap', keys: dict):
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.vx = -PLAYER_SPEED
            self.facing_right = False
            self.anim_frame += 1
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.vx = PLAYER_SPEED
            self.facing_right = True
            self.anim_frame += 1
        else:
            if self.on_ground:
                self.vx *= FRICTION
            else:
                self.vx *= AIR_RESISTANCE
            self.anim_frame = 0
        
        self.jump_cooldown = max(0, self.jump_cooldown - 1)
        if (keys[pygame.K_UP] or keys[pygame.K_SPACE] or keys[pygame.K_w]) and self.on_ground and self.jump_cooldown == 0:
            self.vy = JUMP_STRENGTH
            self.on_ground = False
            self.jump_cooldown = 10
            return True
        
        self.vy += GRAVITY
        self.vy = min(self.vy, 15)
        self._move_and_collide(tilemap)
        return False
    
    def _move_and_collide(self, tilemap: 'TileMap'):
        self.x += self.vx
        rect = self.get_rect()
        
        for tile in tilemap.get_colliding_tiles(rect):
            if tile.type == TILE_BRICK:
                if self.vx > 0:
                    self.x = tile.rect.left - self.width
                    self.vx = 0
                elif self.vx < 0:
                    self.x = tile.rect.right
                    self.vx = 0
        
        self.y += self.vy
        self.on_ground = False
        rect = self.get_rect()
        
        for tile in tilemap.get_colliding_tiles(rect):
            if tile.type == TILE_BRICK:
                if self.vy > 0:
                    self.y = tile.rect.top - self.height
                    self.vy = 0
                    self.on_ground = True
                elif self.vy < 0:
                    self.y = tile.rect.bottom
                    self.vy = 0
    
    def check_spike_collision(self, tilemap: 'TileMap') -> bool:
        rect = self.get_rect()
        for tile in tilemap.get_colliding_tiles(rect):
            if tile.type == TILE_SPIKE:
                return True
        return False
    
    def is_out_of_bounds(self) -> bool:
        return self.y > MAP_HEIGHT * TILE_SIZE + 100
    
    def draw(self, screen: pygame.Surface, camera_x: int, camera_y: int):
        draw_x = int(self.x - camera_x)
        draw_y = int(self.y - camera_y)
        
        body_color = COLOR_PLAYER_BODY
        head_color = COLOR_PLAYER_HEAD
        hat_color = COLOR_PLAYER_HAT
        
        body_rect = pygame.Rect(draw_x + 4, draw_y + 12, 16, 20)
        pygame.draw.rect(screen, body_color, body_rect, border_radius=3)
        pygame.draw.rect(screen, (40, 80, 120), body_rect, 1, border_radius=3)
        
        head_rect = pygame.Rect(draw_x + 6, draw_y, 12, 12)
        pygame.draw.rect(screen, head_color, head_rect, border_radius=2)
        pygame.draw.rect(screen, (200, 180, 150), head_rect, 1, border_radius=2)
        
        hat_rect = pygame.Rect(draw_x + 4, draw_y - 2, 16, 6)
        pygame.draw.rect(screen, hat_color, hat_rect, border_radius=1)
        pygame.draw.rect(screen, (100, 0, 0), hat_rect, 1, border_radius=1)
        
        hat_brim_rect = pygame.Rect(draw_x + 2, draw_y + 2, 20, 3)
        pygame.draw.rect(screen, hat_color, hat_brim_rect, border_radius=1)
        
        eye_x = draw_x + 14 if self.facing_right else draw_x + 10
        pygame.draw.circle(screen, (0, 0, 0), (eye_x, draw_y + 5), 2)
        
        leg_offset = (self.anim_frame // 5) % 2
        leg_color = (40, 40, 40)
        
        if abs(self.vx) > 0.1:
            pygame.draw.rect(screen, leg_color, (draw_x + 4, draw_y + 30 + leg_offset * 3, 6, 10))
            pygame.draw.rect(screen, leg_color, (draw_x + 14, draw_y + 30 + (1 - leg_offset) * 3, 6, 10))
        else:
            pygame.draw.rect(screen, leg_color, (draw_x + 4, draw_y + 30, 6, 10))
            pygame.draw.rect(screen, leg_color, (draw_x + 14, draw_y + 30, 6, 10))


# =============================================================================
# 瓦片类
# =============================================================================

class Tile:
    def __init__(self, x: int, y: int, tile_type: int):
        self.rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
        self.type = tile_type
        self.x = x
        self.y = y


# =============================================================================
# 地图类
# =============================================================================

class TileMap:
    def __init__(self, map_data: List[List[int]]):
        self.tiles: List[Tile] = []
        self.width = len(map_data[0]) if map_data else 0
        self.height = len(map_data)
        
        for y, row in enumerate(map_data):
            for x, tile_type in enumerate(row):
                if tile_type != TILE_EMPTY:
                    self.tiles.append(Tile(x, y, tile_type))
    
    def get_colliding_tiles(self, rect: pygame.Rect) -> List[Tile]:
        colliding = []
        for tile in self.tiles:
            if tile.rect.colliderect(rect):
                colliding.append(tile)
        return colliding
    
    def draw(self, screen: pygame.Surface, camera_x: int, camera_y: int):
        for tile in self.tiles:
            draw_x = tile.rect.x - camera_x
            draw_y = tile.rect.y - camera_y
            
            if draw_x < -TILE_SIZE or draw_x > SCREEN_WIDTH or draw_y < -TILE_SIZE or draw_y > SCREEN_HEIGHT:
                continue
            
            if tile.type == TILE_BRICK:
                base_color = COLOR_BRICK
                highlight = COLOR_BRICK_HIGHLIGHT
                dark = COLOR_BRICK_DARK
                
                pygame.draw.rect(screen, base_color, (draw_x, draw_y, TILE_SIZE, TILE_SIZE))
                
                pygame.draw.rect(screen, highlight, (draw_x, draw_y, TILE_SIZE, 4))
                pygame.draw.rect(screen, highlight, (draw_x, draw_y, 4, TILE_SIZE))
                
                pygame.draw.rect(screen, dark, (draw_x, draw_y + TILE_SIZE - 4, TILE_SIZE, 4))
                pygame.draw.rect(screen, dark, (draw_x + TILE_SIZE - 4, draw_y, 4, TILE_SIZE))
                
                pygame.draw.rect(screen, (80, 40, 10), (draw_x, draw_y, TILE_SIZE, TILE_SIZE), 1)
                
                for i in range(1, 3):
                    line_y = draw_y + i * (TILE_SIZE // 3)
                    pygame.draw.line(screen, (100, 50, 15), (draw_x + 2, line_y), (draw_x + TILE_SIZE - 2, line_y), 1)
                
            elif tile.type == TILE_SPIKE:
                points = [
                    (draw_x + TILE_SIZE // 2, draw_y),
                    (draw_x + TILE_SIZE, draw_y + TILE_SIZE),
                    (draw_x, draw_y + TILE_SIZE)
                ]
                pygame.draw.polygon(screen, COLOR_SPIKE, points)
                pygame.draw.polygon(screen, COLOR_SPIKE_HIGHLIGHT, points, 2)
                
                inner_points = [
                    (draw_x + TILE_SIZE // 2, draw_y + 5),
                    (draw_x + TILE_SIZE - 5, draw_y + TILE_SIZE - 3),
                    (draw_x + 5, draw_y + TILE_SIZE - 3)
                ]
                pygame.draw.polygon(screen, (255, 100, 100), inner_points)


# =============================================================================
# 收集品类
# =============================================================================

class Collectible:
    def __init__(self, x: int, y: int):
        self.x = x * TILE_SIZE + TILE_SIZE // 2
        self.y = y * TILE_SIZE + TILE_SIZE // 2
        self.collected = False
        self.float_offset = random.uniform(0, 2 * math.pi)
        self.glow_time = 0
    
    def update(self):
        self.glow_time += 1
    
    def draw(self, screen: pygame.Surface, camera_x: int, camera_y: int):
        if self.collected:
            return
        
        draw_x = int(self.x - camera_x)
        draw_y = int(self.y - camera_y + math.sin(self.float_offset + self.glow_time / 20) * 3)
        
        glow_size = 20 + int(math.sin(self.glow_time / 15) * 5)
        for i in range(3, 0, -1):
            alpha = 30 + i * 20
            surface = pygame.Surface((glow_size * 2, glow_size * 2), pygame.SRCALPHA)
            pygame.draw.circle(surface, (*COLOR_KEY_GLOW, alpha), (glow_size, glow_size), glow_size - i * 3)
            screen.blit(surface, (draw_x - glow_size, draw_y - glow_size))
        
        size = 10
        points = []
        for i in range(10):
            angle = math.pi / 2 + i * math.pi / 5
            radius = size if i % 2 == 0 else size // 2
            px = draw_x + math.cos(angle) * radius
            py = draw_y - math.sin(angle) * radius
            points.append((px, py))
        
        pygame.draw.polygon(screen, COLOR_KEY, points)
        pygame.draw.polygon(screen, (255, 255, 200), points, 2)
        
        pygame.draw.circle(screen, (255, 255, 150), (draw_x, draw_y), 4)
    
    def check_collision(self, player: Player) -> bool:
        if self.collected:
            return False
        
        key_rect = pygame.Rect(self.x - 12, self.y - 12, 24, 24)
        if key_rect.colliderect(player.get_rect()):
            self.collected = True
            return True
        return False


# =============================================================================
# 传送门类
# =============================================================================

class Portal:
    def __init__(self, x: int, y: int):
        # 传送门位置：x是格子坐标，y是格子坐标
        # 传送门底部与地板对齐，拱门向上延伸
        self.x = x * TILE_SIZE + TILE_SIZE // 2
        self.y = y * TILE_SIZE  # 底部Y坐标（与地板平齐）
        self.active = False
        self.pulse_time = 0
        self.frame = 0
    
    def update(self):
        self.pulse_time += 1
        self.frame += 1
    
    def draw(self, screen: pygame.Surface, camera_x: int, camera_y: int):
        draw_x = int(self.x - camera_x)
        draw_y = int(self.y - camera_y)  # 这是底部位置
        
        color = COLOR_PORTAL_ACTIVE if self.active else COLOR_PORTAL_INACTIVE
        glow_color = COLOR_PORTAL_GLOW if self.active else (150, 150, 150)
        
        # 拱门尺寸
        arch_width = 44
        arch_height = 56
        pillar_width = 10
        pillar_height = 24
        
        # 绘制光晕效果（在拱门后面）
        if self.active:
            pulse = 1 + math.sin(self.pulse_time / 10) * 0.15
            for i in range(4, 0, -1):
                alpha = 40 + i * 25
                radius = int((arch_width // 2 + i * 6) * pulse)
                surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
                pygame.draw.ellipse(surface, (*glow_color, alpha), (0, 0, radius * 2, radius * 2))
                # 光晕中心在拱门半高处
                screen.blit(surface, (draw_x - radius, draw_y - pillar_height - arch_height // 2 - radius // 2))
        
        self._draw_arch(screen, draw_x, draw_y, arch_width, arch_height, 
                       pillar_width, pillar_height, color, glow_color)
    
    def _draw_arch(self, screen: pygame.Surface, x: int, y: int, 
                   arch_width: int, arch_height: int, pillar_width: int, pillar_height: int,
                   color: Tuple[int, int, int], glow_color: Tuple[int, int, int]):
        """
        绘制真正的石拱门结构
        y: 底部位置（与地板平齐）
        拱门从底部向上延伸
        """
        # 石柱从底部向上
        left_pillar_x = x - arch_width // 2
        right_pillar_x = x + arch_width // 2 - pillar_width
        pillar_top_y = y - pillar_height
        
        # 石柱颜色
        stone_base = (100, 100, 110)
        stone_light = (130, 130, 140)
        stone_dark = (70, 70, 80)
        
        # 绘制左石柱（带层次感）
        # 主体
        pygame.draw.rect(screen, stone_base, 
                        (left_pillar_x, pillar_top_y, pillar_width, pillar_height))
        # 高光
        pygame.draw.rect(screen, stone_light, 
                        (left_pillar_x, pillar_top_y, 3, pillar_height))
        # 阴影
        pygame.draw.rect(screen, stone_dark, 
                        (left_pillar_x + pillar_width - 3, pillar_top_y, 3, pillar_height))
        # 边框
        pygame.draw.rect(screen, (50, 50, 60), 
                        (left_pillar_x, pillar_top_y, pillar_width, pillar_height), 2)
        
        # 绘制右石柱
        pygame.draw.rect(screen, stone_base, 
                        (right_pillar_x, pillar_top_y, pillar_width, pillar_height))
        pygame.draw.rect(screen, stone_light, 
                        (right_pillar_x, pillar_top_y, 3, pillar_height))
        pygame.draw.rect(screen, stone_dark, 
                        (right_pillar_x + pillar_width - 3, pillar_top_y, 3, pillar_height))
        pygame.draw.rect(screen, (50, 50, 60), 
                        (right_pillar_x, pillar_top_y, pillar_width, pillar_height), 2)
        
        # 石柱上的石块纹理
        for i in range(2):
            block_y = pillar_top_y + i * (pillar_height // 2)
            # 左柱石块线
            pygame.draw.line(screen, (60, 60, 70), 
                           (left_pillar_x + 2, block_y + pillar_height // 4),
                           (left_pillar_x + pillar_width - 2, block_y + pillar_height // 4), 1)
            # 右柱石块线
            pygame.draw.line(screen, (60, 60, 70), 
                           (right_pillar_x + 2, block_y + pillar_height // 4),
                           (right_pillar_x + pillar_width - 2, block_y + pillar_height // 4), 1)
        
        # 绘制拱门顶部（半圆形）
        arch_top_y = pillar_top_y  # 拱门顶部与石柱顶部对齐
        arch_center_y = arch_top_y - arch_height // 2
        
        # 拱门厚度
        arch_thickness = 8
        
        # 绘制拱门主体（半圆环）
        # 外半圆
        outer_rect = pygame.Rect(x - arch_width // 2, arch_top_y - arch_height, 
                                arch_width, arch_height)
        # 内半圆（挖空）
        inner_rect = pygame.Rect(x - arch_width // 2 + arch_thickness, 
                                arch_top_y - arch_height + arch_thickness,
                                arch_width - arch_thickness * 2, 
                                arch_height - arch_thickness)
        
        # 创建半圆表面
        arch_surface = pygame.Surface((arch_width, arch_height), pygame.SRCALPHA)
        # 绘制实心半圆
        pygame.draw.ellipse(arch_surface, stone_base, (0, 0, arch_width, arch_height))
        # 挖空内部（只保留上半部分作为拱门）
        pygame.draw.ellipse(arch_surface, (0, 0, 0, 0), 
                          (arch_thickness, arch_thickness, 
                           arch_width - arch_thickness * 2, 
                           arch_height - arch_thickness))
        # 只显示上半部分
        screen.blit(arch_surface, (x - arch_width // 2, arch_top_y - arch_height))
        
        # 绘制拱门边框
        pygame.draw.arc(screen, (50, 50, 60), outer_rect, math.pi, 0, 2)
        pygame.draw.arc(screen, (80, 80, 90), inner_rect, math.pi, 0, 2)
        
        # 拱门高光
        pygame.draw.arc(screen, stone_light, 
                       pygame.Rect(x - arch_width // 2 + 2, arch_top_y - arch_height + 2,
                                  arch_width - 4, arch_height - 4), 
                       math.pi, 0, 2)
        
        # 绘制传送门能量核心（在拱门内部）
        center_y = arch_top_y - arch_height // 2
        
        if self.active:
            # 激活状态：旋转的能量粒子
            for i in range(8):
                angle = self.frame / 12 + i * (math.pi / 4)
                radius_x = 8 + math.sin(self.frame / 15 + i) * 3
                radius_y = 12 + math.cos(self.frame / 15 + i) * 4
                px = x + math.cos(angle) * radius_x
                py = center_y + math.sin(angle) * radius_y
                size = 3 + int(math.sin(self.frame / 8 + i) * 1.5)
                pygame.draw.circle(screen, glow_color, (int(px), int(py)), size)
                pygame.draw.circle(screen, (255, 255, 255), (int(px), int(py)), size // 2)
            
            # 中心核心
            core_pulse = 1 + math.sin(self.frame / 10) * 0.2
            core_size = int(6 * core_pulse)
            pygame.draw.circle(screen, glow_color, (x, int(center_y)), core_size)
            pygame.draw.circle(screen, (255, 255, 255), (x, int(center_y)), core_size // 2)
        else:
            # 未激活状态：暗淡的能量点
            for i in range(4):
                angle = self.frame / 40 + i * (math.pi / 2)
                px = x + math.cos(angle) * 6
                py = center_y + math.sin(angle) * 8
                pygame.draw.circle(screen, (100, 100, 110), (int(px), int(py)), 2)
    
    def check_collision(self, player: Player) -> bool:
        if not self.active:
            return False
        # 碰撞检测区域：拱门内部区域
        portal_rect = pygame.Rect(self.x - 15, self.y - 50, 30, 50)
        player_center_x = player.x + player.width // 2
        player_center_y = player.y + player.height // 2
        player_rect = pygame.Rect(player_center_x - 10, player_center_y - 15, 20, 30)
        return portal_rect.colliderect(player_rect)


# =============================================================================
# 相机类
# =============================================================================

class Camera:
    def __init__(self, map_width: int, map_height: int):
        self.x = 0
        self.y = 0
        self.map_width = map_width * TILE_SIZE
        self.map_height = map_height * TILE_SIZE
    
    def update(self, target_x: float, target_y: float):
        target_camera_x = target_x - SCREEN_WIDTH // 2
        target_camera_y = target_y - SCREEN_HEIGHT // 2
        
        self.x = max(0, min(target_camera_x, self.map_width - SCREEN_WIDTH))
        self.y = max(0, min(target_camera_y, self.map_height - SCREEN_HEIGHT))
        
        if self.map_width < SCREEN_WIDTH:
            self.x = -(SCREEN_WIDTH - self.map_width) // 2
        if self.map_height < SCREEN_HEIGHT:
            self.y = -(SCREEN_HEIGHT - self.map_height) // 2
    
    def apply(self, x: float, y: float) -> Tuple[int, int]:
        return (int(x - self.x), int(y - self.y))


# =============================================================================
# 关卡数据
# =============================================================================

LEVELS = [
    {
        "map": [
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
            [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
        ],
        "keys": [(10, 11), (20, 10), (30, 9)],
        "portal": (35, 14),
        "player_start": (3, 11)
    },
    {
        "map": [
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
            [1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [1,1,1,0,0,0,0,0,0,0,1,1,1,1,0,0,0,0,0,0,0,1,1,1,1,0,0,0,0,0,0,0,1,1,1,1,0,0,0,0],
            [1,1,1,1,0,0,0,0,1,1,1,1,1,1,1,1,0,0,0,0,1,1,1,1,1,1,0,0,0,0,1,1,1,1,1,1,1,1,0,0],
            [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
        ],
        "keys": [(7, 10), (18, 11), (28, 10)],
        "portal": (38, 14),
        "player_start": (2, 10)
    },
    {
        "map": [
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
            [1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [1,1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [1,1,1,1,1,1,0,2,2,0,1,1,1,0,2,2,0,1,1,1,0,2,2,0,1,1,1,0,2,2,0,1,1,1,0,2,2,0,0,0],
            [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
        ],
        "keys": [(10, 9), (20, 8), (30, 7)],
        "portal": (38, 14),
        "player_start": (2, 9)
    },
    {
        "map": [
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
            [1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
            [1,1,1,1,1,0,2,2,0,1,1,0,2,2,0,1,1,0,2,2,0,1,1,0,2,2,0,1,1,0,2,2,0,1,1,0,2,2,0,0],
            [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
        ],
        "keys": [(8, 8), (18, 7), (28, 6)],
        "portal": (38, 14),
        "player_start": (2, 10)
    },
]


# =============================================================================
# 游戏主类
# =============================================================================

class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Echo Heights - 失落高塔的冒险")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        
        self.font_large = get_font(72)
        self.font_medium = get_font(48)
        self.font_small = get_font(36)
        self.font_tiny = get_font(24)
        
        self.state = GameState.TITLE
        self.current_level = 0
        self.time_remaining = LEVEL_TIME
        self.fade_alpha = 0
        self.level_complete_timer = 0
        
        self.player: Optional[Player] = None
        self.tilemap: Optional[TileMap] = None
        self.camera: Optional[Camera] = None
        self.keys: List[Collectible] = []
        self.portal: Optional[Portal] = None
        self.particles: List[Particle] = []
        
        self._load_level(0)
    
    def _load_level(self, level_index: int):
        if level_index >= len(LEVELS):
            self.state = GameState.WIN
            return
        
        self.current_level = level_index
        level_data = LEVELS[level_index]
        
        self.tilemap = TileMap(level_data["map"])
        
        start_x, start_y = level_data["player_start"]
        self.player = Player(start_x * TILE_SIZE, start_y * TILE_SIZE)
        
        self.camera = Camera(self.tilemap.width, self.tilemap.height)
        
        self.keys = [Collectible(x, y) for x, y in level_data["keys"]]
        
        portal_x, portal_y = level_data["portal"]
        self.portal = Portal(portal_x, portal_y)
        
        self.time_remaining = LEVEL_TIME
        self.fade_alpha = 0
        self.particles = []
    
    def _spawn_jump_particles(self, x: float, y: float):
        for _ in range(5):
            vx = random.uniform(-2, 2)
            vy = random.uniform(-1, -3)
            particle = Particle(x, y, vx, vy, 20, COLOR_PARTICLE, random.randint(2, 4))
            self.particles.append(particle)
    
    def _spawn_collect_particles(self, x: float, y: float):
        for _ in range(12):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(2, 6)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            particle = Particle(x, y, vx, vy, 35, COLOR_KEY, random.randint(3, 6))
            self.particles.append(particle)
    
    def _draw_gradient_background(self):
        for y in range(SCREEN_HEIGHT):
            ratio = y / SCREEN_HEIGHT
            r = int(COLOR_SKY_TOP[0] * (1 - ratio) + COLOR_SKY_BOTTOM[0] * ratio)
            g = int(COLOR_SKY_TOP[1] * (1 - ratio) + COLOR_SKY_BOTTOM[1] * ratio)
            b = int(COLOR_SKY_TOP[2] * (1 - ratio) + COLOR_SKY_BOTTOM[2] * ratio)
            pygame.draw.line(self.screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))
    
    def handle_events(self) -> bool:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            if event.type == pygame.KEYDOWN:
                if self.state == GameState.TITLE:
                    self.state = GameState.PLAYING
                
                elif self.state == GameState.GAME_OVER:
                    if event.key == pygame.K_r:
                        self._load_level(self.current_level)
                        self.state = GameState.PLAYING
                    elif event.key == pygame.K_q:
                        return False
                
                elif self.state == GameState.WIN:
                    if event.key == pygame.K_r:
                        self._load_level(0)
                        self.state = GameState.TITLE
                    elif event.key == pygame.K_q:
                        return False
                
                elif self.state == GameState.PLAYING:
                    if event.key == pygame.K_r:
                        self._load_level(self.current_level)
        
        return True
    
    def update(self):
        if self.state == GameState.PLAYING:
            keys = pygame.key.get_pressed()
            
            jumped = self.player.update(self.tilemap, keys)
            if jumped:
                self._spawn_jump_particles(self.player.x + self.player.width // 2, 
                                          self.player.y + self.player.height)
            
            if self.player.check_spike_collision(self.tilemap):
                self.state = GameState.GAME_OVER
                return
            
            if self.player.is_out_of_bounds():
                self.state = GameState.GAME_OVER
                return
            
            self.camera.update(self.player.x + self.player.width // 2, 
                             self.player.y + self.player.height // 2)
            
            for key in self.keys:
                if key.check_collision(self.player):
                    self._spawn_collect_particles(key.x, key.y)
            
            all_keys_collected = all(key.collected for key in self.keys)
            self.portal.active = all_keys_collected
            self.portal.update()
            
            if self.portal.check_collision(self.player):
                self.state = GameState.LEVEL_COMPLETE
                self.level_complete_timer = 180
            
            for particle in self.particles:
                particle.update()
            self.particles = [p for p in self.particles if p.is_alive()]
            
            self.time_remaining -= 1 / FPS
            if self.time_remaining <= 0:
                self.time_remaining = 0
                self.state = GameState.GAME_OVER
        
        elif self.state == GameState.LEVEL_COMPLETE:
            self.fade_alpha = min(255, self.fade_alpha + 5)
            
            for particle in self.particles:
                particle.update()
            self.particles = [p for p in self.particles if p.is_alive()]
            
            self.level_complete_timer -= 1
            if self.level_complete_timer <= 0:
                if self.current_level + 1 < len(LEVELS):
                    self._load_level(self.current_level + 1)
                    self.state = GameState.PLAYING
                else:
                    self.state = GameState.WIN
    
    def draw(self):
        self._draw_gradient_background()
        
        if self.state == GameState.TITLE:
            self._draw_title_screen()
        elif self.state == GameState.PLAYING:
            self._draw_game()
        elif self.state == GameState.LEVEL_COMPLETE:
            self._draw_game()
            self._draw_fade_overlay()
            self._draw_level_complete()
        elif self.state == GameState.GAME_OVER:
            self._draw_game()
            self._draw_game_over()
        elif self.state == GameState.WIN:
            self._draw_win_screen()
        
        pygame.display.flip()
    
    def _draw_game(self):
        camera_x = int(self.camera.x)
        camera_y = int(self.camera.y)
        
        self.tilemap.draw(self.screen, camera_x, camera_y)
        
        for key in self.keys:
            key.draw(self.screen, camera_x, camera_y)
        
        self.portal.draw(self.screen, camera_x, camera_y)
        
        for particle in self.particles:
            particle.draw(self.screen, camera_x, camera_y)
        
        self.player.draw(self.screen, camera_x, camera_y)
        
        self._draw_ui()
    
    def _draw_ui(self):
        panel_height = 55
        panel_surface = pygame.Surface((SCREEN_WIDTH, panel_height), pygame.SRCALPHA)
        panel_surface.fill(COLOR_UI_BG)
        self.screen.blit(panel_surface, (0, 0))
        pygame.draw.line(self.screen, COLOR_UI_BORDER, (0, panel_height), (SCREEN_WIDTH, panel_height), 2)
        
        minutes = int(self.time_remaining) // 60
        seconds = int(self.time_remaining) % 60
        time_text = f"{minutes:02d}:{seconds:02d}"
        
        if self.time_remaining < 10:
            time_color = (255, 100, 100) if pygame.time.get_ticks() % 500 < 250 else (255, 50, 50)
        else:
            time_color = COLOR_TEXT
        
        # 时间显示框 - 使用更大的方框避免字体超出
        time_box = pygame.Rect(SCREEN_WIDTH // 2 - 70, 6, 140, 42)
        pygame.draw.rect(self.screen, (0, 0, 0, 100), time_box, border_radius=6)
        pygame.draw.rect(self.screen, COLOR_UI_BORDER, time_box, 2, border_radius=6)
        # 调整文字Y坐标使其在框内居中
        self._draw_text_with_shadow(time_text, self.font_medium, 
                                   (SCREEN_WIDTH // 2, 28), time_color)
        
        collected = sum(1 for key in self.keys if key.collected)
        total = len(self.keys)
        
        # 钥匙显示框 - 调整位置和大小
        key_box_width = 130
        key_box_height = 42
        key_x = SCREEN_WIDTH - key_box_width - 15
        key_box = pygame.Rect(key_x, 6, key_box_width, key_box_height)
        pygame.draw.rect(self.screen, (0, 0, 0, 100), key_box, border_radius=6)
        pygame.draw.rect(self.screen, COLOR_UI_BORDER, key_box, 2, border_radius=6)
        
        # 星星绘制在文字左侧，不遮挡
        star_color = COLOR_KEY if collected == total else (150, 150, 150)
        self._draw_mini_star(key_x + 20, 28, 10, star_color)
        
        key_text = f"{collected}/{total}"
        self._draw_text_with_shadow(key_text, self.font_small, 
                                   (key_x + 75, 28), star_color)
        
        # 关卡显示框 - 调整大小
        level_box_width = 130
        level_box_height = 42
        level_box = pygame.Rect(15, 6, level_box_width, level_box_height)
        pygame.draw.rect(self.screen, (0, 0, 0, 100), level_box, border_radius=6)
        pygame.draw.rect(self.screen, COLOR_UI_BORDER, level_box, 2, border_radius=6)
        
        level_text = f"第 {self.current_level + 1}/{len(LEVELS)} 关"
        self._draw_text_with_shadow(level_text, self.font_small, 
                                   (15 + level_box_width // 2, 28), COLOR_TEXT)
    
    def _draw_mini_star(self, x: int, y: int, size: int, color: Tuple[int, int, int]):
        points = []
        for i in range(10):
            angle = math.pi / 2 + i * math.pi / 5
            radius = size if i % 2 == 0 else size // 2
            px = x + math.cos(angle) * radius
            py = y - math.sin(angle) * radius
            points.append((px, py))
        pygame.draw.polygon(self.screen, color, points)
        pygame.draw.polygon(self.screen, (200, 170, 0), points, 1)
    
    def _draw_title_screen(self):
        for i in range(5):
            alpha = 30 + i * 10
            size = 100 + i * 50
            surface = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            pygame.draw.circle(surface, (100, 150, 255, alpha), (size, size), size)
            self.screen.blit(surface, (SCREEN_WIDTH // 2 - size, 150 - size // 2))
        
        title_text = "Echo Heights"
        for offset in range(10, 0, -2):
            glow_surface = self.font_large.render(title_text, True, (100, 150, 255))
            glow_rect = glow_surface.get_rect(center=(SCREEN_WIDTH // 2, 180))
            glow_surface.set_alpha(50)
            scaled = pygame.transform.scale(glow_surface, 
                                          (glow_rect.width + offset * 2, glow_rect.height + offset * 2))
            self.screen.blit(scaled, (glow_rect.centerx - scaled.get_width() // 2, 
                                     glow_rect.centery - scaled.get_height() // 2))
        
        self._draw_text_with_shadow(title_text, self.font_large, 
                                   (SCREEN_WIDTH // 2, 180), (100, 200, 255))
        
        subtitle_text = "失落高塔的冒险"
        self._draw_text_with_shadow(subtitle_text, self.font_medium, 
                                   (SCREEN_WIDTH // 2, 260), (220, 220, 220))
        
        if pygame.time.get_ticks() % 1000 < 500:
            hint_text = "按任意键开始游戏"
            hint_surface = self.font_small.render(hint_text, True, (255, 255, 200))
            hint_rect = hint_surface.get_rect(center=(SCREEN_WIDTH // 2, 380))
            padding = 20
            box_rect = hint_rect.inflate(padding * 2, padding)
            pygame.draw.rect(self.screen, (0, 0, 0, 150), box_rect, border_radius=10)
            pygame.draw.rect(self.screen, (200, 200, 200), box_rect, 2, border_radius=10)
            self.screen.blit(hint_surface, hint_rect)
        
        controls_text = "方向键/AD移动 | 上方向键/空格/W跳跃 | R重新开始"
        self._draw_text_with_shadow(controls_text, self.font_tiny, 
                                   (SCREEN_WIDTH // 2, 480), (150, 150, 150))
    
    def _draw_level_complete(self):
        text = "关卡完成!"
        self._draw_text_with_shadow(text, self.font_large, 
                                   (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2), 
                                   (100, 255, 100))
    
    def _draw_game_over(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))
        
        text = "游戏结束"
        self._draw_text_with_shadow(text, self.font_large, 
                                   (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 60), 
                                   (255, 80, 80))
        
        restart_text = "按 R 重新开始"
        quit_text = "按 Q 退出"
        
        restart_surface = self.font_small.render(restart_text, True, COLOR_TEXT)
        restart_rect = restart_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20))
        restart_box = restart_rect.inflate(30, 15)
        pygame.draw.rect(self.screen, (50, 50, 50, 200), restart_box, border_radius=8)
        pygame.draw.rect(self.screen, (150, 150, 150), restart_box, 2, border_radius=8)
        self.screen.blit(restart_surface, restart_rect)
        
        quit_surface = self.font_small.render(quit_text, True, COLOR_TEXT)
        quit_rect = quit_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 70))
        quit_box = quit_rect.inflate(30, 15)
        pygame.draw.rect(self.screen, (50, 50, 50, 200), quit_box, border_radius=8)
        pygame.draw.rect(self.screen, (150, 150, 150), quit_box, 2, border_radius=8)
        self.screen.blit(quit_surface, quit_rect)
    
    def _draw_win_screen(self):
        for y in range(SCREEN_HEIGHT):
            ratio = y / SCREEN_HEIGHT
            r = int(20 * (1 - ratio) + 40 * ratio)
            g = int(20 * (1 - ratio) + 30 * ratio)
            b = int(40 * (1 - ratio) + 60 * ratio)
            pygame.draw.line(self.screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))
        
        for i in range(3):
            alpha = 50 - i * 15
            size = 150 + i * 40
            surface = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            pygame.draw.circle(surface, (255, 215, 0, alpha), (size, size), size)
            self.screen.blit(surface, (SCREEN_WIDTH // 2 - size, 150 - size // 2))
        
        text = "恭喜通关!"
        for offset in range(8, 0, -2):
            glow_surface = self.font_large.render(text, True, (255, 200, 100))
            glow_rect = glow_surface.get_rect(center=(SCREEN_WIDTH // 2, 200))
            glow_surface.set_alpha(60)
            scaled = pygame.transform.scale(glow_surface, 
                                          (glow_rect.width + offset * 2, glow_rect.height + offset * 2))
            self.screen.blit(scaled, (glow_rect.centerx - scaled.get_width() // 2, 
                                     glow_rect.centery - scaled.get_height() // 2))
        
        self._draw_text_with_shadow(text, self.font_large, 
                                   (SCREEN_WIDTH // 2, 200), 
                                   (255, 215, 0))
        
        congrats_text = "你成功逃离了失落高塔!"
        self._draw_text_with_shadow(congrats_text, self.font_medium, 
                                   (SCREEN_WIDTH // 2, 290), 
                                   (220, 220, 220))
        
        restart_text = "按 R 返回主菜单"
        quit_text = "按 Q 退出游戏"
        
        restart_surface = self.font_small.render(restart_text, True, COLOR_TEXT)
        restart_rect = restart_surface.get_rect(center=(SCREEN_WIDTH // 2, 380))
        restart_box = restart_rect.inflate(30, 15)
        pygame.draw.rect(self.screen, (50, 50, 50, 200), restart_box, border_radius=8)
        pygame.draw.rect(self.screen, (150, 150, 150), restart_box, 2, border_radius=8)
        self.screen.blit(restart_surface, restart_rect)
        
        quit_surface = self.font_small.render(quit_text, True, COLOR_TEXT)
        quit_rect = quit_surface.get_rect(center=(SCREEN_WIDTH // 2, 430))
        quit_box = quit_rect.inflate(30, 15)
        pygame.draw.rect(self.screen, (50, 50, 50, 200), quit_box, border_radius=8)
        pygame.draw.rect(self.screen, (150, 150, 150), quit_box, 2, border_radius=8)
        self.screen.blit(quit_surface, quit_rect)
    
    def _draw_fade_overlay(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, self.fade_alpha))
        self.screen.blit(overlay, (0, 0))
    
    def _draw_text_with_shadow(self, text: str, font: pygame.font.Font, 
                               pos: Tuple[int, int], color: Tuple[int, int, int]):
        surface = font.render(text, True, COLOR_TEXT_SHADOW)
        rect = surface.get_rect(center=(pos[0] + 2, pos[1] + 2))
        self.screen.blit(surface, rect)
        
        surface = font.render(text, True, color)
        rect = surface.get_rect(center=pos)
        self.screen.blit(surface, rect)
    
    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        
        pygame.quit()


# =============================================================================
# 主程序入口
# =============================================================================

if __name__ == "__main__":
    game = Game()
    game.run()
