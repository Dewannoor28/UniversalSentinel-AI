"""Console worker for the independently bundled GUI."""
import sys
import multiprocessing
import scan_ai
if __name__=='__main__':
    multiprocessing.freeze_support()
    for stream in (sys.stdout,sys.stderr):
        if stream is not None and hasattr(stream,'reconfigure'): stream.reconfigure(encoding='utf-8',errors='replace',line_buffering=True)
    sys.exit(scan_ai.main())
