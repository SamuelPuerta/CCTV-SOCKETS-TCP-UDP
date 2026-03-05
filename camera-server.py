import socket
import threading
import cv2
import numpy as np
import time

# --- Network Configuration ---
HOST = '127.0.0.1'
TCP_PORT = 8080
UDP_PORT = 5055

# --- Global State Variables ---
is_streaming = False
client_address_udp = None

def handle_tcp_control():
    """
    This thread manages the TCP connection (Out-of-band signaling).
    It listens for commands like 'START', 'STOP', or 'QUIT' to control the UDP stream.
    """
    global is_streaming, client_address_udp
    
    # Setup TCP Server socket (SOCK_STREAM)
    tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    tcp_socket.bind((HOST, TCP_PORT))
    tcp_socket.listen(1)
    print(f"[TCP] Control server listening on {HOST}:{TCP_PORT}")
    
    while True:
        # Accept incoming TCP connection (3-way handshake)
        conn, addr = tcp_socket.accept()
        print(f"\n[TCP] Client connected from {addr}")
        
        # Save client's IP to know where to send the UDP video datagrams
        client_address_udp = (addr[0], UDP_PORT)
        
        while True:
            try:
                # Receive control commands
                data = conn.recv(1024).decode('utf-8')
                if not data:
                    break # Client disconnected
                    
                command = data.strip()
                print(f"[TCP] Command received: {command}")
                
                # Process commands
                if command == "START":
                    is_streaming = True
                    conn.sendall(b"ACK: Streaming started\n")
                elif command == "STOP":
                    is_streaming = False
                    conn.sendall(b"ACK: Streaming stopped\n")
                elif command == "QUIT":
                    is_streaming = False
                    conn.sendall(b"ACK: Closing connection\n")
                    break
            except ConnectionResetError:
                break
                
        print(f"[TCP] Client disconnected.")
        conn.close()
        is_streaming = False

def stream_video_udp():
    """
    This function continuously captures video from the webcam, compresses it,
    and sends it via UDP datagrams if 'is_streaming' is True.
    """
    global is_streaming, client_address_udp
    
    # Setup UDP Socket (SOCK_DGRAM)
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    # Initialize webcam (0 is usually the default built-in camera)
    cap = cv2.VideoCapture(0)
    
    # Set resolution to 640x480 to ensure the compressed JPEG fits within a single UDP packet
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    print(f"[UDP] Video streamer ready. Waiting for START command...")
    
    while True:
        if is_streaming and client_address_udp:
            ret, frame = cap.read()
            if not ret:
                continue
            
            # Compress the frame to JPEG format. 
            # Quality is set to 50% to keep the packet size small (under 64KB UDP limit).
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 50]
            result, encoded_frame = cv2.imencode('.jpg', frame, encode_param)
            
            if result:
                # Convert the compressed image into a raw byte array
                byte_data = encoded_frame.tobytes()
                
                # Check if the packet is within safe UDP limits (~65,000 bytes)
                if len(byte_data) < 65000:
                    try:
                        # Send the entire frame in a single datagram. Fire and forget!
                        udp_socket.sendto(byte_data, client_address_udp)
                    except Exception as e:
                        print(f"[UDP] Send error: {e}")
                        
            # Small delay to simulate ~30 Frames Per Second (FPS)
            time.sleep(0.03)
        else:
            # If not streaming, sleep slightly to prevent high CPU usage
            time.sleep(0.1)

if __name__ == "__main__":
    # Start the TCP control channel in a separate background thread
    tcp_thread = threading.Thread(target=handle_tcp_control, daemon=True)
    tcp_thread.start()
    
    # Start the UDP video streaming loop in the main thread
    try:
        stream_video_udp()
    except KeyboardInterrupt:
        print("\nShutting down server...")