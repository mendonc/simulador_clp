import time
import json
import math
import random
import threading
from datetime import datetime
from typing import Optional, Dict, Any
import paho.mqtt.client as mqtt

class FactoryMqttSimulator:
    """
    Simulador MQTT que publica 12 variáveis de máquina industrial:
    - Topics hierárquicos: factory/{machine_id}/{category}/{sensor}
    - Payload JSON com timestamp e metadados
    - QoS configurável e retain para status
    """
    
    def __init__(
        self,
        broker_host: str = "localhost",
        broker_port: int = 1883,
        machine_id: str = "machine001",
        base_topic: str = "factory",
        update_period_s: float = 5.0,
        qos: int = 1,
        verbose: bool = True
    ):
        self.broker_host = broker_host
        self.broker_port = broker_port
        self.machine_id = machine_id
        self.base_topic = base_topic
        self.update_period_s = update_period_s
        self.qos = qos
        self.verbose = verbose
        
        self._client: Optional[mqtt.Client] = None
        self._thread: Optional[threading.Thread] = None
        self._stop_evt = threading.Event()
        self._connected = False
        
    def start(self) -> None:
        if self._client is not None:
            return
            
        # Configura cliente MQTT
        self._client = mqtt.Client(client_id=f"factory_sim_{self.machine_id}")
        self._client.on_connect = self._on_connect
        self._client.on_disconnect = self._on_disconnect
        
        # Will message para indicar quando máquina ficar offline
        will_topic = f"{self.base_topic}/{self.machine_id}/status/online"
        self._client.will_set(will_topic, json.dumps({
            "online": False, 
            "timestamp": datetime.utcnow().isoformat()
        }), qos=self.qos, retain=True)
        
        # Conecta ao broker
        try:
            self._client.connect(self.broker_host, self.broker_port, 60)
            self._client.loop_start()
            
            if self.verbose:
                print(f"[{datetime.now().isoformat(timespec='seconds')}] "
                      f"MQTT conectando a {self.broker_host}:{self.broker_port}")
                      
        except Exception as e:
            print(f"Erro ao conectar MQTT: {e}")
            return
            
        # Inicia thread de simulação
        self._stop_evt.clear()
        self._thread = threading.Thread(target=self._simulation_loop, daemon=True)
        self._thread.start()
        
    def stop(self) -> None:
        self._stop_evt.set()
        
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
            
        if self._client:
            # Publica status offline antes de desconectar
            self._publish_online_status(False)
            self._client.loop_stop()
            self._client.disconnect()
            self._client = None
            
        if self.verbose:
            print("MQTT Simulator parado.")
            
    def snapshot(self) -> Dict[str, Any]:
        """Retorna valores atuais (simulados na hora para demo)"""
        t = time.time()
        return {
            "machine_status": 1,
            "alarm_code": 0,
            "temperature_c": 24.0 + 3.0 * math.sin(t/30) + random.uniform(-0.2, 0.2),
            "pressure_bar": 1.10 + 0.20 * math.sin(t/20) + random.uniform(-0.02, 0.02),
            "spindle_rpm": int(1450 + 120 * math.sin(t/15) + random.uniform(-10, 10)),
            "power_kw": 5.0 + 0.8 * math.sin(t/18) + random.uniform(-0.1, 0.1),
            "vibration_mm_s": 1.20 + 0.30 * math.sin(t/25) + random.uniform(-0.05, 0.05),
            "throughput_uph": max(0, int(110 + 20 * math.sin(t/40) + random.uniform(-5, 5))),
            "scrap_rate_ppm": max(0, int(700 + 200 * math.sin(t/45) + random.uniform(-50, 50))),
            "oil_level_pct": min(100, max(0, int(84 + 4 * math.sin(t/100) + random.uniform(-1, 1)))),
            "motor_current_a": 8.0 + 1.0 * math.sin(t/22) + random.uniform(-0.2, 0.2),
            "humidity_pct": min(100, max(0, int(50 + 10 * math.sin(t/60) + random.uniform(-2, 2))))
        }
        
    # -------------- Internals --------------
    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            self._connected = True
            if self.verbose:
                print(f"MQTT conectado! Publicando em {self.base_topic}/{self.machine_id}/...")
            # Publica status online
            self._publish_online_status(True)
        else:
            print(f"Falha na conexão MQTT: {rc}")
            
    def _on_disconnect(self, client, userdata, rc):
        self._connected = False
        if self.verbose:
            print("MQTT desconectado")
            
    def _publish_online_status(self, online: bool):
        """Publica status online/offline com retain=True"""
        topic = f"{self.base_topic}/{self.machine_id}/status/online"
        payload = {
            "online": online,
            "timestamp": datetime.utcnow().isoformat(),
            "machine_id": self.machine_id
        }
        self._publish(topic, payload, retain=True)
        
    def _publish(self, topic: str, payload: Dict[str, Any], retain: bool = False):
        """Publica payload como JSON"""
        if not self._connected or not self._client:
            return
            
        json_payload = json.dumps(payload)
        try:
            self._client.publish(topic, json_payload, qos=self.qos, retain=retain)
        except Exception as e:
            if self.verbose:
                print(f"Erro ao publicar {topic}: {e}")
                
    def _simulation_loop(self):
        """Loop principal de simulação"""
        next_tick = time.time() + self.update_period_s
        
        while not self._stop_evt.is_set():
            # Espera próximo ciclo
            wait_s = max(0.05, next_tick - time.time())
            self._stop_evt.wait(wait_s)
            if self._stop_evt.is_set():
                break
            next_tick += self.update_period_s
            
            if not self._connected:
                continue
                
            # Gera e publica dados atuais
            data = self.snapshot()
            timestamp = datetime.utcnow().isoformat()
            
            # Publica cada variável em seu próprio topic
            for key, value in data.items():
                category = "status" if key in ["machine_status", "alarm_code"] else "sensors"
                topic = f"{self.base_topic}/{self.machine_id}/{category}/{key}"
                
                payload = {
                    "value": value,
                    "timestamp": timestamp,
                    "machine_id": self.machine_id,
                    "unit": self._get_unit(key)
                }
                
                # Status messages com retain para persistir estado
                retain = (category == "status")
                self._publish(topic, payload, retain=retain)
                
            if self.verbose:
                print(f"[{datetime.now().isoformat(timespec='seconds')}] "
                      f"MQTT: {len(data)} variáveis publicadas")
                      
    def _get_unit(self, var_name: str) -> str:
        """Retorna unidade da variável"""
        units = {
            "machine_status": "enum",
            "alarm_code": "code", 
            "temperature_c": "°C",
            "pressure_bar": "bar",
            "spindle_rpm": "rpm", 
            "power_kw": "kW",
            "vibration_mm_s": "mm/s",
            "throughput_uph": "units/h",
            "scrap_rate_ppm": "ppm",
            "oil_level_pct": "%",
            "motor_current_a": "A",
            "humidity_pct": "%"
        }
        return units.get(var_name, "")
