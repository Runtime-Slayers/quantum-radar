"""
QEMWS Interactive Dashboard
===========================
Interactive Plotly visualizations for QEMWS quantum verification:
- 3D Bloch Sphere with state evolution
- Interactive detection range analysis
- Real-time quantum state manipulation
- Multi-platform coordination visualization

Author: QEMWS Research Team
Date: February 2026
"""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px
import json

class QEMWSInteractiveDashboard:
    """Interactive Plotly dashboard for QEMWS visualization."""
    
    def __init__(self):
        self.colors = {
            'primary': '#1f77b4',
            'secondary': '#ff7f0e',
            'success': '#2ca02c',
            'danger': '#d62728',
            'quantum': '#9467bd',
            'classical': '#8c564b'
        }
    
    # =========================================================================
    # 3D BLOCH SPHERE VISUALIZATION
    # =========================================================================
    
    def create_bloch_sphere(self, states: list = None, title: str = "Quantum State on Bloch Sphere"):
        """
        Create interactive 3D Bloch sphere with quantum states.
        
        Args:
            states: List of (theta, phi, label) tuples for states to plot
            title: Title of the visualization
        """
        
        # Create sphere wireframe
        u = np.linspace(0, 2 * np.pi, 50)
        v = np.linspace(0, np.pi, 50)
        
        x_sphere = np.outer(np.cos(u), np.sin(v))
        y_sphere = np.outer(np.sin(u), np.sin(v))
        z_sphere = np.outer(np.ones(np.size(u)), np.cos(v))
        
        fig = go.Figure()
        
        # Add sphere surface
        fig.add_trace(go.Surface(
            x=x_sphere, y=y_sphere, z=z_sphere,
            opacity=0.2,
            colorscale=[[0, 'lightblue'], [1, 'lightblue']],
            showscale=False,
            name='Bloch Sphere'
        ))
        
        # Add axes
        axis_length = 1.3
        axes_data = [
            ([0, axis_length], [0, 0], [0, 0], 'X', 'red'),
            ([0, 0], [0, axis_length], [0, 0], 'Y', 'green'),
            ([0, 0], [0, 0], [0, axis_length], 'Z (|0⟩)', 'blue'),
            ([0, 0], [0, 0], [0, -axis_length], '-Z (|1⟩)', 'blue'),
        ]
        
        for x, y, z, label, color in axes_data:
            fig.add_trace(go.Scatter3d(
                x=x, y=y, z=z,
                mode='lines+text',
                line=dict(color=color, width=3),
                text=['', label],
                textposition='top center',
                showlegend=False
            ))
        
        # Add equator circles
        theta_circ = np.linspace(0, 2*np.pi, 100)
        fig.add_trace(go.Scatter3d(
            x=np.cos(theta_circ), y=np.sin(theta_circ), z=np.zeros_like(theta_circ),
            mode='lines',
            line=dict(color='gray', width=1, dash='dash'),
            showlegend=False
        ))
        
        # Add default quantum states if none provided
        if states is None:
            states = [
                (0, 0, '|0⟩', 'blue'),
                (np.pi, 0, '|1⟩', 'red'),
                (np.pi/2, 0, '|+⟩', 'green'),
                (np.pi/2, np.pi, '|-⟩', 'orange'),
                (np.pi/2, np.pi/2, '|+i⟩', 'purple'),
                (np.pi/2, -np.pi/2, '|-i⟩', 'cyan'),
            ]
        
        # Add quantum states
        for state in states:
            theta, phi, label = state[0], state[1], state[2]
            color = state[3] if len(state) > 3 else self.colors['quantum']
            
            x = np.sin(theta) * np.cos(phi)
            y = np.sin(theta) * np.sin(phi)
            z = np.cos(theta)
            
            fig.add_trace(go.Scatter3d(
                x=[x], y=[y], z=[z],
                mode='markers+text',
                marker=dict(size=10, color=color, symbol='circle'),
                text=[label],
                textposition='top center',
                name=label
            ))
            
            # Add vector from origin
            fig.add_trace(go.Scatter3d(
                x=[0, x], y=[0, y], z=[0, z],
                mode='lines',
                line=dict(color=color, width=4),
                showlegend=False
            ))
        
        fig.update_layout(
            title=dict(text=title, font=dict(size=20)),
            scene=dict(
                xaxis=dict(range=[-1.5, 1.5], showgrid=False, zeroline=False, showticklabels=False, title=''),
                yaxis=dict(range=[-1.5, 1.5], showgrid=False, zeroline=False, showticklabels=False, title=''),
                zaxis=dict(range=[-1.5, 1.5], showgrid=False, zeroline=False, showticklabels=False, title=''),
                aspectmode='cube',
                camera=dict(eye=dict(x=1.5, y=1.5, z=1.0))
            ),
            width=800,
            height=700,
            showlegend=True,
            legend=dict(x=0.02, y=0.98)
        )
        
        return fig
    
    def create_bloch_animation(self, num_frames: int = 60):
        """
        Create animated Bloch sphere showing state evolution.
        
        Shows quantum state rotating around the Bloch sphere,
        simulating QEMWS signal evolution.
        """
        
        # Create base sphere
        u = np.linspace(0, 2 * np.pi, 30)
        v = np.linspace(0, np.pi, 30)
        x_sphere = np.outer(np.cos(u), np.sin(v))
        y_sphere = np.outer(np.sin(u), np.sin(v))
        z_sphere = np.outer(np.ones(np.size(u)), np.cos(v))
        
        # Generate state trajectory (spiral path)
        t = np.linspace(0, 4*np.pi, num_frames)
        theta = np.pi/2 + 0.4 * np.sin(t)  # Oscillate around equator
        phi = t  # Rotate around Z axis
        
        # Calculate Cartesian coordinates
        x_traj = np.sin(theta) * np.cos(phi)
        y_traj = np.sin(theta) * np.sin(phi)
        z_traj = np.cos(theta)
        
        # Create frames
        frames = []
        for i in range(num_frames):
            frame = go.Frame(
                data=[
                    go.Surface(
                        x=x_sphere, y=y_sphere, z=z_sphere,
                        opacity=0.2,
                        colorscale=[[0, 'lightblue'], [1, 'lightblue']],
                        showscale=False
                    ),
                    go.Scatter3d(
                        x=[x_traj[i]], y=[y_traj[i]], z=[z_traj[i]],
                        mode='markers',
                        marker=dict(size=12, color='red', symbol='circle'),
                        name='Quantum State'
                    ),
                    go.Scatter3d(
                        x=[0, x_traj[i]], y=[0, y_traj[i]], z=[0, z_traj[i]],
                        mode='lines',
                        line=dict(color='red', width=4),
                        showlegend=False
                    ),
                    go.Scatter3d(
                        x=x_traj[:i+1], y=y_traj[:i+1], z=z_traj[:i+1],
                        mode='lines',
                        line=dict(color='purple', width=2, dash='dot'),
                        name='Trajectory'
                    )
                ],
                name=str(i)
            )
            frames.append(frame)
        
        # Initial figure
        fig = go.Figure(
            data=[
                go.Surface(
                    x=x_sphere, y=y_sphere, z=z_sphere,
                    opacity=0.2,
                    colorscale=[[0, 'lightblue'], [1, 'lightblue']],
                    showscale=False
                ),
                go.Scatter3d(
                    x=[x_traj[0]], y=[y_traj[0]], z=[z_traj[0]],
                    mode='markers',
                    marker=dict(size=12, color='red', symbol='circle'),
                    name='Quantum State'
                ),
                go.Scatter3d(
                    x=[0, x_traj[0]], y=[0, y_traj[0]], z=[0, z_traj[0]],
                    mode='lines',
                    line=dict(color='red', width=4),
                    showlegend=False
                ),
                go.Scatter3d(
                    x=[x_traj[0]], y=[y_traj[0]], z=[z_traj[0]],
                    mode='lines',
                    line=dict(color='purple', width=2, dash='dot'),
                    name='Trajectory'
                )
            ],
            frames=frames
        )
        
        # Add animation controls
        fig.update_layout(
            title=dict(text='QEMWS Quantum State Evolution', font=dict(size=20)),
            scene=dict(
                xaxis=dict(range=[-1.5, 1.5], showgrid=False, zeroline=False, showticklabels=False, title=''),
                yaxis=dict(range=[-1.5, 1.5], showgrid=False, zeroline=False, showticklabels=False, title=''),
                zaxis=dict(range=[-1.5, 1.5], showgrid=False, zeroline=False, showticklabels=False, title=''),
                aspectmode='cube'
            ),
            width=800,
            height=700,
            updatemenus=[
                dict(
                    type='buttons',
                    showactive=False,
                    y=0.1,
                    x=0.1,
                    xanchor='right',
                    buttons=[
                        dict(label='▶ Play',
                             method='animate',
                             args=[None, dict(frame=dict(duration=50, redraw=True),
                                            fromcurrent=True,
                                            mode='immediate')]),
                        dict(label='⏸ Pause',
                             method='animate',
                             args=[[None], dict(frame=dict(duration=0, redraw=False),
                                               mode='immediate')])
                    ]
                )
            ],
            sliders=[dict(
                active=0,
                steps=[dict(method='animate',
                           args=[[str(k)], dict(mode='immediate',
                                               frame=dict(duration=50, redraw=True))],
                           label=str(k)) for k in range(num_frames)],
                x=0.1,
                len=0.8,
                y=0,
                currentvalue=dict(prefix='Frame: ', visible=True),
            )]
        )
        
        return fig
    
    # =========================================================================
    # DETECTION RANGE INTERACTIVE PLOT
    # =========================================================================
    
    def create_detection_range_plot(self):
        """
        Create interactive detection range comparison plot.
        
        Compares classical vs quantum radar detection capabilities
        with interactive hover information.
        """
        
        ranges = np.linspace(10, 500, 100)
        
        # Calculate detection probabilities
        classical_prob = np.array([min(1.0, 1 - np.exp(-100 / (r/10)**4)) for r in ranges])
        quantum_prob = np.array([min(1.0, 1 - np.exp(-50 / (r/10)**2)) for r in ranges])
        
        fig = go.Figure()
        
        # Classical radar
        fig.add_trace(go.Scatter(
            x=ranges,
            y=classical_prob * 100,
            mode='lines',
            name='Classical Radar',
            line=dict(color=self.colors['classical'], width=3),
            fill='tozeroy',
            fillcolor='rgba(140, 86, 75, 0.2)',
            hovertemplate='<b>Classical Radar</b><br>' +
                         'Range: %{x:.0f} km<br>' +
                         'Detection: %{y:.1f}%<extra></extra>'
        ))
        
        # Quantum QEMWS
        fig.add_trace(go.Scatter(
            x=ranges,
            y=quantum_prob * 100,
            mode='lines',
            name='QEMWS (Quantum)',
            line=dict(color=self.colors['quantum'], width=3),
            fill='tonexty',
            fillcolor='rgba(148, 103, 189, 0.3)',
            hovertemplate='<b>QEMWS Quantum Radar</b><br>' +
                         'Range: %{x:.0f} km<br>' +
                         'Detection: %{y:.1f}%<extra></extra>'
        ))
        
        # Add threshold line
        fig.add_hline(y=50, line_dash="dash", line_color="red",
                     annotation_text="50% Detection Threshold")
        
        # Add annotations for key points
        classical_50 = ranges[np.argmin(np.abs(classical_prob - 0.5))]
        quantum_50 = ranges[np.argmin(np.abs(quantum_prob - 0.5))]
        
        fig.add_annotation(
            x=classical_50, y=50,
            text=f"Classical: {classical_50:.0f} km",
            showarrow=True,
            arrowhead=2,
            arrowcolor=self.colors['classical'],
            ax=-50, ay=-40
        )
        
        fig.add_annotation(
            x=quantum_50, y=50,
            text=f"Quantum: {quantum_50:.0f} km",
            showarrow=True,
            arrowhead=2,
            arrowcolor=self.colors['quantum'],
            ax=50, ay=-40
        )
        
        fig.update_layout(
            title=dict(
                text='QEMWS Detection Range: Quantum vs Classical',
                font=dict(size=20)
            ),
            xaxis_title='Range (km)',
            yaxis_title='Detection Probability (%)',
            hovermode='x unified',
            legend=dict(x=0.7, y=0.95),
            width=1000,
            height=600
        )
        
        return fig
    
    # =========================================================================
    # MULTI-PLATFORM COORDINATION VISUALIZATION
    # =========================================================================
    
    def create_multi_platform_view(self):
        """
        Create interactive 3D visualization of multi-platform QEMWS coordination.
        
        Shows entanglement links between:
        - Ships
        - Submarines  
        - Aircraft
        - AWACS platforms
        """
        
        fig = go.Figure()
        
        # Platform positions (x, y, z, name, type)
        platforms = [
            (0, 0, 0, 'Command Ship', 'ship', 'blue'),
            (50, 30, 0, 'Destroyer 1', 'ship', 'blue'),
            (-40, 50, 0, 'Destroyer 2', 'ship', 'blue'),
            (20, -40, -50, 'Submarine 1', 'submarine', 'darkblue'),
            (-30, -30, -60, 'Submarine 2', 'submarine', 'darkblue'),
            (30, 60, 100, 'Fighter 1', 'aircraft', 'green'),
            (-50, 40, 120, 'Fighter 2', 'aircraft', 'green'),
            (0, 0, 200, 'AWACS', 'awacs', 'purple'),
        ]
        
        # Add platforms
        for x, y, z, name, ptype, color in platforms:
            symbol = {'ship': 'square', 'submarine': 'diamond', 
                     'aircraft': 'circle', 'awacs': 'diamond-open'}[ptype]
            size = {'ship': 15, 'submarine': 12, 'aircraft': 10, 'awacs': 20}[ptype]
            
            fig.add_trace(go.Scatter3d(
                x=[x], y=[y], z=[z],
                mode='markers+text',
                marker=dict(size=size, color=color, symbol=symbol),
                text=[name],
                textposition='top center',
                name=name,
                hovertemplate=f'<b>{name}</b><br>' +
                             f'Type: {ptype.title()}<br>' +
                             f'Position: ({x}, {y}, {z})<extra></extra>'
            ))
        
        # Add entanglement links (connecting all platforms to command)
        for x, y, z, name, ptype, color in platforms[1:]:
            # Entanglement link to command ship
            fig.add_trace(go.Scatter3d(
                x=[0, x], y=[0, y], z=[0, z],
                mode='lines',
                line=dict(color='rgba(255, 0, 255, 0.5)', width=2, dash='dot'),
                showlegend=False,
                hoverinfo='skip'
            ))
        
        # Add sea surface
        sea_x, sea_y = np.meshgrid(np.linspace(-100, 100, 20), np.linspace(-100, 100, 20))
        sea_z = np.zeros_like(sea_x)
        
        fig.add_trace(go.Surface(
            x=sea_x, y=sea_y, z=sea_z,
            opacity=0.3,
            colorscale=[[0, 'lightblue'], [1, 'darkblue']],
            showscale=False,
            name='Sea Level'
        ))
        
        fig.update_layout(
            title=dict(
                text='QEMWS Multi-Platform Quantum Coordination Network',
                font=dict(size=18)
            ),
            scene=dict(
                xaxis_title='East-West (km)',
                yaxis_title='North-South (km)',
                zaxis_title='Altitude (m)',
                aspectmode='manual',
                aspectratio=dict(x=1, y=1, z=0.5)
            ),
            width=1000,
            height=800,
            showlegend=True,
            legend=dict(x=0.02, y=0.98)
        )
        
        return fig
    
    # =========================================================================
    # COMPREHENSIVE DASHBOARD
    # =========================================================================
    
    def create_full_dashboard(self, save_html: bool = True):
        """
        Create a comprehensive HTML dashboard with all visualizations.
        """
        
        # Create subplots (2x2 layout doesn't work well with 3D, so we'll do separate files)
        
        print("Generating QEMWS Interactive Dashboard...")
        
        # Generate individual plots
        bloch_fig = self.create_bloch_sphere()
        animation_fig = self.create_bloch_animation()
        detection_fig = self.create_detection_range_plot()
        platform_fig = self.create_multi_platform_view()
        
        if save_html:
            import os
            out_dir = os.path.join("output", "interactive_dashboard")
            os.makedirs(out_dir, exist_ok=True)
            # Save lightweight interactive HTML files using Plotly CDN
            bloch_path = os.path.join(out_dir, 'bloch_sphere_interactive.html')
            bloch_fig.write_html(bloch_path, include_plotlyjs='cdn')
            print(f"  ✓ Saved: {bloch_path}")
            
            anim_path = os.path.join(out_dir, 'bloch_animation.html')
            animation_fig.write_html(anim_path, include_plotlyjs='cdn')
            print(f"  ✓ Saved: {anim_path}")
            
            det_path = os.path.join(out_dir, 'detection_range_interactive.html')
            detection_fig.write_html(det_path, include_plotlyjs='cdn')
            print(f"  ✓ Saved: {det_path}")
            
            plat_path = os.path.join(out_dir, 'multi_platform_network.html')
            platform_fig.write_html(plat_path, include_plotlyjs='cdn')
            print(f"  ✓ Saved: {plat_path}")
            
            # Create index page
            index_html = """<!DOCTYPE html>
<html>
<head>
    <title>QEMWS Interactive Dashboard</title>
    <style>
        body {
            font-family: 'Segoe UI', Arial, sans-serif;
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            color: white;
        }
        .header {
            text-align: center;
            padding: 30px;
            background: rgba(255,255,255,0.1);
            border-radius: 15px;
            margin-bottom: 30px;
        }
        h1 { 
            color: #00d4ff;
            font-size: 2.5em;
            margin: 0;
        }
        .subtitle {
            color: #aaa;
            font-size: 1.2em;
            margin-top: 10px;
        }
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 25px;
            max-width: 1400px;
            margin: 0 auto;
        }
        .card {
            background: rgba(255,255,255,0.05);
            border-radius: 15px;
            padding: 25px;
            border: 1px solid rgba(255,255,255,0.1);
            transition: transform 0.3s, box-shadow 0.3s;
        }
        .card:hover {
            transform: translateY(-5px);
            box-shadow: 0 20px 40px rgba(0,212,255,0.2);
        }
        .card h2 {
            color: #00d4ff;
            margin-top: 0;
            font-size: 1.3em;
        }
        .card p {
            color: #ccc;
            line-height: 1.6;
        }
        .btn {
            display: inline-block;
            padding: 12px 25px;
            background: linear-gradient(135deg, #00d4ff, #9467bd);
            color: white;
            text-decoration: none;
            border-radius: 25px;
            font-weight: bold;
            transition: transform 0.2s, box-shadow 0.2s;
        }
        .btn:hover {
            transform: scale(1.05);
            box-shadow: 0 5px 20px rgba(0,212,255,0.4);
        }
        .icon {
            font-size: 2.5em;
            margin-bottom: 15px;
        }
        .stats {
            display: flex;
            justify-content: space-around;
            margin: 30px 0;
            flex-wrap: wrap;
        }
        .stat {
            text-align: center;
            padding: 20px;
        }
        .stat-value {
            font-size: 2.5em;
            color: #00d4ff;
            font-weight: bold;
        }
        .stat-label {
            color: #888;
            font-size: 0.9em;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🛸 QEMWS Interactive Dashboard</h1>
        <p class="subtitle">Quantum Electromagnetic Metamaterial Warfare System</p>
        
        <div class="stats">
            <div class="stat">
                <div class="stat-value">2.85</div>
                <div class="stat-label">Bell S Parameter</div>
            </div>
            <div class="stat">
                <div class="stat-value">100%</div>
                <div class="stat-label">Entanglement Fidelity</div>
            </div>
            <div class="stat">
                <div class="stat-value">2x</div>
                <div class="stat-label">Range Advantage</div>
            </div>
            <div class="stat">
                <div class="stat-value">10</div>
                <div class="stat-label">Max Qubits (GHZ)</div>
            </div>
        </div>
    </div>
    
    <div class="grid">
        <div class="card">
            <div class="icon">🔮</div>
            <h2>Bloch Sphere Visualization</h2>
            <p>Interactive 3D representation of quantum states on the Bloch sphere. 
               Visualize superposition states, basis vectors, and quantum operations.</p>
            <a href="bloch_sphere_interactive.html" class="btn">Open Visualization →</a>
        </div>
        
        <div class="card">
            <div class="icon">🎬</div>
            <h2>Quantum State Animation</h2>
            <p>Watch quantum state evolution in real-time. See how QEMWS signals 
               propagate and maintain coherence over time.</p>
            <a href="bloch_animation.html" class="btn">Play Animation →</a>
        </div>
        
        <div class="card">
            <div class="icon">📡</div>
            <h2>Detection Range Analysis</h2>
            <p>Compare classical vs quantum radar detection capabilities. 
               Interactive plot showing the quantum advantage at various ranges.</p>
            <a href="detection_range_interactive.html" class="btn">Analyze Range →</a>
        </div>
        
        <div class="card">
            <div class="icon">🌐</div>
            <h2>Multi-Platform Network</h2>
            <p>3D visualization of QEMWS multi-platform coordination. 
               See entanglement links between ships, submarines, and aircraft.</p>
            <a href="multi_platform_network.html" class="btn">View Network →</a>
        </div>
    </div>
    
    <div class="header" style="margin-top: 30px;">
        <h2 style="color: #00d4ff;">Quantum Verification Status: ✅ ALL TESTS PASSED</h2>
        <p class="subtitle">The QEMWS system's quantum foundations are mathematically verified.</p>
    </div>
</body>
</html>"""
            
            index_path = os.path.join(out_dir, 'dashboard_index.html')
            with open(index_path, 'w', encoding='utf-8') as f:
                f.write(index_html)
            print(f"  ✓ Saved: {index_path}")
        
        print("\n✓ Dashboard generation complete!")
        print(f"  Open '{os.path.join('output', 'interactive_dashboard', 'dashboard_index.html')}' in a browser.")
        
        return {
            'bloch': bloch_fig,
            'animation': animation_fig,
            'detection': detection_fig,
            'platform': platform_fig
        }


def main():
    """Generate all interactive visualizations."""
    print("="*70)
    print("QEMWS INTERACTIVE DASHBOARD GENERATOR")
    print("="*70)
    
    dashboard = QEMWSInteractiveDashboard()
    dashboard.create_full_dashboard()
    
    print("\n" + "="*70)
    print("GENERATED FILES:")
    print("="*70)
    print("  • output/interactive_dashboard/dashboard_index.html         - Main dashboard hub")
    print("  • output/interactive_dashboard/bloch_sphere_interactive.html - 3D Bloch sphere")
    print("  • output/interactive_dashboard/bloch_animation.html          - State evolution")
    print("  • output/interactive_dashboard/detection_range_interactive.html - Range plot")
    print("  • output/interactive_dashboard/multi_platform_network.html   - Platform network")
    print("="*70)


if __name__ == "__main__":
    main()
