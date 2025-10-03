from time import sleep
from simuladores.simuladorModbusTCP import FactoryModbusSimulator
from simuladores.simuladorOpcua import FactoryOpcUaSimulator
from simuladores.simuladorMqtt import FactoryMqttSimulator  # Import do MQTT

def main():
    # Configurações centralizadas
    CONFIG = {
        "update_period": 5.0,
        "verbose": True,
        "modbus": {
            "host": "0.0.0.0",
            "port": 5020
        },
        "opcua": {
            "endpoint": "opc.tcp://0.0.0.0:4840/freeopcua/server/",
            "namespace": "urn:factory:simulator"
        },
        "mqtt": {
            "broker_host": "localhost",  # ou "broker.hivemq.com" para teste público
            "broker_port": 1883,
            "machine_id": "machine001",
            "base_topic": "factory"
        }
    }
    print("host")
    
    # Instancia simuladores com config
    modbus = FactoryModbusSimulator(
        host=CONFIG["modbus"]["host"],
        port=CONFIG["modbus"]["port"],
        update_period_s=CONFIG["update_period"],
        verbose=CONFIG["verbose"]
    )
    
    opcua = FactoryOpcUaSimulator(
        endpoint=CONFIG["opcua"]["endpoint"],
        namespace_uri=CONFIG["opcua"]["namespace"],
        update_period_s=CONFIG["update_period"],
        verbose=CONFIG["verbose"]
    )
    
    mqtt = FactoryMqttSimulator(
        broker_host=CONFIG["mqtt"]["broker_host"],
        broker_port=CONFIG["mqtt"]["broker_port"],
        machine_id=CONFIG["mqtt"]["machine_id"],
        base_topic=CONFIG["mqtt"]["base_topic"],
        update_period_s=CONFIG["update_period"],
        verbose=CONFIG["verbose"]
    )

    # Start todos os simuladores
    print("🚀 Iniciando simuladores...")
    modbus.start()
    opcua.start()
    mqtt.start()

    try:
        print("📊 Simuladores ativos. Pressione Ctrl+C para parar.")
        while True:
            # Snapshots para debug/console
            mb_vals = modbus.snapshot(12)
            ua_vals = opcua.snapshot()
            mqtt_vals = mqtt.snapshot()  # Dados MQTT
            
            print("="*60)
            print(f"📡 MODBUS HR[0..11]: {mb_vals}")
            print(f"🏭 OPC UA vars: {list(ua_vals.keys())}")  # só as chaves para não poluir
            print(f"📢 MQTT publishing to: factory/machine001/sensors/*")
            print(f"   - Temperature: {mqtt_vals['temperature_c']:.1f}°C")
            print(f"   - Pressure: {mqtt_vals['pressure_bar']:.2f} bar") 
            print(f"   - RPM: {mqtt_vals['spindle_rpm']} rpm")
            sleep(10)  # Aumentei para 10s para não poluir muito
            
    except KeyboardInterrupt:
        print("\n⏹️  Encerrando simuladores...")
    finally:
        # Parar todos com segurança
        print("🔄 Parando simuladores...")
        try:
            modbus.stop()
        except Exception as e:
            print(f"❌ Erro ao parar Modbus: {e}")
        
        try:
            opcua.stop()
        except Exception as e:
            print(f"❌ Erro ao parar OPC UA: {e}")
            
        try:
            mqtt.stop()
        except Exception as e:
            print(f"❌ Erro ao parar MQTT: {e}")
            
        print("✅ Todos os simuladores parados.")

if __name__ == "__main__":
    main()
