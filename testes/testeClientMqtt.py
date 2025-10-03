#!/usr/bin/env python3
import time
import json
import paho.mqtt.client as mqtt
import threading
from datetime import datetime

BROKER_HOST = "127.0.0.1"
BROKER_PORT = 1883
MACHINE_ID = "machine001"
BASE_TOPIC = "factory"

class MqttClientApp:
    def __init__(self):
        self.client = mqtt.Client(client_id=f"test_client_{int(time.time())}")
        self.connected = False
        self.latest_data = {}
        self._lock = threading.Lock()
        
        # Callbacks
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.on_disconnect = self._on_disconnect

    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            self.connected = True
            print(f"Conectado ao broker MQTT em {BROKER_HOST}:{BROKER_PORT}")
            
            # Subscreve a todos os dados da máquina
            topic_pattern = f"{BASE_TOPIC}/{MACHINE_ID}/#"
            client.subscribe(topic_pattern, qos=1)
            print(f"Subscrito aos topics: {topic_pattern}")
        else:
            print(f"Falha na conexão: código {rc}")

    def _on_disconnect(self, client, userdata, rc):
        self.connected = False
        print("Desconectado do broker MQTT")

    def _on_message(self, client, userdata, msg):
        try:
            topic = msg.topic
            payload = json.loads(msg.payload.decode())
            
            # Extrai nome da variável do topic
            var_name = topic.split('/')[-1]
            
            with self._lock:
                self.latest_data[var_name] = payload.get('value')
                
        except Exception as e:
            print(f"Erro ao processar mensagem: {e}")

    def get_snapshot(self):
        """Retorna snapshot dos valores atuais (similar ao OPC UA)"""
        with self._lock:
            return self.latest_data.copy()

def main():
    client_app = MqttClientApp()
    
    try:
        client_app.client.connect(BROKER_HOST, BROKER_PORT, 60)
        client_app.client.loop_start()
        
        # Aguarda dados iniciais
        print("Aguardando dados iniciais...")
        time.sleep(3)
        
        while True:
            valores = client_app.get_snapshot()
            if valores:
                print("Snapshot MQTT:", valores)
            else:
                print("Nenhum dado recebido ainda...")
            time.sleep(2)
            
    except KeyboardInterrupt:
        print("Cliente encerrado.")
    finally:
        client_app.client.loop_stop()
        client_app.client.disconnect()

if __name__ == "__main__":
    main()
