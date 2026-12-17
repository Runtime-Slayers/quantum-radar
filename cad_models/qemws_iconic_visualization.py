"""
QEMWS Iconic Visualization Generator
Creates professional diagrams and visualizations of the QEMWS system

This generates:
1. System architecture diagram (SVG)
2. Technical specification card
3. Comparison diagram (QEMWS vs Traditional Radar)
4. Data flow visualization
"""

import os
import math


class SVGGenerator:
    """Generate SVG graphics"""
    
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.elements = []
        self.defs = []
    
    def add_gradient(self, id: str, colors: list, direction: str = "vertical"):
        """Add gradient definition"""
        if direction == "vertical":
            grad = f'<linearGradient id="{id}" x1="0%" y1="0%" x2="0%" y2="100%">'
        else:
            grad = f'<linearGradient id="{id}" x1="0%" y1="0%" x2="100%" y2="0%">'
        
        for color, offset in colors:
            grad += f'<stop offset="{offset}%" style="stop-color:{color}"/>'
        grad += '</linearGradient>'
        self.defs.append(grad)
    
    def add_filter(self, id: str, filter_type: str = "glow"):
        """Add filter effect"""
        if filter_type == "glow":
            filt = f'''<filter id="{id}" x="-50%" y="-50%" width="200%" height="200%">
                <feGaussianBlur stdDeviation="3" result="coloredBlur"/>
                <feMerge>
                    <feMergeNode in="coloredBlur"/>
                    <feMergeNode in="SourceGraphic"/>
                </feMerge>
            </filter>'''
        elif filter_type == "shadow":
            filt = f'''<filter id="{id}" x="-20%" y="-20%" width="140%" height="140%">
                <feDropShadow dx="2" dy="4" stdDeviation="3" flood-opacity="0.3"/>
            </filter>'''
        self.defs.append(filt)
    
    def rect(self, x, y, w, h, fill="#333", stroke=None, stroke_width=1, rx=0, opacity=1, filter_id=None):
        """Add rectangle"""
        elem = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" rx="{rx}" opacity="{opacity}"'
        if stroke:
            elem += f' stroke="{stroke}" stroke-width="{stroke_width}"'
        if filter_id:
            elem += f' filter="url(#{filter_id})"'
        elem += '/>'
        self.elements.append(elem)
    
    def circle(self, cx, cy, r, fill="#fff", stroke=None, stroke_width=1, opacity=1, filter_id=None):
        """Add circle"""
        elem = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" opacity="{opacity}"'
        if stroke:
            elem += f' stroke="{stroke}" stroke-width="{stroke_width}"'
        if filter_id:
            elem += f' filter="url(#{filter_id})"'
        elem += '/>'
        self.elements.append(elem)
    
    def ellipse(self, cx, cy, rx, ry, fill="#fff", stroke=None, stroke_width=1, opacity=1):
        """Add ellipse"""
        elem = f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" opacity="{opacity}"'
        if stroke:
            elem += f' stroke="{stroke}" stroke-width="{stroke_width}"'
        elem += '/>'
        self.elements.append(elem)
    
    def line(self, x1, y1, x2, y2, stroke="#fff", stroke_width=2, dash=None, opacity=1):
        """Add line"""
        elem = f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{stroke_width}" opacity="{opacity}"'
        if dash:
            elem += f' stroke-dasharray="{dash}"'
        elem += '/>'
        self.elements.append(elem)
    
    def path(self, d, fill="none", stroke="#fff", stroke_width=2, opacity=1, filter_id=None):
        """Add path"""
        elem = f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width}" opacity="{opacity}"'
        if filter_id:
            elem += f' filter="url(#{filter_id})"'
        elem += '/>'
        self.elements.append(elem)
    
    def text(self, x, y, content, font_size=14, fill="#fff", anchor="start", weight="normal", family="Arial"):
        """Add text"""
        elem = f'<text x="{x}" y="{y}" font-size="{font_size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}" font-family="{family}">{content}</text>'
        self.elements.append(elem)
    
    def polygon(self, points, fill="#333", stroke=None, stroke_width=1, opacity=1):
        """Add polygon"""
        pts = " ".join([f"{x},{y}" for x, y in points])
        elem = f'<polygon points="{pts}" fill="{fill}" opacity="{opacity}"'
        if stroke:
            elem += f' stroke="{stroke}" stroke-width="{stroke_width}"'
        elem += '/>'
        self.elements.append(elem)
    
    def generate(self) -> str:
        """Generate complete SVG"""
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" viewBox="0 0 {self.width} {self.height}">\n'
        
        if self.defs:
            svg += '<defs>\n'
            for d in self.defs:
                svg += f'  {d}\n'
            svg += '</defs>\n'
        
        for elem in self.elements:
            svg += f'  {elem}\n'
        
        svg += '</svg>'
        return svg


