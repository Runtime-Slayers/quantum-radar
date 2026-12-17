"""
QEMWS Professional Visualization Suite
======================================
High-quality, realistic 3D visualizations for QEMWS platforms.

Features:
- Photorealistic rendering with proper lighting
- Accurate military platform proportions
- Professional color schemes
- Publication-quality output

Author: QEMWS Visualization Team
Date: February 2026
"""

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import matplotlib.patches as mpatches
from matplotlib.colors import LightSource
import warnings
warnings.filterwarnings('ignore')

# Set high-quality rendering
plt.rcParams['figure.dpi'] = 150
plt.rcParams['savefig.dpi'] = 200
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['Arial', 'Helvetica', 'DejaVu Sans']


class ProfessionalQEMWSVisualizations:
    """Professional-grade QEMWS platform visualizations."""
    
    def __init__(self):
        # Professional color palette
        self.colors = {
            'hull_gray': '#4A5568',
            'hull_dark': '#2D3748',
            'deck_gray': '#718096',
            'qemws_cyan': '#00CED1',
            'qemws_glow': '#00FFFF',
            'radar_white': '#F7FAFC',
            'ocean_blue': '#1E3A5F',
            'sky_gradient': '#87CEEB',
            'submarine_navy': '#1A365D',
            'aircraft_gray': '#A0AEC0',
            'stealth_dark': '#1A202C',
            'warning_red': '#E53E3E',
            'friendly_green': '#38A169',
        }
        
        self.light_source = LightSource(azdeg=315, altdeg=45)
    
    def create_professional_ship(self, save_path='ship_professional.png'):
        """Create professional naval destroyer visualization."""
        
        fig = plt.figure(figsize=(16, 10), facecolor='#0a1628')
        ax = fig.add_subplot(111, projection='3d')
        ax.set_facecolor('#0a1628')
        
        # === HULL CONSTRUCTION ===
        # Main hull profile (DDG-51 inspired proportions)
        length, beam, draft = 150, 20, 6
        
        # Hull bottom (V-shaped for speed)
        hull_x = np.array([0, 15, 60, 120, 140, 150, 140, 120, 60, 15, 0])
        hull_y_port = np.array([10, 0, -2, -2, 0, 10, 20, 22, 22, 20, 10])
        hull_y_starboard = np.array([10, 20, 22, 22, 20, 10, 0, -2, -2, 0, 10])
        
        # Draw hull with shading
        for z in np.linspace(0, 12, 15):
            # Taper hull at waterline
            taper = 1 - 0.1 * (z / 12)
            hull_y_p = 10 + (hull_y_port - 10) * taper
            hull_y_s = 10 + (hull_y_starboard - 10) * taper
            
            alpha = 0.3 + 0.5 * (z / 12)
            color = self._blend_colors(self.colors['hull_dark'], self.colors['hull_gray'], z/12)
            ax.plot(hull_x, hull_y_p, z, color=color, linewidth=2, alpha=alpha)
        
        # Hull surface (simplified mesh)
        u = np.linspace(0, 150, 30)
        v = np.linspace(0, 12, 10)
        U, V = np.meshgrid(u, v)
        
        # Create hull shape
        Y_hull = np.zeros_like(U)
        for i, x in enumerate(u):
            if x < 15:
                width = 8 * (x / 15)
            elif x > 140:
                width = 8 * ((150 - x) / 10)
            else:
                width = 8 + 3 * np.sin(np.pi * (x - 15) / 125)
            Y_hull[:, i] = width
        
        # Port side
        ax.plot_surface(U, 10 - Y_hull, V, color=self.colors['hull_gray'], 
                       alpha=0.7, linewidth=0)
        # Starboard side
        ax.plot_surface(U, 10 + Y_hull, V, color=self.colors['hull_gray'], 
                       alpha=0.7, linewidth=0)
        
        # === SUPERSTRUCTURE ===
        # Main deckhouse
        self._draw_box(ax, 40, 4, 12, 50, 12, 20, self.colors['deck_gray'], alpha=0.9)
        
        # Bridge
        self._draw_box(ax, 50, 5, 32, 25, 10, 10, self.colors['hull_gray'], alpha=0.9)
        
        # === QEMWS ARRAYS (The Star of the Show) ===
        qemws_positions = [
            (30, 2, 15),   # Port forward
            (30, 18, 15),  # Starboard forward
            (90, 2, 15),   # Port aft
            (90, 18, 15),  # Starboard aft
        ]
        
        for pos in qemws_positions:
            self._draw_qemws_array(ax, *pos, size=8)
        
        # === SPY-1 RADAR FACES (4 panels) ===
        radar_positions = [
            (55, 6, 35, 0),    # Forward port
            (55, 14, 35, 180), # Forward starboard
            (65, 6, 32, 0),    # Aft port
            (65, 14, 32, 180), # Aft starboard
        ]
        
        for x, y, z, rot in radar_positions:
            self._draw_radar_panel(ax, x, y, z, rotation=rot)
        
        # === MAST AND SENSORS ===
        # Main mast
        ax.plot([60, 60], [10, 10], [42, 55], color='#4A5568', linewidth=3)
        
        # Rotating radar dome
        u = np.linspace(0, 2*np.pi, 20)
        v = np.linspace(0, np.pi/2, 10)
        x_dome = 60 + 3 * np.outer(np.cos(u), np.sin(v))
        y_dome = 10 + 3 * np.outer(np.sin(u), np.sin(v))
        z_dome = 55 + 3 * np.outer(np.ones(20), np.cos(v))
        ax.plot_surface(x_dome, y_dome, z_dome, color=self.colors['radar_white'], alpha=0.9)
        
        # === WEAPONS SYSTEMS ===
        # VLS cells (forward)
        self._draw_vls(ax, 25, 5, 12, 4, 3)
        
        # 5-inch gun
        self._draw_naval_gun(ax, 15, 10, 14)
        
        # === HELIPAD ===
        self._draw_helipad(ax, 120, 10, 12)
        
        # === WATERLINE ===
        water_x = np.linspace(-20, 170, 50)
        water_y = np.linspace(-20, 40, 50)
        WX, WY = np.meshgrid(water_x, water_y)
        WZ = np.zeros_like(WX) + np.sin(WX/10 + WY/8) * 0.3
        ax.plot_surface(WX, WY, WZ, color=self.colors['ocean_blue'], alpha=0.5)
        
        # === LABELS ===
        ax.text(75, 10, 60, 'DDG-XX QEMWS DESTROYER', fontsize=12, 
               color='white', fontweight='bold', ha='center')
        ax.text(75, -5, 50, 'QEMWS Arrays: Active', fontsize=9, 
               color=self.colors['qemws_cyan'], ha='center')
        
        # === CAMERA AND LIGHTING ===
        ax.view_init(elev=25, azim=-60)
        ax.set_xlim(-10, 160)
        ax.set_ylim(-15, 35)
        ax.set_zlim(-5, 65)
        ax.axis('off')
        
        # Title
        fig.suptitle('QEMWS Naval Platform - Arleigh Burke Class Derivative', 
                    fontsize=16, color='white', fontweight='bold', y=0.95)
        
        plt.tight_layout()
        plt.savefig(save_path, facecolor='#0a1628', edgecolor='none', 
                   bbox_inches='tight', pad_inches=0.2)
        plt.close()
        
        print(f"✓ Saved: {save_path}")
        return save_path
    
    def create_professional_submarine(self, save_path='submarine_professional.png'):
        """Create professional submarine visualization."""
        
        fig = plt.figure(figsize=(16, 10), facecolor='#051525')
        ax = fig.add_subplot(111, projection='3d')
        ax.set_facecolor('#051525')
        
        # === MAIN HULL (Teardrop shape) ===
        theta = np.linspace(0, 2*np.pi, 40)
        z_hull = np.linspace(0, 100, 60)
        
        Theta, Z = np.meshgrid(theta, z_hull)
        
        # Hull radius profile (teardrop)
        radius = np.zeros_like(Z)
        for i, z in enumerate(z_hull):
            if z < 10:
                r = 6 * np.sqrt(z / 10)  # Bow
            elif z > 90:
                r = 6 * np.sqrt((100 - z) / 10)  # Stern
            else:
                r = 6 + 0.5 * np.sin(np.pi * (z - 10) / 80)  # Middle
            radius[i, :] = r
        
        X = radius * np.cos(Theta) + 50
        Y = radius * np.sin(Theta)
        
        ax.plot_surface(Z, X, Y, color=self.colors['submarine_navy'], 
                       alpha=0.85, linewidth=0, shade=True)
        
        # === SAIL (CONNING TOWER) ===
        sail_x = np.linspace(30, 45, 20)
        sail_theta = np.linspace(-np.pi/3, np.pi/3, 15)
        SX, ST = np.meshgrid(sail_x, sail_theta)
        
        sail_r = 4 * np.ones_like(SX)
        SY_inner = 50 + sail_r * np.cos(ST)
        SZ_inner = 6 + 10 * (1 - np.abs(ST) / (np.pi/3))
        
        ax.plot_surface(SX, SY_inner, SZ_inner, color='#1A365D', alpha=0.9)
        
        # === QEMWS ARRAYS (Conformal) ===
        qemws_positions = [
            (25, 50, 6.5, 'bow_top'),
            (60, 50, 6.5, 'mid_top'),
            (40, 56, 0, 'starboard'),
            (40, 44, 0, 'port'),
        ]
        
        for x, y, z, label in qemws_positions:
            self._draw_submarine_qemws(ax, x, y, z)
        
        # === PERISCOPE AND MASTS ===
        ax.plot([37, 37], [50, 50], [16, 25], color='#4A5568', linewidth=2)
        ax.scatter([37], [50], [25], c='red', s=30, marker='o')  # Top
        
        # === DIVING PLANES ===
        # Forward planes
        for y_offset in [-1, 1]:
            ax.plot([10, 10], [50 + 8*y_offset, 50 + 12*y_offset], [0, 0], 
                   color='#2D3748', linewidth=4)
        
        # Stern planes
        for y_offset in [-1, 1]:
            ax.plot([95, 95], [50 + 6*y_offset, 50 + 10*y_offset], [0, 0], 
                   color='#2D3748', linewidth=4)
        
        # === PROPELLER ===
        prop_center = (100, 50, 0)
        for angle in np.linspace(0, 2*np.pi, 7)[:-1]:
            blade_x = [100, 103]
            blade_y = [50 + 3*np.cos(angle), 50 + 5*np.cos(angle)]
            blade_z = [3*np.sin(angle), 5*np.sin(angle)]
            ax.plot(blade_x, blade_y, blade_z, color='#B7791F', linewidth=3)
        
        # === WATER EFFECTS ===
        water_x = np.linspace(-10, 120, 40)
        water_y = np.linspace(30, 70, 40)
        WX, WY = np.meshgrid(water_x, water_y)
        WZ = -10 + np.sin(WX/15) * 0.5 + np.cos(WY/12) * 0.3
        ax.plot_surface(WX, WY, WZ, color='#0B2447', alpha=0.4)
        
        # === LABELS ===
        ax.text(50, 50, 30, 'SSN-XX QEMWS ATTACK SUBMARINE', fontsize=12, 
               color='white', fontweight='bold', ha='center')
        ax.text(50, 30, 22, 'Silent Running | Quantum Stealth Active', fontsize=9, 
               color=self.colors['qemws_cyan'], ha='center')
        
        # === CAMERA ===
        ax.view_init(elev=20, azim=-50)
        ax.set_xlim(-15, 115)
        ax.set_ylim(25, 75)
        ax.set_zlim(-15, 35)
        ax.axis('off')
        
        fig.suptitle('QEMWS Submarine Platform - Virginia Class Derivative', 
                    fontsize=16, color='white', fontweight='bold', y=0.95)
        
        plt.tight_layout()
        plt.savefig(save_path, facecolor='#051525', edgecolor='none', 
                   bbox_inches='tight', pad_inches=0.2)
        plt.close()
        
        print(f"✓ Saved: {save_path}")
        return save_path
    
    def create_professional_fighter(self, save_path='fighter_professional.png'):
        """Create professional stealth fighter visualization."""
        
        fig = plt.figure(figsize=(16, 10), facecolor='#0f1923')
        ax = fig.add_subplot(111, projection='3d')
        ax.set_facecolor('#0f1923')
        
        # Scale factor
        s = 2
        
        # === FUSELAGE ===
        # Nose section
        nose_x = np.linspace(0, 4*s, 20)
        nose_profile = 0.3 * np.sqrt(nose_x / (4*s)) * s
        
        for angle in np.linspace(0, 2*np.pi, 12):
            ax.plot(nose_x, nose_profile * np.cos(angle), 
                   nose_profile * np.sin(angle), color=self.colors['stealth_dark'], linewidth=1)
        
        # Main fuselage (blended wing body)
        fuse_x = np.array([4, 8, 12, 16, 18]) * s
        fuse_y = np.array([0.3, 0.8, 1.0, 0.8, 0.4]) * s
        fuse_z_top = np.array([0.2, 0.5, 0.6, 0.4, 0.2]) * s
        fuse_z_bot = np.array([-0.2, -0.3, -0.3, -0.2, -0.1]) * s
        
        # Draw fuselage cross-sections
        for i in range(len(fuse_x)):
            theta = np.linspace(0, 2*np.pi, 20)
            y_sec = fuse_y[i] * np.cos(theta)
            z_sec = ((fuse_z_top[i] + fuse_z_bot[i])/2 + 
                    (fuse_z_top[i] - fuse_z_bot[i])/2 * np.sin(theta))
            ax.plot([fuse_x[i]]*20, y_sec, z_sec, color=self.colors['aircraft_gray'], 
                   linewidth=1, alpha=0.7)
        
        # === WINGS (Delta-like) ===
        # Wing planform
        wing_x = np.array([8, 6, 12, 16, 14]) * s
        wing_y_left = np.array([1, 5, 7, 6, 1]) * s
        wing_y_right = -wing_y_left
        
        # Left wing
        verts_left = [list(zip(wing_x, wing_y_left, [0]*5))]
        ax.add_collection3d(Poly3DCollection(verts_left, facecolor=self.colors['aircraft_gray'], 
                                            edgecolor='#2D3748', alpha=0.9, linewidth=1))
        
        # Right wing
        verts_right = [list(zip(wing_x, wing_y_right, [0]*5))]
        ax.add_collection3d(Poly3DCollection(verts_right, facecolor=self.colors['aircraft_gray'], 
                                            edgecolor='#2D3748', alpha=0.9, linewidth=1))
        
        # === VERTICAL STABILIZERS (Canted) ===
        for side in [1, -1]:
            tail_x = np.array([14, 15, 17, 16]) * s
            tail_y = np.array([0.8, 1.5, 1.5, 0.8]) * s * side
            tail_z = np.array([0.3, 0.3, 2, 1.5]) * s
            
            verts_tail = [list(zip(tail_x, tail_y, tail_z))]
            ax.add_collection3d(Poly3DCollection(verts_tail, facecolor='#4A5568', 
                                                edgecolor='#2D3748', alpha=0.9))
        
        # === CANOPY ===
        canopy_x = np.linspace(3*s, 7*s, 10)
        canopy_y = 0.4 * s * np.sin(np.pi * (canopy_x - 3*s) / (4*s))
        canopy_z = 0.3 * s + 0.3 * s * np.sin(np.pi * (canopy_x - 3*s) / (4*s))
        
        for angle in np.linspace(-np.pi/3, np.pi/3, 5):
            ax.plot(canopy_x, canopy_y * np.cos(angle), canopy_z + canopy_y * np.sin(angle) * 0.3,
                   color='#63B3ED', linewidth=2, alpha=0.8)
        
        # === QEMWS STEALTH PANELS ===
        qemws_positions = [
            (5*s, 0, 0.4*s, 'nose'),
            (10*s, 3*s, 0, 'wing_left'),
            (10*s, -3*s, 0, 'wing_right'),
            (14*s, 0, 0.2*s, 'tail'),
        ]
        
        for x, y, z, label in qemws_positions:
            self._draw_stealth_qemws(ax, x, y, z, size=1.5*s)
        
        # === ENGINE EXHAUSTS ===
        for side in [0.4, -0.4]:
            ax.scatter([18*s], [side*s], [0], c='orange', s=100, marker='o', alpha=0.8)
            # Exhaust glow
            for r in [1, 2, 3]:
                ax.scatter([18*s + r*0.2], [side*s], [0], c='red', s=50-r*10, 
                          marker='o', alpha=0.3)
        
        # === WEAPONS BAY INDICATORS ===
        ax.plot([9*s, 13*s], [0, 0], [-0.35*s, -0.35*s], color='#E53E3E', 
               linewidth=2, linestyle='--', alpha=0.7)
        
        # === LABELS ===
        ax.text(9*s, 0, 4*s, 'F-XX QEMWS STEALTH FIGHTER', fontsize=12, 
               color='white', fontweight='bold', ha='center')
        ax.text(9*s, -8*s, 3*s, 'ECM Immunity: 100% | S-400 Invisible', fontsize=9, 
               color=self.colors['qemws_cyan'], ha='center')
        
        # === CAMERA ===
        ax.view_init(elev=30, azim=-45)
        ax.set_xlim(-2*s, 22*s)
        ax.set_ylim(-10*s, 10*s)
        ax.set_zlim(-3*s, 5*s)
        ax.axis('off')
        
        fig.suptitle('QEMWS Fighter Platform - 6th Generation Stealth', 
                    fontsize=16, color='white', fontweight='bold', y=0.95)
        
        plt.tight_layout()
        plt.savefig(save_path, facecolor='#0f1923', edgecolor='none', 
                   bbox_inches='tight', pad_inches=0.2)
        plt.close()
        
        print(f"✓ Saved: {save_path}")
        return save_path
    
    def create_professional_awacs(self, save_path='awacs_professional.png'):
        """Create professional AWACS platform visualization."""
        
        fig = plt.figure(figsize=(16, 10), facecolor='#0d1b2a')
        ax = fig.add_subplot(111, projection='3d')
        ax.set_facecolor('#0d1b2a')
        
        s = 1.5  # Scale
        
        # === FUSELAGE (IL-76 / E-3 style) ===
        fuse_length = 50 * s
        fuse_radius = 3 * s
        
        theta = np.linspace(0, 2*np.pi, 30)
        x_fuse = np.linspace(0, fuse_length, 40)
        
        Theta, X = np.meshgrid(theta, x_fuse)
        
        # Radius profile
        R = np.ones_like(X) * fuse_radius
        R[X < 5*s] = fuse_radius * (X[X < 5*s] / (5*s))  # Nose taper
        R[X > 45*s] = fuse_radius * ((fuse_length - X[X > 45*s]) / (5*s))  # Tail taper
        
        Y = R * np.cos(Theta)
        Z = R * np.sin(Theta)
        
        ax.plot_surface(X, Y, Z, color='#718096', alpha=0.85, linewidth=0)
        
        # === WINGS ===
        wing_span = 35 * s
        wing_chord = 8 * s
        
        # Wing vertices
        for side in [1, -1]:
            wing_x = np.array([12, 10, 18, 22]) * s
            wing_y = np.array([fuse_radius, wing_span/2, wing_span/2, fuse_radius]) * side
            wing_z = np.array([0, -1, -1, 0]) * s
            
            verts = [list(zip(wing_x, wing_y, wing_z))]
            ax.add_collection3d(Poly3DCollection(verts, facecolor='#A0AEC0', 
                                                edgecolor='#4A5568', alpha=0.9))
        
        # === QEMWS ROTODOME (The Key Feature) ===
        dome_x = 28 * s
        dome_r = 8 * s
        dome_height = 12 * s
        
        # Support struts
        ax.plot([dome_x - 3*s, dome_x], [0, 0], [fuse_radius, dome_height], 
               color='#4A5568', linewidth=4)
        ax.plot([dome_x + 3*s, dome_x], [0, 0], [fuse_radius, dome_height], 
               color='#4A5568', linewidth=4)
        
        # Rotating dome (disc shape)
        theta_dome = np.linspace(0, 2*np.pi, 40)
        r_dome = np.linspace(0, dome_r, 15)
        T, RR = np.meshgrid(theta_dome, r_dome)
        
        X_dome = dome_x + 0.3 * RR * np.sin(T) * 0  # Flat disc
        Y_dome = RR * np.cos(T)
        Z_dome = dome_height + RR * np.sin(T) * 0.1
        
        # Top surface
        ax.plot_surface(X_dome + 0.5*s, Y_dome, Z_dome + 0.5*s, 
                       color=self.colors['qemws_cyan'], alpha=0.8)
        # Bottom surface
        ax.plot_surface(X_dome - 0.5*s, Y_dome, Z_dome - 0.5*s, 
                       color=self.colors['qemws_cyan'], alpha=0.8)
        
        # Dome edge
        ax.plot(dome_x + dome_r * np.cos(theta_dome) * 0, 
               dome_r * np.cos(theta_dome), 
               dome_height + dome_r * np.sin(theta_dome) * 0.1,
               color=self.colors['qemws_glow'], linewidth=3)
        
        # === ENGINES ===
        engine_y_positions = [10*s, 16*s, -10*s, -16*s]
        for ey in engine_y_positions:
            # Engine nacelle
            eng_theta = np.linspace(0, 2*np.pi, 15)
            eng_x = np.linspace(10*s, 16*s, 10)
            ET, EX = np.meshgrid(eng_theta, eng_x)
            EY = ey + 1.5*s * np.cos(ET)
            EZ = -1.5*s + 1.5*s * np.sin(ET)
            ax.plot_surface(EX, EY, EZ, color='#4A5568', alpha=0.9)
        
        # === T-TAIL ===
        # Vertical stabilizer
        tail_x = np.array([42, 45, 48, 44]) * s
        tail_y = np.array([0, 0, 0, 0])
        tail_z = np.array([fuse_radius, fuse_radius, 12*s, 10*s])
        verts_vtail = [list(zip(tail_x, tail_y, tail_z))]
        ax.add_collection3d(Poly3DCollection(verts_vtail, facecolor='#A0AEC0', 
                                            edgecolor='#4A5568', alpha=0.9))
        
        # Horizontal stabilizer
        for side in [1, -1]:
            htail_x = np.array([44, 43, 47, 48]) * s
            htail_y = np.array([0, 8*s, 8*s, 0]) * side
            htail_z = np.array([10*s, 10*s, 10*s, 10*s])
            verts_htail = [list(zip(htail_x, htail_y, htail_z))]
            ax.add_collection3d(Poly3DCollection(verts_htail, facecolor='#A0AEC0', 
                                                edgecolor='#4A5568', alpha=0.9))
        
        # === QEMWS FUSELAGE ARRAYS ===
        for pos in [(8*s, 3.2*s, 0), (8*s, -3.2*s, 0), (35*s, 2.5*s, 0), (35*s, -2.5*s, 0)]:
            ax.scatter(*pos, c=self.colors['qemws_cyan'], s=80, marker='s', alpha=0.9)
        
        # === RADAR BEAM VISUALIZATION ===
        beam_angles = np.linspace(0, 2*np.pi, 12)
        for angle in beam_angles:
            beam_end_y = dome_r * 3 * np.cos(angle)
            beam_end_z = dome_height + dome_r * 3 * np.sin(angle) * 0.3
            ax.plot([dome_x, dome_x], [0, beam_end_y], [dome_height, beam_end_z],
                   color=self.colors['qemws_glow'], alpha=0.2, linewidth=1)
        
        # === LABELS ===
        ax.text(25*s, 0, 20*s, 'A-50 QEMWS AWACS', fontsize=14, 
               color='white', fontweight='bold', ha='center')
        ax.text(25*s, -20*s, 16*s, '360° Coverage | 50 km Ref (P^1/4 Scaled) | 300 Targets', fontsize=10, 
               color=self.colors['qemws_cyan'], ha='center')
        
        # === CAMERA ===
        ax.view_init(elev=25, azim=-50)
        ax.set_xlim(-5*s, 55*s)
        ax.set_ylim(-25*s, 25*s)
        ax.set_zlim(-10*s, 25*s)
        ax.axis('off')
        
        fig.suptitle('QEMWS AWACS Platform - Airborne Early Warning & Control', 
                    fontsize=16, color='white', fontweight='bold', y=0.95)
        
        plt.tight_layout()
        plt.savefig(save_path, facecolor='#0d1b2a', edgecolor='none', 
                   bbox_inches='tight', pad_inches=0.2)
        plt.close()
        
        print(f"✓ Saved: {save_path}")
        return save_path
    
    # === HELPER METHODS ===
    
    def _blend_colors(self, color1, color2, t):
        """Blend two hex colors."""
        c1 = np.array([int(color1[i:i+2], 16) for i in (1, 3, 5)])
        c2 = np.array([int(color2[i:i+2], 16) for i in (1, 3, 5)])
        c = (1 - t) * c1 + t * c2
        return '#{:02x}{:02x}{:02x}'.format(int(c[0]), int(c[1]), int(c[2]))
    
    def _draw_box(self, ax, x, y, z, dx, dy, dz, color, alpha=0.8):
        """Draw a 3D box."""
        vertices = [
            [(x, y, z), (x+dx, y, z), (x+dx, y+dy, z), (x, y+dy, z)],  # Bottom
            [(x, y, z+dz), (x+dx, y, z+dz), (x+dx, y+dy, z+dz), (x, y+dy, z+dz)],  # Top
        ]
        for v in vertices:
            ax.add_collection3d(Poly3DCollection([v], facecolor=color, 
                                                edgecolor='#2D3748', alpha=alpha))
    
    def _draw_qemws_array(self, ax, x, y, z, size=5):
        """Draw a QEMWS array panel with glow effect."""
        # Main panel
        ax.scatter([x], [y], [z], c=self.colors['qemws_cyan'], s=size**2 * 10, 
                  marker='s', alpha=0.9, edgecolors='white', linewidths=1)
        
        # Glow effect
        for r in [1.5, 2.5, 3.5]:
            ax.scatter([x], [y], [z], c=self.colors['qemws_glow'], 
                      s=size**2 * 10 * r, marker='o', alpha=0.1)
    
    def _draw_submarine_qemws(self, ax, x, y, z):
        """Draw conformal QEMWS array for submarine."""
        ax.scatter([x], [y], [z], c='#9F7AEA', s=100, marker='s', alpha=0.9)
        for r in [1.5, 2.5]:
            ax.scatter([x], [y], [z], c='#9F7AEA', s=100*r, marker='o', alpha=0.15)
    
    def _draw_stealth_qemws(self, ax, x, y, z, size=2):
        """Draw QEMWS panel for stealth aircraft."""
        ax.scatter([x], [y], [z], c='#48BB78', s=size**2 * 20, 
                  marker='s', alpha=0.9, edgecolors='white', linewidths=0.5)
        for r in [1.3, 1.8]:
            ax.scatter([x], [y], [z], c='#48BB78', s=size**2 * 20 * r, 
                      marker='o', alpha=0.15)
    
    def _draw_radar_panel(self, ax, x, y, z, rotation=0):
        """Draw SPY-1 style radar panel."""
        size = 4
        ax.scatter([x], [y], [z], c=self.colors['radar_white'], s=size**2 * 15, 
                  marker='s', alpha=0.9)
    
    def _draw_vls(self, ax, x, y, z, rows, cols):
        """Draw VLS cell array."""
        for i in range(rows):
            for j in range(cols):
                ax.scatter([x + i*2], [y + j*2], [z], c='#2D3748', s=30, marker='s')
    
    def _draw_naval_gun(self, ax, x, y, z):
        """Draw 5-inch naval gun."""
        # Turret base
        ax.scatter([x], [y], [z], c='#4A5568', s=200, marker='o')
        # Barrel
        ax.plot([x, x-8], [y, y], [z+1, z+3], color='#2D3748', linewidth=4)
    
    def _draw_helipad(self, ax, x, y, z):
        """Draw helicopter landing pad."""
        theta = np.linspace(0, 2*np.pi, 30)
        r = 8
        ax.plot(x + r*np.cos(theta), y + r*np.sin(theta), [z]*30, 
               color='#E53E3E', linewidth=2)
        ax.text(x, y, z+0.5, 'H', fontsize=12, color='#E53E3E', 
               ha='center', va='center', fontweight='bold')


def generate_all_professional_visuals(output_dir: str = None):
    """Generate all professional visualizations."""
    import os
    if output_dir is None:
        output_dir = os.path.join("output", "professional_visuals")
    os.makedirs(output_dir, exist_ok=True)

    print("="*70)
    print("GENERATING PROFESSIONAL QEMWS VISUALIZATIONS")
    print("="*70)
    
    viz = ProfessionalQEMWSVisualizations()
    
    viz.create_professional_ship(os.path.join(output_dir, 'ship_professional.png'))
    viz.create_professional_submarine(os.path.join(output_dir, 'submarine_professional.png'))
    viz.create_professional_fighter(os.path.join(output_dir, 'fighter_professional.png'))
    viz.create_professional_awacs(os.path.join(output_dir, 'awacs_professional.png'))
    
    print("\n" + "="*70)
    print("ALL PROFESSIONAL VISUALIZATIONS GENERATED")
    print("="*70)


if __name__ == "__main__":
    generate_all_professional_visuals()
