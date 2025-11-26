"""URDF viewer for visualizing standalone packages."""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
import sys


class URDFViewerGUI:
    """GUI for selecting and viewing URDF files."""
    
    def __init__(self, root):
        self.root = root
        self.root.title("URDF Preview")
        self.root.geometry("500x300")
        
        self.urdf_file_path = None
        
        self.setup_ui()
    
    def setup_ui(self):
        """Set up the user interface."""
        # Instructions
        instruction_frame = ttk.Frame(self.root, padding=20)
        instruction_frame.pack(fill="both", expand=True)
        
        title_label = ttk.Label(
            instruction_frame, 
            text="URDF Preview",
            font=("TkDefaultFont", 16, "bold")
        )
        title_label.pack(pady=(0, 10))
        
        info_label = ttk.Label(
            instruction_frame,
            text="Select a URDF file or standalone package to visualize.\n\n"
                 "Controls in 3D viewer:\n"
                 "• Mouse drag: Rotate view\n"
                 "• Mouse wheel: Zoom in/out\n"
                 "• 'a' key: Toggle axis markers\n"
                 "• 'w' key: Toggle wireframe mode\n"
                 "• 'c' key: Toggle back face culling",
            justify="left"
        )
        info_label.pack(pady=10)
        
        # File selection frame
        select_frame = ttk.Frame(instruction_frame)
        select_frame.pack(pady=20)
        
        ttk.Button(
            select_frame,
            text="Select URDF File",
            command=self.select_urdf_file,
            width=20
        ).pack(side="left", padx=5)
        
        ttk.Button(
            select_frame,
            text="Select Package Folder",
            command=self.select_package_folder,
            width=20
        ).pack(side="left", padx=5)
        
        # Status label
        self.status_label = ttk.Label(
            instruction_frame,
            text="No file selected",
            foreground="gray"
        )
        self.status_label.pack(pady=10)
        
        # Preview button
        self.preview_btn = ttk.Button(
            instruction_frame,
            text="Preview URDF",
            command=self.preview_urdf,
            state="disabled",
            width=20
        )
        self.preview_btn.pack(pady=10)
    
    def select_urdf_file(self):
        """Open file dialog to select a URDF file."""
        filename = filedialog.askopenfilename(
            title="Select URDF File",
            filetypes=[("URDF files", "*.urdf"), ("All files", "*.*")]
        )
        
        if filename:
            self.urdf_file_path = Path(filename)
            self.status_label.config(
                text=f"Selected: {self.urdf_file_path.name}",
                foreground="black"
            )
            self.preview_btn.config(state="normal")
    
    def select_package_folder(self):
        """Open directory dialog to select a package folder."""
        folder = filedialog.askdirectory(
            title="Select Standalone Package Folder"
        )
        
        if folder:
            package_path = Path(folder)
            # Look for URDF files in the package
            urdf_files = list(package_path.glob("*.urdf"))
            
            if not urdf_files:
                messagebox.showwarning(
                    "No URDF Found",
                    f"No URDF files found in {package_path.name}"
                )
                return
            
            if len(urdf_files) == 1:
                self.urdf_file_path = urdf_files[0]
            else:
                # Multiple URDFs, let user choose
                self.urdf_file_path = self.choose_urdf_from_list(urdf_files)
                if not self.urdf_file_path:
                    return
            
            self.status_label.config(
                text=f"Selected: {package_path.name}/{self.urdf_file_path.name}",
                foreground="black"
            )
            self.preview_btn.config(state="normal")
    
    def choose_urdf_from_list(self, urdf_files):
        """Show dialog to choose from multiple URDF files."""
        dialog = URDFSelectionDialog(self.root, urdf_files)
        return dialog.result

    def preview_urdf(self):
        """Launch the 3D preview of the URDF."""
        if not self.urdf_file_path or not self.urdf_file_path.exists():
            messagebox.showerror("Error", "URDF file not found")
            return
        
        try:
            # Check for required packages
            missing_packages = []
            
            try:
                import yourdfpy
            except ImportError:
                missing_packages.append("yourdfpy")
            
            try:
                import trimesh
            except ImportError:
                missing_packages.append("trimesh")
            
            try:
                import pyvista
            except ImportError:
                missing_packages.append("pyvista")
            
            if missing_packages:
                messagebox.showerror(
                    "Missing Dependencies",
                    f"The following packages are not installed:\n"
                    f"{', '.join(missing_packages)}\n\n"
                    f"Please run:\n"
                    f"uv sync\n\n"
                    f"Or manually install with:\n"
                    f"uv pip install {' '.join(missing_packages)}"
                )
                self.root.deiconify()
                return
            
            # Hide the main window
            self.root.withdraw()
            
            print(f"Loading URDF: {self.urdf_file_path}")
            
            # Load and visualize URDF
            urdf = yourdfpy.URDF.load(
                str(self.urdf_file_path),
                build_scene_graph=True,
                load_meshes=True,
                build_collision_scene_graph=False
            )
            
            # Show the 3D viewer
            urdf.show()
            
            # Show the main window again after viewer is closed
            self.root.deiconify()
            
        except Exception as e:
            messagebox.showerror(
                "Error",
                f"Failed to load URDF:\n{str(e)}"
            )
            self.root.deiconify()
            import traceback
            traceback.print_exc()

    # def preview_urdf(self):
    #     """Launch the 3D preview of the URDF."""
    #     if not self.urdf_file_path or not self.urdf_file_path.exists():
    #         messagebox.showerror("Error", "URDF file not found")
    #         return
        
    #     try:
    #         import yourdfpy
            
    #         # Hide the main window
    #         self.root.withdraw()
            
    #         print(f"Loading URDF: {self.urdf_file_path}")
            
    #         # Load and visualize URDF
    #         urdf = yourdfpy.URDF.load(
    #             str(self.urdf_file_path),
    #             build_scene_graph=True,
    #             load_meshes=True,
    #             build_collision_scene_graph=False
    #         )
            
    #         # Show the 3D viewer
    #         urdf.show()
            
    #         # Show the main window again after viewer is closed
    #         self.root.deiconify()
            
    #     except ImportError:
    #         messagebox.showerror(
    #             "Error",
    #             "yourdfpy is not installed.\n\n"
    #             "Please install it with:\n"
    #             "uv pip install yourdfpy"
    #         )
    #         self.root.deiconify()
    #     except Exception as e:
    #         messagebox.showerror(
    #             "Error",
    #             f"Failed to load URDF:\n{str(e)}"
    #         )
    #         self.root.deiconify()
    #         import traceback
    #         traceback.print_exc()


