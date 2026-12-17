"""
QEMWS CAD/CAM SPECIFICATIONS - NAVAL & SUBMARINE PLATFORMS
============================================================

Detailed engineering specifications for QEMWS integration
into naval surface ships and submarines.
"""

from fpdf import FPDF
import os
from datetime import datetime
import math

class CADDocument(FPDF):
    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=20)
        
    def header(self):
        self.set_font('Helvetica', 'B', 10)
        self.set_text_color(0, 80, 150)
        self.cell(0, 10, 'QEMWS CAD/CAM SPECIFICATIONS - NAVAL PLATFORMS', 0, 0, 'C')
        self.ln(5)
        self.set_draw_color(0, 80, 150)
        self.line(10, 15, 200, 15)
        self.ln(10)
        
    def footer(self):
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, f'Page {self.page_no()}/{{nb}}', 0, 0, 'C')

    def title_page(self, title, subtitle):
        self.set_font('Helvetica', 'B', 24)
        self.set_text_color(0, 60, 120)
        self.ln(50)
        self.multi_cell(0, 12, title, align='C')
        self.ln(10)
        self.set_font('Helvetica', '', 14)
        self.set_text_color(80, 80, 80)
        self.multi_cell(0, 8, subtitle, align='C')
        
    def section(self, title):
        self.set_font('Helvetica', 'B', 14)
        self.set_text_color(0, 80, 150)
        self.cell(0, 10, title, 0, 1)
        self.set_draw_color(0, 80, 150)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(5)
        
    def subsection(self, title):
        self.set_font('Helvetica', 'B', 11)
        self.set_text_color(50, 50, 50)
        self.cell(0, 8, title, 0, 1)
        self.ln(2)
        
    def body(self, text):
        self.set_font('Helvetica', '', 10)
        self.set_text_color(0, 0, 0)
        self.multi_cell(0, 5, text)
        self.ln(3)
        
    def dimension(self, name, value, tolerance=""):
        self.set_font('Courier', '', 9)
        self.set_text_color(0, 0, 0)
        tol_str = f" (+/- {tolerance})" if tolerance else ""
        self.cell(0, 5, f"  {name}: {value}{tol_str}", 0, 1)
        
    def draw_ship_profile(self):
        """Draw simplified ship side profile with QEMWS locations"""
        self.set_draw_color(0, 0, 0)
        self.set_fill_color(200, 200, 200)
        
        # Ship hull outline
        x_start = 30
        y_base = self.get_y() + 60
        
        # Hull bottom curve
        self.set_line_width(0.5)
        
        # Simplified hull shape
        hull_points = [
            (x_start, y_base),
            (x_start + 20, y_base + 15),
            (x_start + 150, y_base + 15),
            (x_start + 170, y_base),
            (x_start + 170, y_base - 20),
            (x_start + 160, y_base - 25),
            (x_start + 140, y_base - 30),
            (x_start + 100, y_base - 35),
            (x_start + 60, y_base - 35),
            (x_start + 30, y_base - 30),
            (x_start + 10, y_base - 20),
            (x_start, y_base),
        ]
        
        # Draw hull
        for i in range(len(hull_points) - 1):
            self.line(hull_points[i][0], hull_points[i][1],
                     hull_points[i+1][0], hull_points[i+1][1])
        
        # Superstructure
        self.rect(x_start + 50, y_base - 55, 60, 20, 'D')
        
        # Bridge
        self.rect(x_start + 60, y_base - 70, 30, 15, 'D')
        
        # Mast with QEMWS
        self.set_fill_color(255, 200, 0)
        mast_x = x_start + 75
        self.line(mast_x, y_base - 70, mast_x, y_base - 100)
        self.rect(mast_x - 8, y_base - 105, 16, 10, 'DF')  # QEMWS array
        
        # Label
        self.set_font('Helvetica', 'B', 8)
        self.set_text_color(255, 150, 0)
        self.text(mast_x - 15, y_base - 108, "QEMWS")
        
        # Dimensions
        self.set_font('Helvetica', '', 7)
        self.set_text_color(100, 100, 100)
        
        # Length dimension
        self.line(x_start, y_base + 25, x_start + 170, y_base + 25)
        self.line(x_start, y_base + 22, x_start, y_base + 28)
        self.line(x_start + 170, y_base + 22, x_start + 170, y_base + 28)
        self.text(x_start + 70, y_base + 30, "163m (Kolkata-class)")
        
        self.ln(100)

    def draw_submarine_profile(self):
        """Draw submarine profile with QEMWS mast"""
        self.set_draw_color(0, 0, 0)
        
        x_start = 30
        y_base = self.get_y() + 50
        
        # Hull ellipse (simplified as lines)
        # Draw elongated oval shape
        self.set_line_width(0.5)
        
        # Top curve
        for i in range(20):
            x1 = x_start + i * 7
            x2 = x_start + (i+1) * 7
            y1 = y_base - 15 * math.sin(math.pi * i / 20)
            y2 = y_base - 15 * math.sin(math.pi * (i+1) / 20)
            self.line(x1, y1, x2, y2)
        
        # Bottom curve
        for i in range(20):
            x1 = x_start + i * 7
            x2 = x_start + (i+1) * 7
            y1 = y_base + 15 * math.sin(math.pi * i / 20)
            y2 = y_base + 15 * math.sin(math.pi * (i+1) / 20)
            self.line(x1, y1, x2, y2)
        
        # Conning tower (sail)
        sail_x = x_start + 55
        self.rect(sail_x, y_base - 35, 25, 20, 'D')
        
        # Periscope mast with QEMWS
        self.set_fill_color(255, 200, 0)
        mast_x = sail_x + 12
        self.line(mast_x, y_base - 35, mast_x, y_base - 55)
        self.rect(mast_x - 5, y_base - 60, 10, 8, 'DF')
        
        # Label
        self.set_font('Helvetica', 'B', 8)
        self.set_text_color(255, 150, 0)
        self.text(mast_x - 12, y_base - 63, "QEMWS")
        
        # Propeller
        self.line(x_start + 145, y_base - 5, x_start + 155, y_base - 10)
        self.line(x_start + 145, y_base + 5, x_start + 155, y_base + 10)
        self.line(x_start + 145, y_base, x_start + 155, y_base)
        
        # Length dimension
        self.set_font('Helvetica', '', 7)
        self.set_text_color(100, 100, 100)
        self.line(x_start, y_base + 30, x_start + 145, y_base + 30)
        self.line(x_start, y_base + 27, x_start, y_base + 33)
        self.line(x_start + 145, y_base + 27, x_start + 145, y_base + 33)
        self.text(x_start + 50, y_base + 35, "67.5m (Kalvari-class)")
        
        self.ln(80)

    def draw_aircraft_profile(self):
        """Draw aircraft profile with QEMWS pod"""
        x_start = 50
        y_base = self.get_y() + 40
        
        self.set_draw_color(0, 0, 0)
        self.set_line_width(0.5)
        
        # Fuselage
        self.line(x_start, y_base, x_start + 100, y_base)
        self.line(x_start, y_base - 8, x_start + 100, y_base - 8)
        self.line(x_start, y_base, x_start, y_base - 8)
        self.line(x_start + 100, y_base, x_start + 115, y_base - 4)
        self.line(x_start + 100, y_base - 8, x_start + 115, y_base - 4)
        
        # Wings
        self.line(x_start + 30, y_base - 4, x_start + 10, y_base + 25)
        self.line(x_start + 60, y_base - 4, x_start + 10, y_base + 25)
        self.line(x_start + 30, y_base - 4, x_start + 10, y_base - 33)
        self.line(x_start + 60, y_base - 4, x_start + 10, y_base - 33)
        
        # Tail
        self.line(x_start + 85, y_base - 8, x_start + 80, y_base - 25)
        self.line(x_start + 100, y_base - 8, x_start + 80, y_base - 25)
        
        # QEMWS Pod (centerline)
        self.set_fill_color(255, 200, 0)
        pod_x = x_start + 45
        self.rect(pod_x - 3, y_base + 3, 25, 6, 'DF')
        
        # Label
        self.set_font('Helvetica', 'B', 8)
        self.set_text_color(255, 150, 0)
        self.text(pod_x, y_base + 15, "QEMWS Pod")
        
        self.ln(70)


