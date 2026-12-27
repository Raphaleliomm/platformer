import unittest

import pygame

from src.core.scene import GameplayScene
from src.core.settings import TILE_SIZE as T
from src.tilemap.constants import TILE_AIR, TILE_DIRT, TILE_PLATFORM
from src.tilemap.tilemap import Tilemap


class CollisionTest(unittest.TestCase):
    def setUp(self):
        self.map = Tilemap([[TILE_AIR] * 4 for _ in range(5)])
        self.map.set_tile_id(1, 2, TILE_PLATFORM)
        self.scene = GameplayScene(self.map)
        self.player = self.scene.player
        self.player.x = T + 1

    def test_region_excludes_touching_edges_and_empty_rectangles(self):
        for rect in [(0, T, T, T), (T, 2*T, 0, 3), (0, 2*T, T, T)]:
            self.assertEqual(self.map.get_solid_rects_in_region(pygame.Rect(rect)), [])

    def test_jump_through_then_land(self):
        p = self.player
        p.y = 3*T
        p.vy = -T
        for _ in range(4):
            self.scene._move_and_collide(0.5)
        self.assertEqual(p.y, T)
        self.assertFalse(p.on_ground)
        p.vy = T
        self.scene._move_and_collide(0.5)
        self.assertEqual(p.y + p.height, 2*T)
        self.assertTrue(p.on_ground)
        self.assertEqual(p.vy, 0)

    def test_cross_platform_from_side(self):
        p = self.player
        p.x, p.y, p.vx = 0, 2*T + 1, T
        self.scene._move_and_collide(0.5)
        self.assertEqual(p.x, T/2)
        self.assertFalse(p.on_ground)

    def test_ceiling_stops_upward_velocity(self):
        self.map.set_tile_id(1, 2, TILE_DIRT)
        p = self.player
        p.y, p.vy = 3*T, -10
        self.scene._move_and_collide(0.1)
        self.assertEqual(p.y, 3*T)
        self.assertEqual(p.vy, 0)
        self.assertFalse(p.on_ground)

    def test_long_frame_does_not_skip_floor_or_wall(self):
        p = self.player
        p.y, p.vy = 0, 5*T
        self.scene._move_and_collide(1)
        self.assertTrue(p.on_ground)
        self.assertEqual(p.y + p.height, 2*T)
        self.map.set_tile_id(2, 1, TILE_DIRT)
        p.vx = 5*T
        self.scene._move_and_collide(1)
        self.assertEqual(p.x + p.width, 2*T)
        self.assertEqual(p.vx, 0)
