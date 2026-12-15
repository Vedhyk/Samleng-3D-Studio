"""Compatibility imports for existing lake builders and archived scripts."""
from engine.mesh import Batch, group, solid
from engine.materials import M, material
from engine.daylight import setup_light

__all__ = ['Batch', 'group', 'solid', 'M', 'material', 'setup_light']
