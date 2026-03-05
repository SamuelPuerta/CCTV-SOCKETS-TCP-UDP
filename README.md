# Sistema de Streaming CCTV (Señalización Fuera de Banda)

Este proyecto implementa un sistema básico de transmisión de video en tiempo real utilizando la interfaz de sockets en Linux. Demuestra el principio de **Señalización Fuera de Banda (Out-of-band signaling)**, separando el tráfico de control del tráfico de medios en diferentes protocolos de la capa de transporte (OSI Capa 4).

## Arquitectura de Red

El sistema opera con dos hilos de comunicación paralelos para optimizar la transmisión:

1. **Canal de Control (TCP):** Se establece una conexión orientada a conexión para enviar comandos críticos entre el cliente y el servidor (ej. `START`, `STOP`, `SET_QUALITY`). TCP garantiza que estas órdenes lleguen en orden, sin pérdidas y de forma confiable.
2. **Canal de Datos (UDP):** Una vez que el servidor recibe la orden de inicio, comienza a capturar la cámara web, comprime los fotogramas a formato JPEG y los transmite utilizando datagramas UDP. Se elige UDP por su baja latencia, evitando el problema de "Head-of-line blocking" de TCP. Si un fotograma se pierde por congestión en la red, UDP simplemente lo ignora y procesa el siguiente, garantizando el tiempo real.

## Requisitos del Entorno
* Sistema Operativo: Linux (Ubuntu, Debian, etc.) o WSL.
* Python 3.x
* OpenCV (`pip install opencv-python`)
* NumPy (`pip install numpy`)

## Instrucciones de Ejecución

Para reproducir la experiencia en un entorno local (localhost):

1. **Levantar el Servidor (Cámara):**
   Abre una terminal y ejecuta:
   ```bash
   python3 servidor_camara.py