def create_system_architecture_diagram():
    """Create the main QEMWS system architecture diagram"""
    svg = SVGGenerator(1200, 900)
    
    # Add gradients
    svg.add_gradient("bg_grad", [("#0a1628", 0), ("#1a2744", 100)])
    svg.add_gradient("quantum_grad", [("#00d4ff", 0), ("#0080ff", 100)])
    svg.add_gradient("metal_grad", [("#5a5a6a", 0), ("#3a3a4a", 100)])
    svg.add_gradient("glow_grad", [("#00ffff", 0), ("#0088ff", 50), ("#004488", 100)])
    
    # Add filters
    svg.add_filter("glow", "glow")
    svg.add_filter("shadow", "shadow")
    
    # Background
    svg.rect(0, 0, 1200, 900, fill="url(#bg_grad)")
    
    # Title
    svg.text(600, 38, "QEMWS - QUANTUM ELECTROMAGNETIC METAMATERIAL WARFARE SYSTEM", 
             font_size=23, fill="#00d4ff", anchor="middle", weight="bold")
    svg.text(600, 65, "Non-Cryogenic Room-Temperature Diamond-NV Observer-Effect Sensor", 
             font_size=14, fill="#88aacc", anchor="middle")
    
    # ========== VEHICLE BASE ==========
    # Wheels
    wheel_y = 750
    wheel_positions = [180, 280, 450, 550, 720, 820, 940, 1040]
    for wx in wheel_positions:
        svg.circle(wx, wheel_y, 35, fill="#222", stroke="#444", stroke_width=3)
        svg.circle(wx, wheel_y, 20, fill="#333", stroke="#555", stroke_width=2)
    
    # Chassis
    svg.rect(130, 680, 960, 55, fill="url(#metal_grad)", rx=5, filter_id="shadow")
    
    # ========== QUANTUM PHOTON ARRAY (center-right) ==========
    array_x = 750
    
    # Tower base
    svg.rect(array_x - 40, 580, 80, 100, fill="#4a4a5a", stroke="#6a6a7a", stroke_width=2)
    
    # Tower
    svg.rect(array_x - 35, 380, 70, 200, fill="url(#metal_grad)", stroke="#7a7a8a", stroke_width=2)
    
    # Crystal housing
    svg.ellipse(array_x, 370, 50, 20, fill="#3a3a4a", stroke="#5a5a6a", stroke_width=2)
    svg.rect(array_x - 50, 320, 100, 50, fill="#4a4a5a", rx=5)
    
    # Quantum emission rings (GLOWING!)
    for i, (ry, rx) in enumerate([(35, 60), (25, 45), (15, 30)]):
        y_offset = 280 - i * 25
        svg.ellipse(array_x, y_offset, rx, ry/3, fill="none", 
                   stroke="#00ffff", stroke_width=3, opacity=0.8)
    
    # Central quantum core (BRIGHT GLOW)
    svg.circle(array_x, 200, 25, fill="#00ffff", filter_id="glow")
    svg.circle(array_x, 200, 15, fill="#ffffff")
    
    # Photon emission beams (radiating outward)
    for angle in range(0, 360, 30):
        rad = math.radians(angle)
        x2 = array_x + 180 * math.cos(rad)
        y2 = 200 + 180 * math.sin(rad)
        svg.line(array_x, 200, x2, y2, stroke="#00d4ff", stroke_width=1, 
                dash="5,5", opacity=0.5)
    
    # Label (positioned cleanly right of core above chassis)
    svg.text(array_x + 75, 138, "QUANTUM PHOTON", font_size=12, fill="#00ffff", anchor="middle", weight="bold")
    svg.text(array_x + 75, 153, "EMITTER ARRAY", font_size=12, fill="#00ffff", anchor="middle", weight="bold")
    
    # ========== METAMATERIAL LENS (center-left) ==========
    lens_x = 400
    lens_y = 350
    
    # Dish mount
    svg.rect(lens_x - 25, 500, 50, 180, fill="url(#metal_grad)", stroke="#6a6a7a", stroke_width=2)
    
    # Main parabolic dish
    svg.path(f"M {lens_x - 120} {lens_y + 60} Q {lens_x} {lens_y - 40} {lens_x + 120} {lens_y + 60}",
            stroke="#8899aa", stroke_width=8, fill="none")
    svg.path(f"M {lens_x - 110} {lens_y + 50} Q {lens_x} {lens_y - 30} {lens_x + 110} {lens_y + 50}",
            stroke="#6688aa", stroke_width=4, fill="none")
    
    # Metamaterial lens rings (PURPLE GLOW)
    for i in range(5):
        r = 20 + i * 15
        svg.circle(lens_x, lens_y, r, fill="none", stroke="#aa00ff", 
                  stroke_width=2, opacity=0.6)
    
    # Detector array (center)
    svg.circle(lens_x, lens_y, 15, fill="#00ff88", filter_id="glow")
    
    # Incoming photon paths (from targets)
    for angle in [-60, -30, 0, 30, 60]:
        rad = math.radians(angle - 90)
        x1 = lens_x + 200 * math.cos(rad)
        y1 = lens_y + 200 * math.sin(rad) - 100
        svg.line(x1, y1, lens_x, lens_y, stroke="#00ffaa", stroke_width=1,
                dash="3,3", opacity=0.6)
    
    # Label
    svg.text(lens_x, 262, "DIAMOND-NV WR-90", font_size=12, fill="#aa88ff", anchor="middle", weight="bold")
    svg.text(lens_x, 277, "QTNSD CAVITY", font_size=12, fill="#aa88ff", anchor="middle", weight="bold")
    
    # ========== DEFENSENET COMMAND CENTER (left) ==========
    cmd_x = 200
    cmd_y = 500
    
    # Main housing
    svg.rect(cmd_x - 80, cmd_y, 160, 80, fill="#3a4a3a", stroke="#5a6a5a", 
            stroke_width=2, rx=5, filter_id="shadow")
    
    # Antenna
    svg.line(cmd_x + 50, cmd_y, cmd_x + 50, cmd_y - 60, stroke="#5a5a6a", stroke_width=4)
    svg.circle(cmd_x + 50, cmd_y - 75, 15, fill="#5a6a7a", stroke="#7a8a9a", stroke_width=2)
    
    # Status lights
    for i, color in enumerate(["#00ff00", "#00ff00", "#00ff00", "#ffff00", "#ff8800", "#ff0000"]):
        svg.circle(cmd_x - 60 + i * 20, cmd_y + 20, 5, fill=color, filter_id="glow")
    
    # AI Processing indicator
    svg.text(cmd_x, cmd_y + 45, "DefenseNet GNN", font_size=10, fill="#88ff88", anchor="middle")
    svg.text(cmd_x, cmd_y + 58, "ACTIVE", font_size=10, fill="#00ff00", anchor="middle", weight="bold")
    
    # Label
    svg.text(cmd_x, cmd_y - 20, "DEFENSENET AI", font_size=12, fill="#88ff88", anchor="middle", weight="bold")
    svg.text(cmd_x, cmd_y - 5, "COMMAND CENTER", font_size=12, fill="#88ff88", anchor="middle", weight="bold")
    
    # ========== SHAPE PROCESSOR (right) ==========
    proc_x = 1000
    proc_y = 520
    
    # Cabinet
    svg.rect(proc_x - 50, proc_y, 100, 60, fill="#3a3a4a", stroke="#5a5a6a",
            stroke_width=2, rx=3, filter_id="shadow")
    
    # Display screen (showing shape!)
    svg.rect(proc_x - 35, proc_y + 10, 70, 40, fill="#002244", stroke="#0066aa", stroke_width=2)
    
    # Aircraft shape on screen (the KEY innovation!)
    svg.polygon([(proc_x - 15, proc_y + 35), (proc_x, proc_y + 20), (proc_x + 15, proc_y + 35),
                (proc_x + 5, proc_y + 35), (proc_x, proc_y + 40), (proc_x - 5, proc_y + 35)],
               fill="#00ffff", stroke="#00aaff", stroke_width=1)
    
    # Label
    svg.text(proc_x, proc_y - 10, "SHAPE PROCESSOR", font_size=12, fill="#00aaff", anchor="middle", weight="bold")
    svg.text(proc_x, proc_y + 75, "3D RECONSTRUCTION", font_size=10, fill="#6688aa", anchor="middle")
    
    # ========== DATA FLOW ARROWS ==========
    # Photon Array → Target (directed entanglement channel)
    svg.line(730, 190, 588, 146, stroke="#00d4ff", stroke_width=2, dash="5,3")
    svg.text(662, 160, "Photons → Target", font_size=10, fill="#00d4ff", anchor="start")
    
    # Target → Diamond-NV Receiver (observer-effect state collapse, clear of labels)
    svg.path("M 518 136 Q 405 112 400 242",
            stroke="#00ffaa", stroke_width=2, fill="none")
    svg.text(432, 108, "Observer-Effect Collapse", font_size=10, fill="#00ffaa", anchor="middle")
    
    # Lens → Processor
    svg.line(520, lens_y, proc_x - 60, proc_y + 30, stroke="#aa88ff", stroke_width=2, dash="5,3")
    svg.text(700, 420, "Shape Data", font_size=10, fill="#aa88ff", anchor="middle")
    
    # Processor → DefenseNet
    svg.line(proc_x - 50, proc_y + 50, cmd_x + 80, cmd_y + 40, stroke="#88ff88", stroke_width=2, dash="5,3")
    svg.text(600, 545, "Threat Analysis", font_size=10, fill="#88ff88", anchor="middle")
    
    # DefenseNet → Response
    svg.line(cmd_x - 80, cmd_y + 40, 50, 620, stroke="#ff8800", stroke_width=2, dash="5,3")
    svg.text(80, 580, "INTERCEPT", font_size=12, fill="#ff8800", anchor="start", weight="bold")
    svg.text(80, 595, "COMMAND", font_size=12, fill="#ff8800", anchor="start", weight="bold")
    
    # ========== AIRCRAFT TARGET (top) ==========
    target_x = 552
    target_y = 136
    
    # Aircraft silhouette
    svg.polygon([(target_x - 30, target_y + 10), (target_x, target_y - 20), 
                (target_x + 30, target_y + 10), (target_x + 10, target_y + 10),
                (target_x, target_y + 25), (target_x - 10, target_y + 10)],
               fill="#445566", stroke="#667788", stroke_width=2, opacity=0.8)
    
    # Photon interaction points (showing WHERE they hit)
    interaction_points = [
        (target_x - 20, target_y), (target_x, target_y - 10), (target_x + 20, target_y),
        (target_x - 5, target_y + 15), (target_x + 5, target_y + 15)
    ]
    for px, py in interaction_points:
        svg.circle(px, py, 3, fill="#00ffff", filter_id="glow")
    
    svg.text(target_x, target_y + 45, "TARGET: Metal Body Detected", font_size=11, 
            fill="#ff8866", anchor="middle", weight="bold")
    svg.text(target_x, target_y + 58, "State collapse via quantum perturbation", 
            font_size=9, fill="#aabbcc", anchor="middle")
    
    # ========== KEY INNOVATION BOX ==========
    svg.rect(20, 780, 350, 100, fill="#1a2840", stroke="#00d4ff", stroke_width=2, rx=5)
    svg.text(195, 805, "KEY INNOVATION", font_size=14, fill="#00d4ff", anchor="middle", weight="bold")
    svg.text(30, 830, "• Zero return required → observer-effect collapse", font_size=11, fill="#ccddee")
    svg.text(30, 848, "• Holographic QTNSD profile (300 K Diamond-NV)", font_size=11, fill="#ccddee")
    svg.text(30, 866, "• DefenseNet AI predicts enemy strategy", font_size=11, fill="#ccddee")
    
    # ========== SPECS BOX ==========
    svg.rect(830, 780, 350, 100, fill="#1a2840", stroke="#88ff88", stroke_width=2, rx=5)
    svg.text(1005, 805, "SYSTEM SPECIFICATIONS", font_size=14, fill="#88ff88", anchor="middle", weight="bold")
    svg.text(840, 830, "• Tactical Lock: 6.54 ms QTNSD (50 km X-band)", font_size=11, fill="#ccddee")
    svg.text(840, 848, "• Shape Resolution: Sub-meter accuracy", font_size=11, fill="#ccddee")
    svg.text(840, 866, "• DefenseNet Accuracy: 91-95%", font_size=11, fill="#ccddee")
    
    # Footer
    svg.text(600, 895, "© QEMWS Research | Quantum Defense Technology", 
            font_size=11, fill="#5566aa", anchor="middle")
    
    return svg.generate()


