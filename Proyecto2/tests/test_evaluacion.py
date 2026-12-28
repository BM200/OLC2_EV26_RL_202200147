from dataclasses import replace

import numpy as np
import pytest

from experimentos import ConfiguracionEntrenamiento, entrenar, validar_configuracion
from experimentos.configuraciones import SEMILLAS_VALIDACION
from experimentos.evaluacion import (
    RegistroValidacion,
    resumir_validacion,
    seleccionar_configuraciones,
)


@pytest.mark.parametrize("algoritmo", ["q_learning", "sarsa"])
def test_validacion_reservada_voraz_y_sin_mutaciones(algoritmo: str) -> None:
    resultado = entrenar(ConfiguracionEntrenamiento(algoritmo, "C1", episodios=1))
    agente = resultado.agente
    estado_azar = agente._generador.getstate()
    tabla = agente.tabla_q.copy()
    hiperparametros = (agente.alpha, agente.gamma, agente.epsilon, agente.epsilon_minimo, agente.decaimiento)
    registros = validar_configuracion(resultado)
    semillas = [registro.semilla_climatica for registro in registros]
    assert semillas == list(SEMILLAS_VALIDACION) == list(range(100000, 100100))
    assert set(semillas).isdisjoint(range(100000))
    np.testing.assert_array_equal(agente.tabla_q, tabla)
    assert agente._generador.getstate() == estado_azar
    assert hiperparametros == (
        agente.alpha, agente.gamma, agente.epsilon, agente.epsilon_minimo, agente.decaimiento
    )

    # Tabla empatada y epsilon=1: un validador voraz debe regar siempre 0 mm.
    agente.tabla_q.fill(0)
    agente.epsilon = 1
    assert all(registro.agua_acumulada == 0 for registro in validar_configuracion(resultado))


def test_promedios_incluyen_muertes_y_seleccion_desempata_por_identificador() -> None:
    sobrevive = RegistroValidacion("q_learning", "C2", 100000, 100, 80, 100, 200, True, 60, 90)
    muere = RegistroValidacion("q_learning", "C2", 100001, -40, 10, 0, 20, False, 4, 15)
    c2 = resumir_validacion((sobrevive, muere))
    assert c2.temporadas == 2
    assert c2.recompensa_promedio == 30
    assert c2.crecimiento_promedio == 45
    assert c2.salud_promedio == 50
    assert c2.agua_promedio == 110
    assert c2.supervivencia_porcentaje == 50
    assert c2.dias_optimos_promedio == 32
    assert c2.dias_ejecutados_promedio == 52.5

    c1 = replace(c2, identificador="C1")
    c3 = replace(c2, identificador="C3", recompensa_promedio=29, supervivencia_porcentaje=100)
    sarsa = replace(c3, algoritmo="sarsa")
    assert seleccionar_configuraciones((c2, c3, sarsa, c1)) == {"q_learning": c1, "sarsa": sarsa}
