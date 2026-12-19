import logging
import math
import random

from ursina import *
from environment import Environment, EMPTY
from knowledge import KnowledgeMap
from agent import VacuumAgent
from perception import Perception
from simulation import Simulation, SimulationListener
from evaluation import PerformanceEvaluator

from config import (
    DUST_DENSITY,
    DUST_SEED,
    KNOWLEDGE_MODE,
    LOG_LEVEL,
    ROBOT_SPEED,
    SENSOR_RANGE,
    SHOW_FPS,
)
from hud import Dashboard
from visuals import DustField, create_plant, create_rug, create_window

logging.basicConfig(level=getattr(logging, LOG_LEVEL), format="%(levelname)s: %(message)s")
log = logging.getLogger("vacuum")

# ==================================
# INITIALIZATION
# ==================================

app = Ursina()

Sky(
    color=color.rgb32(135, 206, 235)
)


window.title = 'Smart Autonomous Vacuum Cleaner - 3D'
window.fps_counter.enabled = SHOW_FPS

# ==================================
# COLORS
# ==================================

floor_color = color.rgba32(190, 170, 135, 255)
wall_color = color.rgba32(235, 230, 215, 255)

room_colors = [
    color.rgba32(205, 190, 165, 255),
    color.rgba32(190, 205, 190, 255),
    color.rgba32(190, 200, 220, 255)
]
# ==================================
# HOUSE DIMENSIONS
# ==================================

HOUSE_WIDTH = 30
HOUSE_LENGTH = 20
WALL_HEIGHT = 3
WALL_THICKNESS = 0.3

# ==================================
# FLOOR
# ==================================

floor = Entity(
    model='plane',
    color=floor_color,
    scale=(HOUSE_WIDTH, 1, HOUSE_LENGTH),
    position=(0, 0, 0),
    #collider='box'
)


# ==================================
# ROOM FLOOR DECORATIONS
# ==================================

# Three subtle floor areas
room_floor_1 = Entity(
    model='plane',
    color=room_colors[0],
    scale=(9.5, 1, 19),
    position=(-10, 0.012, 0)
)

room_floor_2 = Entity(
    model='plane',
    color=room_colors[1],
    scale=(9.5, 1, 19),
    position=(0, 0.012, 0)
)

room_floor_3 = Entity(
    model='plane',
    color=room_colors[2],
    scale=(9.5, 1, 19),
    position=(10, 0.012, 0)
)


# ==================================
# WALL CREATION FUNCTION
# ==================================

def create_wall(position, scale):

    return Entity(
        model='cube',
        color=wall_color,
        position=position,
        scale=scale,
        collider='box'
    )


# ==================================
# OUTER WALLS
# ==================================

# Back wall
create_wall(
    (0, WALL_HEIGHT / 2, 10),
    (HOUSE_WIDTH, WALL_HEIGHT, WALL_THICKNESS)
)

# Front wall
create_wall(
    (0, WALL_HEIGHT / 2, -10),
    (HOUSE_WIDTH, WALL_HEIGHT, WALL_THICKNESS)
)

# Left wall
create_wall(
    (-15, WALL_HEIGHT / 2, 0),
    (WALL_THICKNESS, WALL_HEIGHT, HOUSE_LENGTH)
)

# Right wall
create_wall(
    (15, WALL_HEIGHT / 2, 0),
    (WALL_THICKNESS, WALL_HEIGHT, HOUSE_LENGTH)
)


# ==================================
# INTERIOR WALLS
# ==================================

# Doorway width
DOOR_WIDTH = 3

# First divider: Room 1 and Room 2
for z in [5, -5]:

    create_wall(
        (-4.5, WALL_HEIGHT / 2, z),
        (WALL_THICKNESS, WALL_HEIGHT, 8)
    )


# Second divider: Room 2 and Room 3
for z in [5, -5]:

    create_wall(
        (5.5, WALL_HEIGHT / 2, z),
        (WALL_THICKNESS, WALL_HEIGHT, 8)
    )


# ==================================
# VACUUM CLEANER ROBOT
# ==================================

# Main robot controller
robot = Entity(
    position=(0, 0, 0)
)

robot.collider = BoxCollider(
    robot,
    center=Vec3(0, 0.3, 0),
    size=Vec3(0.9, 0.7, 0.9)
)


# ==================================
# ROBOT VISUAL DESIGN
# ==================================

# Outer silver rim
outer_rim = Entity(
    parent=robot,
    model='sphere',
    color=color.rgba32(170, 180, 195, 255),
    scale=(1.45, 0.22, 1.45),
    position=(0, 0.30, 0)
)

# Main dark body
body = Entity(
    parent=robot,
    model='sphere',
    color=color.rgba32(25, 35, 55, 255),
    scale=(1.35, 0.30, 1.35),
    position=(0, 0.36, 0)
)

# Blue top panel
top_panel = Entity(
    parent=robot,
    model='sphere',
    color=color.rgba32(25, 120, 220, 255),
    scale=(0.85, 0.10, 0.85),
    position=(0, 0.51, 0)
)

# Navigation sensor
sensor = Entity(
    parent=robot,
    model='sphere',
    color=color.rgba32(255, 145, 20, 255),
    scale=(0.25, 0.16, 0.25),
    position=(0, 0.61, 0)
)

# Left wheel
left_wheel = Entity(
    parent=robot,
    model='cube',
    color=color.rgba32(15, 15, 20, 255),
    scale=(0.20, 0.25, 0.70),
    position=(-0.65, 0.15, 0)
)

# Right wheel
right_wheel = Entity(
    parent=robot,
    model='cube',
    color=color.rgba32(15, 15, 20, 255),
    scale=(0.20, 0.25, 0.70),
    position=(0.65, 0.15, 0)
)

# Front bumper
front_bumper = Entity(
    parent=robot,
    model='cube',
    color=color.rgba32(190, 205, 220, 255),
    scale=(0.90, 0.12, 0.15),
    position=(0, 0.25, 0.70)
)

# Left LED
left_led = Entity(
    parent=robot,
    model='sphere',
    color=color.rgba32(0, 220, 255, 255),
    scale=0.08,
    position=(-0.35, 0.52, 0.35)
)

# Right LED
right_led = Entity(
    parent=robot,
    model='sphere',
    color=color.rgba32(0, 220, 255, 255),
    scale=0.08,
    position=(0.35, 0.52, 0.35)
)

# Cleaning brush
cleaning_brush = Entity(
    parent=robot,
    model='sphere',
    color=color.rgba32(255, 210, 0, 255),
    scale=(0.45, 0.06, 0.45),
    position=(0, 0.12, 0)
)



# ==================================
# CAMERA
# ==================================

editor_camera = EditorCamera(
    position=(0, 25, -30),
    rotation=(40, 0, 0)
)



# ==========================================
# ROBOT FIRST-PERSON CAMERA
# ==========================================

robot_view_enabled = False

def set_robot_camera():

    camera.parent = robot

    # Camera position relative to robot
    camera.position = Vec3(0, 0.85, 0.35)

    # Look in the robot's forward direction
    camera.rotation = Vec3(0, 0, 0)

    camera.fov = 90


def set_normal_camera():

    camera.parent = scene

    camera.position = Vec3(0, 25, -30)
    camera.rotation = Vec3(40, 0, 0)

    camera.fov = 90


