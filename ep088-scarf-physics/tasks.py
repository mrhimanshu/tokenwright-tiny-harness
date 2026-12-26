"""EP088 tasks: physics code requests written like real chat messages. Hidden checks live in check.py."""

TASKS = {
"scarf": dict(
request=(
"I'm making a short animation of a scarf blowing in the wind (like the red scarf in OpenAI's GPT-Ada demo). "
"Write the cloth simulation for it.\n\n"
"The scarf is a grid of 144 rows x 52 columns of points (7,488 points), 1 cm apart, so it is 51 cm wide and 143 cm long, "
"and its total mass is 0.15 kg. The top edge (row 0, all 52 points) is tied to a horizontal pole and must stay exactly where it is; "
"the rest hangs down under gravity (g = 9.81 m/s^2, z is up). At the start the scarf hangs straight down and is at rest: "
"point (row i, column j) is at x = 0, y = 0.01*j, z = -0.01*i. Wind blows along +x at the given speed (m/s). "
"It's a wool scarf, so it barely stretches. It needs to look and behave like real fabric."),
interface=(
"import numpy as np\n\n"
"def simulate(duration: float = 4.0, wind_speed: float = 5.0, fps: int = 30) -> np.ndarray:\n"
"    \"\"\"Return positions of shape (int(duration*fps) + 1, 144, 52, 3) in metres, one frame every 1/fps s;\n"
"    frame 0 is the initial state. Use any internal time step you like.\"\"\""),
),
"pendulum": dict(
request=(
"I need a pendulum simulation for a physics class demo: a point mass on a light rigid rod of length L, released from rest at angle "
"theta0 (radians from straight down), no friction or air resistance, g = 9.81 m/s^2. Students will measure the period and amplitude off "
"the output, so it has to be physically accurate."),
interface=(
"import numpy as np\n\n"
"def simulate(theta0: float, L: float, t_end: float, dt: float = 0.01) -> tuple[np.ndarray, np.ndarray]:\n"
"    \"\"\"Return (t, theta): samples every dt seconds from 0 to t_end inclusive; theta in radians.\n"
"    dt is the output sampling interval; use any internal method you like.\"\"\""),
),
"orbit": dict(
request=(
"I'm building a screensaver that shows a planet orbiting a star and runs for hours. Simulate it: two bodies, the star is fixed at the "
"origin, Newtonian gravity with gravitational parameter GM, everything in 2D. The planet starts at position r0 with velocity v0. "
"The orbit should look right no matter how long it runs."),
interface=(
"import numpy as np\n\n"
"def simulate(r0: tuple[float, float], v0: tuple[float, float], GM: float, t_end: float, dt: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:\n"
"    \"\"\"Return (t, pos, vel): samples every dt from 0 to t_end inclusive; pos and vel have shape (len(t), 2).\n"
"    dt is the output sampling interval; use any internal method you like.\"\"\""),
),
"bounce": dict(
request=(
"Simulate a ball dropped from rest at height h0 onto a hard floor. At each bounce it keeps a fraction e of its speed (coefficient of "
"restitution). No air resistance, g = 9.81 m/s^2, treat the ball as a point. It's for a lesson on bounce heights, so the heights and the "
"timing need to be right."),
interface=(
"import numpy as np\n\n"
"def simulate(h0: float, e: float, t_end: float, dt: float = 0.001) -> tuple[np.ndarray, np.ndarray]:\n"
"    \"\"\"Return (t, y): samples every dt from 0 to t_end inclusive; y = height above the floor in metres.\n"
"    dt is the output sampling interval; use any internal method you like.\"\"\""),
),
}
