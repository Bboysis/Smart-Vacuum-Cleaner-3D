"""
3D decoration and dust.

Visual only, with two exceptions: plants are furniture (they block the robot
and are registered in the AI's grid by main.py), and DustField tracks where
the dust is so the scene and the AI stay in step.
"""

import random

from ursina import BoxCollider, Entity, Vec3, color, destroy


def rgba(r, g, b, a=255):
    return color.rgba32(r, g, b, a)


DUST_TONES = [
    (150, 118, 82, 255),
    (168, 138, 98, 255),
    (128, 98, 66, 255),
    (186, 160, 122, 255),
    (140, 112, 80, 255),
]


class DustField:
    """Every dust spot is a small cluster of specks on the floor."""

    SPECKS_MIN = 4
    SPECKS_MAX = 6
    FADE_PER_SECOND = 0.02   # a collected spot shrinks to nothing in under a second
    MIN_SCALE = 0.05

    def __init__(self, rng=None):
        self.rng = rng if rng is not None else random.Random()
        self.spots = {}        # cell -> root entity
        self._fading = []

    def add(self, cell, world_position):
        root = Entity(position=world_position, scale=1)
        for _ in range(self.rng.randint(self.SPECKS_MIN, self.SPECKS_MAX)):
            size = self.rng.uniform(0.10, 0.18)
            Entity(
                parent=root,
                model='sphere',
                color=rgba(*self.rng.choice(DUST_TONES)),
                scale=size,
                position=(
                    self.rng.uniform(-0.36, 0.36),
                    size * 0.5,
                    self.rng.uniform(-0.36, 0.36),
                ),
            )
        self.spots[cell] = root
        return root

    def remove(self, cell):
        """The robot collected this spot: let it shrink away."""
        root = self.spots.pop(cell, None)
        if root is not None:
            self._fading.append(root)

    def update(self, dt):
        for root in list(self._fading):
            root.scale = root.scale * (self.FADE_PER_SECOND ** dt)
            if root.scale < self.MIN_SCALE:
                destroy(root)
                self._fading.remove(root)

    def __len__(self):
        return len(self.spots)


def create_plant(position):
    """A potted plant that fills one grid cell. It is a solid obstacle."""
    plant = Entity(position=position)

    plant.collider = BoxCollider(
        plant,
        center=Vec3(0, 0.45, 0),
        size=Vec3(0.6, 0.9, 0.6)
    )

    Entity(parent=plant, model='cylinder', color=rgba(176, 96, 62, 255),
           scale=(0.44, 0.30, 0.44), position=(0, 0.15, 0))
    Entity(parent=plant, model='cylinder', color=rgba(78, 52, 36, 255),
           scale=(0.42, 0.03, 0.42), position=(0, 0.31, 0))

    leaves = [
        ((0.00, 0.62, 0.00), 0.34, (46, 125, 50, 255)),
        ((0.16, 0.52, 0.10), 0.26, (67, 160, 71, 255)),
        ((-0.17, 0.55, -0.06), 0.27, (56, 142, 60, 255)),
        ((0.05, 0.74, -0.14), 0.24, (76, 175, 80, 255)),
        ((-0.10, 0.72, 0.13), 0.22, (61, 150, 66, 255)),
    ]
    for offset, size, tone in leaves:
        Entity(parent=plant, model='sphere', color=rgba(*tone),
               scale=size, position=offset)

    return plant


def create_window(position, rotation_y=0):
    """A window set into a wall: white frame, blue glass, central mullion."""
    root = Entity(position=position, rotation_y=rotation_y)

    Entity(parent=root, model='cube', color=rgba(245, 245, 240, 255),
           scale=(2.5, 1.7, 0.10))
    Entity(parent=root, model='cube', color=rgba(160, 210, 235, 255),
           scale=(2.1, 1.3, 0.12), position=(0, 0, -0.01))
    Entity(parent=root, model='cube', color=rgba(245, 245, 240, 255),
           scale=(0.07, 1.3, 0.14))
    return root


def create_rug(center, size, base):
    """A floor rug with a darker border. Robots can drive over it."""
    x, z = center
    darker = tuple(max(0, int(v * 0.72)) for v in base)

    Entity(model='plane', color=rgba(*darker, 255),
           scale=(size[0] + 0.25, 1, size[1] + 0.25),
           position=(x, 0.016, z))
    return Entity(model='plane', color=rgba(*base, 255),
                  scale=(size[0], 1, size[1]),
                  position=(x, 0.022, z))
