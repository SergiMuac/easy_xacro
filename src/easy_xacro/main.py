"""Main entry point for the xacro GUI converter application."""

import tkinter as tk
from .gui import XacroConverterGUI


def main():
    """Launch the GUI application."""
    root = tk.Tk()
    app = XacroConverterGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()

