"""Renders PNG fora da tela com VTK (vem com o CadQuery): topo, frente, lado, isométrico, explodido, cortes."""

from __future__ import annotations

import cadquery as cq
from cadquery.vis import toVTKAssy
from vtkmodules.vtkRenderingCore import vtkRenderer, vtkRenderWindow, vtkWindowToImageFilter, vtkMapper
from vtkmodules.vtkIOImage import vtkPNGWriter
import vtkmodules.vtkRenderingOpenGL2  # noqa: F401  (registra o backend)

VIEWS = {
    "topo": ((0, 0, 1), (0, 1, 0)),
    "frente": ((0, -1, 0.0001), (0, 0, 1)),
    "iso": ((0.9, -1.4, 1.1), (0, 0, 1)),
    "iso_tras": ((-0.9, 1.4, 1.0), (0, 0, 1)),
    "lado": ((-1, 0.0001, 0.0001), (0, 0, 1)),
}


def _cena(assy: cq.Assembly, size):
    ren = vtkRenderer()
    for a in toVTKAssy(assy, edges=False, tolerance=0.02, angularTolerance=0.15):
        ren.AddActor(a)
    for act in ren.GetActors():
        pr = act.GetProperty()
        pr.SetSpecular(0.25)
        pr.SetSpecularPower(20)
        pr.SetAmbient(0.25)
        pr.SetDiffuse(0.85)
    vtkMapper.SetResolveCoincidentTopologyToPolygonOffset()
    ren.SetBackground(0.97, 0.97, 0.96)
    ren.SetBackground2(0.80, 0.83, 0.88)
    ren.GradientBackgroundOn()
    ren.SetUseFXAA(True)
    win = vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetSize(*size)
    win.AddRenderer(ren)
    return ren, win


def _salvar(win, path):
    win.Render()
    w2i = vtkWindowToImageFilter()
    w2i.SetInput(win)
    w2i.Update()
    wr = vtkPNGWriter()
    wr.SetFileName(path)
    wr.SetInputConnection(w2i.GetOutputPort())
    wr.Write()
    win.Finalize()


def render(assy: cq.Assembly, path: str, view: str = "iso", size=(1600, 1100), zoom: float = 1.0, ortho: bool = False):
    ren, win = _cena(assy, size)
    ren.ResetCamera()
    cam = ren.GetActiveCamera()
    fp = cam.GetFocalPoint()
    d, up = VIEWS[view]
    dist = cam.GetDistance()
    cam.SetPosition(fp[0] + d[0] * dist, fp[1] + d[1] * dist, fp[2] + d[2] * dist)
    cam.SetViewUp(*up)
    if ortho:
        cam.ParallelProjectionOn()
    ren.ResetCamera()
    cam.Zoom(zoom)
    ren.ResetCameraClippingRange()
    _salvar(win, path)


def render_camera(assy: cq.Assembly, path: str, foco, direcao, altura: float, size=(1200, 900), fundo=(0.62, 0.66, 0.72)):
    """Vista ortogonal com a câmera fixa: olhando para `foco` de `direcao`, com `altura` mm na vertical da imagem."""
    ren, win = _cena(assy, size)
    ren.GradientBackgroundOff()
    ren.SetBackground(*fundo)
    cam = ren.GetActiveCamera()
    cam.ParallelProjectionOn()
    cam.SetFocalPoint(*foco)
    cam.SetPosition(*(f + 600 * d for f, d in zip(foco, direcao)))
    cam.SetViewUp(0, 0, 1)
    cam.SetParallelScale(altura / 2)
    ren.ResetCameraClippingRange()
    _salvar(win, path)
