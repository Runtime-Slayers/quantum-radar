"""
QEMWS BALLISTIC MISSILE DEFENSE CAD SIMULATION
================================================
Visualization of layered defense against ballistic missiles
"""

import numpy as np
import matplotlib.pyplot as plt

class BMDSimulation:
    def __init__(self):
        self.fig = plt.figure(figsize=(18, 10))
        self.fig.patch.set_facecolor('#050510')
        
        # 3D trajectory view
        self.ax = self.fig.add_subplot(121, projection='3d')
        self.ax.set_facecolor('#050510')
        
        # Timeline/phases view
        self.ax2 = self.fig.add_subplot(122)
        self.ax2.set_facecolor('#050510')
        
    def draw_earth(self):
        """Draw partial Earth surface"""
        # Curved Earth surface
        u = np.linspace(0, np.pi/4, 30)
        v = np.linspace(0, np.pi/3, 30)
        U, V = np.meshgrid(u, v)
        
        earth_radius = 50
        X = earth_radius * np.sin(U) * np.cos(V) - 25
        Y = earth_radius * np.sin(U) * np.sin(V) - 15
        Z = earth_radius * np.cos(U) - earth_radius + 5
        
        self.ax.plot_surface(X, Y, Z, color='#1a2a1a', alpha=0.5)
        
        # Grid lines on Earth
        for i in range(0, 30, 5):
            self.ax.plot(X[i, :], Y[i, :], Z[i, :], color='#2a4a2a', alpha=0.3, linewidth=0.5)
            self.ax.plot(X[:, i], Y[:, i], Z[:, i], color='#2a4a2a', alpha=0.3, linewidth=0.5)
        
    def draw_atmosphere(self):
        """Draw atmosphere layers"""
        # Troposphere (0-12 km)
        self.ax.plot_surface(
            np.array([[-40, 30], [-40, 30]]),
            np.array([[-20, -20], [20, 20]]),
            np.array([[0, 0], [0, 0]]),
            color='#1a3a5a', alpha=0.1
        )
        
        # Labels for altitude (opaque backing keeps 3D grid lines legible)
        lbl_bg = dict(boxstyle='round,pad=0.2', facecolor='#050510', edgecolor='none', alpha=0.84)
        self.ax.text(24, 0, 3, '12 km\nTroposphere', color='#6b92b8', fontsize=7, ha='left', bbox=lbl_bg)
        self.ax.text(24, 0, 15, '50 km\nStratosphere', color='#6b92b8', fontsize=7, ha='left', bbox=lbl_bg)
        self.ax.text(24, 0, 40, '100 km\nKarman Line\n(Space)', color='#6b92b8', fontsize=7, ha='left', bbox=lbl_bg)
        
        # Altitude lines
        for alt in [3, 15, 40]:
            theta = np.linspace(0, 2*np.pi, 50)
            self.ax.plot(20 * np.cos(theta), 15 * np.sin(theta), 
                        np.full(50, alt), color='#2a4a6a', alpha=0.2, linestyle='--')
    
    def draw_ballistic_trajectory(self):
        """Draw ballistic missile trajectory"""
        # Missile path (parabolic arc through space)
        t = np.linspace(0, 1, 100)
        
        # Launch point
        launch_x, launch_y = -35, 5
        # Target point  
        target_x, target_y = 10, -5
        
        # Trajectory (ballistic arc)
        x = launch_x + (target_x - launch_x) * t
        y = launch_y + (target_y - launch_y) * t
        
        # Altitude profile: boost -> coast -> reentry
        max_alt = 80  # Apogee in space
        z = max_alt * 4 * t * (1 - t)  # Parabolic
        
        # Boost phase (red - engine burning)
        boost_mask = t < 0.15
        self.ax.plot(x[boost_mask], y[boost_mask], z[boost_mask], 
                    color='#ff4400', linewidth=3, label='Boost Phase')
        
        # Engine plume during boost
        for i in range(0, sum(boost_mask), 3):
            self.ax.plot([x[i], x[i] - 2], [y[i], y[i]], [z[i], z[i] - 1],
                        color='#ff8800', alpha=0.5, linewidth=2)
        
        # Midcourse phase (gray - coasting in space)
        mid_mask = (t >= 0.15) & (t < 0.75)
        self.ax.plot(x[mid_mask], y[mid_mask], z[mid_mask], 
                    color='#808080', linewidth=2, label='Midcourse (Space)')
        
        # Decoys deployed
        decoy_idx = 40
        for d in range(3):
            dx = x[decoy_idx:] + 2 * (d - 1) + np.random.randn(len(x[decoy_idx:])) * 0.5
            dy = y[decoy_idx:] + np.random.randn(len(y[decoy_idx:])) * 0.5
            dz = z[decoy_idx:] * (0.95 - 0.05 * d)  # Decoys slow down more
            self.ax.plot(dx[mid_mask[decoy_idx:]], dy[mid_mask[decoy_idx:]], 
                        dz[mid_mask[decoy_idx:]], color='#606060', 
                        linewidth=1, linestyle=':', alpha=0.5)
        
        self.ax.text(x[50], y[50], z[50] + 5, 'DECOYS', color='gray', fontsize=8, ha='center')
        
        # Terminal phase (orange - reentry heating)
        term_mask = t >= 0.75
        self.ax.plot(x[term_mask], y[term_mask], z[term_mask], 
                    color='#ff6600', linewidth=3, label='Terminal (Reentry)')
        
        # Plasma heating
        for i in range(sum(~term_mask), len(t), 3):
            if z[i] < 40:
                self.ax.scatter([x[i]], [y[i]], [z[i]], color='#ffaa00', s=20, alpha=0.5)
        
        lbl_bg = dict(boxstyle='round,pad=0.2', facecolor='#050510', edgecolor='none', alpha=0.86)
        # Warhead marker (placed cleanly above terminal dive, separated from Target City)
        self.ax.scatter([x[75]], [y[75]], [z[75]], color='red', s=160, marker='v')
        self.ax.text(x[75] + 6, y[75] + 4, z[75] + 6, 'WARHEAD', color='red', fontsize=9, 
                    fontweight='bold', ha='center', bbox=lbl_bg)
        
        # Launch point marker
        self.ax.scatter([launch_x], [launch_y], [0], color='red', s=100, marker='^')
        self.ax.text(launch_x - 5, launch_y - 6, 3, 'LAUNCH\nSITE', color='red', fontsize=8, ha='center', bbox=lbl_bg)
        
        # Target marker (spread cleanly away from THAAD / WARHEAD)
        self.ax.scatter([target_x], [target_y], [0], color='cyan', s=150, marker='*')
        self.ax.text(target_x + 7, target_y + 8, 1, 'TARGET\nCITY', color='cyan', fontsize=8.5, ha='center', fontweight='bold', bbox=lbl_bg)
        
        return x, y, z, t
    
    def draw_defense_systems(self, traj_x, traj_y, traj_z, traj_t):
        """Draw QEMWS defense systems"""
        lbl_bg = dict(boxstyle='round,pad=0.2', facecolor='#050510', edgecolor='none', alpha=0.86)
        # Ground QEMWS station
        qemws_x, qemws_y = 5, -10
        self.ax.scatter([qemws_x], [qemws_y], [0], color='#ffd700', s=200, marker='s')
        self.ax.text(qemws_x - 4, qemws_y - 10, 2, 'QEMWS\nSTATION', color='#ffd700', 
                    fontsize=8, ha='center', fontweight='bold', bbox=lbl_bg)
        
        # QEMWS upward cueing cone (high-power upward station scaling from 50 km X-band ref)
        cone_height = 60
        cone_radius = 40
        theta = np.linspace(0, 2*np.pi, 30)
        
        cone_x = qemws_x + cone_radius * np.cos(theta)
        cone_y = qemws_y + cone_radius * np.sin(theta)
        cone_z = np.full(30, cone_height)
        
        for i in range(0, 30, 3):
            self.ax.plot([qemws_x, cone_x[i]], [qemws_y, cone_y[i]], [0, cone_z[i]],
                        color='#00ff00', alpha=0.1, linewidth=1)
        
        self.ax.plot(cone_x, cone_y, cone_z, color='#00ff00', alpha=0.3)
        
        # AEW&C aircraft
        awacs_x, awacs_y, awacs_z = -10, 10, 10
        self.ax.scatter([awacs_x], [awacs_y], [awacs_z], color='#4a90d9', s=100, marker='>')
        self.ax.text(awacs_x + 5, awacs_y + 5, awacs_z + 6, 'AEW&C\nQEMWS', 
                    color='#4a90d9', fontsize=8, ha='center', fontweight='bold', bbox=lbl_bg)
        
        # AEW&C detection line to boost phase
        boost_detect_idx = 8
        self.ax.plot([awacs_x, traj_x[boost_detect_idx]], 
                    [awacs_y, traj_y[boost_detect_idx]], 
                    [awacs_z, traj_z[boost_detect_idx]],
                    color='#00ff00', linewidth=2, linestyle='--')
        self.ax.text(-26, 15, 16, 'BOOST\nDETECTED', color='#00ff00', fontsize=8, ha='center', bbox=lbl_bg)
        
        # High-Energy Laser (HEL) station
        hel_x, hel_y = 8, -8
        self.ax.scatter([hel_x], [hel_y], [0], color='#ff00ff', s=150, marker='D')
        self.ax.text(hel_x + 14, hel_y - 5, 2, 'HEL\nWEAPON', color='#ff00ff', 
                    fontsize=8, ha='center', fontweight='bold', bbox=lbl_bg)
        
        # HEL beam to terminal warhead
        term_intercept_idx = 90
        self.ax.plot([hel_x, traj_x[term_intercept_idx]], 
                    [hel_y, traj_y[term_intercept_idx]], 
                    [0, traj_z[term_intercept_idx]],
                    color='#ff00ff', linewidth=3, alpha=0.8)
        
        # Intercept point
        self.ax.scatter([traj_x[term_intercept_idx]], 
                       [traj_y[term_intercept_idx]], 
                       [traj_z[term_intercept_idx]],
                       color='#ffff00', s=300, marker='*')
        self.ax.text(traj_x[term_intercept_idx] + 5, traj_y[term_intercept_idx], 
                    traj_z[term_intercept_idx] + 5, 'INTERCEPT!', 
                    color='#ffff00', fontsize=10, fontweight='bold', bbox=lbl_bg)
        
        # THAAD interceptor
        thaad_x, thaad_y = 0, -5
        self.ax.scatter([thaad_x], [thaad_y], [0], color='#00ffff', s=100, marker='^')
        self.ax.text(thaad_x - 9, thaad_y + 2, 2, 'THAAD', color='#00ffff', fontsize=8, ha='center', fontweight='bold', bbox=lbl_bg)
        
        # Interceptor trajectory (to midcourse)
        mid_intercept_idx = 45
        int_t = np.linspace(0, 1, 30)
        int_x = thaad_x + (traj_x[mid_intercept_idx] - thaad_x) * int_t
        int_y = thaad_y + (traj_y[mid_intercept_idx] - thaad_y) * int_t
        int_z = traj_z[mid_intercept_idx] * int_t
        
        self.ax.plot(int_x, int_y, int_z, color='#00ffff', linewidth=2, linestyle='-.')
    
    def draw_timeline(self):
        """Draw defense timeline"""
        self.ax2.clear()
        self.ax2.set_facecolor('#050510')
        
        # Timeline axis
        times = [0, 30, 90, 300, 720, 840, 870]  # seconds
        labels = ['Launch', 'QEMWS\nDetect', 'Alert\nSent', 'THAAD\nLaunch', 
                 'Terminal\nPhase', 'HEL\nFire', 'Intercept']
        colors = ['red', '#00ff00', '#ffd700', '#00ffff', '#ff6600', '#ff00ff', '#ffff00']
        
        # Draw timeline bar
        for i in range(len(times) - 1):
            self.ax2.fill_between([times[i], times[i+1]], [0, 0], [1, 1],
                                 color=colors[i], alpha=0.3)
        
        # Event markers (all labels fit safely below trajectory base y=2.35)
        for i, (t, label, color) in enumerate(zip(times, labels, colors, strict=True)):
            self.ax2.scatter([t], [0.5], color=color, s=200, zorder=10)
            y_lbl = 1.12 if i % 2 == 0 else 1.62
            self.ax2.text(t, y_lbl, label, color=color, fontsize=7.8, ha='center', va='bottom', fontweight='bold')
            self.ax2.plot([t, t], [0, 1], color=color, linewidth=2, alpha=0.5)
        
        # Altitude profile (baseline raised to 2.35 so labels never cross curve)
        t_full = np.linspace(0, 870, 100)
        alt_profile = 500 * 4 * (t_full / 870) * (1 - t_full / 870)  # km
        
        alt_scaled = alt_profile / 500 * 2.4 + 2.35  # Scale for plot (peak at 4.75)
        self.ax2.plot(t_full, alt_scaled, color='white', linewidth=2)
        self.ax2.fill_between(t_full, 2.35, alt_scaled, color='#2a3a4a', alpha=0.3)
        
        # Altitude labels (clear separation below phase bars at y=5.65..6.15)
        self.ax2.text(435, 5.05, 'APOGEE\n500 km (Space)', color='white', 
                     fontsize=8.5, ha='center', fontweight='bold')
        
        # Phase labels
        self.ax2.fill_between([0, 90], [5.65, 5.65], [6.15, 6.15], color='#ff4400', alpha=0.5)
        self.ax2.text(45, 5.90, 'BOOST', color='#ff6633', fontsize=8, ha='center', va='center', fontweight='bold')
        
        self.ax2.fill_between([90, 720], [5.65, 5.65], [6.15, 6.15], color='#808080', alpha=0.5)
        self.ax2.text(405, 5.90, 'MIDCOURSE', color='#d0d8e0', fontsize=8, ha='center', va='center', fontweight='bold')
        
        self.ax2.fill_between([720, 870], [5.65, 5.65], [6.15, 6.15], color='#ff6600', alpha=0.5)
        self.ax2.text(795, 5.90, 'TERMINAL', color='#ff8833', fontsize=8, ha='center', va='center', fontweight='bold')
        
        # Defense layers
        self.ax2.text(45, -0.65, 'AEW&C QEMWS\nBOOST DETECT', color='#00ff00', 
                     fontsize=7.5, ha='center')
        self.ax2.text(360, -0.65, 'THAAD\nMIDCOURSE', color='#00ffff', 
                     fontsize=7.5, ha='center')
        self.ax2.text(795, -0.65, 'HEL\nTERMINAL', color='#ff00ff', 
                     fontsize=7.5, ha='center')
        
        # Success indicator (placed cleanly inside trajectory arch)
        self.ax2.text(435, 3.35, 'THREAT\nNEUTRALIZED', color='#00ff00',
                     fontsize=11, fontweight='bold', ha='center', va='center',
                     bbox=dict(boxstyle='round,pad=0.45', facecolor='#003300', edgecolor='#00ff00', linewidth=1.8))
        
        # Legend/specs card on right
        self.ax2.add_patch(plt.Rectangle((930, -0.7), 380, 6.9,
                                         facecolor='#0e1a2b', edgecolor='#2a4a6a', linewidth=1.2, alpha=0.92, zorder=2))
        specs = [
            "LAYERED BMD WITH QEMWS:",
            "",
            "LAYER 1: BOOST DETECTION",
            "  - AEW&C IR + QEMWS cue",
            "  - Detect: T+30 seconds",
            "  - RF ref: 50 km (P^1/4 scale)",
            "",
            "LAYER 2: MIDCOURSE INTERCEPT",
            "  - THAAD guided by QEMWS",
            "  - Discriminates warhead/decoys",
            "",
            "LAYER 3: TERMINAL DEFENSE",
            "  - High-Energy Laser (HEL)",
            "  - 6.54 ms QTNSD handoff",
            "  - Speed of light engagement",
            "",
            "TOTAL DEFENSE TIME: 14.5 min",
            "NUCLEAR THREAT: ELIMINATED"
        ]
        
        for i, spec in enumerate(specs):
            if 'ELIMINATED' in spec or 'LAYER' in spec:
                color = '#00ff00'
            elif 'QEMWS' in spec:
                color = '#ffd700'
            elif ':' in spec:
                color = 'cyan'
            else:
                color = 'white'
            self.ax2.text(945, 5.7 - i * 0.35, spec, color=color, fontsize=7.2, zorder=3)
        
        self.ax2.set_xlim(-60, 1340)
        self.ax2.set_ylim(-1.6, 6.7)
        self.ax2.set_xlabel('Time (seconds)', color='white', fontsize=10)
        self.ax2.tick_params(colors='white')
        self.ax2.set_title('BALLISTIC MISSILE DEFENSE TIMELINE', 
                          color='white', fontsize=12, fontweight='bold')
        
        # Hide y-axis
        self.ax2.set_yticks([])
    
    def setup_view(self):
        """Setup 3D view"""
        self.ax.set_xlim(-40, 30)
        self.ax.set_ylim(-20, 20)
        self.ax.set_zlim(-5, 90)
        
        self.ax.set_xlabel('Distance (x10 km)', color='white')
        self.ax.set_ylabel('Distance (x10 km)', color='white')
        self.ax.set_zlabel('Altitude (x10 km)', color='white')
        
        self.ax.tick_params(colors='white')
        self.ax.xaxis.pane.fill = False
        self.ax.yaxis.pane.fill = False
        self.ax.zaxis.pane.fill = False
        
        self.ax.legend(loc='upper left', fontsize=8)
        
        self.ax.set_title('BALLISTIC MISSILE TRAJECTORY & DEFENSE\nQEMWS Layered Intercept', 
                         color='white', fontsize=12, fontweight='bold', pad=8)
    
    def run(self, save_path=None, show=True):
        """Run simulation"""
        self.draw_earth()
        self.draw_atmosphere()
        traj_x, traj_y, traj_z, traj_t = self.draw_ballistic_trajectory()
        self.draw_defense_systems(traj_x, traj_y, traj_z, traj_t)
        self.draw_timeline()
        self.setup_view()
        
        self.ax.view_init(elev=25, azim=-60)
        
        plt.suptitle('QUANTUM ELECTROMAGNETIC METAMATERIAL WARFARE SYSTEM (QEMWS)\nBALLISTIC MISSILE DEFENSE SIMULATION', 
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
    parser = argparse.ArgumentParser(description="QEMWS Ballistic Missile Defense Simulation")
    parser.add_argument("--save", default=None, help="Save render PNG and exit headless")
    args, _ = parser.parse_known_args()
    headless = bool(args.save or os.environ.get("QEMWS_HEADLESS"))
    save_path = args.save or (os.path.join(os.path.dirname(os.path.dirname(__file__)), "cad_output", "renders", "sim_bmd.png") if headless else None)

    print()
    print("=" * 70)
    print("  QEMWS BALLISTIC MISSILE DEFENSE SIMULATION")
    print("=" * 70)
    print()
    
    sim = BMDSimulation()
    sim.run(save_path=save_path, show=not headless)


if __name__ == "__main__":
    main()
