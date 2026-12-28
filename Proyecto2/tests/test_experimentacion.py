from csv import DictReader
import json
from pathlib import Path

import numpy as np

from experimentos.configuraciones import configuraciones_experimentales
from experimentos.experimentacion import ejecutar_experimento
from servicios import cargar_modelo


def test_seis_configuraciones_y_agentes_independientes() -> None:
    configuraciones = configuraciones_experimentales()
    assert [(configuracion.algoritmo, configuracion.identificador) for configuracion in configuraciones] == [
        (algoritmo, clave) for algoritmo in ("q_learning", "sarsa") for clave in ("C1", "C2", "C3")
    ]
    agentes = [configuracion.crear_agente() for configuracion in configuraciones]
    assert [(agente.alpha, agente.gamma) for agente in agentes] == [(0.1, 0.95), (0.2, 0.95), (0.1, 0.99)] * 2
    for configuracion, agente in zip(configuraciones, agentes, strict=True):
        assert configuracion.episodios == 2000
        assert configuracion.semilla_agente == 202200147
        assert (agente.epsilon, agente.epsilon_minimo, agente.decaimiento) == (1.0, 0.05, 0.995)
        assert np.count_nonzero(agente.tabla_q) == 0
    agentes[0].tabla_q.fill(1)
    agentes[0]._generador.random()
    assert all(np.count_nonzero(agente.tabla_q) == 0 for agente in agentes[1:])
    assert agentes[1]._generador.getstate() == agentes[-1]._generador.getstate()
    assert agentes[0]._generador.getstate() != agentes[1]._generador.getstate()


def test_experimento_exporta_modelos_csv_manifestos_y_png(tmp_path: Path) -> None:
    resumenes = ejecutar_experimento(tmp_path, episodios=2)
    resultados = tmp_path / "resultados"
    entrenamiento = _leer_csv(resultados / "entrenamiento" / "episodios.csv")
    validacion = _leer_csv(resultados / "validacion" / "temporadas.csv")
    resumen = _leer_csv(resultados / "validacion" / "resumen.csv")
    assert (len(entrenamiento), len(validacion), len(resumen)) == (12, 600, 6)
    assert {int(fila["semilla_climatica"]) for fila in entrenamiento} == {0, 1}
    assert {int(fila["semilla_climatica"]) for fila in validacion} == set(range(100000, 100100))
    seleccion = json.loads((tmp_path / "modelos" / "seleccionados.json").read_text(encoding="utf-8"))
    protocolo = json.loads((resultados / "protocolo.json").read_text(encoding="utf-8"))
    assert len(protocolo["configuraciones"]) == 6
    assert protocolo["episodios_ejecutados"] == 12
    assert protocolo["temporadas_validadas"] == 600
    assert protocolo["semillas_climaticas_entrenamiento"] == [0, 1]
    assert protocolo["semillas_climaticas_validacion"] == list(range(100000, 100100))
    assert protocolo["segundos_ejecucion"] >= protocolo["segundos_entrenamiento"] > 0
    for fila in resumenes:
        modelo = cargar_modelo(tmp_path / "modelos" / f"{fila.algoritmo}_{fila.identificador}.json")
        assert modelo.configuracion.episodios == 2
        assert np.count_nonzero(modelo.agente.tabla_q) > 0
    for algoritmo, datos in seleccion.items():
        assert datos["recompensa_promedio"] == max(
            fila.recompensa_promedio for fila in resumenes if fila.algoritmo == algoritmo
        )
        assert cargar_modelo(tmp_path / datos["modelo"]).configuracion.identificador == datos["identificador"]
    graficas = sorted((resultados / "graficas").glob("*.png"))
    assert len(graficas) == 4
    assert all(ruta.read_bytes().startswith(b"\x89PNG\r\n\x1a\n") for ruta in graficas)


def _leer_csv(ruta: Path) -> list[dict[str, str]]:
    with ruta.open(encoding="utf-8", newline="") as archivo:
        return list(DictReader(archivo))