def create_comparison_diagram():
    """Create Traditional Radar vs QEMWS comparison"""
    svg = SVGGenerator(1000, 600)
    
    # Add filters
    svg.add_filter("glow", "glow")
    
    # Background
    svg.rect(0, 0, 1000, 600, fill="#0a1525")
    
    # Title
    svg.text(500, 40, "TRADITIONAL RADAR vs QEMWS", font_size=24, 
            fill="#ffffff", anchor="middle", weight="bold")
    
    # ========== LEFT SIDE: Traditional Radar ==========
    svg.rect(20, 80, 460, 480, fill="#1a1a2a", stroke="#444466", stroke_width=2, rx=10)
    svg.text(250, 115, "TRADITIONAL RADAR (S-400, etc.)", font_size=16, 
            fill="#ff8866", anchor="middle", weight="bold")
    
    # Radar station
    svg.rect(200, 400, 100, 80, fill="#4a4a5a")
    svg.circle(250, 380, 40, fill="none", stroke="#ff8844", stroke_width=3)
    
    # Radar blip on screen
    svg.rect(170, 200, 160, 120, fill="#002211", stroke="#004422", stroke_width=2)
    svg.text(250, 225, "RADAR DISPLAY", font_size=10, fill="#00aa44", anchor="middle")
    
    # Just a DOT (blip)
    svg.circle(250, 280, 5, fill="#00ff00", filter_id="glow")
    svg.text(250, 330, "Only shows: BLIP", font_size=11, fill="#ff6644", anchor="middle")
    
    # Problem description
    svg.text(250, 510, "❌ Detects POSITION only", font_size=12, fill="#ff6644", anchor="middle")
    svg.text(250, 530, "❌ Cannot identify aircraft TYPE", font_size=12, fill="#ff6644", anchor="middle")
    svg.text(250, 550, "❌ Stealth aircraft = invisible", font_size=12, fill="#ff6644", anchor="middle")
    
    # ========== RIGHT SIDE: QEMWS ==========
    svg.rect(520, 80, 460, 480, fill="#1a2a1a", stroke="#446644", stroke_width=2, rx=10)
    svg.text(750, 115, "QEMWS QUANTUM SYSTEM", font_size=16, 
            fill="#00ff88", anchor="middle", weight="bold")
    
    # QEMWS station with quantum glow
    svg.rect(700, 400, 100, 80, fill="#3a4a3a")
    svg.circle(750, 370, 30, fill="#00ffff", opacity=0.3, filter_id="glow")
    svg.circle(750, 370, 15, fill="#00ffff", filter_id="glow")
    
    # Shape display
    svg.rect(670, 200, 160, 120, fill="#001122", stroke="#0044aa", stroke_width=2)
    svg.text(750, 225, "SHAPE DISPLAY", font_size=10, fill="#00aaff", anchor="middle")
    
    # Actual aircraft SHAPE visible!
    svg.polygon([(720, 290), (750, 250), (780, 290), (760, 290), (750, 310), (740, 290)],
               fill="#00ffff", stroke="#00aaff", stroke_width=2)
    svg.text(750, 330, "Shows: ACTUAL SHAPE!", font_size=11, fill="#00ff88", anchor="middle")
    
    # Advantages
    svg.text(750, 510, "✓ Captures full 3D SHAPE", font_size=12, fill="#00ff88", anchor="middle")
    svg.text(750, 530, "✓ Identifies aircraft type from shape", font_size=12, fill="#00ff88", anchor="middle")
    svg.text(750, 550, "✓ Detects stealth (observer-effect collapse)", font_size=12, fill="#00ff88", anchor="middle")
    
    # VS divider
    svg.circle(500, 350, 30, fill="#ffffff", stroke="#000000", stroke_width=2)
    svg.text(500, 358, "VS", font_size=16, fill="#000000", anchor="middle", weight="bold")
    
    return svg.generate()