def create_naval_cad_pdf():
    pdf = CADDocument()
    pdf.alias_nb_pages()
    
    # ==================== COVER ====================
    pdf.add_page()
    pdf.title_page(
        "QEMWS CAD/CAM SPECIFICATIONS",
        "Naval Surface Ships, Submarines, and Aircraft\nEngineering Drawing Package\nRevision 1.0"
    )
    
    pdf.ln(40)
    pdf.set_font('Helvetica', '', 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 6, f"Document Date: {datetime.now().strftime('%B %d, %Y')}", 0, 1, 'C')
    pdf.cell(0, 6, "Classification: ENGINEERING REFERENCE", 0, 1, 'C')
    
    # ==================== SHIP INTEGRATION ====================
    pdf.add_page()
    pdf.section("1. NAVAL SURFACE SHIP INTEGRATION")
    pdf.body("Reference Platform: INS Chennai (Kolkata-class Destroyer)")
    
    pdf.subsection("1.1 Ship Profile with QEMWS Location")
    pdf.draw_ship_profile()
    
    pdf.subsection("1.2 QEMWS-NAVAL-001 Assembly Specifications")
    
    pdf.body("PRIMARY ANTENNA ARRAY:")
    pdf.dimension("Array Type", "4-panel fixed array (90° each)")
    pdf.dimension("Panel Dimensions", "500mm x 500mm each", "2mm")
    pdf.dimension("Combined Aperture", "1.0 m²")
    pdf.dimension("Panel Material", "Metamaterial composite")
    pdf.dimension("Frame Material", "Marine-grade aluminum 6061-T6")
    pdf.dimension("Surface Treatment", "Anodized + hydrophobic coating")
    
    pdf.ln(3)
    pdf.body("PEDESTAL MOUNT:")
    pdf.dimension("Base Plate", "600mm x 600mm x 20mm")
    pdf.dimension("Material", "ASTM A36 steel, hot-dip galvanized")
    pdf.dimension("Bolt Pattern", "8x M20, 500mm bolt circle")
    pdf.dimension("Pedestal Height", "800mm", "5mm")
    pdf.dimension("Pedestal OD", "400mm")
    pdf.dimension("Wall Thickness", "12mm")
    pdf.dimension("Weight", "450 kg")
    
    pdf.ln(3)
    pdf.body("GIMBAL STABILIZATION:")
    pdf.dimension("Type", "2-axis (pitch + roll)")
    pdf.dimension("Range", "+/- 30° each axis")
    pdf.dimension("Accuracy", "0.01°")
    pdf.dimension("Slew Rate", "60°/second")
    pdf.dimension("Gimbal Ring OD", "480mm")
    pdf.dimension("Bearing Type", "Sealed angular contact, duplex")
    
    pdf.add_page()
    pdf.subsection("1.3 Electronics Enclosure")
    
    pdf.body("PROCESSING UNIT:")
    pdf.dimension("Form Factor", "19-inch rack, 6U height")
    pdf.dimension("Depth", "600mm")
    pdf.dimension("Weight", "85 kg")
    pdf.dimension("Power Input", "480V 3-phase, 50/60Hz")
    pdf.dimension("Power Consumption", "700 W quantum core (15 kW shipboard rack incl. aux chiller/C2)")
    pdf.dimension("Cooling", "Forced air + liquid assist")
    pdf.dimension("Operating Temp", "-10°C to +55°C")
    pdf.dimension("Storage Temp", "-40°C to +70°C")
    pdf.dimension("Humidity", "0-95% non-condensing")
    pdf.dimension("Shock", "MIL-STD-810G, 40g")
    pdf.dimension("Vibration", "MIL-STD-810G, 10-500Hz")
    
    pdf.ln(3)
    pdf.body("POWER SUPPLY UNIT:")
    pdf.dimension("Input", "480V 3-phase, 150A")
    pdf.dimension("Output 1", "48V DC, 200A (main)")
    pdf.dimension("Output 2", "-48V DC, 50A (laser)")
    pdf.dimension("Output 3", "24V DC, 30A (controls)")
    pdf.dimension("Efficiency", ">92%")
    pdf.dimension("Form Factor", "19-inch, 4U")
    
    pdf.ln(3)
    pdf.body("COOLING SYSTEM:")
    pdf.dimension("Type", "Seawater heat exchanger")
    pdf.dimension("Capacity", "50 kW thermal")
    pdf.dimension("Flow Rate", "100 L/min seawater")
    pdf.dimension("Glycol Loop", "40 L/min, -20°C to +60°C")
    pdf.dimension("Heat Exchanger", "Titanium plate type")
    
    pdf.subsection("1.4 Cable Specifications")
    
    pdf.body("POWER CABLES:")
    pdf.dimension("Main Power", "4x 70mm² XLPE, armored")
    pdf.dimension("Control Power", "4x 10mm² XLPE")
    pdf.dimension("Routing", "Through cable tray, min bend radius 10x OD")
    
    pdf.body("SIGNAL CABLES:")
    pdf.dimension("Data Bus", "Fiber optic, OM4, 12-fiber bundle")
    pdf.dimension("Control", "Shielded twisted pair, CAT7")
    pdf.dimension("Sync", "Coaxial, RG-214")
    
    # ==================== SUBMARINE INTEGRATION ====================
    pdf.add_page()
    pdf.section("2. SUBMARINE INTEGRATION")
    pdf.body("Reference Platform: INS Kalvari (Scorpene-class)")
    
    pdf.subsection("2.1 Submarine Profile with QEMWS Location")
    pdf.draw_submarine_profile()
    
    pdf.subsection("2.2 QEMWS-SUB-001 Mast-Integrated System")
    
    pdf.body("PERISCOPE MAST INTEGRATION:")
    pdf.dimension("Mast Type", "Non-hull-penetrating (NHP)")
    pdf.dimension("Mast OD", "400mm")
    pdf.dimension("QEMWS Section Length", "350mm")
    pdf.dimension("Total Mast Addition", "300mm height")
    pdf.dimension("Weight in Mast", "150 kg")
    pdf.dimension("Operating Depth", "Periscope depth (10-15m)")
    
    pdf.ln(3)
    pdf.body("OPTICAL WINDOW:")
    pdf.dimension("Material", "Sapphire (Al2O3)")
    pdf.dimension("Dimensions", "200mm x 200mm x 10mm")
    pdf.dimension("Surface", "Anti-reflection coated, hydrophobic")
    pdf.dimension("Transmission", ">95% at 450-1600nm")
    pdf.dimension("Pressure Rating", "20 bar (200m depth)")
    pdf.dimension("Scratch Resistance", "Mohs hardness 9")
    
    pdf.ln(3)
    pdf.body("INTERNAL OPTICS:")
    pdf.dimension("Aperture", "180mm clear")
    pdf.dimension("Focal Length", "500mm")
    pdf.dimension("Field of View", "20° x 20°")
    pdf.dimension("Detector", "InGaAs FPA, 640x512")
    pdf.dimension("Wavelength Range", "450-1700nm")
    pdf.dimension("Frame Rate", "60 Hz standard, 1000 Hz burst")
    
    pdf.add_page()
    pdf.subsection("2.3 Pressure Housing")
    
    pdf.body("MAIN HOUSING:")
    pdf.dimension("Material", "Titanium Grade 5 (Ti-6Al-4V)")
    pdf.dimension("OD", "380mm")
    pdf.dimension("ID", "340mm")
    pdf.dimension("Wall Thickness", "20mm")
    pdf.dimension("Length", "300mm")
    pdf.dimension("Pressure Rating", "60 bar (600m depth equivalent)")
    pdf.dimension("Safety Factor", "3.0x")
    pdf.dimension("End Caps", "Titanium, O-ring sealed")
    pdf.dimension("O-ring", "Viton, dual seal")
    
    pdf.ln(3)
    pdf.body("ELECTRICAL PENETRATORS:")
    pdf.dimension("Power", "2x 30-pin, rated 60 bar")
    pdf.dimension("Signal", "4x fiber optic, rated 60 bar")
    pdf.dimension("Connector Type", "Subconn circular")
    pdf.dimension("Mating Cycles", ">500")
    
    pdf.subsection("2.4 Stealth Considerations")
    
    pdf.body(
        "The QEMWS submarine installation must NOT compromise acoustic or "
        "electromagnetic signature:"
    )
    
    pdf.dimension("Acoustic Signature", "< 0.1 dB increase")
    pdf.dimension("Flow Noise", "Streamlined fairing")
    pdf.dimension("Radar Signature", "RAM coating applied")
    pdf.dimension("Thermal Signature", "No hull heating")
    pdf.dimension("Emission Control", "Passive mode default")
    pdf.dimension("Active Pulse", "< 100ms, random interval")
    
    # ==================== AIRCRAFT INTEGRATION ====================
    pdf.add_page()
    pdf.section("3. AIRCRAFT INTEGRATION")
    pdf.body("Reference Platform: Su-30MKI (IAF)")
    
    pdf.subsection("3.1 Aircraft Profile with QEMWS Pod")
    pdf.draw_aircraft_profile()
    
    pdf.subsection("3.2 QEMWS-POD-1800 Diamond-Hull Targeting Pod")
    
    pdf.body("EXTERNAL DIMENSIONS:")
    pdf.dimension("Overall Length", "1800mm (1830mm w/ purge/tip)", "5mm")
    pdf.dimension("Body Diameter", "360mm (internal bore R<=174.5mm)")
    pdf.dimension("Nose Section", "CVD Diamond tangent-ogive radome")
    pdf.dimension("Tail Section", "Boat-tail w/ non-cryo purge & bus")
    pdf.dimension("Weight", "72 kg", "2kg")
    pdf.dimension("CG Location", "880mm from nose")
    pdf.dimension("Mounting", "Center-line station, MIL-STD-8591")
    
    pdf.ln(3)
    pdf.body("AERODYNAMIC:")
    pdf.dimension("Drag Coefficient", "Cd = 0.018")
    pdf.dimension("Max Speed", "Mach 1.8")
    pdf.dimension("Max G-load", "+9/-3 g")
    pdf.dimension("Altitude", "Sea level to 60,000 ft")
    
    pdf.ln(3)
    pdf.body("QUANTUM & OPTICAL SYSTEM:")
    pdf.dimension("Aperture", "16x16 varactor metasurface")
    pdf.dimension("Window Material", "CVD Diamond Radome + NV WR-90")
    pdf.dimension("Pump Source", "532nm Diode-Pumped Solid State")
    pdf.dimension("Gimbal Range", "+/- 60 deg azimuth, +30/-60 deg elevation")
    pdf.dimension("LOS Stability", "< 10 urad RMS")
    pdf.dimension("Field of View", "2 deg narrow, 15 deg wide")
    
    pdf.add_page()
    pdf.subsection("3.3 Power & Cooling")
    
    pdf.body("ELECTRICAL:")
    pdf.dimension("Input Power", "28V / 270V DC from aircraft bus")
    pdf.dimension("Power Consumption", "700 W nominal (non-cryo 300 K)")
    pdf.dimension("Power Connector", "MIL-DTL-38999, Series III")
    
    pdf.body("THERMAL MANAGEMENT:")
    pdf.dimension("Primary Cooling", "Ram air / Diamond-Hull louvers (300 K)")
    pdf.dimension("Secondary Cooling", "Heat pipes & finned QTNSD heatsink")
    pdf.dimension("Purge Port", "Non-cryogenic N2/dry-air check valve")
    pdf.dimension("Exhaust", "Flush aft louvers")
    pdf.dimension("Ground Cooling", "GSE quick-disconnect purge port")
    
    pdf.subsection("3.4 Interface Control")
    
    pdf.body("DATA INTERFACES:")
    pdf.dimension("Primary", "Photonic Fire-Control Bus (4.50 ms lock)")
    pdf.dimension("Legacy Bridge", "Optional MIL-STD-1553B adapter")
    pdf.dimension("Ethernet", "10 Gbps optical / MIL-STD-1901")
    pdf.dimension("Fiber", "ARINC 629 compatible")
    
    pdf.body("DISCRETE SIGNALS:")
    pdf.dimension("Power On/Off", "28V discrete")
    pdf.dimension("Mode Select", "4-bit encoded")
    pdf.dimension("Weight on Wheels", "Input")
    pdf.dimension("Master Arm", "Input")
    pdf.dimension("Trigger", "Dual redundant")
    
    # ==================== BILL OF MATERIALS ====================
    pdf.add_page()
    pdf.section("4. SUMMARY BILL OF MATERIALS")
    
    pdf.subsection("4.1 QEMWS-NAVAL-001 (Ship)")
    
    headers = ['Item', 'Description', 'Qty', 'Material']
    data = [
        ('NAV-001', 'Antenna Panel Assembly', '4', 'Metamaterial/Al'),
        ('NAV-002', 'Pedestal Mount', '1', 'Steel A36'),
        ('NAV-003', 'Gimbal Assembly', '1', 'Al 7075-T6'),
        ('NAV-004', 'Processing Unit', '1', 'Electronics'),
        ('NAV-005', 'Power Supply', '1', 'Electronics'),
        ('NAV-006', 'Cooling System', '1', 'Titanium/Steel'),
        ('NAV-007', 'Cable Assembly', '1', 'XLPE/Fiber'),
        ('NAV-008', 'Radome', '1', 'Composite'),
    ]
    
    pdf.set_font('Helvetica', 'B', 9)
    pdf.set_fill_color(0, 80, 150)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(30, 7, headers[0], 1, 0, 'C', True)
    pdf.cell(70, 7, headers[1], 1, 0, 'C', True)
    pdf.cell(20, 7, headers[2], 1, 0, 'C', True)
    pdf.cell(50, 7, headers[3], 1, 1, 'C', True)
    
    pdf.set_font('Helvetica', '', 9)
    pdf.set_text_color(0, 0, 0)
    for i, row in enumerate(data):
        fill = i % 2 == 0
        if fill:
            pdf.set_fill_color(245, 245, 245)
        else:
            pdf.set_fill_color(255, 255, 255)
        pdf.cell(30, 6, row[0], 1, 0, 'C', fill)
        pdf.cell(70, 6, row[1], 1, 0, 'L', fill)
        pdf.cell(20, 6, row[2], 1, 0, 'C', fill)
        pdf.cell(50, 6, row[3], 1, 1, 'L', fill)
    
    pdf.ln(10)
    pdf.subsection("4.2 QEMWS-SUB-001 (Submarine)")
    
    data = [
        ('SUB-001', 'Mast Section Assembly', '1', 'Titanium Gr5'),
        ('SUB-002', 'Sapphire Window', '1', 'Al2O3'),
        ('SUB-003', 'Pressure Housing', '1', 'Titanium Gr5'),
        ('SUB-004', 'Optical Assembly', '1', 'Glass/InGaAs'),
        ('SUB-005', 'Electronics Module', '1', 'Various'),
        ('SUB-006', 'Penetrator Set', '1', 'Titanium/PEEK'),
        ('SUB-007', 'O-ring Kit', '1', 'Viton'),
        ('SUB-008', 'Fairing', '1', 'Composite'),
    ]
    
    pdf.set_font('Helvetica', 'B', 9)
    pdf.set_fill_color(0, 80, 150)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(30, 7, headers[0], 1, 0, 'C', True)
    pdf.cell(70, 7, headers[1], 1, 0, 'C', True)
    pdf.cell(20, 7, headers[2], 1, 0, 'C', True)
    pdf.cell(50, 7, headers[3], 1, 1, 'C', True)
    
    pdf.set_font('Helvetica', '', 9)
    pdf.set_text_color(0, 0, 0)
    for i, row in enumerate(data):
        fill = i % 2 == 0
        if fill:
            pdf.set_fill_color(245, 245, 245)
        else:
            pdf.set_fill_color(255, 255, 255)
        pdf.cell(30, 6, row[0], 1, 0, 'C', fill)
        pdf.cell(70, 6, row[1], 1, 0, 'L', fill)
        pdf.cell(20, 6, row[2], 1, 0, 'C', fill)
        pdf.cell(50, 6, row[3], 1, 1, 'L', fill)
    
    # Save inside gitignored output/reports
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'output', 'reports')
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, 'QEMWS_CAD_Naval_Specifications.pdf')
    pdf.output(output_path)
    
    return output_path


if __name__ == "__main__":
    print()
    print("=" * 60)
    print("  QEMWS CAD/CAM SPECIFICATIONS GENERATOR")
    print("=" * 60)
    print()
    
    try:
        path = create_naval_cad_pdf()
        print(f"  SUCCESS! PDF generated at:")
        print(f"  {path}")
        print()
    except Exception as e:
        print(f"  ERROR: {e}")
        import traceback
        traceback.print_exc()