class URDFSelectionDialog:
    """Dialog to select from multiple URDF files."""
    
    def __init__(self, parent, urdf_files):
        self.result = None
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Select URDF File")
        self.dialog.geometry("400x300")
        self.dialog.resizable(False, False)
        
        # Make it modal
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center the dialog
        self.dialog.update_idletasks()
        x = (parent.winfo_screenwidth() // 2) - (400 // 2)
        y = (parent.winfo_screenheight() // 2) - (300 // 2)
        self.dialog.geometry(f"+{x}+{y}")
        
        # Content
        ttk.Label(
            self.dialog,
            text="Multiple URDF files found. Select one:",
            padding=10
        ).pack(pady=(10, 5))
        
        # Listbox with scrollbar
        list_frame = ttk.Frame(self.dialog)
        list_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")
        
        self.listbox = tk.Listbox(
            list_frame,
            yscrollcommand=scrollbar.set,
            selectmode="single"
        )
        self.listbox.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.listbox.yview)
        
        # Populate listbox
        self.urdf_files = urdf_files
        for urdf_file in urdf_files:
            self.listbox.insert(tk.END, urdf_file.name)
        
        self.listbox.selection_set(0)
        self.listbox.bind("<Double-Button-1>", lambda e: self.ok())
        
        # Buttons
        btn_frame = ttk.Frame(self.dialog)
        btn_frame.pack(pady=10)
        
        ttk.Button(
            btn_frame,
            text="OK",
            command=self.ok,
            width=10
        ).pack(side="left", padx=5)
        
        ttk.Button(
            btn_frame,
            text="Cancel",
            command=self.cancel,
            width=10
        ).pack(side="left", padx=5)
        
        # Bind keys
        self.dialog.bind("<Return>", lambda e: self.ok())
        self.dialog.bind("<Escape>", lambda e: self.cancel())
        
        # Wait for dialog to close
        parent.wait_window(self.dialog)
    
    def ok(self):
        selection = self.listbox.curselection()
        if selection:
            self.result = self.urdf_files[selection[0]]
        self.dialog.destroy()
    
    def cancel(self):
        self.result = None
        self.dialog.destroy()


def main():
    """Entry point for the URDF viewer application."""
    root = tk.Tk()
    app = URDFViewerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
