"""Agente SARSA tabular con una acción siguiente elegida por el llamador."""

from entorno import Estado, discretizar_estado

from .q_learning import _AgenteTabular


class AgenteSARSA(_AgenteTabular):
    """Actualiza Q con la acción que se ejecutará en el siguiente paso."""

    def actualizar(
        self,
        estado: Estado,
        accion: int,
        recompensa: float,
        siguiente_estado: Estado | None,
        siguiente_accion: int | None = None,
    ) -> None:
        """Actualiza una entrada Q sin elegir ni volver a sortear la acción siguiente.

        Para un sucesor no terminal, el llamador debe pasar la acción que
        ejecutará. Si el sucesor es terminal o None, la acción se ignora.
        """
        indice = self._indice_actual(estado, accion, recompensa)
        objetivo = recompensa
        if siguiente_estado is not None and not (
            siguiente_estado.terminado or siguiente_estado.salud == 0
        ):
            if siguiente_accion is None:
                raise ValueError("Una transición no terminal requiere la siguiente acción.")
            self._validar_accion(siguiente_accion)
            indice_siguiente = (*discretizar_estado(siguiente_estado), siguiente_accion)
            objetivo += self.gamma * float(self.tabla_q[indice_siguiente])
        self._actualizar_valor(indice, objetivo)
