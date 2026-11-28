
import serial
import tkinter as tk
import time

# CHANGE THIS TO YOUR PICO'S SERIAL PORT
PORT = "COM10"
BAUD_RATE = 115200

pico = serial.Serial(
    PORT,
    BAUD_RATE,
    timeout=0.1,
    write_timeout=0.1
)

time.sleep(2)

current_command = "X"
running = True

def send(command):
    pico.write(command.encode())

def key_pressed(event):
    global current_command

    key = event.keysym.upper()

    if key in ["W", "A", "S", "D", "X"]:
        current_command = key
        send(key)

        status.set({
            "W": "Moving Forward",
            "A": "Turning Left",
            "S": "Moving Backward",
            "D": "Turning Right",
            "X": "Stopped"
        }[key])

    elif key in "123456789" and len(key) == 1:
        send(key)
        speed_text.set(f"Speed: {int(key)*10}%")

def stop_robot(event=None):
    global current_command

    current_command = "X"
    send("X")
    status.set("Stopped")

def key_released(event):
    if event.keysym.upper() == current_command:
        stop_robot()

# Repeat commands to keep the robot moving
def heartbeat():
    if running:
        try:
            send(current_command)
        except serial.SerialException:
            status.set("Connection Lost")
            return

        root.after(100, heartbeat)

def close():
    global running

    running = False

    try:
        send("X")
    finally:
        pico.close()
        root.destroy()

root = tk.Tk()
root.title("Robot Controller")
root.geometry("420x420")

status = tk.StringVar(value="Stopped")
speed_text = tk.StringVar(value="Speed: 60%")

tk.Label(
    root,
    text="ROBOT CONTROLLER",
    font=("Arial", 20, "bold")
).pack(pady=20)

tk.Label(
    root,
    text="W - Forward\n"
         "A - Left    D - Right\n"
         "S - Backward\n"
         "X - Stop\n\n"
         "1-9 - Speed Control",
    font=("Arial", 16)
).pack(pady=10)

tk.Label(
    root,
    textvariable=status,
    font=("Arial", 18)
).pack(pady=15)

tk.Label(
    root,
    textvariable=speed_text,
    font=("Arial", 14)
).pack()

tk.Button(
    root,
    text="STOP",
    bg="red",
    fg="white",
    font=("Arial", 16),
    command=stop_robot
).pack(pady=15)

root.bind("<KeyPress>", key_pressed)
root.bind("<KeyRelease>", key_released)
root.bind("<FocusOut>", stop_robot)
root.protocol("WM_DELETE_WINDOW", close)

heartbeat()
root.mainloop()
