# simuladores/sumuladorModbusTCP.py
import time
import math
import random
import threading
from datetime import datetime
from typing import Optional, List
from pyModbusTCP.server import ModbusServer


__all__ = ["FactoryModbusSimulator"]


class FactoryModbusSimulator:
    """
    Simulador Modbus TCP (pyModbusTCP)
    - Holding Registers 0..11 (40001..40012)
    - HR 0 e 1 fixos (status/alarme)
    - HR 2..11 dinâmicos (atualizados a cada update_period_s)
    """

    def __init__(self, host: str = "0.0.0.0", port: int = 5020, update_period_s: float = 5.0, verbose: bool = True):
        self.host = host
        self.port = port
        self.update_period_s = update_period_s
        self.verbose = verbose

        self._server: Optional[ModbusServer] = None
        self._thread: Optional[threading.Thread] = None
        self._stop_evt = threading.Event()
        self._lock = threading.Lock()

    # ---------------- Public API ----------------
    def start(self) -> None:
        if self._server is not None:
            return  # já está iniciado

        self._server = ModbusServer(host=self.host, port=self.port, no_block=True)
        self._server.start()
        db = self._server.data_bank

        # Inicializa 12 registradores: 0..11
        init_vals = [
            1,    # 0 machine_status (RUNNING)
            0,    # 1 alarm_code
            250,  # 2 temperature (25.0°C *10)
            120,  # 3 pressure (1.20 bar *100)
            1500, # 4 rpm
            55,   # 5 power (5.5 kW *10)
            130,  # 6 vibration (1.30 *100)
            120,  # 7 throughput
            800,  # 8 scrap ppm
            85,   # 9 oil %
            840,  # 10 current (8.4 A *10)
            55    # 11 humidity %
        ]
        with self._lock:
            db.set_holding_registers(0, init_vals)

        if self.verbose:
            print(f"[{datetime.now().isoformat(timespec='seconds')}] Modbus em {self.host}:{self.port}")
            print("HR 0..11 prontos; HR 2..11 atualizados a cada 5s.")

        # inicia thread de atualização
        self._stop_evt.clear()
        self._thread = threading.Thread(target=self._update_loop, name="modbus-sim-loop", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_evt.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        if self._server:
            self._server.stop()
            self._server = None
        if self.verbose:
            print("Simulador parado.")

    def snapshot(self, count: int = 12) -> List[int]:
        """Retorna uma lista com os primeiros 'count' HRs (default 12)."""
        db = self._require_db()
        with self._lock:
            vals = db.get_holding_registers(0, count)
        return vals or [0] * count

    # ---------------- Internals ----------------
    def _require_db(self):
        if not self._server:
            raise RuntimeError("Servidor não iniciado. Chame start().")
        return self._server.data_bank

    def _update_loop(self):
        db = self._require_db()
        next_tick = time.time() + self.update_period_s

        while not self._stop_evt.is_set():
            # espera até o próximo ciclo
            wait_s = max(0.05, next_tick - time.time())
            self._stop_evt.wait(wait_s)
            if self._stop_evt.is_set():
                break
            next_tick += self.update_period_s

            # gera 10 valores dinâmicos (para HR 2..11)
            t = time.time()
            temperature_c    = int((24.0 + 3.0 * math.sin(t/30) + random.uniform(-0.2, 0.2)) * 10)
            pressure_bar     = int((1.10 + 0.20 * math.sin(t/20) + random.uniform(-0.02, 0.02)) * 100)
            spindle_rpm      = int(1450 + 120 * math.sin(t/15) + random.uniform(-10, 10))
            power_kw         = int((5.0 + 0.8 * math.sin(t/18) + random.uniform(-0.1, 0.1)) * 10)
            vibration        = int((1.20 + 0.30 * math.sin(t/25) + random.uniform(-0.05, 0.05)) * 100)
            throughput_uph   = max(0, int(110 + 20 * math.sin(t/40) + random.uniform(-5, 5)))
            scrap_ppm        = max(0, int(700 + 200 * math.sin(t/45) + random.uniform(-50, 50)))
            oil_pct          = min(100, max(0, int(84 + 4 * math.sin(t/100) + random.uniform(-1, 1))))
            motor_current_a  = int((8.0 + 1.0 * math.sin(t/22) + random.uniform(-0.2, 0.2)) * 10)
            humidity_pct     = min(100, max(0, int(50 + 10 * math.sin(t/60) + random.uniform(-2, 2))))

            values = [
                temperature_c, pressure_bar, spindle_rpm, power_kw, vibration,
                throughput_uph, scrap_ppm, oil_pct, motor_current_a, humidity_pct
            ]

            with self._lock:
                # Atualiza HR 2..11 (10 registradores)
                db.set_holding_registers(2, values)

            if self.verbose:
                print(f"[{datetime.now().isoformat(timespec='seconds')}] HR 2..11 atualizados.")
