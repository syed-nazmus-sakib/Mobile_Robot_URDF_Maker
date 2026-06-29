import math
import logging

import numpy as np
from PyQt5.QtWidgets import QOpenGLWidget
from PyQt5.QtCore import Qt

_GL = None
_GLU = None
_QUADRIC = None


def _gl():
    global _GL
    if _GL is None:
        from OpenGL.GL import (
            GL_COLOR_BUFFER_BIT, GL_DEPTH_BUFFER_BIT, GL_DEPTH_TEST,
            GL_MODELVIEW, GL_PROJECTION, GL_QUADS,
            glBegin, glClear, glClearColor, glColor3f, glEnable,
            glEnd, glLoadIdentity, glMatrixMode, glMultMatrixf,
            glNormal3f, glPopMatrix, glPushMatrix, glRotatef, glScalef,
            glTranslatef, glVertex3f, glViewport,
        )
        _GL = {
            'GL_COLOR_BUFFER_BIT': GL_COLOR_BUFFER_BIT,
            'GL_DEPTH_BUFFER_BIT': GL_DEPTH_BUFFER_BIT,
            'GL_DEPTH_TEST': GL_DEPTH_TEST,
            'GL_MODELVIEW': GL_MODELVIEW,
            'GL_PROJECTION': GL_PROJECTION,
            'GL_QUADS': GL_QUADS,
            'glBegin': glBegin,
            'glClear': glClear,
            'glClearColor': glClearColor,
            'glColor3f': glColor3f,
            'glEnable': glEnable,
            'glEnd': glEnd,
            'glLoadIdentity': glLoadIdentity,
            'glMatrixMode': glMatrixMode,
            'glMultMatrixf': glMultMatrixf,
            'glNormal3f': glNormal3f,
            'glPopMatrix': glPopMatrix,
            'glPushMatrix': glPushMatrix,
            'glRotatef': glRotatef,
            'glScalef': glScalef,
            'glTranslatef': glTranslatef,
            'glVertex3f': glVertex3f,
            'glViewport': glViewport,
        }
    return _GL


def _glu():
    global _GLU
    if _GLU is None:
        from OpenGL.GLU import (
            gluCylinder, gluDeleteQuadric, gluDisk, gluNewQuadric,
            gluPerspective, gluQuadricNormals, gluSphere,
            GLU_SMOOTH,
        )
        _GLU = {
            'gluCylinder': gluCylinder,
            'gluDeleteQuadric': gluDeleteQuadric,
            'gluDisk': gluDisk,
            'gluNewQuadric': gluNewQuadric,
            'gluPerspective': gluPerspective,
            'gluQuadricNormals': gluQuadricNormals,
            'gluSphere': gluSphere,
            'GLU_SMOOTH': GLU_SMOOTH,
        }
    return _GLU


def _quadric():
    global _QUADRIC
    if _QUADRIC is None:
        glu = _glu()
        _QUADRIC = glu['gluNewQuadric']()
        glu['gluQuadricNormals'](_QUADRIC, glu['GLU_SMOOTH'])
    return _QUADRIC


def _draw_unit_cube():
    gl = _gl()
    s = 0.5
    faces = (
        ((0, 0, 1),  (-s, -s, s), (s, -s, s), (s, s, s), (-s, s, s)),
        ((0, 0, -1), (s, -s, -s), (-s, -s, -s), (-s, s, -s), (s, s, -s)),
        ((0, 1, 0),  (-s, s, -s), (-s, s, s), (s, s, s), (s, s, -s)),
        ((0, -1, 0), (s, -s, -s), (s, -s, s), (-s, -s, s), (-s, -s, -s)),
        ((1, 0, 0),  (s, -s, -s), (s, s, -s), (s, s, s), (s, -s, s)),
        ((-1, 0, 0), (-s, -s, s), (-s, s, s), (-s, s, -s), (-s, -s, -s)),
    )
    gl['glBegin'](gl['GL_QUADS'])
    for normal, *verts in faces:
        gl['glNormal3f'](*normal)
        for v in verts:
            gl['glVertex3f'](*v)
    gl['glEnd']()