def toggle_robot_view():
    global robot_view_enabled

    robot_view_enabled = not robot_view_enabled

    if robot_view_enabled:
        editor_camera.enabled = False
        set_robot_camera()
        print("Robot first-person view enabled!")
    else:
        set_normal_camera()
        editor_camera.enabled = True
        print("Normal camera view enabled!")


# ==================================
# LIGHTING
# ==================================

AmbientLight(
    color=color.rgba32(110, 110, 125, 255)
)

sun = DirectionalLight(
    rotation=(45, -45, 45),
    color=color.rgba32(200, 195, 180, 255)
)

sun.shadows = True
sun.shadow_map_resolution = Vec2(2048, 2048)

# ==================================
# AI INITIALIZATION
# ==================================

environment = Environment()
ai_robot = VacuumAgent(environment.robot_start)
perception = Perception(environment, radius=SENSOR_RANGE)


# ==================================
# STATIC OBSTACLES / FURNITURE
# ==================================

static_obstacle_entities = {}


def obstacle_grid_to_world(position):

    row, col = position

    x = col - (environment.cols - 1) / 2
    z = (environment.rows - 1) / 2 - row

    return Vec3(x, 0, z)


def find_free_cell(preferred_position, room_columns):
    
    preferred_row, preferred_col = preferred_position

    available_cells = []

    for row in range(2, environment.rows - 2):
        for col in room_columns:

            position = (row, col)

            if (
                environment.grid[row][col] == EMPTY
                and position != environment.robot_start
                and position != environment.charging_station
            ):
                available_cells.append(position)

    if not available_cells:
        return None

    return min(
        available_cells,
        key=lambda position:
            abs(position[0] - preferred_row)
            + abs(position[1] - preferred_col)
    )


def create_table(position):

    world_position = obstacle_grid_to_world(position)

    # Main table controller and collision area
    table = Entity(
        position=world_position
    )

    table.collider = BoxCollider(
        table,
        center=Vec3(0, 0.4, 0),
        size=Vec3(0.9, 0.8, 0.9)
    )

    # Tabletop
    Entity(
        parent=table,
        model='cube',
        color=color.rgba32(115, 75, 45, 255),
        scale=(0.9, 0.15, 0.9),
        position=(0, 0.7, 0)
    )

    # Four table legs
    for x in [-0.32, 0.32]:
        for z in [-0.32, 0.32]:

            Entity(
                parent=table,
                model='cube',
                color=color.rgba32(80, 55, 35, 255),
                scale=(0.12, 0.65, 0.12),
                position=(x, 0.325, z)
            )

    return table


# One furniture object in each room
furniture_locations = [
    ((5, 5), range(2, 10)),
    #((5, 15), range(11, 20)),
    #((5, 25), range(21, 29))
]

for preferred_position, room_columns in furniture_locations:

    obstacle_position = find_free_cell(
        preferred_position,
        room_columns
    )

    if obstacle_position is None:
        print("No available furniture position!")
        continue

    row, col = obstacle_position

    # Register the obstacle in the AI environment
    environment.add_wall(row, col)

    # Create its 3D representation
    furniture = create_table(obstacle_position)

    static_obstacle_entities[obstacle_position] = furniture

    print("Static obstacle created:", obstacle_position)


print(
    "Total static obstacles:",
    len(static_obstacle_entities)
)


# ==========================================
# DINING ROOM - LARGE DINING TABLE
# ==========================================


def create_dining_table(position, rotation=0):

    world_position = obstacle_grid_to_world(position)

    if rotation in (90, 270):
        world_position.x += 0.5
        world_position.z -= 1.0
    else:
        world_position.x += 1.0
        world_position.z -= 0.5

    table = Entity(
        position=world_position,
        rotation_y=rotation
    )

    table.collider = BoxCollider(
        table,
        center=Vec3(0, 0.4, 0),
        size=Vec3(2.9, 0.8, 1.9)
    )

    wood_color = color.rgba32(125, 85, 50, 255)
    dark_wood = color.rgba32(75, 50, 30, 255)

    # Tabletop
    Entity(
        parent=table,
        model='cube',
        color=wood_color,
        scale=(2.8, 0.15, 1.8),
        position=(0, 0.7, 0)
    )

    # Four legs
    for x in [-1.25, 1.25]:
        for z in [-0.75, 0.75]:

            Entity(
                parent=table,
                model='cube',
                color=dark_wood,
                scale=(0.15, 0.65, 0.15),
                position=(x, 0.325, z)
            )

    return table


# ==========================================
# DINING ROOM - DINING CHAIR
# ==========================================

def create_dining_chair(position, rotation=0):

    world_position = obstacle_grid_to_world(position)

    chair = Entity(
        position=world_position,
        rotation_y=rotation
    )

    chair.collider = BoxCollider(
        chair,
        center=Vec3(0, 0.4, 0),
        size=Vec3(0.85, 0.8, 0.85)
    )

    seat_color = color.rgba32(125, 85, 50, 255)
    dark_color = color.rgba32(75, 50, 30, 255)

    # Seat
    Entity(
        parent=chair,
        model='cube',
        color=seat_color,
        scale=(0.78, 0.15, 0.78),
        position=(0, 0.45, 0)
    )

    # Backrest
    Entity(
        parent=chair,
        model='cube',
        color=dark_color,
        scale=(0.78, 0.75, 0.12),
        position=(0, 0.82, -0.32)
    )

    # Four legs
    for x in [-0.30, 0.30]:
        for z in [-0.30, 0.30]:

            Entity(
                parent=chair,
                model='cube',
                color=dark_color,
                scale=(0.09, 0.45, 0.09),
                position=(x, 0.225, z)
            )

    return chair


def find_free_rectangle(
    preferred_position,
    room_columns,
    width=3,
    depth=2,
    rotation=0
):

    preferred_row, preferred_col = preferred_position

    # A 90-degree rotation swaps width and depth
    if rotation in (90, 270):
        footprint_width = depth
        footprint_depth = width
    else:
        footprint_width = width
        footprint_depth = depth

    available_positions = []

    for row in range(2, environment.rows - footprint_depth - 2):
        for col in room_columns:

            footprint = [
                (row + r, col + c)
                for r in range(footprint_depth)
                for c in range(footprint_width)
            ]

            if not all(
                0 <= r < environment.rows
                and 0 <= c < environment.cols
                and c in room_columns
                for r, c in footprint
            ):
                continue

            if all(
                environment.grid[r][c] == EMPTY
                and (r, c) != environment.robot_start
                and (r, c) != environment.charging_station
                for r, c in footprint
            ):
                available_positions.append((row, col))

    if not available_positions:
        return None

    return min(
        available_positions,
        key=lambda p:
            abs(p[0] - preferred_row)
            + abs(p[1] - preferred_col)
    )


def place_dining_table(
    preferred_position,
    room_columns,
    rotation=0
):

    dining_position = find_free_rectangle(
        preferred_position,
        room_columns,
        width=3,
        depth=2,
        rotation=rotation
    )

    if dining_position is None:
        print("No available space for dining table near:",
              preferred_position)
        return None

    row, col = dining_position    
    
    if rotation in (90, 270):
        footprint_width = 2
        footprint_depth = 3
    else:
        footprint_width = 3
        footprint_depth = 2

    dining_table = create_dining_table(
        dining_position,
        rotation
    )
    dining_table.grid_position = dining_position

    for r in range(footprint_depth):
        for c in range(footprint_width):

            obstacle_cell = (row + r, col + c)

            environment.add_wall(*obstacle_cell)

            static_obstacle_entities[obstacle_cell] = dining_table

    print(
        f"Dining table created at {dining_position}, "
        f"rotation={rotation}, "
        f"footprint={footprint_depth}x{footprint_width}"
    )

    return dining_table


