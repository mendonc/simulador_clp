# Simuladores — Modbus TCP + OPC UA

Este projeto oferece dois simuladores simples e independentes para testes de integração:

* **Modbus TCP** (pyModbusTCP): 12 Holding Registers (40001–40012)
* **OPC UA** (python-opcua): 12 variáveis tipadas (Float/Int)
* **MQTT** (paho-mqtt): 12 topics hierárquicos com payload JSON

Ambos atualizam parâmetros a cada **5 segundos**.

---

## ✅ Pré‑requisitos

* Python 3.10+ (recomendado)
* Broker MQTT (ex: Mosquitto local ou broker público)
---

## 🚀 Setup rápido

```bash
# 1) Crie e ative a virtualenv
python -m venv venv
source venv/bin/activate   # Linux/macOS
# .\venv\Scripts\activate # Windows PowerShell

# 2) Instale as dependências
pip install -r requirements.txt

# 3) [Opcional] Instale e rode broker MQTT local
sudo apt install mosquitto mosquitto-clients  # Linux
# ou brew install mosquitto                   # macOS
# ou use broker público para testes

# 4) Rode os dois simuladores juntos
python main.py
```

> **Portas padrão**: Modbus em `5020`, OPC UA em `4840`e MQTT em `1883`.

---

## 🧩 Estrutura do projeto

```
Simulador/
├─ main.py                         # Sobe Modbus + OPC UA juntos
├─ Readme.md
├─ requirements.txt
├─ testes/
│  ├─ testeClientModbusTCP.py      # cliente de leitura Modbus 
│  ├─ testeClientOpcua.py          # cliente de leitura OPC UA 
   └─ testeClientMqtt.py           # cliente de leitura MQTT
└─ simuladores/
   ├─ __init__.py
   ├─ simuladorModbusTCP.py        # FactoryModbusSimulator
   ├─ simuladorOpcua.py            # FactoryOpcUaSimulator
   └─ simuladorMqtt.py             # FactoryMqttSimulator
```

````
Simulador/
├─ main.py                         # Sobe | Modbus | OPC UA | Mqtt | juntos
└─ simuladores/
├─ **init**.py
├─ simuladorModbusTCP.py        # FactoryModbusSimulator
├─ simuladorOpcua.py            # FactoryOpcUaSimulator
└─ simuladorMqtt.py             # FactoryMqttSimulator

````

## 🧪 Testes de cliente

> Os clientes **já existem** na pasta `testes/`. Basta rodar.

### 1) Cliente Modbus (leitura periódica)

Abra um novo terminal (com a venv ativa) e execute:

```bash
python testes/testeClientModbusTCP.py

```

### 2) Cliente OPC UA (leitura periódica)

Em outro terminal (com a venv ativa) execute:

```bash
python testes/testeClientOpcua.py
```

### 3) Cliente MQTT (subscrição em tempo real)

Em outro terminal (com a venv ativa) execute:


```bash
python testes/testeClientMqtt.py

```

Ou use ferramentas de linha de comando:


# Subscrever a todos os sensores
```bash
mosquitto_sub -h localhost -t "factory/machine001/sensors/+" -v
```

# Subscrever a tudo da máquina
```bash
mosquitto_sub -h localhost -t "factory/machine001/#" -v

```

### Output Esperado 

# Modbus TCP:
```bash

Leitura [0..11]: [1, 0, 245, 115, 1480, 52, 125, 115, 750, 84, 820, 52]
Leitura [0..11]: [1, 0, 248, 118, 1485, 54, 128, 118, 755, 85, 825, 53]
```
# OPC UA:
```bash

Snapshot OPC UA: {'machine_status': 1, 'alarm_code': 0, 'temperature_c': 24.8, ...}
Snapshot OPC UA: {'machine_status': 1, 'alarm_code': 0, 'temperature_c': 24.5, ...}
```
# MQTT:

```bash

Conectado ao broker MQTT em 127.0.0.1:1883
Subscrito aos topics: factory/machine001/#
Snapshot MQTT: {'machine_status': 1, 'alarm_code': 0, 'temperature_c': 24.3, ...}
```

## 📊 Mapas de parâmetros

### Estilo **Modbus TCP**

| Endereço Lógico | Endereço Interno (0-based) | Nome              | Tipo/Unidade    | Observação                |
| --------------- | -------------------------- | ----------------- | --------------- | ------------------------- |
| 40001           | 0                          | machine\_status   | `uint16`        | 0 = STOPPED, 1 = RUNNING  |
| 40002           | 1                          | alarm\_code       | `uint16`        | 0 = sem alarme, >0 código |
| 40003           | 2                          | temperature\_c    | `uint16` (x10)  | 0.1 °C por unidade        |
| 40004           | 3                          | pressure\_bar     | `uint16` (x100) | 0.01 bar por unidade      |
| 40005           | 4                          | spindle\_rpm      | `uint16`        | rotações por minuto       |
| 40006           | 5                          | power\_kw         | `uint16` (x10)  | 0.1 kW por unidade        |
| 40007           | 6                          | vibration\_mm\_s  | `uint16` (x100) | 0.01 mm/s por unidade     |
| 40008           | 7                          | throughput\_uph   | `uint16`        | unidades/hora             |
| 40009           | 8                          | scrap\_rate\_ppm  | `uint16`        | peças defeituosas (ppm)   |
| 40010           | 9                          | oil\_level\_pct   | `uint16`        | % nível de óleo (0–100)   |
| 40011           | 10                         | motor\_current\_a | `uint16` (x10)  | 0.1 A por unidade         |
| 40012           | 11                         | humidity\_pct     | `uint16`        | % umidade (0–100)         |

### Estilo **OPC UA**

| BrowseName        | Tipo OPC UA | Unidade | Observação                |
| ----------------- | ----------- | ------- | ------------------------- |
| machine\_status   | Int16       | estado  | 0 = STOPPED, 1 = RUNNING  |
| alarm\_code       | Int16       | código  | 0 = sem alarme, >0 código |
| temperature\_c    | Float       | °C      | valor físico direto       |
| pressure\_bar     | Float       | bar     | valor físico direto       |
| spindle\_rpm      | Int32       | rpm     | rotações por minuto       |
| power\_kw         | Float       | kW      | valor físico direto       |
| vibration\_mm\_s  | Float       | mm/s    | vibração da máquina       |
| throughput\_uph   | Int32       | unid/h  | produtividade             |
| scrap\_rate\_ppm  | Int32       | ppm     | peças defeituosas         |
| oil\_level\_pct   | Int16       | %       | nível de óleo             |
| motor\_current\_a | Float       | A       | corrente do motor         |
| humidity\_pct     | Int16       | %       | umidade ambiente          |

---


### Estilo **MQTT**


| Variable Name	| Topic Path	                              | Tipo JSON	   | Unidade	| Observação
| --------------- | ------------------------------------------ | ------------ | --------- | ------------------------- |
| machine_status	| factory/machine001/status/machine_status	| integer	   | estado	   | 0 = STOPPED, 1 = RUNNING
| alarm_code	   | factory/machine001/status/alarm_code	      | integer	   | código	   | 0 = sem alarme, >0 código
| temperature_c	| factory/machine001/sensors/temperature_c	| float	      | °C	      | valor físico direto
| pressure_bar 	| factory/machine001/sensors/pressure_bar	   | float	      | bar	      | valor físico direto
| spindle_rpm	   | factory/machine001/sensors/spindle_rpm	   | integer	   | rpm	      | rotações por minuto
| power_kw	      | factory/machine001/sensors/power_kw	      | float	      | kW	      | valor físico direto
| vibration_mm_s	| factory/machine001/sensors/vibration_mm_s	| float	      | mm/s	   | vibração da máquina
| throughput_uph	| factory/machine001/sensors/throughput_uph	| integer	   | unid/h	   | produtividade
| scrap_rate_ppm	| factory/machine001/sensors/scrap_rate_ppm	| integer	   | ppm	      | peças defeituosas
| oil_level_pct	| factory/machine001/sensors/oil_level_pct	| integer	   | %	      | nível de óleo
| motor_current_a	| factory/machine001/sensors/motor_current_a	| float	      | A	      | corrente do motor
| humidity_pct	   | factory/machine001/sensors/humidity_pct	   | integer	   | %	      | umidade ambiente

