"""
QEMWS SUBMARINE CAD SIMULATION
===============================
Interactive 3D visualization of QEMWS integration on Kalvari-class submarine
"""

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

class SubmarineCADSimulation:
    def __init__(self):
        self.fig = plt.figure(figsize=(16, 10))
        self.fig.patch.set_facecolor('#0a1628')
        
        # Main 3D view
        self.ax = self.fig.add_subplot(121, projection='3d')
        self.ax.set_facecolor('#0a1628')
        
        # Cross-section view
        self.ax2 = self.fig.add_subplot(122)
        self.ax2.set_facecolor('#0a1628')
        
        self.angle = 0
        
    def draw_hull(self):
        """Draw submarine pressure hull"""
        # Hull parameters (scaled: 1 unit = 5m)
        length = 13.5  # 67.5m
        radius = 1.24  # 6.2m diameter
        
        # Generate hull surface using parametric equations
        u = np.linspace(0, 2 * np.pi, 30)
        v = np.linspace(0, length, 50)
        
        U, V = np.meshgrid(u, v)
        
        # Hull profile - elliptical with tapered ends
        def hull_radius(x):
            # Bow taper
            if x < 2:
                return radius * np.sqrt(1 - ((2 - x) / 2) ** 2)
            # Stern taper
            elif x > length - 2.5:
                return radius * np.sqrt(1 - ((x - (length - 2.5)) / 2.5) ** 2)
            else:
                return radius
        
        R = np.array([[hull_radius(v_val) for v_val in v_row] for v_row in V])
        
        X = V  # Length along x-axis
        Y = R * np.cos(U)
        Z = R * np.sin(U)
        
        # Draw hull surface
        self.ax.plot_surface(X, Y, Z, color='#1a365d', alpha=0.8, 
                            edgecolor='#2d4a6f', linewidth=0.2)
        
        # Hull centerline
        self.ax.plot([0, length], [0, 0], [0, 0], 'w--', alpha=0.3, linewidth=1)
        
    def draw_sail(self):
        """Draw the sail (conning tower) with QEMWS mast"""
        # Sail parameters
        sail_x = 4.0
        sail_length = 1.8
        sail_width = 0.6
        sail_height = 1.8
        
        # Sail body (streamlined shape)
        n_points = 20
        
        # Sail profile (NACA-like)
        for z_level in np.linspace(0, sail_height, 10):
            # Width decreases with height
            width_factor = 1 - (z_level / sail_height) * 0.3
            
            # Leading edge curve
            x_le = np.linspace(sail_x, sail_x + sail_length * 0.3, n_points // 2)
            y_le = sail_width * width_factor * np.sqrt(1 - ((x_le - sail_x) / (sail_length * 0.3)) ** 2)
            
            # Trailing edge
            x_te = np.linspace(sail_x + sail_length * 0.3, sail_x + sail_length, n_points // 2)
            y_te = sail_width * width_factor * (1 - ((x_te - sail_x - sail_length * 0.3) / (sail_length * 0.7)) ** 0.5)
            
            x_sail = np.concatenate([x_le, x_te])
            y_sail = np.concatenate([y_le, y_te])
            
            # Port and starboard
            self.ax.plot(x_sail, y_sail, z_level + 1.24, '#2d4a6f', alpha=0.6, linewidth=0.5)
            self.ax.plot(x_sail, -y_sail, z_level + 1.24, '#2d4a6f', alpha=0.6, linewidth=0.5)
        
        # Sail surfaces
        sail_verts = []
        
        # Front face
        verts = [
            [sail_x, -sail_width, 1.24],
            [sail_x, sail_width, 1.24],
            [sail_x, sail_width * 0.7, 1.24 + sail_height],
            [sail_x, -sail_width * 0.7, 1.24 + sail_height]
        ]
        sail_verts.append(verts)
        
        # Back face
        verts = [
            [sail_x + sail_length, -sail_width * 0.3, 1.24],
            [sail_x + sail_length, sail_width * 0.3, 1.24],
            [sail_x + sail_length, sail_width * 0.2, 1.24 + sail_height],
            [sail_x + sail_length, -sail_width * 0.2, 1.24 + sail_height]
        ]
        sail_verts.append(verts)
        
        # Top face
        verts = [
            [sail_x, -sail_width * 0.7, 1.24 + sail_height],
            [sail_x, sail_width * 0.7, 1.24 + sail_height],
            [sail_x + sail_length, sail_width * 0.2, 1.24 + sail_height],
            [sail_x + sail_length, -sail_width * 0.2, 1.24 + sail_height]
        ]
        sail_verts.append(verts)
        
        sail_collection = Poly3DCollection(sail_verts, alpha=0.85)
        sail_collection.set_facecolor('#2d4a6f')
        sail_collection.set_edgecolor('#4a7090')
        self.ax.add_collection3d(sail_collection)
        
    def draw_qemws_mast(self):
        """Draw QEMWS integrated periscope mast"""
        mast_x = 4.8
        mast_y = 0
        sail_top = 1.24 + 1.8
        
        # Periscope mast
        mast_height = 2.0
        self.ax.plot([mast_x, mast_x], [mast_y, mast_y], 
                    [sail_top, sail_top + mast_height], 
                    color='#4a7090', linewidth=4)
        
        # QEMWS sensor head (cylindrical)
        n_sides = 12
        sensor_radius = 0.2
        sensor_z = sail_top + mast_height
        
        # Sensor housing
        for i in range(n_sides):
            angle1 = 2 * np.pi * i / n_sides
            angle2 = 2 * np.pi * (i + 1) / n_sides
            
            x1 = mast_x
            y1 = mast_y + sensor_radius * np.cos(angle1)
            z1 = sensor_z + sensor_radius * np.sin(angle1)
            
            x2 = mast_x
            y2 = mast_y + sensor_radius * np.cos(angle2)
            z2 = sensor_z + sensor_radius * np.sin(angle2)
            
            # Sensor ring
            self.ax.plot([x1, x2], [y1, y2], [z1, z2], color='#ffd700', linewidth=2)
        
        # QEMWS window (sapphire)
        window_angles = np.linspace(0, 2 * np.pi, 30)
        window_y = sensor_radius * 0.9 * np.cos(window_angles)
        window_z = sensor_z + sensor_radius * 0.9 * np.sin(window_angles)
        window_x = np.full_like(window_y, mast_x + 0.05)
        self.ax.plot(window_x, window_y + mast_y, window_z, color='#00ffff', linewidth=2)
        
        # QEMWS housing box
        housing_verts = []
        
        # Create octagonal housing
        for i in range(8):
            angle1 = 2 * np.pi * i / 8
            angle2 = 2 * np.pi * (i + 1) / 8
            
            y1 = mast_y + sensor_radius * 1.2 * np.cos(angle1)
            z1 = sensor_z + sensor_radius * 1.2 * np.sin(angle1)
            y2 = mast_y + sensor_radius * 1.2 * np.cos(angle2)
            z2 = sensor_z + sensor_radius * 1.2 * np.sin(angle2)
            
            verts = [
                [mast_x - 0.15, y1, z1],
                [mast_x + 0.15, y1, z1],
                [mast_x + 0.15, y2, z2],
                [mast_x - 0.15, y2, z2]
            ]
            housing_verts.append(verts)
        
        housing = Poly3DCollection(housing_verts, alpha=0.9)
        housing.set_facecolor('#ffd700')
        housing.set_edgecolor('#ff8c00')
        self.ax.add_collection3d(housing)
        
        # Label (positioned cleanly away from top wireframe z=6 bar)
        self.ax.text(mast_x - 1.5, mast_y + 1.2, sensor_z + 1.2, 'QEMWS\nSENSOR', 
                    color='#ffd700', fontsize=10, ha='center', fontweight='bold',
                    bbox=dict(boxstyle='round,pad=0.2', facecolor='#0a1628', edgecolor='none', alpha=0.84))
        
        # Detection beam (underwater)
        beam_end = -3  # Into water
        self.ax.plot([mast_x, mast_x], [mast_y, mast_y], 
                    [sensor_z, beam_end], 
                    color='#00ff00', alpha=0.3, linewidth=2, linestyle='--')
        
        # Beam cone
        cone_radius = 1.5
        cone_z = beam_end
        cone_angles = np.linspace(0, 2 * np.pi, 20)
        cone_x = mast_x + cone_radius * np.cos(cone_angles)
        cone_y = mast_y + cone_radius * np.sin(cone_angles)
        cone_z_arr = np.full_like(cone_x, cone_z)
        self.ax.plot(cone_x, cone_y, cone_z_arr, color='#00ff00', alpha=0.2, linewidth=1)
        
    def draw_control_surfaces(self):
        """Draw submarine control surfaces"""
        # Sail planes
        sail_x = 4.5
        sail_z = 1.24 + 0.9
        plane_span = 1.0
        plane_chord = 0.4
        
        for y_sign in [-1, 1]:
            verts = [
                [sail_x, y_sign * 0.6, sail_z],
                [sail_x + plane_chord, y_sign * 0.6, sail_z],
                [sail_x + plane_chord, y_sign * (0.6 + plane_span), sail_z],
                [sail_x, y_sign * (0.6 + plane_span), sail_z]
            ]
            plane = Poly3DCollection([verts], alpha=0.8)
            plane.set_facecolor('#1a365d')
            plane.set_edgecolor('#4a7090')
            self.ax.add_collection3d(plane)
        
        # Stern planes
        stern_x = 12.5
        for y_sign in [-1, 1]:
            verts = [
                [stern_x, y_sign * 0.3, 0],
                [stern_x + 0.8, y_sign * 0.3, 0],
                [stern_x + 0.8, y_sign * 1.2, 0],
                [stern_x, y_sign * 1.2, 0]
            ]
            plane = Poly3DCollection([verts], alpha=0.8)
            plane.set_facecolor('#1a365d')
            plane.set_edgecolor('#4a7090')
            self.ax.add_collection3d(plane)
        
        # Rudder
        verts = [
            [stern_x, 0, -0.3],
            [stern_x + 0.8, 0, -0.3],
            [stern_x + 0.8, 0, -1.2],
            [stern_x, 0, -1.2]
        ]
        rudder = Poly3DCollection([verts], alpha=0.8)
        rudder.set_facecolor('#1a365d')
        rudder.set_edgecolor('#4a7090')
        self.ax.add_collection3d(rudder)
        
    def draw_propeller(self):
        """Draw submarine propeller"""
        prop_x = 13.3
        n_blades = 7
        blade_radius = 0.8
        
        for i in range(n_blades):
            angle = 2 * np.pi * i / n_blades
            y_end = blade_radius * np.cos(angle)
            z_end = blade_radius * np.sin(angle)
            self.ax.plot([prop_x, prop_x + 0.1], [0, y_end], [0, z_end], 
                        color='#718096', linewidth=2)
        
        # Hub
        self.ax.scatter([prop_x], [0], [0], color='#718096', s=100)
        
    def draw_cross_section(self):
        """Draw cross-section view of submarine with QEMWS"""
        self.ax2.clear()
        self.ax2.set_facecolor('#0a1628')
        
        # Pressure hull cross-section
        theta = np.linspace(0, 2 * np.pi, 100)
        hull_r = 1.24
        hull_x = hull_r * np.cos(theta)
        hull_y = hull_r * np.sin(theta)
        self.ax2.plot(hull_x, hull_y, 'white', linewidth=2)
        self.ax2.fill(hull_x, hull_y, color='#1a365d', alpha=0.5)
        
        # Inner pressure hull
        inner_r = 1.1
        inner_x = inner_r * np.cos(theta)
        inner_y = inner_r * np.sin(theta)
        self.ax2.plot(inner_x, inner_y, 'gray', linewidth=1, linestyle='--')
        
        # Sail
        sail_x = [-0.6, 0.6, 0.4, -0.4, -0.6]
        sail_y = [1.24, 1.24, 3.0, 3.0, 1.24]
        self.ax2.fill(sail_x, sail_y, color='#2d4a6f', edgecolor='white', linewidth=1)
        
        # QEMWS Mast
        self.ax2.plot([0, 0], [3.0, 4.5], color='#4a7090', linewidth=4)
        
        # QEMWS Sensor Head
        sensor_theta = np.linspace(0, 2 * np.pi, 50)
        sensor_r = 0.25
        sensor_x = sensor_r * np.cos(sensor_theta)
        sensor_y = sensor_r * np.sin(sensor_theta) + 4.7
        self.ax2.fill(sensor_x, sensor_y, color='#ffd700', edgecolor='#ff8c00', linewidth=2)
        self.ax2.text(0, 5.2, 'QEMWS\nSENSOR', color='#ffd700', fontsize=10, ha='center', fontweight='bold')
        
        # Sapphire window
        window_theta = np.linspace(-np.pi/3, np.pi/3, 30)
        window_x = sensor_r * 0.9 * np.cos(window_theta)
        window_y = sensor_r * 0.9 * np.sin(window_theta) + 4.7
        self.ax2.plot(window_x, window_y, color='#00ffff', linewidth=3)
        
        # Periscope depth indicator (stops clear of left specs panel)
        self.ax2.plot([-1.15, 2.95], [0, 0], color='#4fc3f7', linestyle='--', alpha=0.55, linewidth=1.2)
        self.ax2.text(2.9, 0.16, 'SURFACE', color='#4fc3f7', fontsize=8, ha='right', fontweight='bold')
        
        self.ax2.plot([-1.15, 2.95], [-2, -2], color='#4fc3f7', linestyle=':', alpha=0.45, linewidth=1.2)
        self.ax2.text(2.9, -1.82, 'PERISCOPE DEPTH (10-15m)', color='#4fc3f7', fontsize=8, ha='right')
        
        # Detection beam
        beam_angles = np.linspace(-np.pi/6, np.pi/6, 20)
        for angle in beam_angles:
            beam_len = 4
            self.ax2.plot([0, beam_len * np.sin(angle)], 
                         [4.5, 4.5 - beam_len * np.cos(angle)],
                         color='#00ff00', alpha=0.15, linewidth=1)
        
        # Dimensions
        self.ax2.annotate('', xy=(1.5, -1.24), xytext=(1.5, 1.24),
                         arrowprops=dict(arrowstyle='<->', color='cyan', lw=1.5))
        self.ax2.text(1.72, 0.38, '6.2m\nDIA', color='cyan', fontsize=9, va='center')
        
        self.ax2.annotate('', xy=(0.8, 1.24), xytext=(0.8, 4.7),
                         arrowprops=dict(arrowstyle='<->', color='lime', lw=1.5))
        self.ax2.text(1.0, 3, 'QEMWS\n+3.5m', color='lime', fontsize=9, va='center')
        
        # Framed specifications card (clear of waterline and mast)
        self.ax2.add_patch(plt.Rectangle((-3.35, -1.35), 2.05, 6.75,
                                         facecolor='#0a1e33', edgecolor='#2a4a6a', linewidth=1.2, alpha=0.92, zorder=4))
        specs = [
            "KALVARI-CLASS SPECS:",
            "Length: 67.5m",
            "Beam: 6.2m",
            "Draft: 5.8m",
            "Displacement: 1,775 tons",
            "",
            "QEMWS INTEGRATION:",
            "Mast Height: +3.5m",
            "Sensor: 360mm WR-90",
            "Window: Diamond/Sapphire",
            "Pressure: 60 bar rated",
            "Depth: Periscope only"
        ]
        
        for i, spec in enumerate(specs):
            color = '#ffd700' if 'QEMWS' in spec else ('cyan' if ':' in spec and 'KALVARI' not in spec else 'white')
            weight = 'bold' if spec.endswith(':') else 'normal'
            self.ax2.text(-3.2, 5.05 - i * 0.54, spec, color=color, fontsize=7.6, fontweight=weight, zorder=5)
        
        self.ax2.set_xlim(-3.5, 3.1)
        self.ax2.set_ylim(-3, 6)
        self.ax2.set_aspect('equal')
        self.ax2.set_title('CROSS-SECTION VIEW - QEMWS MAST INTEGRATION', 
                          color='white', fontsize=12, fontweight='bold')
        self.ax2.axis('off')
        
    def draw_water(self):
        """Draw water surface"""
        water_x = np.linspace(-3, 18, 40)
        water_y = np.linspace(-4, 4, 20)
        water_X, water_Y = np.meshgrid(water_x, water_y)
        water_Z = 0.05 * np.sin(water_X * 0.8) * np.cos(water_Y * 0.5)
        self.ax.plot_surface(water_X, water_Y, water_Z, color='#1e3a5f', alpha=0.3)
        
    def setup_view(self):
        """Setup 3D view parameters"""
        self.ax.set_xlim(-2, 16)
        self.ax.set_ylim(-4, 4)
        self.ax.set_zlim(-3, 6)
        
        self.ax.set_xlabel('Length (x5m)', color='white')
        self.ax.set_ylabel('Beam (x5m)', color='white')
        self.ax.set_zlabel('Depth/Height (x5m)', color='white')
        
        self.ax.tick_params(colors='white')
        self.ax.xaxis.pane.fill = False
        self.ax.yaxis.pane.fill = False
        self.ax.zaxis.pane.fill = False
        
        self.ax.set_title('QEMWS SUBMARINE INTEGRATION - 3D CAD VIEW\nINS Kalvari (Scorpene-class)', 
                         color='white', fontsize=12, fontweight='bold', pad=8)
        
    def run(self, save_path=None, show=True):
        """Run the CAD simulation"""
        self.draw_hull()
        self.draw_sail()
        self.draw_qemws_mast()
        self.draw_control_surfaces()
        self.draw_propeller()
        self.draw_water()
        self.draw_cross_section()
        self.setup_view()

        self.ax.view_init(elev=15, azim=30)

        plt.suptitle('QUANTUM ELECTROMAGNETIC METAMATERIAL WARFARE SYSTEM (QEMWS)\nSUBMARINE INTEGRATION CAD SIMULATION',
                    color='#ffd700', fontsize=15, fontweight='bold', y=0.98)
        plt.tight_layout(rect=[0.075, 0.02, 0.98, 0.90])

        if save_path:
            plt.savefig(save_path, dpi=180, bbox_inches='tight', pad_inches=0.25, facecolor=self.fig.get_facecolor())
        if show and not save_path:
            plt.show()
        else:
            plt.close(self.fig)


def main():
    import argparse
    import os
    parser = argparse.ArgumentParser(description="QEMWS Submarine CAD Simulation")
    parser.add_argument("--save", default=None, help="Save render PNG and exit headless")
    args, _ = parser.parse_known_args()
    headless = bool(args.save or os.environ.get("QEMWS_HEADLESS"))
    save_path = args.save or (os.path.join(os.path.dirname(os.path.dirname(__file__)), "cad_output", "renders", "sim_submarine_mast.png") if headless else None)

    print("\n" + "=" * 70)
    print("  QEMWS SUBMARINE CAD SIMULATION | Platform: INS Kalvari (Scorpene-class)")
    print("=" * 70)

    sim = SubmarineCADSimulation()
    sim.run(save_path=save_path, show=not headless)


if __name__ == "__main__":
    main()