# ==========================================
# PLACE CHAIRS AROUND DINING TABLE
# ==========================================

def place_dining_chairs(
    table_position,
    room_columns,
    rotation=0
):

    row, col = table_position

    if rotation in (90, 270):

        # Table occupies 3 rows x 2 columns
        chair_positions = []

        for offset in range(3):

            # Left side of the table
            chair_positions.append(
                ((row + offset, col - 1), 90)
            )

            # Right side of the table
            chair_positions.append(
                ((row + offset, col + 2), 270)
            )

    else:

        # Table occupies 2 rows x 3 columns
        chair_positions = []

        for offset in range(3):

            # Upper side of the table
            chair_positions.append(
                ((row - 1, col + offset), 180)
            )

            # Lower side of the table
            chair_positions.append(
                ((row + 2, col + offset), 0)
            )

    created_chairs = 0

    for position, chair_rotation in chair_positions:

        chair_row, chair_col = position

        # Check whether the chair position is valid
        if not (
            0 <= chair_row < environment.rows
            and 0 <= chair_col < environment.cols
            and chair_col in room_columns
        ):
            print("Chair outside room:", position)
            continue

        # Check whether the cell is free
        if (
            environment.grid[chair_row][chair_col] != EMPTY
            or position == environment.robot_start
            or position == environment.charging_station
        ):
            print("Chair position occupied:", position)
            continue

        # Create chair
        chair_entity = create_dining_chair(
            position,
            chair_rotation
        )

        # Register as AI obstacle
        environment.add_wall(
            chair_row,
            chair_col
        )

        static_obstacle_entities[position] = chair_entity

        created_chairs += 1

        print("Dining chair created:", position)

    print(
        f"Created {created_chairs} of "
        f"{len(chair_positions)} chairs."
    )


# ==========================================
# PLACE TWO DINING TABLES
# ==========================================

# Living room / Salon
salon_dining_table = place_dining_table(
    preferred_position=(14, 2),
    room_columns=range(2, 10),
    rotation=0
)

# Middle room
middle_dining_table = place_dining_table(
    preferred_position=(4, 12),
    room_columns=range(11, 20),
    rotation=90
)


# ==========================================
# PLACE CHAIRS AROUND BOTH DINING TABLES
# ==========================================

if salon_dining_table is not None:
    place_dining_chairs(
        salon_dining_table.grid_position,
        range(2, 10),
        rotation=0
    )

if middle_dining_table is not None:
    place_dining_chairs(
        middle_dining_table.grid_position,
        range(11, 20),
        rotation=90
    )


# ==========================================
# LIVING ROOM - TWO-CELL SOFA
# ==========================================


def find_free_footprint(
    preferred_position,
    room_columns,
    width=2,
    orientation="horizontal"
):
    preferred_row, preferred_col = preferred_position
    available_positions = []

    for row in range(2, environment.rows - 2):
        for col in room_columns:

            if orientation == "horizontal":
                footprint = [
                    (row, col + offset)
                    for offset in range(width)
                ]
            else:
                footprint = [
                    (row + offset, col)
                    for offset in range(width)
                ]

            # Check that every cell is inside the room and grid
            if not all(
                0 <= r < environment.rows
                and 0 <= c < environment.cols
                and c in room_columns
                for r, c in footprint
            ):
                continue

            # Every cell must be free
            if all(
                environment.grid[r][c] == EMPTY
                and (r, c) != environment.robot_start
                and (r, c) != environment.charging_station
                for r, c in footprint
            ):
                available_positions.append((row, col))

    if not available_positions:
        return None

    return min(
        available_positions,
        key=lambda p:
            abs(p[0] - preferred_row)
            + abs(p[1] - preferred_col)
    )


def create_sofa(position, rotation=0):

    row, col = position
    world_position = obstacle_grid_to_world(position)

    if rotation == 0:
        # Center across two horizontal cells
        world_position.x += 0.5
    else:
        # Center across two vertical cells
        world_position.z -= 0.5

    sofa = Entity(
        position=world_position,
        rotation_y=rotation
    )

    sofa.collider = BoxCollider(
        sofa,
        center=Vec3(0, 0.4, 0),
        size=Vec3(1.9, 0.8, 0.9)
    )

    sofa_color = color.rgba32(65, 95, 135, 255)
    dark_color = color.rgba32(45, 70, 105, 255)

    # Main seat
    Entity(
        parent=sofa,
        model='cube',
        color=sofa_color,
        scale=(1.75, 0.25, 0.78),
        position=(0, 0.35, 0)
    )

    # Backrest
    Entity(
        parent=sofa,
        model='cube',
        color=dark_color,
        scale=(1.75, 0.65, 0.18),
        position=(0, 0.65, -0.30)
    )

    # Two seat cushions
    for x in [-0.43, 0.43]:
        Entity(
            parent=sofa,
            model='cube',
            color=color.rgba32(85, 120, 160, 255),
            scale=(0.82, 0.10, 0.65),
            position=(x, 0.49, 0.02)
        )

    # Armrests
    for x in [-0.87, 0.87]:
        Entity(
            parent=sofa,
            model='cube',
            color=dark_color,
            scale=(0.18, 0.45, 0.78),
            position=(x, 0.43, 0)
        )

    # Legs
    for x in [-0.78, 0.78]:
        for z in [-0.30, 0.30]:
            Entity(
                parent=sofa,
                model='cube',
                color=color.rgba32(65, 45, 30, 255),
                scale=(0.09, 0.20, 0.09),
                position=(x, 0.10, z)
            )

    return sofa


def place_two_cell_sofa(preferred_position, room_columns, rotation=0):

    orientation = "horizontal" if rotation == 0 else "vertical"

    sofa_position = find_free_footprint(
        preferred_position,
        room_columns,
        width=2,
        orientation=orientation
    )

    if sofa_position is None:
        print("No available space for sofa near:", preferred_position)
        return None

    row, col = sofa_position

    sofa_entity = create_sofa(
        sofa_position,
        rotation=rotation
    )

    # Register both occupied cells in the AI environment
    if orientation == "horizontal":
        footprint = [
            (row, col),
            (row, col + 1)
        ]
    else:
        footprint = [
            (row, col),
            (row + 1, col)
        ]

    for obstacle_cell in footprint:
        environment.add_wall(*obstacle_cell)
        static_obstacle_entities[obstacle_cell] = sofa_entity

    print(
        f"Sofa created at {sofa_position}, "
        f"rotation={rotation}, footprint={footprint}"
    )

    return sofa_entity



# ==========================================
# PLACE THREE LIVING ROOM SOFAS
# ==========================================

living_room_columns = range(2, 10)

# Original sofa - horizontal
main_sofa = place_two_cell_sofa(
    preferred_position=(7, 5),
    room_columns=living_room_columns,
    rotation=0
)

# New left-side sofa - rotated 90 degrees
left_sofa = place_two_cell_sofa(
    preferred_position=(4, 3),
    room_columns=living_room_columns,
    rotation=90
)

