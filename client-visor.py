import socket
import threading
import cv2
import numpy as np

# --- Network Configuration ---
SERVER_IP = '127.0.0.1'
TCP_PORT = 8080
UDP_PORT = 5055

# --- Global State Variables ---
latest_frame = None
is_running = True

def receive_video_udp():
    """
    This thread constantly listens on the UDP port for incoming video frames,
    decodes them from JPEG bytes back to an OpenCV image matrix, and updates the global frame.
    """
    global latest_frame, is_running
    
    # Setup UDP socket to listen for incoming datagrams
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    udp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    udp_socket.bind(('127.0.0.1', UDP_PORT))
    
    # Set a timeout so the thread can cleanly exit when the app closes
    udp_socket.settimeout(1.0) 
    
    print(f"[UDP] Listening for video frames on port {UDP_PORT}...")
    
    while is_running:
        try:
            # Buffer size must be large enough to receive the compressed JPEG (max 65535 bytes)
            data, addr = udp_socket.recvfrom(65535)
            
            # Convert the byte array back to a numpy array (uint8)
            np_data = np.frombuffer(data, dtype=np.uint8)
            
            # Decode the JPEG back into a raw BGR image matrix for OpenCV
            frame = cv2.imdecode(np_data, cv2.IMREAD_COLOR)
            
            if frame is not None:
                latest_frame = frame
                
        except socket.timeout:
            # Expected behavior when no data is arriving, loop continues
            continue
        except Exception as e:
            print(f"[UDP] Receive error: {e}")
            
    udp_socket.close()

if __name__ == "__main__":
    print("--- CCTV Client Started ---")
    
    # 1. Connect to TCP Control Channel
    tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        tcp_socket.connect((SERVER_IP, TCP_PORT))
        print(f"[TCP] Connected to control server at {SERVER_IP}:{TCP_PORT}")
    except ConnectionRefusedError:
        print("[TCP] Connection failed. Is the server running?")
        exit()
        
    # 2. Start UDP listening thread
    udp_thread = threading.Thread(target=receive_video_udp, daemon=True)
    udp_thread.start()
    
    # 3. Send initial command to start streaming automatically
    print("[TCP] Sending START command...")
    tcp_socket.sendall(b"START\n")
    
    # 4. Main loop to render the GUI 
    # (OpenCV requires GUI window operations to run on the main thread)
    print("\n--- CONTROLS ---")
    print("Press 's' in the video window to STOP/START stream.")
    print("Press 'q' in the video window to QUIT.")
    print("----------------\n")
    
    is_streaming_active = True
    
    while is_running:
        if latest_frame is not None:
            # Display the latest frame received via UDP
            cv2.imshow("CCTV Live Stream - UDP", latest_frame)
        else:
            # Create a placeholder black screen if no data is received yet
            placeholder = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(placeholder, "Waiting for UDP data...", (130, 240), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            cv2.imshow("CCTV Live Stream - UDP", placeholder)
            
        # Wait for key press (1ms delay) to keep the window responsive
        key = cv2.waitKey(1) & 0xFF
        
        # Handle user keyboard input
        if key == ord('q'):
            print("Exiting application...")
            tcp_socket.sendall(b"QUIT\n")
            is_running = False
            break
            
        elif key == ord('s'):
            # Toggle streaming state via TCP command
            is_streaming_active = not is_streaming_active
            command = b"START\n" if is_streaming_active else b"STOP\n"
            
            tcp_socket.sendall(command)
            print(f"[TCP] Sent command: {command.decode().strip()}")
            
            if not is_streaming_active:
                latest_frame = None # Clear screen immediately when stopped
                
    # Clean up resources
    cv2.destroyAllWindows()
    tcp_socket.close()
    udp_thread.join()