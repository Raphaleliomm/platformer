"""
Scene — a discrete game state / screen.

Scenes encapsulate a full game mode (e.g. menu, gameplay, pause).
Every scene must implement:
  - handle_event(event)
  - update(dt)
  - draw(surface)

The Game loop delegates to whichever scene is currently active.
"""

from math import ceil, floor

import pygame

from src.rendering.camera import Camera
from src.tilemap.tilemap import Tilemap
from src.entities.entity import Entity
from src.input.handler import InputHandler


class Scene:
    """Abstract base for all scenes."""

    def handle_event(self, event: pygame.event.Event) -> None:
        """Process a single Pygame event."""
        pass

    def update(self, dt: float) -> None:
        """Update game logic for this scene."""
        pass

    def draw(self, surface: pygame.Surface) -> None:
        """Render this scene onto *surface*."""
        pass


class GameplayScene(Scene):
    """
    The main platformer gameplay scene.

    Owns the tilemap, camera, entities, input handler, and
    ties them all together each frame.
    """

    def __init__(self, tilemap: Tilemap) -> None:
        super().__init__()
        self.tilemap = tilemap
        self.camera = Camera()
        self.input = InputHandler()

        # ── Player entity ────────────────────────────────────────────────
        self.player = Entity(
            x=32.0,
            y=32.0,
            width=12,
            height=14,
        )
        # Snap camera to player on start
        self.camera.follow_snap(self.player.rect)

        # ── Additional entities ──────────────────────────────────────────
        self.entities: list[Entity] = []

    # ── Overrides ────────────────────────────────────────────────────────

    def handle_event(self, event: pygame.event.Event) -> None:
        """Let the input handler absorb key-down events for just-pressed checks."""
        pass  # InputHandler polls state, no per-event feeding needed

    def update(self, dt: float) -> None:
        # 1. Update input state
        self.input.update()

        # 2. Player input-driven forces (set velocity, not position yet)
        self._apply_player_input(dt)

        # 3. Apply gravity (integrate acceleration into velocity)
        self._apply_gravity(dt)

        # 4. Move the player on each axis SEPARATELY, resolving collisions
        #    per-axis to get proper wall-sliding and ground landing.
        self._move_and_collide(dt)

        # 5. Update all other entities
        for entity in self.entities:
            entity.update(dt)

        # 6. Camera follow
        self.camera.follow(self.player.rect)
        self.camera.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        # 1. Draw tilemap (background layer)
        self.tilemap.draw(surface, self.camera)

        # 2. Draw entities (player drawn as a cyan rectangle)
        self.player.draw(surface, self.camera)
        for entity in self.entities:
            entity.draw(surface, self.camera)

    # ── Physics Pipeline ─────────────────────────────────────────────────

    def _apply_player_input(self, dt: float) -> None:
        """
        Convert player input into horizontal velocity.
        Does NOT apply gravity — that's done in _apply_gravity.
        """
        from src.core.settings import (
            PLAYER_ACCELERATION,
            PLAYER_MAX_SPEED,
            PLAYER_FRICTION,
        )

        h = self.input.get_horizontal()

        if h != 0:
            # Accelerate
            self.player.vx += h * PLAYER_ACCELERATION * dt
        else:
            # Friction (framerate-independent exponential decay)
            self.player.vx *= pow(1.0 - PLAYER_FRICTION, dt * 60.0)
            if abs(self.player.vx) < 0.5:
                self.player.vx = 0.0

        # Clamp horizontal speed
        self.player.vx = max(
            -PLAYER_MAX_SPEED, min(PLAYER_MAX_SPEED, self.player.vx)
        )

        # Jump
        from src.core.settings import PLAYER_JUMP_VELOCITY
        if self.input.is_action_just_pressed("jump") and self.player.on_ground:
            self.player.vy = PLAYER_JUMP_VELOCITY
            self.player.on_ground = False

    def _apply_gravity(self, dt: float) -> None:
        """
        Apply gravitational acceleration to vertical velocity,
        clamping to terminal velocity.
        """
        from src.core.settings import GRAVITY, MAX_FALL_SPEED

        self.player.vy += GRAVITY * dt
        if self.player.vy > MAX_FALL_SPEED:
            self.player.vy = MAX_FALL_SPEED

    def _move_and_collide(self, dt: float) -> None:
        """
        Move the player on X and Y axes separately, resolving
        collisions with solid tiles after each axis.
        Uses float-based AABB to avoid integer truncation issues.
        """
        p = self.player

        # Query the whole path so a long frame cannot skip a thin obstacle.
        def tiles(x0, y0, x1, y1):
            left, top = floor(x0), floor(y0)
            region = pygame.Rect(left, top, ceil(x1) - left, ceil(y1) - top)
            for rect in self.tilemap.get_solid_rects_in_region(region):
                col, row = self.tilemap.world_to_tile(rect.x, rect.y)
                yield rect, self.tilemap.is_one_way(col, row)

        x = p.x + p.vx * dt
        for rect, one_way in tiles(min(x, p.x) - 1, p.y, max(x, p.x) + p.width + 1, p.y + p.height):
            if one_way:
                continue
            if p.x + p.width <= rect.left <= x + p.width:
                x = rect.left - p.width
                p.vx = 0.0
            elif x <= rect.right <= p.x:
                x = rect.right
                p.vx = 0.0
        p.x = x

        p.on_ground = False
        y = p.y + p.vy * dt
        for rect, one_way in tiles(p.x, min(y, p.y) - 1, p.x + p.width, max(y, p.y) + p.height + 1):
            if p.y + p.height <= rect.top <= y + p.height:
                y = rect.top - p.height
                p.on_ground = True
                p.vy = 0.0
            elif not one_way and y <= rect.bottom <= p.y:
                y = rect.bottom
                p.vy = 0.0
        p.y = y