# New right-side sofa - rotated 90 degrees
right_sofa = place_two_cell_sofa(
    preferred_position=(4, 7),
    room_columns=living_room_columns,
    rotation=270
)




# ==========================================
# LIVING ROOM - SINGLE SEAT ARMCHAIR
# ==========================================

def create_armchair(position):

    world_position = obstacle_grid_to_world(position)

    chair = Entity(position=world_position)

    chair.collider = BoxCollider(
        chair,
        center=Vec3(0, 0.4, 0),
        size=Vec3(0.9, 0.8, 0.9)
    )

    sofa_color = color.rgba32(65, 95, 135, 255)
    dark_color = color.rgba32(45, 70, 105, 255)

    # Seat
    Entity(
        parent=chair,
        model='cube',
        color=sofa_color,
        scale=(0.78, 0.25, 0.78),
        position=(0, 0.35, 0)
    )

    # Backrest
    Entity(
        parent=chair,
        model='cube',
        color=dark_color,
        scale=(0.78, 0.65, 0.18),
        position=(0, 0.65, -0.30)
    )

    # Armrests
    for x in [-0.36, 0.36]:
        Entity(
            parent=chair,
            model='cube',
            color=dark_color,
            scale=(0.16, 0.45, 0.78),
            position=(x, 0.43, 0)
        )

    # Legs
    for x in [-0.30, 0.30]:
        for z in [-0.30, 0.30]:
            Entity(
                parent=chair,
                model='cube',
                color=color.rgba32(65, 45, 30, 255),
                scale=(0.08, 0.20, 0.08),
                position=(x, 0.10, z)
            )

    return chair


# ==========================================
# PLACE LIVING ROOM ARMCHAIR
# ==========================================

armchair_position = find_free_cell(
    (7, 4),
    range(2, 10)
)

if armchair_position is not None:

    row, col = armchair_position

    armchair_entity = create_armchair(
        armchair_position
    )

    # Register the armchair as an AI obstacle
    environment.add_wall(row, col)

    static_obstacle_entities[armchair_position] = armchair_entity

    print("Living room armchair created:", armchair_position)

else:
    print("No available location for the armchair!")


# ==================================
# LIVING ROOM TV STAND
# ==================================

def create_tv_stand(position):

    world_position = obstacle_grid_to_world(position)

    stand = Entity(position=world_position)

    # Collision boundary
    stand.collider = BoxCollider(
        stand,
        center=Vec3(0, 0.35, 0),
        size=Vec3(0.95, 0.7, 0.9)
    )

    # Wooden cabinet
    Entity(
        parent=stand,
        model='cube',
        color=color.rgba32(105, 65, 40, 255),
        scale=(0.95, 0.35, 0.65),
        position=(0, 0.25, 0)
    )

    # Cabinet top
    Entity(
        parent=stand,
        model='cube',
        color=color.rgba32(135, 90, 55, 255),
        scale=(1.0, 0.07, 0.7),
        position=(0, 0.46, 0)
    )

    # TV screen
    Entity(
        parent=stand,
        model='cube',
        color=color.rgba32(15, 20, 28, 255),
        scale=(0.85, 0.55, 0.08),
        position=(0, 0.82, -0.12)
    )

    # TV display
    Entity(
        parent=stand,
        model='cube',
        color=color.rgba32(35, 75, 105, 255),
        scale=(0.78, 0.47, 0.015),
        position=(0, 0.82, -0.075)
    )

    # TV base
    Entity(
        parent=stand,
        model='cube',
        color=color.rgba32(25, 25, 25, 255),
        scale=(0.3, 0.04, 0.2),
        position=(0, 0.55, -0.12)
    )

    return stand


tv_stand_position = find_free_cell(
    (3, 5),
    range(2, 10)
)

if tv_stand_position is not None:

    row, col = tv_stand_position
    environment.add_wall(row, col)

    tv_stand_entity = create_tv_stand(
        tv_stand_position
    )

    static_obstacle_entities[tv_stand_position] = tv_stand_entity

    print("TV stand created:", tv_stand_position)

else:
    print("No available location for the TV stand!")

# ==================================
# LIVING ROOM COFFEE TABLE
# ==================================

def create_coffee_table(position):

    world_position = obstacle_grid_to_world(position)

    table = Entity(position=world_position)

    # Collision boundary
    table.collider = BoxCollider(
        table,
        center=Vec3(0, 0.25, 0),
        size=Vec3(0.9, 0.5, 0.9)
    )

    # Tabletop
    Entity(
        parent=table,
        model='cube',
        color=color.rgba32(115, 75, 45, 255),
        scale=(0.9, 0.12, 0.75),
        position=(0, 0.48, 0)
    )

    # Four legs
    for x in [-0.32, 0.32]:
        for z in [-0.25, 0.25]:
            Entity(
                parent=table,
                model='cube',
                color=color.rgba32(75, 45, 25, 255),
                scale=(0.08, 0.45, 0.08),
                position=(x, 0.23, z)
            )

    return table


coffee_table_position = find_free_cell(
    (7, 7),
    range(2, 10)
)

if coffee_table_position is not None:
    row, col = coffee_table_position
    environment.add_wall(row, col)

    coffee_table_entity = create_coffee_table(
        coffee_table_position
    )

    static_obstacle_entities[coffee_table_position] = coffee_table_entity

    print("Coffee table created:", coffee_table_position)
else:
    print("No available location for the coffee table!")


# ==========================================
# KITCHEN - CABINET AND COUNTERTOP
# ==========================================

def create_kitchen_cabinet(position):

    world_position = obstacle_grid_to_world(position)

    # Center across three horizontal grid cells
    world_position.x += 1.0

    cabinet = Entity(position=world_position)

    cabinet.collider = BoxCollider(
        cabinet,
        center=Vec3(0, 0.45, 0),
        size=Vec3(2.9, 0.9, 0.9)
    )

    wood_color = color.rgba32(125, 85, 55, 255)
    dark_color = color.rgba32(80, 55, 35, 255)
    counter_color = color.rgba32(190, 185, 175, 255)

    # Main cabinet body
    Entity(
        parent=cabinet,
        model='cube',
        color=wood_color,
        scale=(2.8, 0.8, 0.85),
        position=(0, 0.4, 0)
    )

    # Countertop
    Entity(
        parent=cabinet,
        model='cube',
        color=counter_color,
        scale=(2.95, 0.12, 0.95),
        position=(0, 0.86, 0)
    )

    # Cabinet doors
    for x in [-0.9, 0, 0.9]:

        Entity(
            parent=cabinet,
            model='cube',
            color=dark_color,
            scale=(0.75, 0.55, 0.035),
            position=(x, 0.42, -0.44)
        )

    return cabinet


def create_kitchen_corner_cabinet(position):

    # Position represents the first cell of the vertical (2-cell) section
    world_position = obstacle_grid_to_world(position)

    # Centre the cabinet across its two vertical grid cells
    world_position.z -= 0.5

    length = 1.9  # just under the two cells it occupies

    cabinet = Entity(
        position=world_position,
        rotation_y=90
    )

    cabinet.collider = BoxCollider(
        cabinet,
        center=Vec3(0, 0.45, 0),
        size=Vec3(length, 0.9, 0.9)
    )

    wood_color = color.rgba32(125, 85, 55, 255)
    dark_color = color.rgba32(80, 55, 35, 255)
    counter_color = color.rgba32(190, 185, 175, 255)

    # Main cabinet body
    Entity(
        parent=cabinet,
        model='cube',
        color=wood_color,
        scale=(length, 0.8, 0.85),
        position=(0, 0.4, 0)
    )

    # Countertop
    Entity(
        parent=cabinet,
        model='cube',
        color=counter_color,
        scale=(length + 0.1, 0.12, 0.95),
        position=(0, 0.86, 0)
    )

    # Cabinet doors
    for x in [-0.6, 0.6]:

        Entity(
            parent=cabinet,
            model='cube',
            color=dark_color,
            scale=(0.55, 0.55, 0.035),
            position=(x, 0.42, -0.44)
        )

    return cabinet