def create_dataflow_diagram():
    """Create detailed data flow diagram"""
    svg = SVGGenerator(1200, 700)
    
    svg.add_filter("glow", "glow")
    
    # Background
    svg.rect(0, 0, 1200, 700, fill="#0d1520")
    
    # Title
    svg.text(600, 40, "QEMWS DATA FLOW: Observer-Effect Collapse to Intercept Command", 
            font_size=21, fill="#00d4ff", anchor="middle", weight="bold")
    
    # Flow boxes
    boxes = [
        (100, 150, "1. PHOTON\nEMISSION", "#00aaff", "532 nm pumped\nentangled pairs"),
        (300, 150, "2. OBSERVER\nPERTURBATION", "#ffaa00", "Target triggers\nwavefunction collapse"),
        (500, 150, "3. DIAMOND-NV\nCAVITY", "#aa00ff", "300 K WR-90\nQTNSD readout"),
        (700, 150, "4. HOLOGRAPHIC\nSHAPE", "#00ffaa", "3D silhouette built\nfrom collapse data"),
        (900, 150, "5. DEFENSENET\nANALYSIS", "#ff0088", "GNN identifies\nthreat network"),
        (1100, 150, "6. INTERCEPT\nCOMMAND", "#ff4400", "Optimal response\ncommanded"),
    ]
    
    for i, (x, y, label, color, desc) in enumerate(boxes):
        # Box
        svg.rect(x - 70, y, 140, 80, fill="#1a2535", stroke=color, stroke_width=3, rx=10)
        
        # Label
        lines = label.split('\n')
        for j, line in enumerate(lines):
            svg.text(x, y + 25 + j * 18, line, font_size=12, fill=color, anchor="middle", weight="bold")
        
        # Description
        desc_lines = desc.split('\n')
        for j, line in enumerate(desc_lines):
            svg.text(x, y + 100 + j * 15, line, font_size=10, fill="#aabbcc", anchor="middle")
        
        # Arrow to next
        if i < len(boxes) - 1:
            svg.line(x + 70, y + 40, x + 130, y + 40, stroke=color, stroke_width=3)
            svg.polygon([(x + 125, y + 30), (x + 145, y + 40), (x + 125, y + 50)], fill=color)
    
    # Detailed process boxes below
    process_y = 350
    svg.rect(50, process_y, 350, 280, fill="#1a2535", stroke="#00aaff", stroke_width=2, rx=5)
    svg.text(225, process_y + 25, "OBSERVER-EFFECT PHYSICS", font_size=14, fill="#00aaff", anchor="middle", weight="bold")
    svg.text(60, process_y + 55, "• Entangled signal probes stealth airframe", font_size=11, fill="#ccddee")
    svg.text(60, process_y + 75, "• Any interaction collapses retained idler state", font_size=11, fill="#ccddee")
    svg.text(60, process_y + 95, "• Coherence drop ΔP scales with target bounds", font_size=11, fill="#ccddee")
    svg.text(60, process_y + 115, "• Immunity to RAM coatings (no return needed)", font_size=11, fill="#ccddee")
    svg.text(60, process_y + 145, "Detection mechanisms:", font_size=12, fill="#00aaff", weight="bold")
    svg.text(60, process_y + 165, "  → Purity Drop (Tr[ρ²]): Coherence loss readout", font_size=10, fill="#88aacc")
    svg.text(60, process_y + 185, "  → QTNSD Gain: Phase-sensitive NV squeezing", font_size=10, fill="#88aacc")
    svg.text(60, process_y + 205, "  → Diamond-NV Cavities: Room-temp (300 K) ops", font_size=10, fill="#88aacc")
    
    svg.rect(425, process_y, 350, 280, fill="#1a2535", stroke="#00ffaa", stroke_width=2, rx=5)
    svg.text(600, process_y + 25, "SHAPE RECONSTRUCTION", font_size=14, fill="#00ffaa", anchor="middle", weight="bold")
    svg.text(435, process_y + 55, "• Point cloud from photon interactions", font_size=11, fill="#ccddee")
    svg.text(435, process_y + 75, "• Surface reconstruction algorithm", font_size=11, fill="#ccddee")
    svg.text(435, process_y + 95, "• Temporal aggregation (multiple passes)", font_size=11, fill="#ccddee")
    svg.text(435, process_y + 115, "• Sub-meter resolution achievable", font_size=11, fill="#ccddee")
    svg.text(435, process_y + 145, "Output data:", font_size=12, fill="#00ffaa", weight="bold")
    svg.text(435, process_y + 165, "  → 3D mesh of target shape", font_size=10, fill="#88aacc")
    svg.text(435, process_y + 185, "  → Size/dimensions estimation", font_size=10, fill="#88aacc")
    svg.text(435, process_y + 205, "  → Aircraft type classification", font_size=10, fill="#88aacc")
    
    svg.rect(800, process_y, 350, 280, fill="#1a2535", stroke="#ff0088", stroke_width=2, rx=5)
    svg.text(975, process_y + 25, "DEFENSENET AI ANALYSIS", font_size=14, fill="#ff0088", anchor="middle", weight="bold")
    svg.text(810, process_y + 55, "• Graph Neural Network processing", font_size=11, fill="#ccddee")
    svg.text(810, process_y + 75, "• Multi-target coordination detection", font_size=11, fill="#ccddee")
    svg.text(810, process_y + 95, "• Command hierarchy identification", font_size=11, fill="#ccddee")
    svg.text(810, process_y + 115, "• Attack pattern prediction", font_size=11, fill="#ccddee")
    svg.text(810, process_y + 145, "Threat signatures:", font_size=12, fill="#ff0088", weight="bold")
    svg.text(810, process_y + 165, "  → Coordinated swarm (3-8 assets)", font_size=10, fill="#88aacc")
    svg.text(810, process_y + 185, "  → Decoy + real target pattern", font_size=10, fill="#88aacc")
    svg.text(810, process_y + 205, "  → Command & control structure", font_size=10, fill="#88aacc")
    svg.text(810, process_y + 230, "Accuracy: 91-95% on known threats", font_size=11, fill="#00ff00")
    svg.text(810, process_y + 250, "Zero-shot: 78-85% on novel threats", font_size=11, fill="#ffff00")
    
    # Footer
    svg.text(600, 680, "QEMWS + DefenseNet: Complete Quantum Defense Solution", 
            font_size=14, fill="#6688aa", anchor="middle")
    
    return svg.generate()


