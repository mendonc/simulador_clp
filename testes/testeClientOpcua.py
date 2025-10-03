#!/usr/bin/env python3
import time
from opcua import Client

SERVER_URL = "opc.tcp://127.0.0.1:4840/freeopcua/server/"  

def main():
    client = Client(SERVER_URL)
    try:
        client.connect()
        print(f"Conectado ao servidor OPC UA em {SERVER_URL}")

        root = client.get_root_node()
        objects = root.get_child(["0:Objects"])
        machine = objects.get_child(["2:Machine"]) 

        vars_nodes = machine.get_children()
        print("Nós encontrados em Machine:")
        for n in vars_nodes:
            print(" -", n)

        while True:
            valores = {}
            for n in vars_nodes:
                browse_name = n.get_browse_name().Name
                valores[browse_name] = n.get_value()
            print("Snapshot OPC UA:", valores)
            time.sleep(2)

    except KeyboardInterrupt:
        print("Cliente encerrado.")
    finally:
        client.disconnect()

if __name__ == "__main__":
    main()
