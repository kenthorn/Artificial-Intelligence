# # ui_controls.py

# This module provides a graphical user interface (GUI) for controlling the creature simulation.        
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import subprocess
import os
import sys
# This script provides a GUI for controlling the creature simulation, allowing users to select a CSV file containing creature genomes,
# choose a terrain type, and start or stop the simulation. It uses the tkinter library for  
class SimulationController:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Creature Simulation Controller")
        self.root.geometry("400x300")
        
        # Variables
        self.csv_file = tk.StringVar()
        self.terrain_type = tk.StringVar(value="gaussian_pyramid")
        self.simulation_process = None
        
        self.setup_ui()
        # Set the default style for buttons
    def setup_ui(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # CSV File selection
        ttk.Label(main_frame, text="Select Creature CSV File:").grid(row=0, column=0, sticky=tk.W, pady=5)
        
        csv_frame = ttk.Frame(main_frame)
        csv_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Entry(csv_frame, textvariable=self.csv_file, width=40).grid(row=0, column=0, sticky=(tk.W, tk.E))
        ttk.Button(csv_frame, text="Browse", command=self.browse_csv).grid(row=0, column=1, padx=(5, 0))
        
        # Terrain selection
        ttk.Label(main_frame, text="Select Terrain Type:").grid(row=2, column=0, sticky=tk.W, pady=(15, 5))
        
        terrain_options = [
            "gaussian_pyramid",
            "mountain", 
            "mountain_with_cubes",
            "rolling_hills",
            "canyon",
            "flat",
            "ridged"
        ]
        
        terrain_combo = ttk.Combobox(main_frame, textvariable=self.terrain_type, 
                                   values=terrain_options, state="readonly", width=20)
        terrain_combo.grid(row=3, column=0, sticky=tk.W, pady=5)
        
        # Control buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=4, column=0, pady=(20, 10))
        
        self.start_button = ttk.Button(button_frame, text="Start Simulation", 
                                     command=self.start_simulation, style="Accent.TButton")
        self.start_button.grid(row=0, column=0, padx=5)
        
        self.stop_button = ttk.Button(button_frame, text="Stop Simulation", 
                                    command=self.stop_simulation, state="disabled")
        self.stop_button.grid(row=0, column=1, padx=5)
        
        # Status
        self.status_label = ttk.Label(main_frame, text="Ready to start simulation", 
                                    foreground="green")
        self.status_label.grid(row=5, column=0, pady=10)
        
        # Instructions
        instructions = """Instructions:
1. Select a CSV file containing creature genome
2. Choose terrain type from dropdown
3. Click 'Start Simulation' to begin
4. Use 'Stop Simulation' to end early"""
        
        ttk.Label(main_frame, text=instructions, justify=tk.LEFT, 
                 font=("Arial", 9)).grid(row=6, column=0, pady=(10, 0), sticky=tk.W)
        # Set the style for buttons
    def browse_csv(self):
        """Open file dialog to select CSV file"""
        filename = filedialog.askopenfilename(
            title="Select Creature CSV File",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if filename:
            self.csv_file.set(filename)
    # This function opens a file dialog to allow the user to select a CSV file containing creature genomes.
    def start_simulation(self):
        """Start the simulation in a separate process"""
        if not self.csv_file.get():
            messagebox.showerror("Error", "Please select a CSV file first!")
            return
            
        if not os.path.exists(self.csv_file.get()):
            messagebox.showerror("Error", "Selected CSV file does not exist!")
            return
        
        try:
            # Prepare command
            script_path = os.path.join(os.path.dirname(__file__), "realtime_from_csv.py")
            cmd = [sys.executable, script_path, self.csv_file.get()]
            
            # Set environment variable for terrain type
            env = os.environ.copy()
            env['TERRAIN_TYPE'] = self.terrain_type.get()
            
            # Start simulation process
            self.simulation_process = subprocess.Popen(cmd, env=env)
            
            # Update UI
            self.start_button.config(state="disabled")
            self.stop_button.config(state="normal")
            self.status_label.config(text=f"Simulation running with {self.terrain_type.get()} terrain", 
                                   foreground="blue")
            
            # Monitor process in background
            self.monitor_simulation()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start simulation: {str(e)}")
    # This function starts the simulation by running a separate Python script with the selected CSV file and terrain type.
    def stop_simulation(self):
        """Stop the running simulation"""
        if self.simulation_process:
            self.simulation_process.terminate()
            self.simulation_process = None
            
        # Update UI
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
        self.status_label.config(text="Simulation stopped", foreground="red")
    # This function stops the currently running simulation process and updates the UI accordingly.
    def monitor_simulation(self):
        """Monitor simulation process and update UI when it ends"""
        if self.simulation_process:
            poll = self.simulation_process.poll()
            if poll is None:
                # Process still running, check again in 1 second
                self.root.after(1000, self.monitor_simulation)
            else:
                # Process ended
                self.simulation_process = None
                self.start_button.config(state="normal")
                self.stop_button.config(state="disabled")
                self.status_label.config(text="Simulation completed", foreground="green")
    
    def run(self):
        """Start the UI application"""
        self.root.mainloop()
# This function starts the main event loop of the tkinter application, allowing the GUI to run and respond to user interactions.
if __name__ == "__main__":
    app = SimulationController()
    app.run()