# ==========================================
# PLACE KITCHEN CABINETS
# ==========================================

kitchen_columns = range(11, 20)

kitchen_cabinet = None
kitchen_cabinet_position = find_free_rectangle(
    preferred_position=(2, 16),
    room_columns=kitchen_columns,
    width=3,
    depth=1,
    rotation=0
)

if kitchen_cabinet_position is not None:

    row, col = kitchen_cabinet_position

    kitchen_cabinet = create_kitchen_cabinet(
        kitchen_cabinet_position
    )

    kitchen_cabinet.grid_position = kitchen_cabinet_position

    # Register all three cells
    for offset in range(3):

        obstacle_cell = (row, col + offset)

        environment.add_wall(*obstacle_cell)

        static_obstacle_entities[obstacle_cell] = kitchen_cabinet

    print(
        "Kitchen cabinet created:",
        kitchen_cabinet_position
    )

else:
    print("No available space for kitchen cabinets!")


# ==========================================
# KITCHEN - SECOND SECTION (L SHAPE)
# ==========================================

if kitchen_cabinet is not None:

    row, col = kitchen_cabinet.grid_position

    # The new section starts below the rightmost
    # cell of the existing horizontal cabinet.
    corner_position = (row + 1, col + 2)

    # Find a free 1-column x 2-row footprint
    available_position = find_free_rectangle(
        preferred_position=corner_position,
        room_columns=kitchen_columns,
        width=1,
        depth=2,
        rotation=0
    )

    if available_position == corner_position:

        corner_cabinet = create_kitchen_corner_cabinet(
            corner_position
        )

        corner_cabinet.grid_position = corner_position

        # Register both occupied cells
        for offset in range(2):

            obstacle_cell = (
                row + 1 + offset,
                col + 2
            )

            environment.add_wall(*obstacle_cell)

            static_obstacle_entities[obstacle_cell] = corner_cabinet

        print("L-shaped kitchen section created!")

    else:
        print(
            "Could not place the kitchen corner section safely.",
            "Available position:",
            available_position
        )


# ==========================================
# KITCHEN - UPPER WALL CABINETS
# ==========================================

def create_upper_kitchen_cabinet(position):

    world_position = obstacle_grid_to_world(position)

    # Match the lower cabinet's horizontal position
    world_position.x += 1.0
    world_position.y = 1.65

    upper_cabinet = Entity(
        position=world_position
    )

    cabinet_color = color.rgba32(145, 105, 70, 255)
    door_color = color.rgba32(110, 75, 48, 255)

    # Main cabinet body
    Entity(
        parent=upper_cabinet,
        model='cube',
        color=cabinet_color,
        scale=(2.8, 0.85, 0.42)
    )

    # Three cabinet doors
    for x in [-0.9, 0, 0.9]:

        Entity(
            parent=upper_cabinet,
            model='cube',
            color= color.rgb32(255, 255, 255),#door_color,
            scale=(0.88, 0.75, 0.045),
            position=(x, 0, -0.23)
        )

        # Small door handle
        Entity(
            parent=upper_cabinet,
            model='cube',
            color=color.rgba32(190, 170, 120, 255),
            scale=(0.035, 0.12, 0.035),
            position=(x + 0.30, 0, -0.27)
        )

    return upper_cabinet

# ==========================================
# PLACE UPPER KITCHEN CABINETS
# ==========================================

if kitchen_cabinet is not None:

    upper_kitchen_cabinet = create_upper_kitchen_cabinet(
        kitchen_cabinet.grid_position
    )

    print("Upper kitchen cabinets created!")


# ==========================================
# KITCHEN - REFRIGERATOR
# ==========================================

def create_refrigerator(position):

    world_position = obstacle_grid_to_world(position)

    fridge = Entity(position=world_position)

    fridge.collider = BoxCollider(
        fridge,
        center=Vec3(0, 0.9, 0),
        size=Vec3(0.85, 1.8, 0.85)
    )

    fridge_color = color.rgba32(185, 195, 205, 255)
    door_color = color.rgba32(215, 220, 225, 255)
    dark_color = color.rgba32(90, 100, 110, 255)

    # Main refrigerator body
    Entity(
        parent=fridge,
        model='cube',
        color=fridge_color,
        scale=(0.85, 1.8, 0.85),
        position=(0, 0.9, 0)
    )

    # Refrigerator door
    Entity(
        parent=fridge,
        model='cube',
        color=door_color,
        scale=(0.76, 1.72, 0.045),
        position=(0, 0.9, -0.44)
    )

    # Freezer separator
    Entity(
        parent=fridge,
        model='cube',
        color=dark_color,
        scale=(0.77, 0.025, 0.05),
        position=(0, 1.25, -0.47)
    )

    # Door handles
    for y in [0.85, 1.55]:

        Entity(
            parent=fridge,
            model='cube',
            color=dark_color,
            scale=(0.045, 0.25, 0.055),
            position=(0.30, y, -0.49)
        )

    return fridge


# ==========================================
# PLACE KITCHEN REFRIGERATOR
# ==========================================

if kitchen_cabinet is not None:

    cabinet_row, cabinet_col = kitchen_cabinet.grid_position

    refrigerator_position = find_free_cell(
        (cabinet_row, cabinet_col - 1),
        range(11, 20)
    )

    if refrigerator_position is not None:

        fridge_row, fridge_col = refrigerator_position

        refrigerator = create_refrigerator(
            refrigerator_position
        )

        environment.add_wall(
            fridge_row,
            fridge_col
        )

        static_obstacle_entities[refrigerator_position] = refrigerator

        print(
            "Kitchen refrigerator created:",
            refrigerator_position
        )

    else:
        print("No available space for refrigerator!")


# ==========================================
# KITCHEN - SINK
# ==========================================

def create_kitchen_sink(parent, position):

    sink = Entity(
        parent=parent,
        position=position
    )

    # Stainless steel sink rim
    Entity(
        parent=sink,
        model='cube',
        color=color.rgba32(170, 180, 185, 255),
        scale=(0.85, 0.055, 0.65),
        position=(0, 0, 0)
    )

    # Dark basin
    Entity(
        parent=sink,
        model='cube',
        color=color.rgba32(65, 75, 80, 255),
        scale=(0.68, 0.035, 0.48),
        position=(0, 0.035, 0)
    )

    # Basin bottom
    Entity(
        parent=sink,
        model='cube',
        color=color.rgba32(105, 115, 120, 255),
        scale=(0.55, 0.015, 0.35),
        position=(0, 0.055, 0)
    )

    # Faucet base
    Entity(
        parent=sink,
        model='cylinder',
        color=color.rgba32(160, 170, 175, 255),
        scale=(0.09, 0.12, 0.09),
        position=(0, 0.10, 0.32)
    )

    # Faucet vertical pipe
    Entity(
        parent=sink,
        model='cylinder',
        color=color.rgba32(190, 200, 205, 255),
        scale=(0.045, 0.30, 0.045),
        position=(0, 0.24, 0.32)
    )

    # Faucet spout
    Entity(
        parent=sink,
        model='cube',
        color=color.rgba32(190, 200, 205, 255),
        scale=(0.05, 0.05, 0.22),
        position=(0, 0.36, 0.22)
    )

    return sink


