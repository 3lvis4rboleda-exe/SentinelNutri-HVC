"""Módulo de configuración y detección automática de nodo (Equipo 1 vs Equipo 2)."""

from .node_detector import NodeIdentity, classify_hardware, detect_current_node

__all__ = ["NodeIdentity", "classify_hardware", "detect_current_node"]

