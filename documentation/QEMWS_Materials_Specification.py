"""
QEMWS COMPLETE MATERIALS & ELEMENT SPECIFICATION
=================================================

Atomic-level breakdown of all materials used in QEMWS
with quantum physics explanations.
"""

from fpdf import FPDF
import os
from datetime import datetime

class MaterialsDocument(FPDF):
    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=20)
        
    def header(self):
        self.set_font('Helvetica', 'B', 10)
        self.set_text_color(0, 100, 50)
        self.cell(0, 10, 'QEMWS MATERIALS & ELEMENT SPECIFICATION', 0, 0, 'C')
        self.ln(5)
        self.set_draw_color(0, 100, 50)
        self.line(10, 15, 200, 15)
        self.ln(10)
        
    def footer(self):
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, f'Page {self.page_no()}/{{nb}}', 0, 0, 'C')

    def title_page(self, title, subtitle):
        self.set_font('Helvetica', 'B', 24)
        self.set_text_color(0, 80, 50)
        self.ln(50)
        self.multi_cell(0, 12, title, align='C')
        self.ln(10)
        self.set_font('Helvetica', '', 14)
        self.set_text_color(80, 80, 80)
        self.multi_cell(0, 8, subtitle, align='C')
        
    def section(self, title):
        self.set_font('Helvetica', 'B', 14)
        self.set_text_color(0, 100, 50)
        self.cell(0, 10, title, 0, 1)
        self.set_draw_color(0, 100, 50)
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

    def element_box(self, symbol, name, atomic_num, mass, properties, role):
        """Draw a periodic table style element box"""
        x = self.get_x()
        y = self.get_y()
        
        # Box outline
        self.set_draw_color(0, 80, 50)
        self.set_fill_color(240, 255, 240)
        self.rect(x, y, 35, 45, 'DF')
        
        # Atomic number
        self.set_font('Helvetica', '', 8)
        self.set_text_color(100, 100, 100)
        self.text(x + 2, y + 6, str(atomic_num))
        
        # Symbol
        self.set_font('Helvetica', 'B', 20)
        self.set_text_color(0, 80, 50)
        self.text(x + 10, y + 22, symbol)
        
        # Name
        self.set_font('Helvetica', '', 7)
        self.set_text_color(0, 0, 0)
        self.text(x + 2, y + 30, name)
        
        # Mass
        self.set_font('Helvetica', '', 6)
        self.text(x + 2, y + 36, f"{mass} u")
        
        # Properties text to the right
        self.set_xy(x + 40, y)
        self.set_font('Helvetica', '', 9)
        self.set_text_color(0, 0, 0)
        self.multi_cell(140, 4.5, f"Properties: {properties}\n\nRole in QEMWS: {role}")
        
        self.set_y(y + 50)
        