# ==========================================
# KITCHEN - COOKING STOVE
# ==========================================

def create_kitchen_stove(parent, position):

    stove = Entity(
        parent=parent,
        position=position
    )

    # Black glass stove surface
    Entity(
        parent=stove,
        model='cube',
        color=color.rgba32(35, 38, 42, 255),
        scale=(0.85, 0.045, 0.72)
    )

    # Four burners
    for x in [-0.22, 0.22]:
        for z in [-0.19, 0.19]:

            # Burner outer ring
            Entity(
                parent=stove,
                model='cylinder',
                color=color.rgba32(105, 110, 115, 255),
                scale=(0.17, 0.025, 0.17),
                position=(x, 0.035, z)
            )

            # Burner center
            Entity(
                parent=stove,
                model='cylinder',
                color=color.rgba32(35, 35, 35, 255),
                scale=(0.09, 0.03, 0.09),
                position=(x, 0.055, z)
            )

    return stove

# ==========================================
# KITCHEN - FRUIT BOWL
# ==========================================

def create_fruit_bowl(parent, position):

    bowl = Entity(
        parent=parent,
        position=position
    )

    bowl_color = color.rgba32(75, 75, 80, 255)

    # Bowl base
    Entity(
        parent=bowl,
        model='sphere',
        color=bowl_color,
        scale=(0.65, 0.18, 0.48),
        position=(0, 0.08, 0)
    )

    fruits = [
        (0, 0.27, 0, color.rgba32(220, 45, 35, 255)),
        (-0.18, 0.25, 0.08, color.rgba32(240, 155, 25, 255)),
        (0.17, 0.25, -0.08, color.rgba32(220, 45, 35, 255))
    ]

    for x, y, z, fruit_color in fruits:

        Entity(
            parent=bowl,
            model='sphere',
            color=fruit_color,
            scale=0.22,
            position=(x, y, z)
        )

    return bowl


# ==========================================
# KITCHEN - UTENSIL HOLDER
# ==========================================

def create_utensil_holder(parent, position):

    holder = Entity(
        parent=parent,
        position=position
    )

    holder_color = color.rgba32(100, 100, 105, 255)
    utensil_color = color.rgba32(155, 155, 160, 255)

    # Container
    Entity(
        parent=holder,
        model='cylinder',
        color=holder_color,
        scale=(0.28, 0.4, 0.28),
        position=(0, 0.2, 0)
    )

    # Three cooking utensils
    for x in [-0.09, 0, 0.09]:

        Entity(
            parent=holder,
            model='cube',
            color=utensil_color,
            scale=(0.035, 0.42, 0.035),
            position=(x, 0.55, 0)
        )

    return holder


# ==========================================
# PLACE SINK, HOOD AND STOVE
# ==========================================

if kitchen_cabinet is not None:

    # Sink on the left side
    kitchen_sink = create_kitchen_sink(
        kitchen_cabinet,
        position=(-0.70, 0.96, 0)
    )

    # Stove on the right side
    kitchen_stove = create_kitchen_stove(
        kitchen_cabinet,
        position=(0.70, 0.96, 0)
    )    

    create_fruit_bowl(
        kitchen_cabinet,
        position=(1.0, 1.0, -1.5)
    )
    
    create_utensil_holder(
        kitchen_cabinet,
        position=(-1.0, 1.0, -1.5)
    )

        

    print("Kitchen sink and stove created!")


# ==========================================
# BEDROOM - DOUBLE BED
# ==========================================

def create_bed(position):

    world_position = obstacle_grid_to_world(position)

    # Bed occupies 3 columns x 4 rows: centre it over those twelve grid cells.
    world_position.x += 1.0
    world_position.z -= 1.5

    bed = Entity(position=world_position)

    # Bed frame collider
    bed.collider = BoxCollider(
        bed,
        center=Vec3(0, 0.25, 0),
        size=Vec3(2.95, 0.5, 3.95)
    )

    wood = color.rgba32(115, 75, 45, 255)
    dark_wood = color.rgba32(75, 48, 30, 255)
    mattress_color = color.rgba32(235, 230, 220, 255)
    pillow_color = color.rgba32(250, 248, 240, 255)

    # Main wooden bed frame
    Entity(
        parent=bed,
        model='cube',
        color=wood,
        scale=(3.0, 0.35, 4.0),
        position=(0, 0.18, 0)
    )

    # Mattress
    Entity(
        parent=bed,
        model='cube',
        color=mattress_color,
        scale=(2.85, 0.25, 3.75),
        position=(0, 0.48, 0)
    )

    # Headboard - faces the top wall
    Entity(
        parent=bed,
        model='cube',
        color=dark_wood,
        scale=(3.05, 1.1, 0.16),
        position=(0, 0.65, 1.48)
    )

    # Two pillows near the headboard
    for x in [-0.7, 0.7]:

        Entity(
            parent=bed,
            model='cube',
            color=pillow_color,
            scale=(1.0, 0.13, 0.55),
            position=(x, 0.68, 1.05)
        )

    return bed


# ==========================================
# BEDROOM - PLACE DOUBLE BED
# ==========================================

bedroom_columns = range(21, 29)

bed_position = find_free_rectangle(
    preferred_position=(0, 21),
    room_columns=bedroom_columns,
    width=3,
    depth=4,
    rotation=0
)

bed = None

if bed_position is not None:

    row, col = bed_position

    bed = create_bed(bed_position)

    bed.grid_position = bed_position

    # Register all twelve occupied cells (4 rows x 3 columns)
    for r in range(4):
        for c in range(3):

            obstacle_cell = (
                row + r,
                col + c
            )

            environment.add_wall(*obstacle_cell)

            static_obstacle_entities[obstacle_cell] = bed

    print("Bedroom double bed created:", bed_position)

else:
    print("No available space for the bedroom bed!")


# ==========================================
# BEDROOM - WARDROBE
# ==========================================

def create_wardrobe(position):

    world_position = obstacle_grid_to_world(position)

    # Three cells wide: centre on the middle cell
    world_position.x += 1.0

    wardrobe = Entity(position=world_position)

    wardrobe.collider = BoxCollider(
        wardrobe,
        center=Vec3(0, 1.0, 0),
        size=Vec3(2.8, 2.0, 0.9)
    )

    wood = color.rgba32(125, 80, 48, 255)
    dark_wood = color.rgba32(75, 48, 30, 255)
    handle_color = color.rgba32(190, 165, 115, 255)

    # Main body
    Entity(
        parent=wardrobe,
        model='cube',
        color=wood,
        scale=(2.8, 2.0, 0.9),
        position=(0, 1.0, 0)
    )

    # Three wardrobe doors
    for x in [-0.9, 0, 0.9]:

        Entity(
            parent=wardrobe,
            model='cube',
            color=dark_wood,
            scale=(0.85, 1.85, 0.045),
            position=(x, 1.0, -0.47)
        )

        # Door handle
        Entity(
            parent=wardrobe,
            model='cube',
            color=handle_color,
            scale=(0.045, 0.25, 0.06),
            position=(x + 0.32, 1.0, -0.51)
        )

    return wardrobe



