"""
QEMWS AEW&C (AIRBORNE EARLY WARNING) CAD SIMULATION
=====================================================
Interactive 3D visualization of QEMWS integration on A-50 / IL-76 platform
"""

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

class AEWCADSimulation:
    def __init__(self):
        self.fig = plt.figure(figsize=(16, 10))
        self.fig.patch.set_facecolor('#0a1a2e')
        
        # Main 3D view
        self.ax = self.fig.add_subplot(121, projection='3d')
        self.ax.set_facecolor('#0a1a2e')
        
        # Coverage diagram
        self.ax2 = self.fig.add_subplot(122)
        self.ax2.set_facecolor('#0a1a2e')
        
    def draw_fuselage(self):
        """Draw IL-76 fuselage"""
        # IL-76 parameters (scale: 1 unit = 2m)
        length = 23  # 46m
        
        # Nose section (rounded)
        nose_length = 3
        for i in range(20):
            t = i / 20
            x = t * nose_length
            radius = 2.0 * np.sqrt(t)
            
            theta = np.linspace(0, 2 * np.pi, 20)
            y = radius * np.cos(theta)
            z = radius * np.sin(theta)
            x_arr = np.full_like(y, x)
            
            self.ax.plot(x_arr, y, z, color='#4a6080', alpha=0.4, linewidth=0.5)
        
        # Main fuselage (constant section)
        main_length = 16
        fuselage_radius = 2.3
        
        for x in np.linspace(nose_length, nose_length + main_length, 25):
            theta = np.linspace(0, 2 * np.pi, 20)
            y = fuselage_radius * np.cos(theta)
            z = fuselage_radius * np.sin(theta)
            x_arr = np.full_like(y, x)
            
            self.ax.plot(x_arr, y, z, color='#4a6080', alpha=0.4, linewidth=0.5)
        
        # Tail section (tapered)
        tail_start = nose_length + main_length
        tail_length = length - tail_start
        
        for i in range(15):
            t = i / 15
            x = tail_start + t * tail_length
            radius = fuselage_radius * (1 - t * 0.5)
            
            theta = np.linspace(0, 2 * np.pi, 20)
            y = radius * np.cos(theta)
            z = radius * np.sin(theta)
            x_arr = np.full_like(y, x)
            
            self.ax.plot(x_arr, y, z, color='#4a6080', alpha=0.4, linewidth=0.5)
        
        # Fuselage surface
        fuse_verts = []
        x_coords = [0, 3, 19, 23]
        radii = [0, 2.3, 2.3, 1.2]
        
        for i in range(len(x_coords) - 1):
            # Top panel
            verts = [
                [x_coords[i], -radii[i], radii[i] * 0.5],
                [x_coords[i+1], -radii[i+1], radii[i+1] * 0.5],
                [x_coords[i+1], radii[i+1], radii[i+1] * 0.5],
                [x_coords[i], radii[i], radii[i] * 0.5]
            ]
            fuse_verts.append(verts)
        
        fuse_surface = Poly3DCollection(fuse_verts, alpha=0.7)
        fuse_surface.set_facecolor('#3d5060')
        fuse_surface.set_edgecolor('#5a7080')
        self.ax.add_collection3d(fuse_surface)
        
        # Cockpit windows
        for i in range(4):
            self.ax.plot([1.5 + i * 0.4, 1.5 + i * 0.4], [-0.8, -0.8], [1.2, 1.6], 
                        'cyan', linewidth=2, alpha=0.7)
        
    def draw_wings(self):
        """Draw high-mounted swept wings"""
        wing_root_x = 8
        wing_span = 12.5  # Half span (50m total / 2 / scale)
        wing_chord_root = 6
        wing_chord_tip = 2
        sweep_angle = 25  # degrees
        
        wing_z = 2.3  # High-mounted
        
        # Port wing
        tip_x = wing_root_x + wing_span * np.tan(np.radians(sweep_angle))
        
        wing_port = [
            [wing_root_x, 2.3, wing_z],
            [tip_x, wing_span, wing_z - 0.5],
            [tip_x + wing_chord_tip, wing_span, wing_z - 0.5],
            [wing_root_x + wing_chord_root, 2.3, wing_z]
        ]
        
        wing_star = [
            [wing_root_x, -2.3, wing_z],
            [tip_x, -wing_span, wing_z - 0.5],
            [tip_x + wing_chord_tip, -wing_span, wing_z - 0.5],
            [wing_root_x + wing_chord_root, -2.3, wing_z]
        ]
        
        for verts in [wing_port, wing_star]:
            wing = Poly3DCollection([verts], alpha=0.8)
            wing.set_facecolor('#3d5060')
            wing.set_edgecolor('#6a8090')
            self.ax.add_collection3d(wing)
        
        # Wing thickness
        wing_port_bottom = [
            [wing_root_x + 1, 2.3, wing_z - 0.4],
            [tip_x + 0.5, wing_span, wing_z - 0.8],
            [tip_x + wing_chord_tip - 0.5, wing_span, wing_z - 0.8],
            [wing_root_x + wing_chord_root - 1, 2.3, wing_z - 0.4]
        ]
        
        wing_star_bottom = [
            [wing_root_x + 1, -2.3, wing_z - 0.4],
            [tip_x + 0.5, -wing_span, wing_z - 0.8],
            [tip_x + wing_chord_tip - 0.5, -wing_span, wing_z - 0.8],
            [wing_root_x + wing_chord_root - 1, -2.3, wing_z - 0.4]
        ]
        
        for verts in [wing_port_bottom, wing_star_bottom]:
            wing = Poly3DCollection([verts], alpha=0.6)
            wing.set_facecolor('#2d4050')
            wing.set_edgecolor('#5a7080')
            self.ax.add_collection3d(wing)
    
    def draw_engines(self):
        """Draw four turbofan engines"""
        engine_positions = [
            (10, 4.5, 1.5),   # Port outer
            (9.5, 3.2, 1.8),  # Port inner
            (9.5, -3.2, 1.8), # Star inner
            (10, -4.5, 1.5),  # Star outer
        ]
        
        for pos in engine_positions:
            x, y, z = pos
            
            # Engine nacelle
            for i, dx in enumerate(np.linspace(0, 2.5, 15)):
                t = i / 15
                radius = 0.5 * (1 - 0.1 * t)
                
                theta = np.linspace(0, 2 * np.pi, 20)
                ex = x + dx
                ey = y + radius * np.cos(theta)
                ez = z + radius * np.sin(theta)
                
                self.ax.plot(np.full_like(ey, ex), ey, ez, 
                           color='#3d5060', alpha=0.5, linewidth=0.5)
            
            # Engine inlet
            theta = np.linspace(0, 2 * np.pi, 30)
            inlet_y = y + 0.5 * np.cos(theta)
            inlet_z = z + 0.5 * np.sin(theta)
            self.ax.plot(np.full_like(inlet_y, x), inlet_y, inlet_z, 
                        color='#2a3a4a', linewidth=2)
            
            # Pylon
            self.ax.plot([x + 1, x + 1], [y, y * 0.7], [z + 0.5, 2.0], 
                        color='#4a6080', linewidth=2)
    
    def draw_tail(self):
        """Draw T-tail configuration"""
        # Vertical stabilizer
        tail_x = 19
        tail_height = 5
        
        vert_stab = [
            [tail_x, 0, 2.0],
            [tail_x + 3, 0, 2.0],
            [tail_x + 4, 0, tail_height + 2],
            [tail_x + 1, 0, tail_height + 2]
        ]
        
        vstab = Poly3DCollection([vert_stab], alpha=0.8)
        vstab.set_facecolor('#3d5060')
        vstab.set_edgecolor('#6a8090')
        self.ax.add_collection3d(vstab)
        
        # Horizontal stabilizer (T-tail)
        horiz_span = 5
        horiz_z = tail_height + 2
        
        horiz_stab_port = [
            [tail_x + 2, 0, horiz_z],
            [tail_x + 3, horiz_span, horiz_z],
            [tail_x + 4.5, horiz_span, horiz_z],
            [tail_x + 4, 0, horiz_z]
        ]
        
        horiz_stab_star = [
            [tail_x + 2, 0, horiz_z],
            [tail_x + 3, -horiz_span, horiz_z],
            [tail_x + 4.5, -horiz_span, horiz_z],
            [tail_x + 4, 0, horiz_z]
        ]
        
        for verts in [horiz_stab_port, horiz_stab_star]:
            hstab = Poly3DCollection([verts], alpha=0.8)
            hstab.set_facecolor('#3d5060')
            hstab.set_edgecolor('#6a8090')
            self.ax.add_collection3d(hstab)
    
    def draw_radar_dome(self):
        """Draw the rotating radar dome (rotodome)"""
        dome_x = 12
        dome_z = 4.5  # Above fuselage
        dome_radius = 3.5
        dome_height = 1.0
        
        # Dome surface
        theta = np.linspace(0, 2 * np.pi, 40)
        phi = np.linspace(0, np.pi / 2, 20)
        THETA, PHI = np.meshgrid(theta, phi)
        
        # Oblate spheroid (flattened)
        X = dome_x + dome_height * np.cos(PHI)
        Y = dome_radius * np.sin(PHI) * np.cos(THETA)
        Z = dome_z + dome_radius * 0.3 * np.sin(PHI) * np.sin(THETA)
        
        # Draw dome outline
        for i in range(0, 40, 4):
            self.ax.plot(X[:, i], Y[:, i], Z[:, i], color='#6a8090', alpha=0.5, linewidth=0.5)
        
        for i in range(0, 20, 4):
            self.ax.plot(X[i, :], Y[i, :], Z[i, :], color='#6a8090', alpha=0.5, linewidth=0.5)
        
        # Dome support pylons
        self.ax.plot([dome_x - 1, dome_x - 1], [0, 0], [2.3, dome_z], 
                    color='#4a6080', linewidth=3)
        self.ax.plot([dome_x + 1, dome_x + 1], [0, 0], [2.3, dome_z], 
                    color='#4a6080', linewidth=3)
        
        # Label
        self.ax.text(dome_x, 0, dome_z + 2, 'PHALCON\nRADAR', 
                    color='#90a0b0', fontsize=9, ha='center')
    
    def draw_qemws_arrays(self):
        """Draw QEMWS conformal arrays on fuselage"""
        array_positions = [
            (10, 2.4, 0.5, 0),      # Port side
            (10, -2.4, 0.5, 180),   # Starboard side
            (5, 0, 2.3, 90),        # Top forward
            (15, 0, 2.0, 270),      # Top aft
        ]
        
        for x, y, z, _angle in array_positions:
            # Array panel (1.2m x 0.6m scaled)
            panel_w = 0.6
            panel_h = 0.3
            
            # Create panel based on position
            if abs(y) > 2:  # Side mounted
                verts = [
                    [x - panel_w, y, z - panel_h],
                    [x + panel_w, y, z - panel_h],
                    [x + panel_w, y, z + panel_h],
                    [x - panel_w, y, z + panel_h]
                ]
            else:  # Top mounted
                verts = [
                    [x - panel_w, -panel_h, z],
                    [x + panel_w, -panel_h, z],
                    [x + panel_w, panel_h, z],
                    [x - panel_w, panel_h, z]
                ]
            
            panel = Poly3DCollection([verts], alpha=0.9)
            panel.set_facecolor('#ffd700')
            panel.set_edgecolor('#ff8c00')
            self.ax.add_collection3d(panel)
            
            # Detection cone
            cone_len = 8
            n_rays = 8
            
            for i in range(n_rays):
                ray_angle = 2 * np.pi * i / n_rays
                
                if abs(y) > 2:  # Side array
                    end_y = y + np.sign(y) * cone_len
                    end_x = x + cone_len * 0.3 * np.cos(ray_angle)
                    end_z = z + cone_len * 0.3 * np.sin(ray_angle)
                else:  # Top array
                    end_z = z + cone_len * 0.3
                    end_x = x + cone_len * np.cos(ray_angle)
                    end_y = cone_len * np.sin(ray_angle)
                
                self.ax.plot([x, end_x], [y, end_y], [z, end_z],
                           color='#00ff00', alpha=0.15, linewidth=1)
        
        # Label elevated and offset right of Phalcon radome with leader line
        self.ax.plot([10, 8], [0, 6.2], [3.6, 4.8],
                    color='#ffd700', linestyle=':', linewidth=1.1, alpha=0.85)
        self.ax.text(8, 6.8, 5.0, 'QEMWS\nARRAY', 
                    color='#ffd700', fontsize=10, ha='center', fontweight='bold')
    
    def draw_coverage_diagram(self):
        """Draw 2D coverage diagram"""
        self.ax2.clear()
        self.ax2.set_facecolor('#0a1a2e')
        
        # Earth curve (simplified)
        theta = np.linspace(-np.pi/3, np.pi/3, 100)
        earth_radius = 40  # Scaled
        earth_x = earth_radius * np.sin(theta)
        earth_y = -earth_radius * np.cos(theta) + earth_radius - 5
        self.ax2.fill(earth_x, earth_y, color='#1a3a2a', alpha=0.5)
        self.ax2.plot(earth_x, earth_y, color='#2a5a3a', linewidth=2)
        
        # AEW&C aircraft
        aircraft_alt = 10  # 30,000 ft scaled
        self.ax2.scatter([0], [aircraft_alt], color='#4a6080', s=200, marker='^', zorder=10)
        self.ax2.text(0, aircraft_alt + 2, 'A-50 PHALCON\n(30,000 ft)', 
                     color='white', fontsize=9, ha='center')
        
        # Radar coverage (limited by jamming)
        radar_range = 25
        radar_theta = np.linspace(-np.pi/2.5, np.pi/2.5, 50)
        radar_x = radar_range * np.sin(radar_theta)
        radar_y = aircraft_alt + radar_range * np.cos(radar_theta) - radar_range
        self.ax2.fill(np.append(radar_x, 0), np.append(radar_y, aircraft_alt), 
                     color='#ff4444', alpha=0.2)
        self.ax2.plot(radar_x, radar_y, color='#ff4444', linewidth=1, linestyle='--',
                     label='Radar (jammable)')
        
        # QEMWS coverage (jam-proof)
        qemws_range = 30
        qemws_theta = np.linspace(-np.pi/2, np.pi/2, 50)
        qemws_x = qemws_range * np.sin(qemws_theta)
        qemws_y = aircraft_alt + qemws_range * np.cos(qemws_theta) - qemws_range
        self.ax2.fill(np.append(qemws_x, 0), np.append(qemws_y, aircraft_alt), 
                     color='#00ff00', alpha=0.15)
        self.ax2.plot(qemws_x, qemws_y, color='#00ff00', linewidth=2,
                     label='QEMWS (jam-proof)')
        
        # Enemy aircraft with ECM
        enemy_x = -15
        enemy_y = 3
        self.ax2.scatter([enemy_x], [enemy_y], color='red', s=100, marker='>', zorder=10)
        self.ax2.text(enemy_x - 2.0, enemy_y - 1.6, 'ENEMY\n(ECM ON)', 
                     color='red', fontsize=8, ha='right', va='top',
                     bbox=dict(boxstyle='round,pad=0.2', facecolor='#0a1a2e', edgecolor='none', alpha=0.84))
        
        # ECM jamming cone
        jam_theta = np.linspace(np.pi/3, 2*np.pi/3, 20)
        jam_range = 10.5
        jam_x = enemy_x + jam_range * np.cos(jam_theta)
        jam_y = enemy_y + jam_range * np.sin(jam_theta)
        self.ax2.fill(np.append(jam_x, enemy_x), np.append(jam_y, enemy_y), 
                     color='#ff8800', alpha=0.25)
        self.ax2.text(enemy_x - 0.5, enemy_y + 11.2, 'ECM\nJAMMING', 
                     color='#ff8800', fontsize=8, ha='center',
                     bbox=dict(boxstyle='round,pad=0.18', facecolor='#0a1a2e', edgecolor='none', alpha=0.82))
        
        # Detection lines
        # Radar blocked by ECM
        self.ax2.plot([0, enemy_x + 3], [aircraft_alt, enemy_y + 2], 
                     color='#ff4444', linewidth=1, linestyle=':', alpha=0.6)
        self.ax2.text(-4.8, 5.6, 'RADAR\nJAMMED', color='#ff4444', fontsize=7.5, ha='center',
                     bbox=dict(boxstyle='round,pad=0.18', facecolor='#0a1a2e', edgecolor='none', alpha=0.84))
        
        # QEMWS sees through
        self.ax2.plot([0, enemy_x], [aircraft_alt, enemy_y], 
                     color='#00ff00', linewidth=2)
        self.ax2.text(-8.6, 3.6, 'QEMWS\nTRACKS', color='#00ff00', fontsize=7.5, ha='center',
                     bbox=dict(boxstyle='round,pad=0.18', facecolor='#0a1a2e', edgecolor='none', alpha=0.84))
        
        # Friendly aircraft
        friendly_x = 10
        friendly_y = 5
        self.ax2.scatter([friendly_x], [friendly_y], color='cyan', s=100, marker='^', zorder=10)
        self.ax2.text(friendly_x, friendly_y - 2.2, 'FRIENDLY\n(IFF OK)', 
                     color='cyan', fontsize=8, ha='center')
        
        # S-400 battery on ground
        self.ax2.scatter([5], [-3], color='#ffd700', s=150, marker='s', zorder=10)
        self.ax2.text(5, -6.5, 'S-400\n(QEMWS DATA)', color='#ffd700', fontsize=8, ha='center')
        
        # Data link
        self.ax2.plot([0, 5], [aircraft_alt, -3], color='#ffd700', 
                     linewidth=1, linestyle='-.', alpha=0.7)
        
        # Framed specifications card on right (clear of 30 km coverage arc)
        self.ax2.add_patch(plt.Rectangle((22.0, -5.0), 21.0, 21.0,
                                         facecolor='#0f2238', edgecolor='#2a4a6a', linewidth=1.2, alpha=0.92, zorder=5))
        specs = [
            "A-50EI PHALCON + QEMWS:",
            "",
            "RADAR (Phalcon):",
            "  Range: 400 km",
            "  Tracks: 100 targets",
            "  VULNERABLE TO ECM",
            "",
            "QEMWS ARRAYS (300 K):",
            "  Ref: 50 km X-band (700 W)",
            "  Scale: P^1/4 power-law",
            "  ECM IMMUNE (QTNSD)",
            "",
            "COMBINED CAPABILITY:",
            "  - Holographic ID",
            "  - Jamming penetration",
            "  - Quantum IFF",
            "  - Photonic Bus handoff"
        ]
        
        for i, spec in enumerate(specs):
            if 'VULNERABLE' in spec:
                color = '#ff5555'
            elif 'IMMUNE' in spec or 'QEMWS' in spec:
                color = '#00ff88'
            elif ':' in spec:
                color = 'cyan'
            else:
                color = 'white'
            self.ax2.text(23.0, 14.5 - i * 1.12, spec, color=color, fontsize=7.2, zorder=6)
        
        self.ax2.set_xlim(-29, 44.5)
        self.ax2.set_ylim(-8.5, 22)
        self.ax2.set_aspect('equal')
        self.ax2.legend(loc='upper left', fontsize=8, framealpha=0.85, facecolor='#0a1a2e', edgecolor='#2a4a6a')
        self.ax2.set_title('OPERATIONAL COVERAGE - ECM IMMUNITY', 
                          color='white', fontsize=12, fontweight='bold')
        self.ax2.axis('off')
    
    def setup_view(self):
        """Setup 3D view"""
        self.ax.set_xlim(-5, 30)
        self.ax.set_ylim(-15, 15)
        self.ax.set_zlim(-3, 10)
        
        self.ax.set_xlabel('Length (x2m)', color='white')
        self.ax.set_ylabel('Span (x2m)', color='white')
        self.ax.set_zlabel('Height (x2m)', color='white')
        
        self.ax.tick_params(colors='white')
        self.ax.xaxis.pane.fill = False
        self.ax.yaxis.pane.fill = False
        self.ax.zaxis.pane.fill = False
        
        self.ax.set_title('QEMWS AEW&C INTEGRATION - 3D CAD VIEW\nA-50EI Phalcon (IL-76 based)', 
                         color='white', fontsize=12, fontweight='bold', pad=8)
    
    def run(self, save_path=None, show=True):
        """Run simulation"""
        self.draw_fuselage()
        self.draw_wings()
        self.draw_engines()
        self.draw_tail()
        self.draw_radar_dome()
        self.draw_qemws_arrays()
        self.draw_coverage_diagram()
        self.setup_view()
        
        self.ax.view_init(elev=20, azim=45)
        
        plt.suptitle('QUANTUM ELECTROMAGNETIC METAMATERIAL WARFARE SYSTEM (QEMWS)\nAEW&C INTEGRATION - AIRBORNE EARLY WARNING', 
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
    parser = argparse.ArgumentParser(description="QEMWS AEW&C CAD Simulation")
    parser.add_argument("--save", default=None, help="Save render PNG and exit headless")
    args, _ = parser.parse_known_args()
    headless = bool(args.save or os.environ.get("QEMWS_HEADLESS"))
    save_path = args.save or (os.path.join(os.path.dirname(os.path.dirname(__file__)), "cad_output", "renders", "sim_awacs.png") if headless else None)

    print()
    print("=" * 70)
    print("  QEMWS AEW&C (AIRBORNE EARLY WARNING) CAD SIMULATION")
    print("  Platform: A-50EI Phalcon (IL-76 based)")
    print("=" * 70)
    print()
    
    sim = AEWCADSimulation()
    sim.run(save_path=save_path, show=not headless)


if __name__ == "__main__":
    main()
