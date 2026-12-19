"""
Settings shared by the 3D game, the experiments and the layout preview.
Change values here rather than in the code.
"""

# How much the robot knows about the house at the start:
#   "full":    it starts with the complete map (default)
#   "explore": it maps the house with its sensor
KNOWLEDGE_MODE = "full"

ROBOT_SPEED = 4.0          # grid cells per second at 1x speed
SENSOR_RANGE = 2           # cells (Manhattan distance)

DUST_DENSITY = 0.35        # share of the free floor that is covered in dust
DUST_SEED = None           # an integer gives the same dust layout every run

SHOW_FPS = False           # the frame-rate counter in the corner
LOG_LEVEL = "WARNING"      # "INFO" prints the robot's decisions to the console
