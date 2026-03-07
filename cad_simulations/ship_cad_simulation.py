"""
QEMWS NAVAL SHIP CAD SIMULATION
================================
Interactive 3D visualization of QEMWS integration on Kolkata-class destroyer
"""

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import matplotlib.animation as animation

class ShipCADSimulation:
    def __init__(self):
        self.fig = plt.figure(figsize=(16, 10))
        self.fig.patch.set_facecolor('#1a1a2e')
        
        # Main 3D view
        self.ax = self.fig.add_subplot(121, projection='3d')
        self.ax.set_facecolor('#1a1a2e')
        
        # Side profile view
        self.ax2 = self.fig.add_subplot(122)
        self.ax2.set_facecolor('#1a1a2e')
        
        self.angle = 0
        
    def draw_hull(self):
        """Draw the ship hull"""
        # Hull parameters (scaled: 1 unit = 10m)
        length = 16.3  # 163m
        beam = 1.74    # 17.4m
        draft = 0.64   # 6.4m
        
        # Hull vertices - simplified bow shape
        hull_x = np.array([0, 1, 2, 14, 15, 16, 16.3, 16, 15, 14, 2, 1, 0])
        hull_y_port = np.array([0, 0.4, 0.7, 0.87, 0.85, 0.7, 0, -0.7, -0.85, -0.87, -0.7, -0.4, 0])
        hull_y_star = -hull_y_port
        
        # Draw waterline
        for z in [0, -0.3, -0.64]:
            scale = 1 + z * 0.15
            self.ax.plot(hull_x, hull_y_port * scale, z, 'gray', alpha=0.5, linewidth=1)
            self.ax.plot(hull_x, hull_y_star * scale, z, 'gray', alpha=0.5, linewidth=1)
        
        # Hull surface
        hull_verts = []
        for i in range(len(hull_x) - 1):
            # Port side panel
            verts = [
                [hull_x[i], hull_y_port[i], 0],
                [hull_x[i+1], hull_y_port[i+1], 0],
                [hull_x[i+1], hull_y_port[i+1] * 0.85, -0.64],
                [hull_x[i], hull_y_port[i] * 0.85, -0.64]
            ]
            hull_verts.append(verts)
            
            # Starboard side panel
            verts_s = [
                [hull_x[i], hull_y_star[i], 0],
                [hull_x[i+1], hull_y_star[i+1], 0],
                [hull_x[i+1], hull_y_star[i+1] * 0.85, -0.64],
                [hull_x[i], hull_y_star[i] * 0.85, -0.64]
            ]
            hull_verts.append(verts_s)
        
        hull_collection = Poly3DCollection(hull_verts, alpha=0.7)
        hull_collection.set_facecolor('#4a5568')
        hull_collection.set_edgecolor('#718096')
        self.ax.add_collection3d(hull_collection)
        
        # Deck
        deck_x = np.linspace(1, 15, 20)
        deck_y = np.linspace(-0.8, 0.8, 10)
        deck_X, deck_Y = np.meshgrid(deck_x, deck_y)
        deck_Z = np.zeros_like(deck_X) + 0.05
        self.ax.plot_surface(deck_X, deck_Y, deck_Z, color='#2d3748', alpha=0.8)
        
    def draw_superstructure(self):
        """Draw ship superstructure"""
        # Main superstructure block
        self.draw_box(5, -0.6, 0.05, 6, 1.2, 1.5, '#3d4f5f', 'Main Superstructure')
        
        # Bridge
        self.draw_box(7, -0.4, 1.55, 2.5, 0.8, 0.8, '#4a6572', 'Bridge')
        
        # Bridge windows
        for i in range(5):
            self.ax.plot([7.3 + i*0.4, 7.3 + i*0.4], [-0.41, -0.41], [1.8, 2.1], 'cyan', linewidth=2, alpha=0.7)
        
        # Funnel
        self.draw_box(9, -0.3, 0.05, 1.5, 0.6, 2.2, '#2d3748', 'Funnel')
        
        # Helicopter deck
        self.draw_box(12, -0.7, 0.05, 3, 1.4, 0.1, '#4a5568', 'Helo Deck')
        
        # Hangar
        self.draw_box(11, -0.5, 0.15, 1.5, 1.0, 1.0, '#3d4f5f', 'Hangar')
        
    def draw_qemws_system(self):
        """Draw QEMWS antenna array and components"""
        # Main mast
        mast_x, mast_y = 8, 0
        mast_height = 4.5
        
        # Mast structure
        self.ax.plot([mast_x, mast_x], [mast_y, mast_y], [2.35, mast_height], 
                     color='#718096', linewidth=3)
        
        # QEMWS Array Housing (golden/yellow for visibility)
        array_size = 0.5
        array_z = mast_height
        
        # Four-panel QEMWS array (rotated pyramid shape)
        panels = [
            # Front panel
            [[mast_x - array_size, mast_y, array_z],
             [mast_x + array_size, mast_y, array_z],
             [mast_x + array_size, mast_y, array_z + 0.8],
             [mast_x - array_size, mast_y, array_z + 0.8]],
            # Back panel
            [[mast_x - array_size, mast_y, array_z],
             [mast_x + array_size, mast_y, array_z],
             [mast_x + array_size, mast_y, array_z + 0.8],
             [mast_x - array_size, mast_y, array_z + 0.8]],
            # Port panel
            [[mast_x, mast_y - array_size, array_z],
             [mast_x, mast_y + array_size, array_z],
             [mast_x, mast_y + array_size, array_z + 0.8],
             [mast_x, mast_y - array_size, array_z + 0.8]],
        ]
        
        # Draw octagonal QEMWS housing
        n_sides = 8
        radius = 0.4
        for i in range(n_sides):
            angle1 = 2 * np.pi * i / n_sides
            angle2 = 2 * np.pi * (i + 1) / n_sides
            
            x1 = mast_x + radius * np.cos(angle1)
            y1 = mast_y + radius * np.sin(angle1)
            x2 = mast_x + radius * np.cos(angle2)
            y2 = mast_y + radius * np.sin(angle2)
            
            panel = [
                [x1, y1, array_z],
                [x2, y2, array_z],
                [x2, y2, array_z + 0.6],
                [x1, y1, array_z + 0.6]
            ]
            
            qemws_panel = Poly3DCollection([panel], alpha=0.9)
            qemws_panel.set_facecolor('#ffd700')  # Gold color
            qemws_panel.set_edgecolor('#ff8c00')
            self.ax.add_collection3d(qemws_panel)
        
        # Top cap
        top_verts = []
        for i in range(n_sides):
            angle = 2 * np.pi * i / n_sides
            top_verts.append([mast_x + radius * np.cos(angle), 
                             mast_y + radius * np.sin(angle), 
                             array_z + 0.6])
        top_panel = Poly3DCollection([top_verts], alpha=0.9)
        top_panel.set_facecolor('#ffd700')
        self.ax.add_collection3d(top_panel)
        
        # Emitter beams (showing scanning pattern)
        for angle in [0, 45, 90, 135, 180, 225, 270, 315]:
            rad = np.radians(angle)
            beam_len = 3
            self.ax.plot([mast_x, mast_x + beam_len * np.cos(rad)],
                        [mast_y, mast_y + beam_len * np.sin(rad)],
                        [array_z + 0.3, array_z + 0.3],
                        color='#00ff00', alpha=0.3, linewidth=1, linestyle='--')
        
        # Label
        self.ax.text(mast_x, mast_y, array_z + 1.2, 'QEMWS\nARRAY', 
                    color='#ffd700', fontsize=10, ha='center', fontweight='bold')
        
        # Electronics room
        self.draw_box(6, 0.3, 0.05, 1.5, 0.4, 0.8, '#2d5a2d', 'QEMWS\nElectronics')
        
    def draw_box(self, x, y, z, dx, dy, dz, color, label=''):
        """Draw a 3D box"""
        vertices = [
            [[x, y, z], [x+dx, y, z], [x+dx, y+dy, z], [x, y+dy, z]],  # bottom
            [[x, y, z+dz], [x+dx, y, z+dz], [x+dx, y+dy, z+dz], [x, y+dy, z+dz]],  # top
            [[x, y, z], [x+dx, y, z], [x+dx, y, z+dz], [x, y, z+dz]],  # front
            [[x, y+dy, z], [x+dx, y+dy, z], [x+dx, y+dy, z+dz], [x, y+dy, z+dz]],  # back
            [[x, y, z], [x, y+dy, z], [x, y+dy, z+dz], [x, y, z+dz]],  # left
            [[x+dx, y, z], [x+dx, y+dy, z], [x+dx, y+dy, z+dz], [x+dx, y, z+dz]],  # right
        ]
        
        box = Poly3DCollection(vertices, alpha=0.8)
        box.set_facecolor(color)
        box.set_edgecolor('#ffffff')
        self.ax.add_collection3d(box)
        
    def draw_weapons(self):
        """Draw weapon systems"""
        # Forward gun (Oto Melara)
        self.draw_box(2.5, -0.2, 0.05, 0.5, 0.4, 0.4, '#4a5568', '')
        self.ax.plot([2.75, 2.0], [0, 0], [0.35, 0.5], color='#718096', linewidth=4)
        
        # VLS cells
        self.draw_box(4, -0.4, 0.05, 0.8, 0.8, 0.3, '#2d3748', 'VLS')
        
        # CIWS
        self.draw_box(10.5, 0.4, 1.55, 0.3, 0.3, 0.3, '#4a5568', 'CIWS')
        
    def draw_side_profile(self):
        """Draw 2D side profile with dimensions"""
        self.ax2.clear()
        self.ax2.set_facecolor('#1a1a2e')
        
        # Hull outline
        hull_x = [0, 16.3, 16.3, 15.5, 2, 0.5, 0]
        hull_y = [0, 0, -0.64, -0.64, -0.64, -0.3, 0]
        self.ax2.fill(hull_x, hull_y, color='#4a5568', edgecolor='white', linewidth=1)
        
        # Superstructure
        self.ax2.add_patch(plt.Rectangle((5, 0), 6, 1.5, color='#3d4f5f', edgecolor='white'))
        self.ax2.add_patch(plt.Rectangle((7, 1.5), 2.5, 0.8, color='#4a6572', edgecolor='white'))
        self.ax2.add_patch(plt.Rectangle((9, 0), 1.5, 2.2, color='#2d3748', edgecolor='white'))
        self.ax2.add_patch(plt.Rectangle((11, 0), 1.5, 1.0, color='#3d4f5f', edgecolor='white'))
        
        # Mast
        self.ax2.plot([8, 8], [2.3, 4.5], color='#718096', linewidth=3)
        
        # QEMWS Array
        self.ax2.add_patch(plt.Rectangle((7.6, 4.5), 0.8, 0.6, color='#ffd700', edgecolor='#ff8c00', linewidth=2))
        self.ax2.text(8, 5.4, 'QEMWS\nARRAY', color='#ffd700', fontsize=9, ha='center', fontweight='bold')
        
        # Dimensions
        self.ax2.annotate('', xy=(16.3, -1.2), xytext=(0, -1.2),
                         arrowprops=dict(arrowstyle='<->', color='cyan', lw=1.5))
        self.ax2.text(8, -1.5, '163m', color='cyan', fontsize=10, ha='center')
        
        self.ax2.annotate('', xy=(17, 0), xytext=(17, 4.5),
                         arrowprops=dict(arrowstyle='<->', color='lime', lw=1.5))
        self.ax2.text(17.5, 2.2, '45m\n(mast)', color='lime', fontsize=9, ha='left')
        
        # Waterline
        self.ax2.axhline(y=0, color='#4fc3f7', linestyle='--', alpha=0.5, linewidth=1)
        self.ax2.text(-0.5, 0.1, 'WL', color='#4fc3f7', fontsize=8)
        
        self.ax2.set_xlim(-2, 20)
        self.ax2.set_ylim(-2, 7)
        self.ax2.set_aspect('equal')
        self.ax2.set_title('SIDE PROFILE - INS Chennai (Kolkata-class)', 
                          color='white', fontsize=12, fontweight='bold')
        self.ax2.axis('off')
        
        # Specifications box
        specs = [
            "SPECIFICATIONS:",
            "Length: 163m",
            "Beam: 17.4m", 
            "Draft: 6.4m",
            "Displacement: 7,500 tons",
            "",
            "QEMWS ARRAY:",
            "Height: 45m (above WL)",
            "Aperture: 1.0 m²",
            "Coverage: 360°",
            "Range: 600+ km"
        ]
        for i, spec in enumerate(specs):
            color = '#ffd700' if 'QEMWS' in spec else ('cyan' if ':' in spec and 'SPEC' not in spec else 'white')
            weight = 'bold' if spec.endswith(':') else 'normal'
            self.ax2.text(-1.5, 6 - i * 0.5, spec, color=color, fontsize=8, fontweight=weight)
        
    def draw_water(self):
        """Draw water surface"""
        water_x = np.linspace(-5, 25, 50)
        water_y = np.linspace(-5, 5, 20)
        water_X, water_Y = np.meshgrid(water_x, water_y)
        water_Z = 0.1 * np.sin(water_X * 0.5 + self.angle * 0.1) * np.cos(water_Y * 0.3)
        water_Z -= 0.65
        self.ax.plot_surface(water_X, water_Y, water_Z, color='#1e3a5f', alpha=0.4)
        
    def setup_view(self):
        """Setup 3D view parameters"""
        self.ax.set_xlim(-2, 20)
        self.ax.set_ylim(-5, 5)
        self.ax.set_zlim(-2, 6)
        
        self.ax.set_xlabel('Length (x10m)', color='white')
        self.ax.set_ylabel('Beam (x10m)', color='white')
        self.ax.set_zlabel('Height (x10m)', color='white')
        
        self.ax.tick_params(colors='white')
        self.ax.xaxis.pane.fill = False
        self.ax.yaxis.pane.fill = False
        self.ax.zaxis.pane.fill = False
        
        self.ax.set_title('QEMWS NAVAL INTEGRATION - 3D CAD VIEW\nINS Chennai (Kolkata-class Destroyer)', 
                         color='white', fontsize=14, fontweight='bold', pad=20)
        
    def animate(self, frame):
        """Animation function for rotating view"""
        self.angle = frame
        self.ax.view_init(elev=20, azim=frame)
        return []
        
    def run(self, animate_view=True):
        """Run the CAD simulation"""
        self.draw_hull()
        self.draw_superstructure()
        self.draw_qemws_system()
        self.draw_weapons()
        self.draw_water()
        self.draw_side_profile()
        self.setup_view()
        
        self.ax.view_init(elev=25, azim=45)
        
        plt.tight_layout()
        
        if animate_view:
            ani = animation.FuncAnimation(self.fig, self.animate, frames=range(0, 360, 2),
                                         interval=50, blit=True)
        
        plt.suptitle('QUANTUM ELECTROMAGNETIC METAMATERIAL WARFARE SYSTEM (QEMWS)\nNAVAL SHIP INTEGRATION CAD SIMULATION', 
                    color='#ffd700', fontsize=16, fontweight='bold', y=0.98)
        
        plt.show()


def main():
    print()
    print("=" * 70)
    print("  QEMWS NAVAL SHIP CAD SIMULATION")
    print("  Platform: INS Chennai (Kolkata-class Destroyer)")
    print("=" * 70)
    print()
    print("  Loading 3D CAD model...")
    print("  - Hull geometry")
    print("  - Superstructure")
    print("  - QEMWS array integration")
    print("  - Weapons systems")
    print()
    print("  Controls:")
    print("  - Left mouse: Rotate view")
    print("  - Right mouse: Zoom")
    print("  - Middle mouse: Pan")
    print()
    
    sim = ShipCADSimulation()
    sim.run(animate_view=False)  # Set True for auto-rotation


if __name__ == "__main__":
    main()
