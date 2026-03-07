"""
QEMWS 3D CAD Viewer - Interactive Antenna Visualization
=========================================================
Real-time 3D visualization of the metamaterial antenna system
with rotation, zoom, and component inspection.

Uses PyOpenGL for hardware-accelerated rendering.
"""

import pygame
from pygame.locals import *
import numpy as np
import math
import time

try:
    from OpenGL.GL import *
    from OpenGL.GLU import *
    from OpenGL.GLUT import *
    OPENGL_AVAILABLE = True
except ImportError:
    OPENGL_AVAILABLE = False
    print("OpenGL not available, falling back to software rendering")


class MetamaterialAntenna3D:
    """3D model of the metamaterial antenna array"""
    
    def __init__(self):
        self.array_size = 64  # 64x64 elements
        self.element_spacing = 0.5  # λ/2 spacing in cm
        self.element_size = 0.3
        self.base_height = 2.0
        
        # Generate element data
        self.elements = self._generate_elements()
        self.display_lists = {}
        
    def _generate_elements(self):
        """Generate antenna element positions and properties"""
        elements = []
        half_size = self.array_size // 2
        
        for i in range(self.array_size):
            for j in range(self.array_size):
                x = (i - half_size) * self.element_spacing
                y = (j - half_size) * self.element_spacing
                z = 0
                
                # Circular aperture
                r = math.sqrt(x*x + y*y)
                max_r = half_size * self.element_spacing
                
                if r < max_r * 0.95:  # 95% fill factor
                    elements.append({
                        'pos': (x, y, z),
                        'active': True,
                        'phase': 0,
                        'amplitude': 1.0
                    })
        
        return elements
    
    def create_display_lists(self):
        """Create OpenGL display lists for faster rendering"""
        if not OPENGL_AVAILABLE:
            return
            
        # Base plate
        self.display_lists['base'] = glGenLists(1)
        glNewList(self.display_lists['base'], GL_COMPILE)
        self._draw_base_plate()
        glEndList()
        
        # Single element (to be instanced)
        self.display_lists['element'] = glGenLists(1)
        glNewList(self.display_lists['element'], GL_COMPILE)
        self._draw_single_element()
        glEndList()
        
    def _draw_base_plate(self):
        """Draw the antenna base structure"""
        size = (self.array_size // 2 + 2) * self.element_spacing
        
        # Main platform
        glColor3f(0.3, 0.3, 0.35)
        glBegin(GL_QUADS)
        # Top
        glNormal3f(0, 0, 1)
        glVertex3f(-size, -size, -0.5)
        glVertex3f(size, -size, -0.5)
        glVertex3f(size, size, -0.5)
        glVertex3f(-size, size, -0.5)
        # Bottom
        glNormal3f(0, 0, -1)
        glVertex3f(-size, -size, -self.base_height)
        glVertex3f(-size, size, -self.base_height)
        glVertex3f(size, size, -self.base_height)
        glVertex3f(size, -size, -self.base_height)
        glEnd()
        
        # Sides
        glColor3f(0.25, 0.25, 0.3)
        glBegin(GL_QUADS)
        # Front
        glNormal3f(0, -1, 0)
        glVertex3f(-size, -size, -0.5)
        glVertex3f(-size, -size, -self.base_height)
        glVertex3f(size, -size, -self.base_height)
        glVertex3f(size, -size, -0.5)
        # Back
        glNormal3f(0, 1, 0)
        glVertex3f(-size, size, -0.5)
        glVertex3f(size, size, -0.5)
        glVertex3f(size, size, -self.base_height)
        glVertex3f(-size, size, -self.base_height)
        # Left
        glNormal3f(-1, 0, 0)
        glVertex3f(-size, -size, -0.5)
        glVertex3f(-size, size, -0.5)
        glVertex3f(-size, size, -self.base_height)
        glVertex3f(-size, -size, -self.base_height)
        # Right
        glNormal3f(1, 0, 0)
        glVertex3f(size, -size, -0.5)
        glVertex3f(size, -size, -self.base_height)
        glVertex3f(size, size, -self.base_height)
        glVertex3f(size, size, -0.5)
        glEnd()
        
    def _draw_single_element(self):
        """Draw a single antenna element"""
        s = self.element_size / 2
        h = 0.15  # Element height
        
        # Gold-colored patch
        glColor3f(0.83, 0.69, 0.22)  # Gold
        
        glBegin(GL_QUADS)
        # Top
        glNormal3f(0, 0, 1)
        glVertex3f(-s, -s, h)
        glVertex3f(s, -s, h)
        glVertex3f(s, s, h)
        glVertex3f(-s, s, h)
        glEnd()
        
        # Sides
        glColor3f(0.7, 0.55, 0.15)
        glBegin(GL_QUADS)
        glVertex3f(-s, -s, 0)
        glVertex3f(-s, -s, h)
        glVertex3f(s, -s, h)
        glVertex3f(s, -s, 0)
        
        glVertex3f(s, -s, 0)
        glVertex3f(s, -s, h)
        glVertex3f(s, s, h)
        glVertex3f(s, s, 0)
        
        glVertex3f(s, s, 0)
        glVertex3f(s, s, h)
        glVertex3f(-s, s, h)
        glVertex3f(-s, s, 0)
        
        glVertex3f(-s, s, 0)
        glVertex3f(-s, s, h)
        glVertex3f(-s, -s, h)
        glVertex3f(-s, -s, 0)
        glEnd()
        
    def draw(self, phase_offset=0, beam_az=0, beam_el=0):
        """Draw the complete antenna array"""
        if not OPENGL_AVAILABLE:
            return
            
        # Draw base
        glCallList(self.display_lists['base'])
        
        # Draw elements with phase coloring
        for elem in self.elements:
            x, y, z = elem['pos']
            
            # Calculate phase for beam steering visualization
            phase = (x * math.sin(math.radians(beam_az)) + 
                    y * math.sin(math.radians(beam_el))) * 2 + phase_offset
            
            # Color based on phase (for visualization)
            r = 0.5 + 0.5 * math.sin(phase)
            g = 0.7 + 0.3 * math.cos(phase)
            b = 0.2
            
            glPushMatrix()
            glTranslatef(x, y, z)
            
            # Draw element with phase-based color
            s = self.element_size / 2
            h = 0.1 + 0.05 * math.sin(phase)
            
            glColor3f(r, g, b)
            glBegin(GL_QUADS)
            glVertex3f(-s, -s, h)
            glVertex3f(s, -s, h)
            glVertex3f(s, s, h)
            glVertex3f(-s, s, h)
            glEnd()
            
            glPopMatrix()


class CAD3DViewer:
    """Interactive 3D CAD viewer for QEMWS antenna"""
    
    def __init__(self, width=1200, height=800):
        self.width = width
        self.height = height
        
        # Camera parameters
        self.camera_distance = 50
        self.camera_azimuth = 45
        self.camera_elevation = 30
        self.camera_target = [0, 0, 0]
        
        # Mouse interaction
        self.mouse_pressed = False
        self.last_mouse_pos = (0, 0)
        
        # Animation
        self.phase_offset = 0
        self.beam_azimuth = 0
        self.beam_elevation = 0
        self.animate = True
        
        # Initialize
        self._init_pygame()
        self._init_opengl()
        
        # Create antenna model
        self.antenna = MetamaterialAntenna3D()
        self.antenna.create_display_lists()
        
    def _init_pygame(self):
        """Initialize pygame with OpenGL context"""
        pygame.init()
        
        if OPENGL_AVAILABLE:
            pygame.display.set_mode((self.width, self.height), 
                                   DOUBLEBUF | OPENGL | RESIZABLE)
        else:
            pygame.display.set_mode((self.width, self.height))
            
        pygame.display.set_caption("QEMWS 3D CAD Viewer - Metamaterial Antenna Array")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont('consolas', 14)
        
    def _init_opengl(self):
        """Initialize OpenGL settings"""
        if not OPENGL_AVAILABLE:
            return
            
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        
        # Light position
        glLightfv(GL_LIGHT0, GL_POSITION, [10, 10, 20, 1])
        glLightfv(GL_LIGHT0, GL_AMBIENT, [0.3, 0.3, 0.3, 1])
        glLightfv(GL_LIGHT0, GL_DIFFUSE, [0.8, 0.8, 0.8, 1])
        
        # Background color (dark gray)
        glClearColor(0.1, 0.1, 0.15, 1)
        
        # Enable smooth shading
        glShadeModel(GL_SMOOTH)
        
        # Set up projection
        self._setup_projection()
        
    def _setup_projection(self):
        """Set up the projection matrix"""
        if not OPENGL_AVAILABLE:
            return
            
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(45, self.width / self.height, 0.1, 1000)
        glMatrixMode(GL_MODELVIEW)
        
    def _update_camera(self):
        """Update camera position based on spherical coordinates"""
        if not OPENGL_AVAILABLE:
            return
            
        glLoadIdentity()
        
        # Calculate camera position
        cam_x = self.camera_distance * math.cos(math.radians(self.camera_elevation)) * \
                math.sin(math.radians(self.camera_azimuth))
        cam_y = self.camera_distance * math.cos(math.radians(self.camera_elevation)) * \
                math.cos(math.radians(self.camera_azimuth))
        cam_z = self.camera_distance * math.sin(math.radians(self.camera_elevation))
        
        gluLookAt(cam_x + self.camera_target[0], 
                  cam_y + self.camera_target[1],
                  cam_z + self.camera_target[2],
                  self.camera_target[0], 
                  self.camera_target[1], 
                  self.camera_target[2],
                  0, 0, 1)
        
    def _draw_grid(self):
        """Draw reference grid"""
        if not OPENGL_AVAILABLE:
            return
            
        glDisable(GL_LIGHTING)
        glColor3f(0.3, 0.3, 0.3)
        
        glBegin(GL_LINES)
        grid_size = 40
        grid_step = 5
        
        for i in range(-grid_size, grid_size + 1, grid_step):
            glVertex3f(i, -grid_size, -2.1)
            glVertex3f(i, grid_size, -2.1)
            glVertex3f(-grid_size, i, -2.1)
            glVertex3f(grid_size, i, -2.1)
        glEnd()
        
        # Axis indicators
        glLineWidth(2)
        glBegin(GL_LINES)
        # X axis (red)
        glColor3f(1, 0, 0)
        glVertex3f(0, 0, -2)
        glVertex3f(5, 0, -2)
        # Y axis (green)
        glColor3f(0, 1, 0)
        glVertex3f(0, 0, -2)
        glVertex3f(0, 5, -2)
        # Z axis (blue)
        glColor3f(0, 0, 1)
        glVertex3f(0, 0, -2)
        glVertex3f(0, 0, 3)
        glEnd()
        glLineWidth(1)
        
        glEnable(GL_LIGHTING)
        
    def _draw_beam_pattern(self):
        """Draw beam pattern cone"""
        if not OPENGL_AVAILABLE:
            return
            
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        
        # Beam cone
        beam_length = 30
        beam_width = 3  # degrees
        
        glPushMatrix()
        glRotatef(self.beam_azimuth, 0, 0, 1)
        glRotatef(-self.beam_elevation, 1, 0, 0)
        
        # Main beam (semi-transparent green)
        glColor4f(0, 1, 0, 0.2)
        
        # Draw cone
        num_segments = 20
        glBegin(GL_TRIANGLE_FAN)
        glVertex3f(0, 0, 0.5)  # Apex at antenna
        
        for i in range(num_segments + 1):
            angle = 2 * math.pi * i / num_segments
            r = beam_length * math.tan(math.radians(beam_width))
            x = r * math.cos(angle)
            y = r * math.sin(angle)
            glVertex3f(x, y, beam_length)
        glEnd()
        
        # Beam centerline
        glColor4f(0, 1, 0, 0.8)
        glBegin(GL_LINES)
        glVertex3f(0, 0, 0.5)
        glVertex3f(0, 0, beam_length)
        glEnd()
        
        glPopMatrix()
        
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)
        
    def _draw_info_overlay(self):
        """Draw information overlay"""
        # This requires switching to 2D mode which is complex with OpenGL
        # For simplicity, we'll print to console instead
        pass
        
    def handle_events(self):
        """Handle pygame events"""
        for event in pygame.event.get():
            if event.type == QUIT:
                return False
                
            elif event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    return False
                elif event.key == K_SPACE:
                    self.animate = not self.animate
                elif event.key == K_r:
                    # Reset camera
                    self.camera_distance = 50
                    self.camera_azimuth = 45
                    self.camera_elevation = 30
                elif event.key == K_LEFT:
                    self.beam_azimuth = (self.beam_azimuth - 5) % 360
                elif event.key == K_RIGHT:
                    self.beam_azimuth = (self.beam_azimuth + 5) % 360
                elif event.key == K_UP:
                    self.beam_elevation = min(90, self.beam_elevation + 5)
                elif event.key == K_DOWN:
                    self.beam_elevation = max(-90, self.beam_elevation - 5)
                    
            elif event.type == MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    self.mouse_pressed = True
                    self.last_mouse_pos = event.pos
                elif event.button == 4:  # Scroll up
                    self.camera_distance = max(10, self.camera_distance - 5)
                elif event.button == 5:  # Scroll down
                    self.camera_distance = min(200, self.camera_distance + 5)
                    
            elif event.type == MOUSEBUTTONUP:
                if event.button == 1:
                    self.mouse_pressed = False
                    
            elif event.type == MOUSEMOTION:
                if self.mouse_pressed:
                    dx = event.pos[0] - self.last_mouse_pos[0]
                    dy = event.pos[1] - self.last_mouse_pos[1]
                    self.camera_azimuth += dx * 0.5
                    self.camera_elevation = max(-89, min(89, self.camera_elevation + dy * 0.5))
                    self.last_mouse_pos = event.pos
                    
            elif event.type == VIDEORESIZE:
                self.width, self.height = event.size
                if OPENGL_AVAILABLE:
                    pygame.display.set_mode((self.width, self.height), 
                                           DOUBLEBUF | OPENGL | RESIZABLE)
                    self._setup_projection()
                    
        return True
        
    def update(self, dt):
        """Update animation"""
        if self.animate:
            self.phase_offset += dt * 3
            
    def render(self):
        """Render the scene"""
        if not OPENGL_AVAILABLE:
            # Fallback software rendering
            screen = pygame.display.get_surface()
            screen.fill((20, 20, 30))
            font = pygame.font.SysFont('consolas', 20)
            text = font.render("OpenGL not available - 3D view disabled", True, (255, 100, 100))
            screen.blit(text, (self.width // 2 - 180, self.height // 2))
            pygame.display.flip()
            return
            
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        
        self._update_camera()
        self._draw_grid()
        self.antenna.draw(self.phase_offset, self.beam_azimuth, self.beam_elevation)
        self._draw_beam_pattern()
        
        pygame.display.flip()
        
    def run(self):
        """Main loop"""
        print("\n" + "="*60)
        print("  QEMWS 3D CAD VIEWER")
        print("="*60)
        print("\nControls:")
        print("  Mouse Drag  - Rotate view")
        print("  Scroll      - Zoom in/out")
        print("  Arrow Keys  - Steer beam")
        print("  SPACE       - Toggle animation")
        print("  R           - Reset view")
        print("  ESC         - Exit")
        print("="*60 + "\n")
        
        running = True
        while running:
            dt = self.clock.tick(60) / 1000.0
            
            running = self.handle_events()
            self.update(dt)
            self.render()
            
        pygame.quit()


def main():
    """Run the 3D CAD viewer"""
    viewer = CAD3DViewer()
    viewer.run()


if __name__ == "__main__":
    main()
