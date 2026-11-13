import numpy as np
import matplotlib.pyplot as plt

yaw_deg = 0  # yaw angle in degrees
yaw = np.deg2rad(yaw_deg)

# Unit vector from yaw
u = np.array([np.cos(yaw), np.sin(yaw)])

fig, ax = plt.subplots(figsize=(5, 5))
ax.quiver(0, 0, u[0], u[1], angles="xy", scale_units="xy", scale=1, color="tab:red")

# Unit circle for reference
t = np.linspace(0, 2 * np.pi, 200)
ax.plot(np.cos(t), np.sin(t), "k--", lw=0.5)

ax.set_xlim(-1.2, 1.2)
ax.set_ylim(-1.2, 1.2)
ax.set_aspect("equal")
ax.axhline(0, color="gray", lw=0.5)
ax.axvline(0, color="gray", lw=0.5)
ax.set_xlabel("x")
ax.set_ylabel("y")
ax.set_title(f"Unit vector at yaw = {yaw_deg}°")
ax.grid(True, alpha=0.3)
plt.show()