def generate_all_diagrams():
    """Generate all visualization files"""
    output_dir = os.path.join(os.path.dirname(__file__), "..", "cad_output", "visualizations")
    os.makedirs(output_dir, exist_ok=True)
    
    print("\n" + "="*60)
    print("  GENERATING QEMWS VISUALIZATIONS")
    print("="*60)
    
    # System architecture
    print("\n  [1/3] Creating system architecture diagram...")
    arch_svg = create_system_architecture_diagram()
    arch_path = os.path.join(output_dir, "QEMWS_system_architecture.svg")
    with open(arch_path, 'w', encoding='utf-8') as f:
        f.write(arch_svg)
    print(f"        Saved: {arch_path}")
    
    # Comparison diagram
    print("\n  [2/3] Creating comparison diagram...")
    comp_svg = create_comparison_diagram()
    comp_path = os.path.join(output_dir, "QEMWS_vs_traditional_radar.svg")
    with open(comp_path, 'w', encoding='utf-8') as f:
        f.write(comp_svg)
    print(f"        Saved: {comp_path}")
    
    # Data flow diagram
    print("\n  [3/3] Creating data flow diagram...")
    flow_svg = create_dataflow_diagram()
    flow_path = os.path.join(output_dir, "QEMWS_data_flow.svg")
    with open(flow_path, 'w', encoding='utf-8') as f:
        f.write(flow_svg)
    print(f"        Saved: {flow_path}")
    
    print("\n" + "="*60)
    print("  VISUALIZATION GENERATION COMPLETE!")
    print("="*60)
    print(f"\n  Files saved in: {os.path.abspath(output_dir)}")
    print("\n  These SVG files can be:")
    print("  • Opened in any web browser")
    print("  • Imported into Figma/Illustrator")
    print("  • Used in presentations")
    print("  • Converted to PNG/PDF")
    print("="*60 + "\n")


if __name__ == "__main__":
    generate_all_diagrams()