### Payload JSON Padrão

json
```
{
  "value": <valor_da_variável>,
  "timestamp": "2025-09-16T03:15:00.123Z",
  "machine_id": "machine001",
  "unit": "<unidade>"
}
```

# Topics Auxiliares

| Topic Path	                              | Payload	                              | Retained      | Observação
| ------------------------------------------ | --------------------------------------- | ------------- |------------------------- |
| factory/machine001/status/online	         | {"online": true, "timestamp": "..."}	   | ✅ Sim       | Status de conectividade
| factory/machine001/config/update_rate	   | {"rate_seconds": 5, "timestamp": "..."}	| ✅ Sim       | Taxa de atualização


### Características MQTT

QoS Level: 1 (At least once delivery)
Retained Messages: Topics de status mantêm último valor
Will Message: factory/machine001/status/online → {"online": false}
Wildcards: Use + para um nível, # para multinível

### Configurações
Todos os simuladores podem ser configurados via parâmetros no main.py:

# Exemplo de configurações personalizadas

```bash
modbus = FactoryModbusSimulator(host="0.0.0.0", port=5020)
opcua = FactoryOpcUaSimulator(endpoint="opc.tcp://0.0.0.0:4840/factory/")
mqtt = FactoryMqttSimulator(broker_host="localhost", machine_id="machine001")
```


### Comparação dos 3 Clientes


| Aspecto	| ModbusTCP	                  | OPC UA	MQTT
| ----------| --------------------------- | ---------------------------------------------------- |
| Conexão	| ModbusClient()	            | Client().connect()	mqtt.Client().connect()
| Leitura	| read_holding_registers()	   | node.get_value()	Callback on_message()
| Estrutura	| Array indexado [0..11]	   | Hierarquia navegável	Topics hierárquicos
| Snapshot	| Lista de inteiros	         | Dict de valores tipados	Dict de valores JSON
| Padrão	   | Polling (request/response)	| Polling (request/response)	Push (publish/subscribe)


### Estruturas de Dados dos 3 Protocolos

# Modbus TCP:
``` python
[1, 0, 245, 115, 1480, 52, 125, 115, 750, 84, 820, 52]
```
# OPC UA:

```python
{
    'machine_status': 1, 
    'alarm_code': 0, 
    'temperature_c': 24.5, 
    'pressure_bar': 1.15,
    'spindle_rpm': 1480,
    # ...
}
```

# MQTT:
``` python

{
    'machine_status': 1,
    'alarm_code': 0, 
    'temperature_c': 24.5,
    'pressure_bar': 1.15,
    'spindle_rpm': 1480,
    # ...
}
```


### Vantagens de Cada Protocolo



| Modbus TCP                          |  OPC UA	                           |  MQTT
| ----------------------------------- | ---------------------------------- | ------------------------------- |
| ✅ Simplicidade extrema	         | ✅ Metadados ricos	               | ✅ Push automático
| ✅ Baixo overhead	               | ✅ Navegação hierárquica	         | ✅ Múltiplos clientes
| ✅ Compatibilidade universal	      | ✅ Tipos de dados nativos	         | ✅ Cloud-ready
| ❌ Sem metadados	                  | ❌ Complexidade alta	            | ❌ Necessita broker
| ❌ Polling obrigatório	            | ❌ Overhead significativo	         | ❌ Sem browsing nativo