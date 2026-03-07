"""
QEMWS AIRCRAFT CAD SIMULATION
==============================
Interactive 3D visualization of QEMWS targeting pod on Su-30MKI
"""

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import matplotlib.patches as mpatches

class AircraftCADSimulation:
    def __init__(self):
        self.fig = plt.figure(figsize=(16, 10))
        self.fig.patch.set_facecolor('#0d1421')
        
        # Main 3D view
        self.ax = self.fig.add_subplot(121, projection='3d')
        self.ax.set_facecolor('#0d1421')
        
        # Pod detail view
        self.ax2 = self.fig.add_subplot(122)
        self.ax2.set_facecolor('#0d1421')
        
    def draw_fuselage(self):
        """Draw aircraft fuselage"""
        # Fuselage parameters (scale: 1 unit = 1m)
        length = 21.9  # Su-30MKI length
        
        # Nose section (ogive)
        nose_length = 5
        nose_points = 30
        for i in range(nose_points):
            t = i / nose_points
            x = t * nose_length
            radius = 0.8 * np.sqrt(t)  # Ogive profile
            
            theta = np.linspace(0, 2 * np.pi, 20)
            y = radius * np.cos(theta)
            z = radius * np.sin(theta)
            x_arr = np.full_like(y, x)
            
            self.ax.plot(x_arr, y, z, color='#4a5568', alpha=0.4, linewidth=0.5)
        
        # Main fuselage (constant section)
        main_length = 12
        fuselage_width = 1.6
        fuselage_height = 1.4
        
        for x in np.linspace(nose_length, nose_length + main_length, 20):
            # Elliptical cross-section
            theta = np.linspace(0, 2 * np.pi, 20)
            y = fuselage_width / 2 * np.cos(theta)
            z = fuselage_height / 2 * np.sin(theta)
            x_arr = np.full_like(y, x)
            
            self.ax.plot(x_arr, y, z, color='#4a5568', alpha=0.4, linewidth=0.5)
        
        # Tail section
        tail_start = nose_length + main_length
        tail_length = length - tail_start
        
        for i in range(15):
            t = i / 15
            x = tail_start + t * tail_length
            width = fuselage_width / 2 * (1 - t * 0.6)
            height = fuselage_height / 2 * (1 - t * 0.5)
            
            theta = np.linspace(0, 2 * np.pi, 20)
            y = width * np.cos(theta)
            z = height * np.sin(theta)
            x_arr = np.full_like(y, x)
            
            self.ax.plot(x_arr, y, z, color='#4a5568', alpha=0.4, linewidth=0.5)
        
        # Fuselage surface panels (simplified)
        fuse_verts = []
        
        # Top surface
        x_coords = [0, 5, 17, 21.9]
        y_coords = [0, 0.8, 0.8, 0.3]
        z_top = [0, 0.7, 0.7, 0.4]
        
        for i in range(len(x_coords) - 1):
            verts = [
                [x_coords[i], -y_coords[i], z_top[i]],
                [x_coords[i+1], -y_coords[i+1], z_top[i+1]],
                [x_coords[i+1], y_coords[i+1], z_top[i+1]],
                [x_coords[i], y_coords[i], z_top[i]]
            ]
            fuse_verts.append(verts)
        
        fuse_surface = Poly3DCollection(fuse_verts, alpha=0.7)
        fuse_surface.set_facecolor('#3d4f5f')
        fuse_surface.set_edgecolor('#5a6f7f')
        self.ax.add_collection3d(fuse_surface)
        
        # Cockpit canopy
        canopy_verts = [
            [3, -0.4, 0.7],
            [7, -0.4, 0.9],
            [7, 0.4, 0.9],
            [3, 0.4, 0.7]
        ]
        canopy = Poly3DCollection([canopy_verts], alpha=0.5)
        canopy.set_facecolor('#4fc3f7')
        canopy.set_edgecolor('#00bcd4')
        self.ax.add_collection3d(canopy)
        
    def draw_wings(self):
        """Draw delta wings with canards"""
        # Main wing (delta configuration)
        wing_root_x = 8
        wing_tip_x = 15
        wing_span = 7.3  # Half span (14.7m total)
        
        # Port wing
        wing_verts_port = [
            [wing_root_x, 0.8, 0],      # Root leading
            [wing_tip_x, wing_span, 0], # Tip leading
            [wing_tip_x + 3, wing_span, 0],  # Tip trailing
            [wing_root_x + 8, 0.8, 0]   # Root trailing
        ]
        
        # Starboard wing
        wing_verts_star = [
            [wing_root_x, -0.8, 0],
            [wing_tip_x, -wing_span, 0],
            [wing_tip_x + 3, -wing_span, 0],
            [wing_root_x + 8, -0.8, 0]
        ]
        
        for verts in [wing_verts_port, wing_verts_star]:
            wing = Poly3DCollection([verts], alpha=0.8)
            wing.set_facecolor('#3d4f5f')
            wing.set_edgecolor('#718096')
            self.ax.add_collection3d(wing)
        
        # Leading edge extensions (LERX)
        lerx_port = [
            [5, 0.8, 0.3],
            [8, 2.0, 0.1],
            [10, 2.0, 0],
            [8, 0.8, 0.1]
        ]
        lerx_star = [
            [5, -0.8, 0.3],
            [8, -2.0, 0.1],
            [10, -2.0, 0],
            [8, -0.8, 0.1]
        ]
        
        for verts in [lerx_port, lerx_star]:
            lerx = Poly3DCollection([verts], alpha=0.8)
            lerx.set_facecolor('#4a5f6f')
            lerx.set_edgecolor('#718096')
            self.ax.add_collection3d(lerx)
        
        # Canards
        canard_x = 5
        canard_span = 2.5
        
        canard_port = [
            [canard_x, 0.6, 0.2],
            [canard_x + 0.5, canard_span, 0.1],
            [canard_x + 1.5, canard_span, 0.1],
            [canard_x + 1.5, 0.6, 0.2]
        ]
        canard_star = [
            [canard_x, -0.6, 0.2],
            [canard_x + 0.5, -canard_span, 0.1],
            [canard_x + 1.5, -canard_span, 0.1],
            [canard_x + 1.5, -0.6, 0.2]
        ]
        
        for verts in [canard_port, canard_star]:
            canard = Poly3DCollection([verts], alpha=0.8)
            canard.set_facecolor('#4a5f6f')
            canard.set_edgecolor('#718096')
            self.ax.add_collection3d(canard)
        
    def draw_tail(self):
        """Draw vertical stabilizers"""
        # Twin vertical tails (canted outward)
        tail_x = 18
        tail_height = 3.5
        tail_chord = 3
        cant_angle = 15  # degrees
        
        for y_base, cant_dir in [(2.5, 1), (-2.5, -1)]:
            # Canted tail
            verts = [
                [tail_x, y_base, 0.3],
                [tail_x + tail_chord, y_base + cant_dir * tail_height * np.tan(np.radians(cant_angle)), 0.3],
                [tail_x + tail_chord - 1, y_base + cant_dir * (tail_height * np.tan(np.radians(cant_angle)) + 0.5), tail_height],
                [tail_x + 0.5, y_base + cant_dir * 0.3, tail_height * 0.7]
            ]
            tail = Poly3DCollection([verts], alpha=0.8)
            tail.set_facecolor('#3d4f5f')
            tail.set_edgecolor('#718096')
            self.ax.add_collection3d(tail)
        
    def draw_engines(self):
        """Draw twin engine nacelles"""
        engine_length = 6
        engine_radius = 0.5
        
        for y_pos in [1.5, -1.5]:
            # Engine intake
            theta = np.linspace(0, 2 * np.pi, 20)
            
            # Intake
            for i, x in enumerate(np.linspace(8, 8 + engine_length, 15)):
                t = i / 15
                r = engine_radius * (1.2 - 0.3 * t)  # Slight taper
                
                y = y_pos + r * np.cos(theta)
                z = -0.3 + r * np.sin(theta)
                x_arr = np.full_like(y, x)
                
                self.ax.plot(x_arr, y, z, color='#2d3748', alpha=0.5, linewidth=0.5)
            
            # Nozzle (afterburner)
            nozzle_x = 8 + engine_length
            nozzle = plt.Circle((0, 0), engine_radius * 0.8)
            
            theta = np.linspace(0, 2 * np.pi, 30)
            nozzle_y = y_pos + engine_radius * 0.8 * np.cos(theta)
            nozzle_z = -0.3 + engine_radius * 0.8 * np.sin(theta)
            nozzle_x_arr = np.full_like(nozzle_y, nozzle_x + 0.5)
            
            self.ax.plot(nozzle_x_arr, nozzle_y, nozzle_z, color='#ff6b00', linewidth=2)
            
    def draw_qemws_pod(self):
        """Draw QEMWS targeting pod"""
        # Pod mounted on centerline station
        pod_x = 10  # Position along fuselage
        pod_y = 0   # Centerline
        pod_z = -0.8  # Below fuselage
        
        pod_length = 2.5
        pod_radius = 0.2
        
        # Pod body (cylindrical with ogive nose)
        n_sections = 30
        
        for i in range(n_sections):
            t = i / n_sections
            x = pod_x + t * pod_length
            
            # Ogive nose for first 20%
            if t < 0.2:
                r = pod_radius * np.sqrt(t / 0.2)
            # Boat-tail for last 15%
            elif t > 0.85:
                r = pod_radius * (1 - (t - 0.85) / 0.15 * 0.3)
            else:
                r = pod_radius
            
            theta = np.linspace(0, 2 * np.pi, 20)
            y = pod_y + r * np.cos(theta)
            z = pod_z + r * np.sin(theta)
            x_arr = np.full_like(y, x)
            
            self.ax.plot(x_arr, y, z, color='#ffd700', alpha=0.7, linewidth=0.8)
        
        # Pod surface
        pod_verts = []
        n_faces = 8
        
        for i in range(n_faces):
            angle1 = 2 * np.pi * i / n_faces
            angle2 = 2 * np.pi * (i + 1) / n_faces
            
            y1 = pod_y + pod_radius * np.cos(angle1)
            z1 = pod_z + pod_radius * np.sin(angle1)
            y2 = pod_y + pod_radius * np.cos(angle2)
            z2 = pod_z + pod_radius * np.sin(angle2)
            
            verts = [
                [pod_x + 0.5, y1, z1],
                [pod_x + pod_length - 0.4, y1, z1],
                [pod_x + pod_length - 0.4, y2, z2],
                [pod_x + 0.5, y2, z2]
            ]
            pod_verts.append(verts)
        
        pod_surface = Poly3DCollection(pod_verts, alpha=0.85)
        pod_surface.set_facecolor('#ffd700')
        pod_surface.set_edgecolor('#ff8c00')
        self.ax.add_collection3d(pod_surface)
        
        # Sensor window (ZnSe)
        window_x = pod_x + 0.3
        window_theta = np.linspace(-np.pi/2, np.pi/2, 30)
        window_y = pod_y + pod_radius * 0.9 * np.cos(window_theta)
        window_z = pod_z + pod_radius * 0.9 * np.sin(window_theta)
        window_x_arr = np.full_like(window_y, window_x)
        
        self.ax.plot(window_x_arr, window_y, window_z, color='#00ffff', linewidth=3)
        
        # Gimbal indication
        self.ax.scatter([pod_x + 0.8], [pod_y], [pod_z], color='#00ffff', s=50)
        
        # Label
        self.ax.text(pod_x + pod_length / 2, pod_y, pod_z - 0.6, 
                    'QEMWS\nPOD', color='#ffd700', fontsize=10, 
                    ha='center', fontweight='bold')
        
        # Scanning beam
        beam_angles = np.linspace(-30, 30, 10)
        for angle in beam_angles:
            rad = np.radians(angle)
            beam_len = 3
            self.ax.plot([pod_x + 0.5, pod_x + 0.5 - beam_len * np.cos(rad)],
                        [pod_y, pod_y + beam_len * np.sin(rad)],
                        [pod_z, pod_z - beam_len * 0.3],
                        color='#00ff00', alpha=0.15, linewidth=1)
        
        # Pylon
        pylon_verts = [
            [pod_x + 0.8, -0.1, -0.4],
            [pod_x + 1.8, -0.1, -0.4],
            [pod_x + 1.8, 0.1, -0.4],
            [pod_x + 0.8, 0.1, -0.4],
            [pod_x + 0.8, -0.08, pod_z + pod_radius],
            [pod_x + 1.8, -0.08, pod_z + pod_radius],
            [pod_x + 1.8, 0.08, pod_z + pod_radius],
            [pod_x + 0.8, 0.08, pod_z + pod_radius]
        ]
        
        # Pylon faces
        pylon_faces = [
            [pylon_verts[0], pylon_verts[1], pylon_verts[5], pylon_verts[4]],
            [pylon_verts[2], pylon_verts[3], pylon_verts[7], pylon_verts[6]],
            [pylon_verts[0], pylon_verts[3], pylon_verts[7], pylon_verts[4]],
            [pylon_verts[1], pylon_verts[2], pylon_verts[6], pylon_verts[5]]
        ]
        
        pylon = Poly3DCollection(pylon_faces, alpha=0.8)
        pylon.set_facecolor('#4a5568')
        pylon.set_edgecolor('#718096')
        self.ax.add_collection3d(pylon)
        
    def draw_pod_detail(self):
        """Draw detailed pod cross-section"""
        self.ax2.clear()
        self.ax2.set_facecolor('#0d1421')
        
        # Pod outline (side view)
        pod_x = np.array([0, 0.3, 0.5, 2.0, 2.3, 2.5, 2.3, 2.0, 0.5, 0.3, 0])
        pod_y = np.array([0, 0.18, 0.2, 0.2, 0.18, 0, -0.18, -0.2, -0.2, -0.18, 0])
        
        self.ax2.fill(pod_x, pod_y, color='#ffd700', edgecolor='#ff8c00', linewidth=2, alpha=0.8)
        
        # Internal components
        
        # Sensor window
        window_theta = np.linspace(-np.pi/2, np.pi/2, 50)
        window_x = 0.1 + 0.1 * np.cos(window_theta)
        window_y = 0.15 * np.sin(window_theta)
        self.ax2.plot(window_x, window_y, color='#00ffff', linewidth=3)
        self.ax2.text(0.1, -0.35, 'ZnSe\nWindow', color='#00ffff', fontsize=8, ha='center')
        
        # Gimbal assembly
        gimbal_theta = np.linspace(0, 2 * np.pi, 50)
        gimbal_r = 0.12
        gimbal_x = 0.5 + gimbal_r * np.cos(gimbal_theta)
        gimbal_y = gimbal_r * np.sin(gimbal_theta)
        self.ax2.fill(gimbal_x, gimbal_y, color='#4a5568', edgecolor='white', linewidth=1)
        self.ax2.text(0.5, -0.35, 'Gimbal\nAssembly', color='white', fontsize=8, ha='center')
        
        # QEMWS Sensor
        sensor_x = 0.5 + 0.08 * np.cos(gimbal_theta)
        sensor_y = 0.08 * np.sin(gimbal_theta)
        self.ax2.fill(sensor_x, sensor_y, color='#00ff00', edgecolor='lime', alpha=0.7)
        
        # Laser source
        self.ax2.add_patch(plt.Rectangle((0.8, -0.08), 0.25, 0.16, 
                                         color='#ff4444', edgecolor='white', linewidth=1))
        self.ax2.text(0.925, -0.35, 'InGaAsP\nLaser', color='#ff4444', fontsize=8, ha='center')
        
        # Electronics
        self.ax2.add_patch(plt.Rectangle((1.15, -0.12), 0.4, 0.24, 
                                         color='#2d5a2d', edgecolor='white', linewidth=1))
        self.ax2.text(1.35, -0.35, 'Signal\nProcessor', color='#2d5a2d', fontsize=8, ha='center')
        
        # Cooling
        self.ax2.add_patch(plt.Rectangle((1.65, -0.1), 0.25, 0.2, 
                                         color='#4fc3f7', edgecolor='white', linewidth=1))
        self.ax2.text(1.775, -0.35, 'TEC\nCooler', color='#4fc3f7', fontsize=8, ha='center')
        
        # Power supply
        self.ax2.add_patch(plt.Rectangle((2.0, -0.08), 0.2, 0.16, 
                                         color='#ff8c00', edgecolor='white', linewidth=1))
        self.ax2.text(2.1, -0.35, 'PSU', color='#ff8c00', fontsize=8, ha='center')
        
        # Dimensions
        self.ax2.annotate('', xy=(2.5, 0.35), xytext=(0, 0.35),
                         arrowprops=dict(arrowstyle='<->', color='cyan', lw=1.5))
        self.ax2.text(1.25, 0.42, '2500mm', color='cyan', fontsize=10, ha='center')
        
        self.ax2.annotate('', xy=(2.7, 0.2), xytext=(2.7, -0.2),
                         arrowprops=dict(arrowstyle='<->', color='lime', lw=1.5))
        self.ax2.text(2.85, 0, '400mm', color='lime', fontsize=9, ha='left', va='center')
        
        # Specifications
        specs = [
            "QEMWS-AIR-001 POD:",
            "Weight: 350 kg",
            "Power: 25 kW max",
            "Interface: MIL-STD-1553B",
            "",
            "OPTICAL SYSTEM:",
            "Aperture: 150mm",
            "FOV: 2 deg / 15 deg",
            "LOS: 10 urad RMS",
            "",
            "GIMBAL:",
            "Az: +/- 60 deg",
            "El: +30/-60 deg",
            "",
            "OPERATING:",
            "Alt: 0-60,000 ft",
            "Speed: Mach 1.8 max"
        ]
        
        for i, spec in enumerate(specs):
            color = '#ffd700' if 'QEMWS' in spec or 'POD' in spec else ('cyan' if ':' in spec else 'white')
            weight = 'bold' if spec.endswith(':') else 'normal'
            self.ax2.text(-0.8, 0.5 - i * 0.065, spec, color=color, fontsize=7, fontweight=weight)
        
        self.ax2.set_xlim(-1, 3.2)
        self.ax2.set_ylim(-0.6, 0.7)
        self.ax2.set_aspect('equal')
        self.ax2.set_title('QEMWS TARGETING POD - INTERNAL LAYOUT', 
                          color='white', fontsize=12, fontweight='bold')
        self.ax2.axis('off')
        
    def setup_view(self):
        """Setup 3D view"""
        self.ax.set_xlim(-2, 25)
        self.ax.set_ylim(-10, 10)
        self.ax.set_zlim(-3, 5)
        
        self.ax.set_xlabel('Length (m)', color='white')
        self.ax.set_ylabel('Span (m)', color='white')
        self.ax.set_zlabel('Height (m)', color='white')
        
        self.ax.tick_params(colors='white')
        self.ax.xaxis.pane.fill = False
        self.ax.yaxis.pane.fill = False
        self.ax.zaxis.pane.fill = False
        
        self.ax.set_title('QEMWS AIRCRAFT INTEGRATION - 3D CAD VIEW\nSu-30MKI (IAF)', 
                         color='white', fontsize=14, fontweight='bold', pad=20)
        
    def run(self):
        """Run the simulation"""
        self.draw_fuselage()
        self.draw_wings()
        self.draw_tail()
        self.draw_engines()
        self.draw_qemws_pod()
        self.draw_pod_detail()
        self.setup_view()
        
        self.ax.view_init(elev=20, azim=45)
        
        plt.tight_layout()
        plt.suptitle('QUANTUM ELECTROMAGNETIC METAMATERIAL WARFARE SYSTEM (QEMWS)\nAIRCRAFT INTEGRATION CAD SIMULATION', 
                    color='#ffd700', fontsize=16, fontweight='bold', y=0.98)
        
        plt.show()


def main():
    print()
    print("=" * 70)
    print("  QEMWS AIRCRAFT CAD SIMULATION")
    print("  Platform: Su-30MKI (Indian Air Force)")
    print("=" * 70)
    print()
    print("  Loading 3D CAD model...")
    print("  - Fuselage geometry")
    print("  - Delta wings + canards")
    print("  - Twin vertical tails")
    print("  - Twin AL-31FP engines")
    print("  - QEMWS targeting pod")
    print()
    print("  Controls:")
    print("  - Left mouse: Rotate view")
    print("  - Right mouse: Zoom")
    print("  - Middle mouse: Pan")
    print()
    
    sim = AircraftCADSimulation()
    sim.run()


if __name__ == "__main__":
    main()
