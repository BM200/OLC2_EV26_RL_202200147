from dataclasses import replace
from random import Random, getstate

import pytest

from agentes import Agente, AgenteAleatorio, AgenteRiegoFijo, AgenteRiegoPorUmbral
from entorno import Estado, Simulador
from entorno.configuracion import DIAS_EPISODIO


def test_agente_aleatorio_solo_genera_acciones_validas() -> None:
    agente = AgenteAleatorio(147)
    estado = Estado(dia=1, clima=0)
    assert {agente.seleccionar_accion(estado) for _ in range(100)} == {0, 1, 2, 3}


def test_agente_aleatorio_reproduce_su_secuencia_con_la_misma_semilla() -> None:
    estado = Estado(dia=1, clima=0)
    primero = AgenteAleatorio(300147)
    segundo = AgenteAleatorio(300147)
    esperado = Random(300147)
    for _ in range(100):
        assert primero.seleccionar_accion(estado) == segundo.seleccionar_accion(
            estado
        ) == esperado.randrange(4)


def test_agente_aleatorio_no_altera_el_clima_ni_el_generador_global() -> None:
    semilla_climatica = 147
    clima_esperado = Random(semilla_climatica).choices(
        [0, 1, 2, 3], weights=[45, 30, 15, 10], k=DIAS_EPISODIO
    )
    simulador = Simulador(semilla_climatica)
    estado_global = getstate()
    agente = AgenteAleatorio(semilla_climatica + 300000)
    for clima in clima_esperado:
        estado = simulador.estado
        assert estado.clima == clima
        agente.seleccionar_accion(estado)
        # Controlar el riego de esta prueba para observar el calendario completo.
        riego_controlado = (2, 1, 0, 0)[clima] if estado.humedad < 60 else 0
        simulador.paso(riego_controlado)

    assert simulador.estado.dia == DIAS_EPISODIO
    assert simulador.estado.terminado
    assert getstate() == estado_global


@pytest.mark.parametrize("humedad", [0, 29, 44, 45, 75, 100])
def test_agente_fijo_siempre_devuelve_accion_uno(humedad: int) -> None:
    agente = AgenteRiegoFijo()
    for clima in range(4):
        assert agente.seleccionar_accion(Estado(dia=1, clima=clima, humedad=humedad)) == 1


@pytest.mark.parametrize(
    ("humedad", "accion"), [(0, 2), (29, 2), (44, 2), (45, 0), (75, 0), (100, 0)]
)
def test_agente_por_umbral_usa_la_humedad_exacta(humedad: int, accion: int) -> None:
    estado = Estado(dia=1, clima=0, humedad=humedad)
    assert AgenteRiegoPorUmbral().seleccionar_accion(estado) == accion


@pytest.mark.parametrize(
    "agente",
    [AgenteAleatorio(300147), AgenteRiegoFijo(), AgenteRiegoPorUmbral()],
    ids=["aleatorio", "fijo", "umbral"],
)
def test_temporada_desde_el_inicio_hasta_el_estado_terminal(agente: Agente) -> None:
    simulador = Simulador(147)
    for dia in range(1, DIAS_EPISODIO + 1):
        estado = simulador.estado
        assert estado.dia == dia
        assert not estado.terminado
        copia = replace(estado)
        accion = agente.seleccionar_accion(estado)
        assert estado == copia
        resultado = simulador.paso(accion)
        assert resultado.dia_procesado == dia
        if resultado.estado.terminado:
            break

    final = simulador.estado
    assert final.terminado
    assert final.dia == dia
    assert final.salud == 0 or dia == DIAS_EPISODIO
    with pytest.raises(RuntimeError):
        simulador.paso(0)