# ==========================================
# BEDROOM - PLACE WARDROBE
# ==========================================

wardrobe_position = find_free_rectangle(
    preferred_position=(0, 26),
    room_columns=bedroom_columns,
    width=3,
    depth=1,
    rotation=0
)

wardrobe = None

if wardrobe_position is not None:

    row, col = wardrobe_position

    wardrobe = create_wardrobe(wardrobe_position)

    wardrobe.grid_position = wardrobe_position

    # Register all three occupied cells
    for offset in range(3):

        obstacle_cell = (row, col + offset)

        environment.add_wall(*obstacle_cell)

        static_obstacle_entities[obstacle_cell] = wardrobe

    print("Bedroom wardrobe created:", wardrobe_position)

else:
    print("No available space for the wardrobe!")


# ==========================================
# BEDROOM - STUDY DESK
# ==========================================

def create_study_desk(position):

    world_position = obstacle_grid_to_world(position)

    # Three cells wide: centre on the middle cell
    world_position.x += 1.0

    desk = Entity(position=world_position)

    desk.collider = BoxCollider(
        desk,
        center=Vec3(0, 0.7, 0),
        size=Vec3(2.8, 1.4, 0.9)
    )

    wood = color.rgba32(125, 80, 48, 255)
    dark_wood = color.rgba32(75, 48, 30, 255)

    # Desk top
    Entity(
        parent=desk,
        model='cube',
        color=wood,
        scale=(2.8, 0.12, 0.9),
        position=(0, 1.35, 0)
    )

    # Two side supports
    for x in [-1.15, 1.15]:

        Entity(
            parent=desk,
            model='cube',
            color=dark_wood,
            scale=(0.15, 1.3, 0.8),
            position=(x, 0.65, 0)
        )

    # Front drawer
    Entity(
        parent=desk,
        model='cube',
        color=dark_wood,
        scale=(1.0, 0.3, 0.05),
        position=(0, 1.05, -0.46)
    )

    # Drawer handle
    Entity(
        parent=desk,
        model='cube',
        color=color.rgba32(190, 165, 115, 255),
        scale=(0.25, 0.04, 0.04),
        position=(0, 1.05, -0.50)
    )

    return desk


# ==========================================
# BEDROOM - PLACE STUDY DESK
# ==========================================

study_desk_position = find_free_rectangle(
    preferred_position=(14, 25),
    room_columns=bedroom_columns,
    width=3,
    depth=1,
    rotation=0
)

study_desk = None

if study_desk_position is not None:

    row, col = study_desk_position

    study_desk = create_study_desk(
        study_desk_position
    )

    study_desk.grid_position = study_desk_position

    for offset in range(3):

        obstacle_cell = (row, col + offset)

        environment.add_wall(*obstacle_cell)

        static_obstacle_entities[obstacle_cell] = study_desk

    print("Study desk created:", study_desk_position)

else:
    print("No available space for study desk!")


# ==========================================
# BEDROOM - OFFICE CHAIR
# ==========================================

def create_office_chair(position):

    chair = Entity(position=position)

    black = color.rgba32(35, 38, 42, 255)
    cushion_color = color.rgba32(65, 70, 76, 255)
    metal = color.rgba32(110, 115, 120, 255)

    # Central support
    Entity(
        parent=chair,
        model='cylinder',
        color=metal,
        scale=(0.12, 0.65, 0.12),
        position=(0, 0.35, 0)
    )

    # Seat
    Entity(
        parent=chair,
        model='cube',
        color=cushion_color,
        scale=(0.9, 0.18, 0.85),
        position=(0, 0.75, 0)
    )

    # Backrest
    Entity(
        parent=chair,
        model='cube',
        color=black,
        scale=(0.85, 1.0, 0.16),
        position=(0, 1.3, 0.35)
    )

    # Five chair legs and wheels
    for angle in range(0, 360, 72):

        leg = Entity(
            parent=chair,
            model='cube',
            color=metal,
            scale=(0.65, 0.07, 0.09),
            position=(0, 0.12, 0),
            rotation_y=angle
        )

        Entity(
            parent=chair,
            model='sphere',
            color=black,
            scale=0.16,
            position=(
                0.28 * math.sin(math.radians(angle)),
                0.08,
                0.28 * math.cos(math.radians(angle))
            )
        )

    return chair


# ==========================================
# BEDROOM - PLACE OFFICE CHAIR
# ==========================================

office_chair = None

if study_desk is not None:

    desk_row, desk_col = study_desk.grid_position

    chair_position = (
        desk_row + 2,
        desk_col + 1
    )

    free_position = find_free_cell(
        chair_position,
        bedroom_columns
    )

    if free_position is not None:

        chair_world_position = obstacle_grid_to_world(
            free_position
        )
        

        office_chair = create_office_chair(
            chair_world_position

        )

        office_chair.rotation_y = 180
        office_chair.grid_position = free_position

        environment.add_wall(*free_position)

        static_obstacle_entities[free_position] = office_chair

        print("Office chair created:", free_position)


# ==================================
# GRID TO 3D COORDINATE CONVERSION
# ==================================

def grid_to_world(position):

    row, col = position

    x = col - (environment.cols - 1) / 2
    z = (environment.rows - 1) / 2 - row

    return Vec3(x, 0, z)

# Place the 3D robot at the AI starting position

robot.position = grid_to_world(ai_robot.get_position())

# ==========================================
# CHARGING STATION - WALL SIGN
# ==========================================

def create_charging_station_sign(position):

    sign = Entity(
        position=position,
        rotation_y=0
    )

    # Colors
    dark_frame = color.rgba32(25, 32, 40, 255)
    green = color.rgba32(50, 230, 110, 255)
    white = color.rgba32(240, 245, 245, 255)

    # Main signboard
    Entity(
        parent=sign,
        model='cube',
        color=dark_frame,
        scale=(3.2, 1.25, 0.12),
        position=(0, 0, 0)
    )

    # Green border at top
    Entity(
        parent=sign,
        model='cube',
        color=green,
        scale=(3.2, 0.045, 0.025),
        position=(0, 0.62, -0.07)
    )

    # Battery outline
    Entity(
        parent=sign,
        model='cube',
        color=green,
        scale=(0.48, 0.48, 0.04),
        position=(-1.05, 0.08, -0.09)
    )

    # Battery interior
    Entity(
        parent=sign,
        model='cube',
        color=dark_frame,
        scale=(0.37, 0.37, 0.045),
        position=(-1.05, 0.08, -0.12)
    )

    # Battery positive terminal
    Entity(
        parent=sign,
        model='cube',
        color=green,
        scale=(0.16, 0.12, 0.04),
        position=(-1.05, 0.36, -0.09)
    )

    # Battery charging bolt
    Text(
        parent=sign,
        text='⚡',
        position=(-1.14, 0.00, -0.18),
        scale=2.5,
        color=green
    )

    # Main title
    Text(
        parent=sign,
        text='CHARGING',
        position=(-0.65, 0.20, -0.12),
        scale=1.15,
        color=white
    )

    Text(
        parent=sign,
        text='STATION',
        position=(-0.65, -0.18, -0.12),
        scale=1.15,
        color=green
    )

    # Indicator light
    Entity(
        parent=sign,
        model='sphere',
        color=green,
        scale=0.12,
        position=(1.35, -0.43, -0.15)
    )

    return sign