def create_materials_pdf():
    pdf = MaterialsDocument()
    pdf.alias_nb_pages()
    
    # ==================== COVER ====================
    pdf.add_page()
    pdf.title_page(
        "QEMWS MATERIALS SPECIFICATION",
        "Complete Element-Level Analysis\nAtomic Properties & Quantum Behavior\nRevision 1.0"
    )
    
    pdf.ln(40)
    pdf.set_font('Helvetica', '', 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 6, f"Document Date: {datetime.now().strftime('%B %d, %Y')}", 0, 1, 'C')
    pdf.cell(0, 6, "Classification: MATERIALS ENGINEERING", 0, 1, 'C')
    
    # ==================== METAMATERIAL ELEMENTS ====================
    pdf.add_page()
    pdf.section("1. METAMATERIAL & DIAMOND HULL ELEMENTS")
    
    pdf.body(
        "The QEMWS Diamond-Hull metasurface and auxiliary photonic stack manipulate "
        "electromagnetic waves at sub-wavelength scales using precisely engineered structures. "
        "The following elements support room-temperature Diamond-NV entanglement and beam steering."
    )
    
    pdf.subsection("1.1 Gold (Au) - Primary Plasmonic Element")
    pdf.element_box(
        "Au", "Gold", 79, 196.97,
        "Plasmon resonance at 520nm (visible). Low resistivity (2.44 x 10^-8 ohm-m). "
        "Excellent oxidation resistance. Face-centered cubic crystal structure.",
        "Forms nanorods (10nm x 40nm) that support localized surface plasmon resonance (LSPR). "
        "When photons interact with gold nanostructures, conduction electrons oscillate "
        "collectively, creating an enhanced local electromagnetic field. This enables "
        "sub-wavelength focusing and negative effective permittivity at design wavelengths."
    )
    
    pdf.subsection("1.2 Silver (Ag) - High-Q Plasmonic Element")
    pdf.element_box(
        "Ag", "Silver", 47, 107.87,
        "Highest electrical conductivity of all elements (6.3 x 10^7 S/m). "
        "Plasmon resonance at 400nm. Sharp LSPR peaks (high Q-factor).",
        "Used for UV-enhanced detection layers. Silver's lower optical losses compared "
        "to gold at shorter wavelengths enable detection of high-energy photons. "
        "Nanosphere arrays (20nm diameter) with 40nm spacing create metamaterial "
        "with effective permeability mu_eff < 0 at target wavelengths."
    )
    
    pdf.subsection("1.3 Silicon (Si) - Dielectric Substrate")
    pdf.element_box(
        "Si", "Silicon", 14, 28.09,
        "Bandgap: 1.12 eV (indirect). Refractive index: 3.5 at 1550nm. "
        "Transparent in NIR (1100-2500nm). Diamond cubic structure.",
        "Forms the structural substrate of the metamaterial. Silicon nanopillars "
        "act as dielectric resonators, supporting Mie resonances that provide "
        "magnetic dipole response. Combined with metallic elements, enables "
        "simultaneous negative permittivity AND permeability (double-negative metamaterial)."
    )
    
    pdf.add_page()
    pdf.subsection("1.4 Titanium (Ti) - Adhesion Layer")
    pdf.element_box(
        "Ti", "Titanium", 22, 47.87,
        "Excellent adhesion to glass/silicon. Forms stable oxide (TiO2). "
        "High strength-to-weight ratio. Biocompatible.",
        "Ultra-thin (2-5nm) adhesion layer between Au/Ag nanostructures and Si substrate. "
        "Without Ti, gold and silver would delaminate under thermal cycling. "
        "Also contributes to mechanical durability of the Diamond-Hull metasurface stack."
    )
    
    pdf.subsection("1.5 Carbon (C) - Diamond Hull Substrate")
    pdf.element_box(
        "C", "Carbon", 6, 12.011,
        "CVD Synthetic Diamond. Hardness: 10 Mohs. Highest thermal conductivity. "
        "Optically transparent from UV to microwave.",
        "Forms the entire stealth conformal radome (Diamond Hull). Acts as the rigid "
        "housing for the nitrogen-vacancy (NV) centers, enabling room-temperature "
        "entanglement generation and instantaneous Quantum Tensor Network State Discrimination."
    )
    
    pdf.subsection("1.6 Nitrogen (N) - Quantum Defect Center")
    pdf.element_box(
        "N", "Nitrogen", 7, 14.007,
        "Group V element. Stable in diamond lattice as substitutional defect.",
        "Creates Nitrogen-Vacancy (NV) centers within the diamond hull. When optically "
        "pumped, provides the quantum spin states necessary to generate Two-Mode Squeezed "
        "Vacuum (TMSV) photons for observer-effect holography."
    )
    
    # ==================== DETECTOR ELEMENTS ====================
    pdf.section("2. PHOTODETECTOR SEMICONDUCTOR ELEMENTS")
    
    pdf.body(
        "The QEMWS uses compound semiconductor photodetectors based on III-V and "
        "II-VI materials. These detect photons across the spectrum from UV to LWIR."
    )
    
    pdf.subsection("2.1 Indium (In) - Narrow Bandgap Former")
    pdf.element_box(
        "In", "Indium", 49, 114.82,
        "Low melting point (156.6C). Forms In2O3 (transparent conductor). "
        "Group III element. Tetragonal crystal structure.",
        "Combined with Ga and As to form InGaAs detector material. Adjusting "
        "In:Ga ratio tunes the bandgap: In0.53Ga0.47As has 0.74 eV bandgap, "
        "detecting 1.0-1.7 um wavelengths. Higher In content extends sensitivity "
        "to 2.6 um (extended InGaAs)."
    )
    
    pdf.subsection("2.2 Gallium (Ga) - Bandgap Modifier")
    pdf.element_box(
        "Ga", "Gallium", 31, 69.72,
        "Low melting point (29.8C - melts in hand!). Group III element. "
        "Forms multiple compounds with Group V elements.",
        "The Ga content in InGaAs controls lattice matching to InP substrate. "
        "In0.53Ga0.47As is lattice-matched to InP, critical for low-defect epitaxial growth. "
        "Defects create dark current noise - proper stoichiometry is essential."
    )
    
    pdf.subsection("2.3 Arsenic (As) - III-V Compound Former")
    pdf.element_box(
        "As", "Arsenic", 33, 74.92,
        "Group V element. Toxic in elemental form but stable in III-V compounds. "
        "Rhombohedral crystal structure. Sublimes at 615C.",
        "Provides the Group V component in InGaAs detector. The In-As and Ga-As "
        "bonds form the zinc-blende crystal structure with direct bandgap, "
        "enabling efficient photon absorption and electron-hole generation."
    )
    
    pdf.add_page()
    pdf.subsection("2.4 Phosphorus (P) - Substrate Component")
    pdf.element_box(
        "P", "Phosphorus", 15, 30.97,
        "Group V element. Bandgap of InP: 1.35 eV (direct). "
        "Transparent to wavelengths > 920nm.",
        "InP (Indium Phosphide) forms the transparent substrate for back-illuminated "
        "InGaAs detectors. Photons pass through InP and are absorbed in InGaAs layer. "
        "InP's larger bandgap prevents unwanted absorption in the substrate."
    )
    
    pdf.subsection("2.5 Mercury (Hg) - LWIR Detection")
    pdf.element_box(
        "Hg", "Mercury", 80, 200.59,
        "Liquid at room temperature. Group IIB element. Forms HgTe with "
        "inverted band structure (semi-metal).",
        "In HgCdTe (MCT) detectors, Hg content determines cutoff wavelength. "
        "Hg0.8Cd0.2Te detects 8-12 um (thermal IR). The small/negative bandgap "
        "of HgTe combined with positive bandgap of CdTe creates tunable detector. "
        "NON-RADIOACTIVE but toxic - requires careful handling during manufacture."
    )
    
    pdf.subsection("2.6 Cadmium (Cd) - Bandgap Tuning")
    pdf.element_box(
        "Cd", "Cadmium", 48, 112.41,
        "Group IIB element. CdTe bandgap: 1.5 eV. Used in X-ray/gamma detectors.",
        "Adjusting Cd:Hg ratio in MCT tunes detection wavelength. More Cd = "
        "shorter wavelength cutoff. Cd also stabilizes the crystal structure "
        "and reduces defect density."
    )
    
    pdf.subsection("2.7 Tellurium (Te) - II-VI Anion")
    pdf.element_box(
        "Te", "Tellurium", 52, 127.60,
        "Group VI element. Semiconductor (bandgap 0.35 eV). "
        "Trigonal crystal structure.",
        "Provides the Group VI anion in HgCdTe. The Hg-Te and Cd-Te bonds form "
        "the zinc-blende structure. Te content is stoichiometric (50 at%) while "
        "Hg:Cd ratio varies to tune the bandgap."
    )
    
    # ==================== LASER ELEMENTS ====================
    pdf.add_page()
    pdf.section("3. LASER SOURCE ELEMENTS (NON-RADIOACTIVE)")
    
    pdf.body(
        "ALL QEMWS laser sources are based on semiconductor or solid-state materials. "
        "NONE contain radioactive isotopes. This section proves the non-radioactive "
        "nature of each element used."
    )
    
    pdf.subsection("3.1 532 nm Diode & Diamond-NV Optics (Non-Radioactive)")
    
    pdf.body("INDIUM (In-49):")
    pdf.body(
        "Natural indium has two stable isotopes: In-113 (4.3%) and In-115 (95.7%). "
        "In-115 has an extremely long half-life (4.41 x 10^14 years) - for practical "
        "purposes, it is STABLE. The decay rate is so low that indium is classified "
        "as a non-radioactive material in all industrial and regulatory contexts."
    )
    
    pdf.body("GALLIUM (Ga-31):")
    pdf.body(
        "Natural gallium consists of Ga-69 (60.1%) and Ga-71 (39.9%), both completely "
        "STABLE with no radioactive decay. Gallium poses zero radiation hazard."
    )
    
    pdf.body("ARSENIC (As-33):")
    pdf.body(
        "Natural arsenic is 100% As-75, which is completely STABLE. While arsenic "
        "is chemically toxic, it is NOT radioactive."
    )
    
    pdf.body("PHOSPHORUS (P-15):")
    pdf.body(
        "Natural phosphorus is 100% P-31, completely STABLE. P-32 and P-33 are "
        "radioactive but are NOT present in natural phosphorus or semiconductor-grade materials."
    )
    
    pdf.subsection("3.2 Nd:YAG Laser Elements")
    
    pdf.body("NEODYMIUM (Nd-60):")
    pdf.body(
        "Natural neodymium has 7 stable/quasi-stable isotopes. Nd-144 (23.8%) is "
        "technically radioactive with half-life 2.29 x 10^15 years - essentially "
        "infinite and classified as STABLE for all practical purposes. The decay "
        "is so slow that natural Nd emits no measurable radiation."
    )
    
    pdf.body("YTTRIUM (Y-39):")
    pdf.body(
        "Natural yttrium is 100% Y-89, completely STABLE. Used as the 'Y' in YAG "
        "(Yttrium Aluminum Garnet: Y3Al5O12)."
    )
    
    pdf.body("ALUMINUM (Al-13):")
    pdf.body(
        "Natural aluminum is 100% Al-27, completely STABLE. Forms the garnet crystal "
        "structure with yttrium and oxygen."
    )
    
    pdf.body("OXYGEN (O-8):")
    pdf.body(
        "Natural oxygen is 99.76% O-16, 0.04% O-17, 0.20% O-18 - ALL STABLE. "
        "Completes the YAG garnet crystal."
    )
    
    # ==================== STRUCTURAL MATERIALS ====================
    pdf.add_page()
    pdf.section("4. STRUCTURAL & OPTICAL MATERIALS")
    
    pdf.subsection("4.1 Sapphire Window (Al2O3)")
    pdf.body("ALUMINUM (Al-13):")
    pdf.body(
        "100% Al-27, STABLE. Sapphire is crystalline aluminum oxide with hardness 9 "
        "on Mohs scale (second only to diamond). Transparent from UV (150nm) to "
        "mid-IR (5500nm). Used for submarine optical windows to withstand pressure "
        "and seawater erosion."
    )
    
    pdf.subsection("4.2 CVD Diamond Radome & Optional IR Window (ZnSe)")
    pdf.body("CARBON (C-6, CVD Diamond):")
    pdf.body(
        "Chemical-vapor-deposited diamond (98.9% C-12, 1.1% C-13, completely STABLE) "
        "forms the QEMWS pod tangent-ogive radome and WR-90 NV spin cavity, providing "
        "extreme thermal conductivity (>2000 W/mK) and room-temperature (300 K) operation."
    )
    pdf.body("ZINC (Zn-30) & SELENIUM (Se-34) (Optional FLIR Aperture):")
    pdf.body(
        "Natural zinc has 5 stable isotopes. ALL are STABLE. Zn-64 is most abundant "
        "at 48.6%. Used in ZnSe windows for aircraft FLIR pods."
    )
    pdf.body("SELENIUM (Se-34):")
    pdf.body(
        "Natural selenium has 6 stable isotopes; all primary ZnSe channels used for optional "
        "co-located IR apertures are completely stable and non-radioactive."
    )
    
    pdf.subsection("4.3 Titanium Housing (Ti-6Al-4V)")
    pdf.body("TITANIUM (Ti-22):")
    pdf.body(
        "5 stable isotopes, all non-radioactive. Ti-48 is most abundant (73.8%). "
        "Grade 5 titanium (Ti-6Al-4V) has ultimate strength 1100 MPa and excellent "
        "seawater corrosion resistance. Used for submarine pressure housings."
    )
    pdf.body("VANADIUM (V-23):")
    pdf.body(
        "99.75% V-51, STABLE. V-50 (0.25%) has half-life 1.4 x 10^17 years - "
        "effectively stable. Adds strength to Ti alloy."
    )
    
    # ==================== SAFETY SUMMARY ====================
    pdf.add_page()
    pdf.section("5. RADIATION SAFETY CERTIFICATION")
    
    pdf.body(
        "This document certifies that the QEMWS system contains NO radioactive "
        "materials as defined by IAEA, NRC, or AERB standards."
    )
    
    pdf.subsection("5.1 Summary Table")
    
    headers = ['Element', 'Atomic #', 'Stable?', 'Half-life', 'Hazard']
    data = [
        ('Gold (Au)', '79', 'YES', 'Infinite', 'None'),
        ('Silver (Ag)', '47', 'YES', 'Infinite', 'None'),
        ('Silicon (Si)', '14', 'YES', 'Infinite', 'None'),
        ('Titanium (Ti)', '22', 'YES', 'Infinite', 'None'),
        ('Carbon (C)', '6', 'YES', 'Infinite', 'None'),
        ('Nitrogen (N)', '7', 'YES', 'Infinite', 'None'),
        ('Indium (In)', '49', 'YES*', '4.4x10^14 yr', 'Negligible'),
        ('Gallium (Ga)', '31', 'YES', 'Infinite', 'None'),
        ('Arsenic (As)', '33', 'YES', 'Infinite', 'Chemical only'),
        ('Phosphorus (P)', '15', 'YES', 'Infinite', 'None'),
        ('Mercury (Hg)', '80', 'YES', 'Infinite', 'Chemical only'),
        ('Cadmium (Cd)', '48', 'YES', 'Infinite', 'Chemical only'),
        ('Tellurium (Te)', '52', 'YES', 'Infinite', 'None'),
        ('Neodymium (Nd)', '60', 'YES*', '2.3x10^15 yr', 'Negligible'),
        ('Yttrium (Y)', '39', 'YES', 'Infinite', 'None'),
        ('Aluminum (Al)', '13', 'YES', 'Infinite', 'None'),
        ('Zinc (Zn)', '30', 'YES', 'Infinite', 'None'),
        ('Selenium (Se)', '34', 'YES', 'Infinite', 'None'),
    ]
    
    pdf.set_font('Helvetica', 'B', 8)
    pdf.set_fill_color(0, 100, 50)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(35, 6, headers[0], 1, 0, 'C', True)
    pdf.cell(20, 6, headers[1], 1, 0, 'C', True)
    pdf.cell(20, 6, headers[2], 1, 0, 'C', True)
    pdf.cell(35, 6, headers[3], 1, 0, 'C', True)
    pdf.cell(30, 6, headers[4], 1, 1, 'C', True)
    
    pdf.set_font('Helvetica', '', 8)
    for i, row in enumerate(data):
        fill = i % 2 == 0
        if fill:
            pdf.set_fill_color(240, 255, 240)
        else:
            pdf.set_fill_color(255, 255, 255)
        pdf.set_text_color(0, 0, 0)
        pdf.cell(35, 5, row[0], 1, 0, 'L', fill)
        pdf.cell(20, 5, row[1], 1, 0, 'C', fill)
        pdf.cell(20, 5, row[2], 1, 0, 'C', fill)
        pdf.cell(35, 5, row[3], 1, 0, 'C', fill)
        pdf.cell(30, 5, row[4], 1, 1, 'C', fill)
    
    pdf.ln(5)
    pdf.body(
        "* In-115 and Nd-144 have half-lives exceeding 10^14 years. For comparison, "
        "the age of the universe is only 1.4 x 10^10 years. These isotopes are "
        "classified as 'primordial' and pose ZERO radiation hazard."
    )
    
    pdf.ln(5)
    pdf.set_font('Helvetica', 'B', 11)
    pdf.set_text_color(0, 100, 50)
    pdf.cell(0, 8, "CERTIFICATION STATEMENT", 0, 1, 'C')
    pdf.set_font('Helvetica', '', 10)
    pdf.set_text_color(0, 0, 0)
    pdf.multi_cell(0, 5, 
        "This document certifies that the Quantum Electromagnetic Metamaterial Warfare "
        "System (QEMWS) uses ONLY non-radioactive materials. All optical pump and cavity "
        "sources use solid-state (532 nm diode / Nd:YAG) and synthetic CVD Diamond-NV cores. "
        "No nuclear materials, radioactive isotopes, or radiation-emitting components are present "
        "in any QEMWS subsystem.", align='C'
    )
    
    # Save inside gitignored output/reports
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'output', 'reports')
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, 'QEMWS_Materials_Specification.pdf')
    pdf.output(output_path)
    
    return output_path


if __name__ == "__main__":
    print()
    print("=" * 60)
    print("  QEMWS MATERIALS SPECIFICATION GENERATOR")
    print("=" * 60)
    print()
    
    try:
        path = create_materials_pdf()
        print(f"  SUCCESS! PDF generated at:")
        print(f"  {path}")
        print()
    except Exception as e:
        print(f"  ERROR: {e}")
        import traceback
        traceback.print_exc()
