import unittest

import pygame

from src.rendering.camera import Camera


class CameraTest(unittest.TestCase):
    def test_equal_elapsed_time_gives_equal_camera_position(self):
        target = pygame.Rect(254, 170, 12, 12)
        positions = []

        for fps in (30, 60, 120):
            camera = Camera()
            camera.follow(target)
            for _ in range(fps):
                camera.update(1 / fps)
            positions.append((camera.x, camera.y))

        for x, y in positions[1:]:
            self.assertAlmostEqual(x, positions[0][0])
            self.assertAlmostEqual(y, positions[0][1])

    def test_zero_elapsed_time_leaves_camera_in_place(self):
        camera = Camera()
        camera.follow(pygame.Rect(254, 170, 12, 12))
        camera.update(0)
        self.assertEqual((camera.x, camera.y), (0.0, 0.0))
