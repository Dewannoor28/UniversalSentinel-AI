"""Optional desktop drag/drop and OS credential-store support."""
import tkinter as tk
from tkinter import ttk
SERVICE='UniversalSentinel AI'
ACCOUNT='VirusTotal API'
def make_root():
    try:
        from tkinterdnd2 import TkinterDnD
        return TkinterDnD.Tk()
    except (ImportError,RuntimeError,tk.TclError):
        return tk.Tk()
def register_drop(widget, callback):
    try:
        from tkinterdnd2 import DND_FILES
        widget.drop_target_register(DND_FILES)
        widget.dnd_bind('<<Drop>>',lambda event:callback(widget.tk.splitlist(event.data)))
        return True
    except (ImportError,AttributeError,RuntimeError,tk.TclError):return False
def credential_backend():
    import keyring
    b=keyring.get_keyring()
    # Do not use plaintext/third-party fallback backends.
    if not type(b).__module__.startswith(('keyring.backends.Windows','keyring.backends.macOS','keyring.backends.SecretService','keyring.backends.kwallet')):
        raise RuntimeError('No supported OS credential store; use a session-only key.')
    return b
def load_key():
    try:return credential_backend().get_password(SERVICE,ACCOUNT) or ''
    except Exception:return ''
def save_key(key):
    credential_backend().set_password(SERVICE,ACCOUNT,key)
def forget_key():
    b=credential_backend()
    if b.get_password(SERVICE,ACCOUNT):b.delete_password(SERVICE,ACCOUNT)