class OpenGLWidget(QOpenGLWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMouseTracking(True)
        self.zoom = -5
        self.rotation = np.identity(4, dtype=np.float32)
        self.lastPos3D = None

        self.L, self.W, self.H = 1.2, 0.8, 0.3
        self.wheel_radius, self.wheel_width = 0.22, 0.12
        self.chassis_color = (0.5, 0.5, 0.5)
        self.wheel_color = (0.0, 0.0, 0.0)
        self.robot_type = "4_wheeled"

        self.sensors = []

    def initializeGL(self):
        gl = _gl()
        gl['glEnable'](gl['GL_DEPTH_TEST'])
        gl['glClearColor'](0.957, 0.965, 0.976, 1.0)
        _quadric()

    def resizeGL(self, w, h):
        gl = _gl()
        glu = _glu()
        gl['glViewport'](0, 0, w, h)
        gl['glMatrixMode'](gl['GL_PROJECTION'])
        gl['glLoadIdentity']()
        glu['gluPerspective'](45, w / h if h != 0 else 1, 0.1, 100.0)
        gl['glMatrixMode'](gl['GL_MODELVIEW'])

    def paintGL(self):
        gl = _gl()
        glu = _glu()
        q = _quadric()
        gl['glClear'](gl['GL_COLOR_BUFFER_BIT'] | gl['GL_DEPTH_BUFFER_BIT'])
        gl['glLoadIdentity']()
        gl['glTranslatef'](0.0, 0.0, self.zoom)
        gl['glMultMatrixf'](self.rotation.T)

        gl['glPushMatrix']()
        gl['glColor3f'](*self.chassis_color)
        gl['glScalef'](self.L, self.W, self.H)
        _draw_unit_cube()
        gl['glPopMatrix']()

        gl['glColor3f'](*self.wheel_color)
        if self.robot_type == "4_wheeled":
            wheel_positions = [
                ( self.L / 2 - self.wheel_radius / 1.5,  self.W / 2 + self.wheel_width / 2, -self.H / 2),
                ( self.L / 2 - self.wheel_radius / 1.5, -self.W / 2 - self.wheel_width / 2, -self.H / 2),
                (-self.L / 2 + self.wheel_radius / 1.5,  self.W / 2 + self.wheel_width / 2, -self.H / 2),
                (-self.L / 2 + self.wheel_radius / 1.5, -self.W / 2 - self.wheel_width / 2, -self.H / 2),
            ]
            for pos in wheel_positions:
                self._draw_wheel(glu, q, pos, self.wheel_radius, self.wheel_width)

        elif self.robot_type == "3_wheeled":
            wheel_positions = [
                (self.L / 2, 0, -self.H / 2),
                (-self.L / 2 + self.wheel_radius / 1.5,  self.W / 2 + self.wheel_width / 2, -self.H / 2),
                (-self.L / 2 + self.wheel_radius / 1.5, -self.W / 2 - self.wheel_width / 2, -self.H / 2),
            ]
            for pos in wheel_positions:
                self._draw_wheel(glu, q, pos, self.wheel_radius, self.wheel_width)

        elif self.robot_type == "2_wheeled_caster":
            for pos in [
                (-self.L / 4,  self.W / 2 + self.wheel_width / 2, -self.H / 2),
                (-self.L / 4, -self.W / 2 - self.wheel_width / 2, -self.H / 2),
            ]:
                self._draw_wheel(glu, q, pos, self.wheel_radius, self.wheel_width)
            gl['glPushMatrix']()
            gl['glTranslatef'](self.L / 2 - self.wheel_radius, 0, -self.H / 2)
            glu['gluSphere'](q, self.wheel_radius, 20, 20)
            gl['glPopMatrix']()

        for s in self.sensors:
            color = self._sensor_gl_color(s)
            gl['glColor3f'](*color)
            gl['glPushMatrix']()
            gl['glTranslatef'](s.x, s.y, s.z)
            gl['glRotatef'](math.degrees(s.yaw),   0, 0, 1)
            gl['glRotatef'](math.degrees(s.pitch), 0, 1, 0)
            gl['glRotatef'](math.degrees(s.roll),  1, 0, 0)
            if s.sensor_type == 'lidar':
                gl['glTranslatef'](0, 0, -s.length / 2)
                glu['gluCylinder'](q, s.radius, s.radius, s.length, 20, 20)
            else:
                gl['glScalef'](s.cam_depth, s.cam_width, s.cam_height)
                _draw_unit_cube()
            gl['glPopMatrix']()

    @staticmethod
    def _draw_wheel(glu, q, pos, radius, width):
        gl = _gl()
        gl['glPushMatrix']()
        gl['glTranslatef'](*pos)
        gl['glRotatef'](90, 1, 0, 0)
        gl['glTranslatef'](0, 0, -width / 2)
        glu['gluCylinder'](q, radius, radius, width, 20, 20)
        glu['gluDisk'](q, 0, radius, 20, 1)
        gl['glTranslatef'](0, 0, width)
        gl['glRotatef'](180, 1, 0, 0)
        glu['gluDisk'](q, 0, radius, 20, 1)
        gl['glPopMatrix']()

    _COLOR_MAP = {
        'Gray':      (0.50, 0.50, 0.50),
        'Silver':    (0.75, 0.75, 0.75),
        'Dark Gray': (0.25, 0.25, 0.25),
        'Black':     (0.05, 0.05, 0.05),
        'White':     (1.00, 1.00, 1.00),
        'Red':       (1.00, 0.00, 0.00),
        'Maroon':    (0.50, 0.00, 0.00),
        'Orange':    (1.00, 0.50, 0.00),
        'Yellow':    (1.00, 1.00, 0.00),
        'Green':     (0.00, 0.80, 0.00),
        'Lime':      (0.50, 1.00, 0.00),
        'Teal':      (0.00, 0.50, 0.50),
        'Cyan':      (0.00, 1.00, 1.00),
        'Blue':      (0.00, 0.20, 1.00),
        'Navy':      (0.00, 0.00, 0.50),
        'Purple':    (0.50, 0.00, 0.50),
        'Pink':      (1.00, 0.40, 0.70),
        'Brown':     (0.60, 0.30, 0.10),
    }

    def _sensor_gl_color(self, s):
        return self._COLOR_MAP.get(s.color, (0.5, 0.5, 0.5))

    def updateRobotModel(self, L, W, H, wheel_radius, wheel_width,
                         chassis_color, wheel_color, robot_type="4_wheeled", caster_radius=None):
        try:
            self.L, self.W, self.H = L, W, H
            self.wheel_radius = float(wheel_radius)
            self.wheel_width = float(wheel_width)
            self.chassis_color = chassis_color
            self.wheel_color = wheel_color
            self.robot_type = robot_type
            self.update()
        except ValueError as e:
            logging.error("Error updating robot model parameters: %s", e)

    def updateSensors(self, sensors: list):
        self.sensors = list(sensors)
        self.update()

    def _map_to_sphere(self, x, y):
        width, height = self.width(), self.height()
        if width <= 0 or height <= 0:
            return np.array([0.0, 0.0, 0.0], dtype=np.float32)
        nx = (2.0 * x - width) / width
        ny = (height - 2.0 * y) / height
        length2 = nx * nx + ny * ny
        if length2 > 1.0:
            norm = 1.0 / np.sqrt(length2)
            return np.array([nx * norm, ny * norm, 0.0], dtype=np.float32)
        return np.array([nx, ny, np.sqrt(1.0 - length2)], dtype=np.float32)

    def mousePressEvent(self, event):
        self.lastPos3D = self._map_to_sphere(event.x(), event.y())

    def mouseMoveEvent(self, event):
        if not (event.buttons() & Qt.LeftButton):
            return
        currentPos3D = self._map_to_sphere(event.x(), event.y())
        if self.lastPos3D is None or np.array(self.lastPos3D).size != 3:
            self.lastPos3D = currentPos3D
            return
        axis = np.cross(self.lastPos3D, currentPos3D)
        dot = np.clip(np.dot(self.lastPos3D, currentPos3D), -1.0, 1.0)
        angle = np.arccos(dot)
        if np.linalg.norm(axis) > 1e-5:
            axis /= np.linalg.norm(axis)
            c, s = np.cos(angle), np.sin(angle)
            t = 1 - c
            ax, ay, az = axis
            R = np.array([
                [t*ax*ax + c,      t*ax*ay - s*az, t*ax*az + s*ay, 0],
                [t*ax*ay + s*az,   t*ay*ay + c,    t*ay*az - s*ax, 0],
                [t*ax*az - s*ay,   t*ay*az + s*ax, t*az*az + c,    0],
                [0, 0, 0, 1]
            ], dtype=np.float32)
            self.rotation = R @ self.rotation
        self.lastPos3D = currentPos3D
        self.update()

    def wheelEvent(self, event):
        self.zoom += event.angleDelta().y() / 120 * 0.5
        self.update()
