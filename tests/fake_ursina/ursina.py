"""
Minimal headless stand-in for the parts of the `ursina` API used by main.py.

It does NOT render anything. It records entities, supports axis-aligned box
colliders (with 90-degree yaw handling), and drives the module's update()
and input() functions frame by frame from Ursina.run(), so that the
simulation logic in main.py can be executed and tested without a display.
"""
import math as _math
import time as _time_module
import sys as _sys
import traceback

_ENTITIES = []


class Vec3:
    __slots__ = ("x", "y", "z")

    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x, self.y, self.z = float(x), float(y), float(z)

    def __add__(self, o):
        return Vec3(self.x + o.x, self.y + o.y, self.z + o.z)

    def __sub__(self, o):
        return Vec3(self.x - o.x, self.y - o.y, self.z - o.z)

    def __mul__(self, s):
        return Vec3(self.x * s, self.y * s, self.z * s)

    __rmul__ = __mul__

    def length(self):
        return _math.sqrt(self.x ** 2 + self.y ** 2 + self.z ** 2)

    def normalized(self):
        n = self.length()
        return Vec3(self.x / n, self.y / n, self.z / n) if n else Vec3()

    def __eq__(self, o):
        return isinstance(o, Vec3) and (self.x, self.y, self.z) == (o.x, o.y, o.z)

    def __repr__(self):
        return f"Vec3({self.x:.2f}, {self.y:.2f}, {self.z:.2f})"


class Vec2(tuple):
    def __new__(cls, x=0, y=0):
        return tuple.__new__(cls, (x, y))


def _to_vec3(value):
    if value is None:
        return Vec3()
    if isinstance(value, Vec3):
        return value
    if isinstance(value, (int, float)):
        return Vec3(value, value, value)
    return Vec3(*value)


class _Color:
    def rgba32(self, r, g, b, a=255):
        return (r, g, b, a)

    def rgb32(self, r, g, b):
        return (r, g, b, 255)

    def __getattr__(self, name):
        return name


color = _Color()


class Entity:
    def __init__(self, parent=None, position=None, model=None, color=None,
                 scale=None, rotation_y=0, rotation=None, **kwargs):
        self.parent = parent if isinstance(parent, Entity) else None
        self.position = _to_vec3(position)
        self.model = model
        self.color = color
        self.scale = scale
        self.rotation_y = rotation_y
        self.rotation = rotation
        self.collider = None
        self.enabled = True
        self.destroyed = False
        self.text = None
        for key, value in kwargs.items():
            setattr(self, key, value)
        # Real ursina: collider='box' builds a BoxCollider sized to the model's scale.
        if isinstance(self.collider, str) and self.collider == "box":
            size = _to_vec3(self.scale) if self.scale is not None else Vec3(1, 1, 1)
            self.collider = BoxCollider(self, center=Vec3(), size=size)
        _ENTITIES.append(self)

    def __repr__(self):
        return f"<Entity model={self.model!r} pos={self.position}>"


class Text(Entity):
    def __init__(self, parent=None, text="", position=None, **kwargs):
        super().__init__(parent=parent, position=position, **kwargs)
        self.text = text


class BoxCollider:
    def __init__(self, entity, center=None, size=None):
        self.entity = entity
        self.center = _to_vec3(center)
        self.size = _to_vec3(size)


class _Hit:
    def __init__(self, hit, entity=None):
        self.hit = hit
        self.entity = entity


def _world_box(entity, collider):
    """Axis-aligned world box of a collider (handles 90/270 degree yaw)."""
    yaw = (entity.rotation_y or 0) % 180
    cx, cy, cz = collider.center.x, collider.center.y, collider.center.z
    sx, sy, sz = collider.size.x, collider.size.y, collider.size.z
    if abs(yaw - 90) < 1e-6:
        cx, cz = cz, -cx
        sx, sz = sz, sx
    px, py, pz = entity.position.x, entity.position.y, entity.position.z
    center = (px + cx, py + cy, pz + cz)
    half = (sx / 2, sy / 2, sz / 2)
    return tuple((c - h, c + h) for c, h in zip(center, half))


def _boxes_overlap(a, b, eps=1e-4):
    return all(a_min < b_max - eps and b_min < a_max - eps
               for (a_min, a_max), (b_min, b_max) in zip(a, b))


class _Sky(Entity):
    pass


class _Camera:
    def __init__(self):
        self.parent = None
        self.position = Vec3()
        self.rotation = Vec3()
        self.fov = 90
        self.ui = Entity()


class _Window:
    class _Fps:
        enabled = False

    def __init__(self):
        self.title = ""
        self.fps_counter = _Window._Fps()


camera = _Camera()
window = _Window()
scene = Entity()
time = _time_module  # ursina's `time.dt` is set by the engine; we set it in run()
time.dt = 1 / 60
# Ursina also re-exports the math module through its star import.
math = _math


def Sky(**kwargs):
    return Entity(**kwargs)


def AmbientLight(**kwargs):
    return Entity(**kwargs)


def DirectionalLight(**kwargs):
    return Entity(**kwargs)


class EditorCamera(Entity):
    pass


def destroy(entity):
    if entity in _ENTITIES:
        _ENTITIES.remove(entity)
    entity.destroyed = True
    entity.enabled = False


def _collider_entities(exclude):
    return [e for e in _ENTITIES
            if e is not exclude and e.enabled and e.collider is not None]


class _Robot(Entity):
    def intersects(self):
        own = self.collider
        if own is None:
            return _Hit(False)
        own_box = _world_box(self, own)
        for other in _collider_entities(self):
            if _boxes_overlap(own_box, _world_box(other, other.collider)):
                return _Hit(True, other)
        return _Hit(False)


# Entities whose `intersects()` is used must support it: make all entities do so.
def _entity_intersects(self):
    return _Robot.intersects(self)


Entity.intersects = _entity_intersects


LAST_APP = None


class Ursina:
    """Headless app: run() drives the calling module's update() and input()."""

    max_frames = 400_000
    frame_dt = 1 / 60
    on_frame = None  # optional hook(frame_index, module_globals) for scripted tests

    def __init__(self, *args, **kwargs):
        global LAST_APP
        LAST_APP = self
        self.frames = 0
        self.stop_reason = "not run"
        self.exception = None

    def run(self):
        caller_globals = _sys._getframe(1).f_globals
        update = caller_globals.get("update")
        keys = caller_globals.get("input")
        self.frames = 0
        self.stop_reason = "max frames reached"
        self.exception = None
        try:
            while self.frames < self.max_frames:
                time.dt = self.frame_dt
                if self.on_frame:
                    self.on_frame(self.frames, caller_globals)
                if update:
                    update()
                self.frames += 1
                sim = caller_globals.get("simulation")
                if sim is not None and sim.status != "running":
                    self.stop_reason = f"simulation status = {sim.status}"
                    break
                if caller_globals.get("autonomous_running") is False:
                    self.stop_reason = "autonomous_running became False"
                    break
        except Exception as exc:  # report, do not hide
            self.exception = exc
            self.trace = traceback.format_exc()
            self.stop_reason = f"exception: {type(exc).__name__}: {exc}"
        self.caller_globals = caller_globals
        self.keys = keys


def get_entities():
    return list(_ENTITIES)


def reset_scene():
    _ENTITIES.clear()
