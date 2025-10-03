#!/usr/bin/env python3
import time
import math
import random
import threading
from datetime import datetime
from typing import Optional, Dict, Any, List

from opcua import ua, Server


class FactoryOpcUaSimulator:
    """
    Servidor OPC UA que expõe 12 variáveis:
      - machine_status (Int16)    -> 0=STOPPED, 1=RUNNING
      - alarm_code (Int16)
      - temperature_c (Float)     -> °C (dinâmico)
      - pressure_bar (Float)      -> bar (dinâmico)
      - spindle_rpm (Int32)       -> rpm (dinâmico)
      - power_kw (Float)          -> kW (dinâmico)
      - vibration_mm_s (Float)    -> mm/s (dinâmico)
      - throughput_uph (Int32)    -> unid/h (dinâmico)
      - scrap_rate_ppm (Int32)    -> ppm (dinâmico)
      - oil_level_pct (Int16)     -> % (dinâmico)
      - motor_current_a (Float)   -> A (dinâmico)
      - humidity_pct (Int16)      -> % (dinâmico)

    Atualiza 10 variáveis dinâmicas a cada `update_period_s` (default 5s).
    """

    def __init__(
        self,
        endpoint: str = "opc.tcp://0.0.0.0:4840/freeopcua/server/",
        namespace_uri: str = "urn:factory:simulator",
        update_period_s: float = 5.0,
        verbose: bool = True,
    ):
        self.endpoint = endpoint
        self.namespace_uri = namespace_uri
        self.update_period_s = update_period_s
        self.verbose = verbose

        self._server: Optional[Server] = None
        self._idx: Optional[int] = None
        self._vars: Dict[str, Any] = {}
        self._thread: Optional[threading.Thread] = None
        self._stop_evt = threading.Event()

    # -------------- API pública --------------
    def start(self) -> None:
        if self._server is not None:
            return

        server = Server()
        server.set_endpoint(self.endpoint)
        server.set_server_name("Factory Machine OPC UA Simulator")

        # Namespace
        idx = server.register_namespace(self.namespace_uri)

        # Raiz de objetos
        objects = server.get_objects_node()
        machine = objects.add_object(idx, "Machine")

        # Variáveis (2 fixas + 10 dinâmicas)
        # Tipos UA selecionados de acordo com a grandeza
        self._vars = {
            "machine_status": machine.add_variable(idx, "machine_status", 1, ua.VariantType.Int16),
            "alarm_code": machine.add_variable(idx, "alarm_code", 0, ua.VariantType.Int16),

            "temperature_c": machine.add_variable(idx, "temperature_c", 25.0, ua.VariantType.Float),
            "pressure_bar": machine.add_variable(idx, "pressure_bar", 1.20, ua.VariantType.Float),
            "spindle_rpm": machine.add_variable(idx, "spindle_rpm", 1500, ua.VariantType.Int32),
            "power_kw": machine.add_variable(idx, "power_kw", 5.5, ua.VariantType.Float),
            "vibration_mm_s": machine.add_variable(idx, "vibration_mm_s", 1.30, ua.VariantType.Float),
            "throughput_uph": machine.add_variable(idx, "throughput_uph", 120, ua.VariantType.Int32),
            "scrap_rate_ppm": machine.add_variable(idx, "scrap_rate_ppm", 800, ua.VariantType.Int32),
            "oil_level_pct": machine.add_variable(idx, "oil_level_pct", 85, ua.VariantType.Int16),
            "motor_current_a": machine.add_variable(idx, "motor_current_a", 8.4, ua.VariantType.Float),
            "humidity_pct": machine.add_variable(idx, "humidity_pct", 55, ua.VariantType.Int16),
        }

        # Permite escrita (se desejar alterar por cliente)
        for v in self._vars.values():
            v.set_writable()

        # Inicia servidor
        server.start()
        self._server = server
        self._idx = idx

        if self.verbose:
            print(f"[{datetime.now().isoformat(timespec='seconds')}] OPC UA em {self.endpoint}")
            print(f"Namespace URI: {self.namespace_uri}")

        # Inicia o loop de atualização em thread
        self._stop_evt.clear()
        self._thread = threading.Thread(target=self._update_loop, name="opcua-sim-loop", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_evt.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        if self._server:
            self._server.stop()
            self._server = None
        if self.verbose:
            print("OPC UA Simulator parado.")

    def snapshot(self) -> Dict[str, Any]:
        """Retorna um dicionário com os 12 valores atuais."""
        if not self._server:
            raise RuntimeError("Servidor não iniciado. Chame start().")
        out = {}
        for k, node in self._vars.items():
            try:
                out[k] = node.get_value()
            except Exception:
                out[k] = None
        return out

    # -------------- Internos --------------
    def _update_loop(self):
        # Atualiza somente as variáveis dinâmicas;
        # você pode também recalcular machine_status/alarm_code se quiser.
        next_tick = time.time() + self.update_period_s

        while not self._stop_evt.is_set():
            wait_s = max(0.05, next_tick - time.time())
            self._stop_evt.wait(wait_s)
            if self._stop_evt.is_set():
                break
            next_tick += self.update_period_s

            t = time.time()
            # Dinâmicos:
            temperature_c   = 24.0 + 3.0 * math.sin(t / 30.0) + random.uniform(-0.2, 0.2)
            pressure_bar    = 1.10 + 0.20 * math.sin(t / 20.0) + random.uniform(-0.02, 0.02)
            spindle_rpm     = int(1450 + 120 * math.sin(t / 15.0) + random.uniform(-10, 10))
            power_kw        = 5.0 + 0.8 * math.sin(t / 18.0) + random.uniform(-0.1, 0.1)
            vibration       = 1.20 + 0.30 * math.sin(t / 25.0) + random.uniform(-0.05, 0.05)
            throughput_uph  = max(0, int(110 + 20 * math.sin(t / 40.0) + random.uniform(-5, 5)))
            scrap_ppm       = max(0, int(700 + 200 * math.sin(t / 45.0) + random.uniform(-50, 50)))
            oil_pct         = min(100, max(0, int(84 + 4 * math.sin(t / 100.0) + random.uniform(-1, 1))))
            motor_current_a = 8.0 + 1.0 * math.sin(t / 22.0) + random.uniform(-0.2, 0.2)
            humidity_pct    = min(100, max(0, int(50 + 10 * math.sin(t / 60.0) + random.uniform(-2, 2))))

            # Atualiza nós UA
            try:
                self._vars["temperature_c"].set_value(ua.Variant(temperature_c, ua.VariantType.Float))
                self._vars["pressure_bar"].set_value(ua.Variant(pressure_bar, ua.VariantType.Float))
                self._vars["spindle_rpm"].set_value(ua.Variant(spindle_rpm, ua.VariantType.Int32))
                self._vars["power_kw"].set_value(ua.Variant(power_kw, ua.VariantType.Float))
                self._vars["vibration_mm_s"].set_value(ua.Variant(vibration, ua.VariantType.Float))
                self._vars["throughput_uph"].set_value(ua.Variant(throughput_uph, ua.VariantType.Int32))
                self._vars["scrap_rate_ppm"].set_value(ua.Variant(scrap_ppm, ua.VariantType.Int32))
                self._vars["oil_level_pct"].set_value(ua.Variant(oil_pct, ua.VariantType.Int16))
                self._vars["motor_current_a"].set_value(ua.Variant(motor_current_a, ua.VariantType.Float))
                self._vars["humidity_pct"].set_value(ua.Variant(humidity_pct, ua.VariantType.Int16))

                # Se quiser, gere eventos de parada/alarme:
                # ex.: 1% chance de STOP
                if random.random() < 0.01:
                    self._vars["machine_status"].set_value(ua.Variant(0, ua.VariantType.Int16))
                    self._vars["alarm_code"].set_value(ua.Variant(101, ua.VariantType.Int16))
                else:
                    self._vars["machine_status"].set_value(ua.Variant(1, ua.VariantType.Int16))
                    self._vars["alarm_code"].set_value(ua.Variant(0, ua.VariantType.Int16))

                if self.verbose:
                    print(f"[{datetime.now().isoformat(timespec='seconds')}] OPC UA: variáveis dinâmicas atualizadas.")
            except Exception as e:
                if self.verbose:
                    print("Falha ao atualizar nós UA:", e)

