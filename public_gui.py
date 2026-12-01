"""Bundled end-user GUI entry point. No Python installation needed after packaging."""
import os
from pathlib import Path
os.environ['SENTINEL_PUBLIC']='1'
os.environ['SENTINEL_PROJECT']=str(Path.home()/ 'UniversalSentinel_Reports')
import tkinter as tk
from desktop_v7 import App
if __name__=='__main__':
    root=tk.Tk(); App(root); root.mainloop()
