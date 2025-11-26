"""GUI implementation for xacro converter."""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
from typing import Dict
import tempfile
import os
from .xacro_parser import (
    parse_xacro_arguments, 
    convert_xacro_to_urdf, 
    create_standalone_package,
    XacroArgument
)


class XacroConverterGUI:
    """Main GUI window for xacro converter."""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Easy Xacro: Xacro to URDF Converter")
        self.root.geometry("700x550")
        
        self.xacro_file_path = None
        self.arguments: Dict[str, XacroArgument] = {}
        self.argument_entries: Dict[str, tk.Entry] = {}
        
        self.setup_ui()
    
    def setup_ui(self):
        """Set up the user interface."""
        # File selection frame
        file_frame = ttk.LabelFrame(self.root, text="Select Xacro File", padding=10)
        file_frame.pack(fill="x", padx=10, pady=10)
        
        self.file_label = ttk.Label(file_frame, text="No file selected", 
                                     foreground="gray")
        self.file_label.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        ttk.Button(file_frame, text="Browse...", 
                   command=self.browse_file).pack(side="right")
        
        # Arguments frame (scrollable)
        args_frame = ttk.LabelFrame(self.root, text="Xacro Arguments", padding=10)
        args_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Create canvas for scrollable content
        canvas = tk.Canvas(args_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(args_frame, orient="vertical", command=canvas.yview)
        self.scrollable_frame = ttk.Frame(canvas)
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.args_info_label = ttk.Label(self.scrollable_frame, 
                                          text="Load a xacro file to see arguments",
                                          foreground="gray")
        self.args_info_label.pack(pady=20)
        
        # Button frame
        button_frame = ttk.Frame(self.root)
        button_frame.pack(fill="x", padx=10, pady=10)
        
        # Standalone package button
        self.standalone_btn = ttk.Button(
            button_frame, 
            text="Generate Standalone Package", 
            command=self.generate_standalone_package,
            state="disabled"
        )
        self.standalone_btn.pack(side="right", padx=(5, 0))
        
        # Convert button
        self.convert_btn = ttk.Button(
            button_frame, 
            text="Convert to URDF", 
            command=self.convert_file,
            state="disabled"
        )
        self.convert_btn.pack(side="right")
    
    def browse_file(self):
        """Open file dialog to select xacro file."""
        filename = filedialog.askopenfilename(
            title="Select Xacro File",
            filetypes=[("Xacro files", "*.xacro"), ("All files", "*.*")]
        )
        
        if filename:
            self.xacro_file_path = filename
            self.file_label.config(text=Path(filename).name, foreground="black")
            self.load_arguments()
            # Enable both buttons when xacro file is loaded
            self.convert_btn.config(state="normal")
            self.standalone_btn.config(state="normal")
    
    def load_arguments(self):
        """Parse and display arguments from the selected xacro file."""
        try:
            self.arguments = parse_xacro_arguments(self.xacro_file_path)
            self.display_arguments()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to parse xacro file:\n{e}")
    
    def display_arguments(self):
        """Display argument input fields in the GUI."""
        # Clear existing widgets
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        
        self.argument_entries.clear()
        
        if not self.arguments:
            label = ttk.Label(self.scrollable_frame, 
                             text="No arguments found in this xacro file",
                             foreground="gray")
            label.pack(pady=20)
            return
        
        # Create input fields for each argument
        for i, (arg_name, arg) in enumerate(self.arguments.items()):
            row_frame = ttk.Frame(self.scrollable_frame)
            row_frame.pack(fill="x", pady=5, padx=5)
            
            # Argument name label
            name_label = ttk.Label(row_frame, text=f"{arg_name}:", width=20)
            name_label.pack(side="left", padx=(0, 10))
            
            # Input entry
            entry = ttk.Entry(row_frame, width=40)
            entry.pack(side="left", fill="x", expand=True)
            
            # Set default value if available
            if arg.default is not None:
                entry.insert(0, arg.default)
                entry.config(foreground="gray")
                
                # Add placeholder behavior
                def on_focus_in(event, e=entry, default=arg.default):
                    if e.get() == default:
                        e.config(foreground="black")
                
                entry.bind("<FocusIn>", on_focus_in)
            
            self.argument_entries[arg_name] = entry
    
    def get_argument_values(self) -> Dict[str, str]:
        """Collect argument values from GUI entries."""
        arg_values = {}
        for arg_name, entry in self.argument_entries.items():
            value = entry.get().strip()
            if value:  # Only include non-empty values
                arg_values[arg_name] = value
        return arg_values
    
    def convert_file(self):
        """Convert the xacro file to URDF with user-provided arguments."""
        if not self.xacro_file_path:
            messagebox.showwarning("Warning", "Please select a xacro file first")
            return
        
        # Ask for output file location
        output_path = filedialog.asksaveasfilename(
            title="Save URDF File",
            defaultextension=".urdf",
            filetypes=[("URDF files", "*.urdf"), ("All files", "*.*")],
            initialfile=Path(self.xacro_file_path).stem + ".urdf"
        )
        
        if not output_path:
            return
        
        # Collect argument values from entries
        arg_values = self.get_argument_values()
        
        # Convert xacro to URDF
        success = convert_xacro_to_urdf(self.xacro_file_path, output_path, arg_values)
        
        if success:
            messagebox.showinfo("Success", 
                              f"URDF file created successfully:\n{output_path}")
        else:
            messagebox.showerror("Error", "Failed to convert xacro to URDF")
    
    def generate_standalone_package(self):
        """Generate a standalone package with URDF and meshes."""
        if not self.xacro_file_path:
            messagebox.showwarning("Warning", "Please select a xacro file first")
            return
        
        # Ask for output directory
        output_dir = filedialog.askdirectory(
            title="Select Directory for Standalone Package"
        )
        
        if not output_dir:
            return
        
        # Ask for package name
        package_name = Path(self.xacro_file_path).stem
        dialog = PackageNameDialog(self.root, package_name)
        package_name = dialog.result
        
        if not package_name:
            return
        
        # Collect argument values from entries
        arg_values = self.get_argument_values()
        
        # Create temporary URDF file
        temp_dir = tempfile.mkdtemp()
        temp_urdf_path = os.path.join(temp_dir, f"{package_name}.urdf")
        
        try:
            # Convert xacro to URDF in temp location
            success = convert_xacro_to_urdf(self.xacro_file_path, temp_urdf_path, arg_values)
            
            if not success:
                messagebox.showerror("Error", "Failed to convert xacro to URDF")
                return
            
            # Create standalone package
            success = create_standalone_package(
                temp_urdf_path,
                self.xacro_file_path,
                output_dir,
                package_name
            )
            
            if success:
                package_path = Path(output_dir) / package_name
                messagebox.showinfo("Success", 
                                  f"Standalone package created successfully:\n{package_path}")
            else:
                messagebox.showerror("Error", "Failed to create standalone package")
        
        finally:
            # Clean up temporary files
            try:
                import shutil
                shutil.rmtree(temp_dir)
            except Exception as e:
                print(f"Warning: Could not clean up temp directory: {e}")


class PackageNameDialog:
    """Simple dialog to get package name from user."""
    
    def __init__(self, parent, default_name):
        self.result = None
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Package Name")
        self.dialog.geometry("400x150")
        self.dialog.resizable(False, False)
        
        # Make it modal
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center the dialog
        self.dialog.update_idletasks()
        x = (parent.winfo_screenwidth() // 2) - (400 // 2)
        y = (parent.winfo_screenheight() // 2) - (150 // 2)
        self.dialog.geometry(f"+{x}+{y}")
        
        # Content
        ttk.Label(self.dialog, text="Enter package name:", 
                 padding=10).pack(pady=(20, 5))
        
        self.entry = ttk.Entry(self.dialog, width=40)
        self.entry.pack(padx=20, pady=5)
        self.entry.insert(0, default_name)
        self.entry.select_range(0, tk.END)
        self.entry.focus()
        
        # Buttons
        btn_frame = ttk.Frame(self.dialog)
        btn_frame.pack(pady=20)
        
        ttk.Button(btn_frame, text="OK", 
                  command=self.ok, width=10).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Cancel", 
                  command=self.cancel, width=10).pack(side="left", padx=5)
        
        # Bind Enter key
        self.entry.bind("<Return>", lambda e: self.ok())
        self.dialog.bind("<Escape>", lambda e: self.cancel())
        
        # Wait for dialog to close
        parent.wait_window(self.dialog)
    
    def ok(self):
        self.result = self.entry.get().strip()
        self.dialog.destroy()
    
    def cancel(self):
        self.result = None
        self.dialog.destroy()