# ==========================================
# CHARGING STATION - CIRCULAR MARKER
# ==========================================


def create_charging_marker(position):

    marker = Entity(
        position=position + Vec3(0, 0.15, 0)
    )

    # Charging pad: a subtle green disc on the floor under the dock
    Entity(
        parent=marker,
        model='cylinder',
        color=color.rgba32(50, 230, 110, 110),
        scale=(1.6, 0.02, 1.6),
        position=(0, 0, 0)
    )

    return marker



charging_position = grid_to_world(environment.charging_station)

charging_sign = create_charging_station_sign(
    position=charging_position + Vec3(0, 2.5, -0.5)
)

charging_marker = create_charging_marker(
    charging_position
)

# ==================================
# DECORATION
# ==================================

# Windows on the outer walls (visual only): (position, rotation_y)
WINDOW_LAYOUT = [
    ((-9, 1.7, 9.85), 0),
    ((0, 1.7, 9.85), 0),
    ((9, 1.7, 9.85), 0),
    ((-9, 1.7, -9.85), 0),
    ((9, 1.7, -9.85), 0),
    ((-14.85, 1.7, -5), 90),
    ((-14.85, 1.7, 5), 90),
    ((14.85, 1.7, -5), 90),
    ((14.85, 1.7, 5), 90),
]
for window_position, window_rotation in WINDOW_LAYOUT:
    create_window(window_position, rotation_y=window_rotation)

# Rugs under the living room, the middle room and the bedroom: (centre, size, colour)
RUG_LAYOUT = [
    ((-9, 3), (5.5, 5.0), (96, 120, 140)),
    ((0.5, 0.5), (4.5, 4.5), (120, 140, 100)),
    ((10, 0.5), (4.5, 6.0), (160, 120, 120)),
]
for rug_center, rug_size, rug_base in RUG_LAYOUT:
    create_rug(center=rug_center, size=rug_size, base=rug_base)

# Potted plants in the corners. They are furniture: the AI sees them as obstacles.
plant_cells = []
for cell in [(17, 1), (17, 28), (1, 28), (17, 19)]:
    row, col = cell
    if environment.grid[row][col] != EMPTY or cell == environment.charging_station:
        continue
    static_obstacle_entities[cell] = create_plant(grid_to_world(cell))
    environment.add_wall(row, col)
    plant_cells.append(cell)


# ==================================
# DUST
# ==================================

dust_rng = random.Random(DUST_SEED) if DUST_SEED is not None else random.Random()
dust_cells = environment.place_dust(DUST_DENSITY, dust_rng)

dust = DustField(dust_rng)
for dust_position in dust_cells:
    dust.add(dust_position, grid_to_world(dust_position))

log.info("Dust spots placed: %d (%.0f%% of the floor)",
         len(dust_cells), 100 * DUST_DENSITY)


# ==================================
# AUTONOMOUS CLEANING SYSTEM
# ==================================

if KNOWLEDGE_MODE == "full":
    knowledge = KnowledgeMap.from_world(environment, environment.charging_station)
else:
    knowledge = KnowledgeMap(environment.rows, environment.cols, environment.charging_station)

dynamic_obstacle_entities = {}
path_entities = []
show_path = False
time_scale = 1.0
SPEEDS = {'1': 1.0, '2': 2.0, '4': 4.0}

LED_COLORS = {
    "cleaning": color.rgba32(50, 230, 110, 255),
    "completed": color.rgba32(50, 230, 110, 255),
    "exploring": color.rgba32(0, 200, 255, 255),
    "charging": color.rgba32(255, 210, 40, 255),
    "returning": color.rgba32(255, 150, 40, 255),
    "stopped": color.rgba32(255, 60, 60, 255),
}


def clear_path_markers():

    for marker in path_entities:
        destroy(marker)

    path_entities.clear()


def draw_path(path):

    clear_path_markers()

    for position in path:

        path_entities.append(
            Entity(
                model='sphere',
                color=color.rgba32(0, 150, 255, 180),
                scale=0.18,
                position=grid_to_world(position) + Vec3(0, 0.08, 0)
            )
        )


def create_dynamic_obstacle(position):

    obstacle = Entity(
        position=grid_to_world(position)
    )

    obstacle.collider = BoxCollider(
        obstacle,
        center=Vec3(0, 0.4, 0),
        size=Vec3(0.7, 0.8, 0.7)
    )

    Entity(
        parent=obstacle,
        model='cube',
        color=color.rgba32(220, 100, 45, 255),
        scale=(0.7, 0.8, 0.7),
        position=(0, 0.4, 0)
    )

    dynamic_obstacle_entities[position] = obstacle


def move_robot(grid_position):
    """Physical check used by the simulation.

    Moves the 3D robot to `grid_position` and reports whether it touched
    anything. On a collision the robot is put back where it was.
    """
    previous = robot.position
    robot.position = grid_to_world(grid_position)

    if robot.intersects().hit:
        robot.position = previous
        return False

    return True


class SceneListener(SimulationListener):
    """Keeps the 3D scene in sync with simulation events."""

    def on_decision(self, action, target, path):
        if show_path:
            draw_path(path)

    def on_dirt_cleaned(self, cell):
        dust.remove(cell)

    def on_obstacle_added(self, cell):
        create_dynamic_obstacle(cell)

    def on_charge_started(self):
        clear_path_markers()

    def on_stopped(self, status, reason):
        print(f"\nSIMULATION STOPPED ({status}): {reason}")
        print(evaluator.format_report())

    def on_completed(self, summary):
        print("\nCLEANING COMPLETED!")
        print(evaluator.format_report())


simulation = Simulation(
    environment,
    ai_robot,
    knowledge,
    perception=perception,
    speed=ROBOT_SPEED,
    listener=SceneListener(),
    can_move=move_robot,
)

evaluator = PerformanceEvaluator(simulation)

# Place the 3D robot on its starting cell, then let the AI sense and choose
robot.position = grid_to_world(ai_robot.get_position())
simulation.start()

dashboard = Dashboard(camera.ui)


# ==================================
# KEYBOARD CONTROL
# ==================================

def toggle_path_view():

    global show_path

    show_path = not show_path

    if not show_path:
        clear_path_markers()


def input(key):

    global time_scale

    if key == 'v':
        toggle_robot_view()

    elif key == 'o':
        simulation.add_obstacle_on_route()

    elif key in ('p', 'space'):
        simulation.toggle_pause()

    elif key == 'g':
        toggle_path_view()

    elif key in SPEEDS:
        time_scale = SPEEDS[key]


# ==================================
# MAIN LOOP
# ==================================

last_led_state = None


def update_robot_lights():

    global last_led_state

    if simulation.status in ("stopped", "halted"):
        state = "stopped"
    else:
        state = ai_robot.state

    if state != last_led_state:
        led = LED_COLORS.get(state, LED_COLORS["cleaning"])
        left_led.color = led
        right_led.color = led
        last_led_state = state


def update():

    dt = time.dt * time_scale

    simulation.update(dt)
    dust.update(dt)

    if simulation.running:
        cleaning_brush.rotation_y += 900 * dt

    update_robot_lights()
    dashboard.update(simulation.summary(), paused=simulation.paused, speed=time_scale)


app.run()
