"""Bundled end-user GUI entry point. No Python installation needed after packaging."""
import os
from pathlib import Path
os.environ['SENTINEL_PUBLIC']='1'
os.environ['SENTINEL_PROJECT']=str(Path.home()/ 'UniversalSentinel_Reports')
from gui_extras import make_root
from desktop import App
if __name__=='__main__':
    root=make_root(); App(root); root.mainloop()
