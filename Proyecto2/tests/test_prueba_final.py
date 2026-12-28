from csv import DictReader
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pytest

from agentes import AgenteAleatorio, AgenteQLearning, AgenteSARSA
from entorno import Simulador
from entorno.trazabilidad import trazar_temporada
from experimentos import ConfiguracionEntrenamiento
from experimentos import prueba_final
from servicios import ModeloEntrenado, guardar_modelo


def test_protocolo_reserva_exactamente_las_semillas_de_prueba() -> None:
    assert tuple(prueba_final.SEMILLAS_PRUEBA) == tuple(range(200000, 200100))
    assert prueba_final.DESPLAZAMIENTO_ALEATORIO == 300000


def test_traza_recompensa_terminal_y_conserva_el_clima_del_dia_procesado() -> None:
    simulador = Simulador(climas=[0, 1] + [0] * 88)

    def no_regar(estado):
        assert not estado.terminado
        return 0

    traza = list(trazar_temporada(simulador, no_regar))
    assert traza[0].estado_inicial.clima == 0
    assert traza[0].resultado.estado.clima == 1
    assert traza[-1].resultado.estado.terminado
    assert traza[-1].resultado.estado.salud == 0
    assert traza[-1].resultado.recompensa == -40
    assert sum(dia.resultado.recompensa for dia in traza) == simulador.estado.recompensa_acumulada
    assert sum(dia.riego_mm for dia in traza) == simulador.estado.agua_acumulada == 0
    assert list(trazar_temporada(simulador, no_regar)) == []


def test_prueba_final_exporta_y_no_modifica_modelos(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Modelos sintéticos: esta prueba no necesita entrenar ni gastar semillas reservadas.
    semillas = range(91000, 91002)
    monkeypatch.setattr(prueba_final, "SEMILLAS_PRUEBA", semillas)
    modelos = tmp_path / "modelos"
    modelos.mkdir()
    seleccion = {}
    for algoritmo in ("q_learning", "sarsa"):
        configuracion = ConfiguracionEntrenamiento(algoritmo, "C2")
        agente = configuracion.crear_agente()
        agente.tabla_q[..., 1:3] = 7
        ruta = f"modelos/{algoritmo}_C2.json"
        guardar_modelo(tmp_path / ruta, ModeloEntrenado(configuracion, agente))
        seleccion[algoritmo] = {"identificador": "C2", "modelo": ruta}
    (modelos / "seleccionados.json").write_text(json.dumps(seleccion), encoding="utf-8")
    originales = {ruta: sha256(ruta.read_bytes()).hexdigest() for ruta in modelos.iterdir()}

    cargar = prueba_final.cargar_modelo
    cargados = []

    def observar_carga(ruta):
        modelo = cargar(ruta)
        agente = modelo.agente
        cargados.append((agente, agente.tabla_q.copy(), agente.epsilon, agente._generador.getstate()))
        return modelo

    def prohibir_actualizacion(*args, **kwargs):
        pytest.fail("No se debe aprender durante la prueba final.")

    monkeypatch.setattr(prueba_final, "cargar_modelo", observar_carga)
    for clase in (AgenteQLearning, AgenteSARSA):
        monkeypatch.setattr(clase, "actualizar", prohibir_actualizacion)

    resumenes = prueba_final.ejecutar_prueba_final(tmp_path)
    assert len(resumenes) == 5
    for agente, tabla, epsilon, generador in cargados:
        np.testing.assert_array_equal(agente.tabla_q, tabla)
        assert agente.epsilon == epsilon
        assert agente._generador.getstate() == generador
    assert originales == {ruta: sha256(ruta.read_bytes()).hexdigest() for ruta in modelos.iterdir()}

    salida = tmp_path / "resultados" / "prueba_final"
    with (salida / "temporadas.csv").open(encoding="utf-8", newline="") as archivo:
        filas = list(DictReader(archivo))
    assert len(filas) == 10
    for resumen in resumenes:
        grupo = [fila for fila in filas if fila["agente"] == resumen.agente]
        assert [int(fila["semilla_climatica"]) for fila in grupo] == list(semillas)
        assert resumen.supervivencia_porcentaje == 50 * sum(fila["supervivencia"] == "True" for fila in grupo)
        for fila in grupo:
            if resumen.agente in ("Q-Learning C2", "SARSA C2", "Riego fijo"):
                assert int(fila["agua_acumulada"]) == 5 * int(fila["dias_ejecutados"])
            if resumen.agente == "Aleatorio":
                semilla = int(fila["semilla_climatica"])
                aleatorio = AgenteAleatorio(semilla + 300000)
                simulador = Simulador(semilla)
                for _ in trazar_temporada(simulador, aleatorio.seleccionar_accion):
                    pass
                assert int(fila["semilla_aleatoria"]) == semilla + 300000
                assert float(fila["recompensa_total"]) == simulador.estado.recompensa_acumulada
    with (salida / "resumen.csv").open(encoding="utf-8", newline="") as archivo:
        assert len(list(DictReader(archivo))) == 5
    protocolo = json.loads((salida / "protocolo.json").read_text(encoding="utf-8"))
    assert protocolo["temporadas_ejecutadas"] == 10
    assert protocolo["politica_modelos"]["epsilon_efectivo"] == 0
    assert {ruta.name for ruta in salida.glob("*.png")} == {
        "comparacion_agentes.png", "crecimiento_vs_agua.png",
    }
