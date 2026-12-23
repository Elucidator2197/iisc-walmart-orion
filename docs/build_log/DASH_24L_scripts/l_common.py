"""24-L shared: re-uses the 24-D loader with this session's scratch folder."""
import sys
from pathlib import Path
sys.path.insert(0, "<project>/docs/build_log/DASH_24D_scripts")
import d_common as C
C.SCRATCH = Path("<tmp>
C.OUT = C.ROOT / "reports" / "dash_24l"
B, V4, V5, ROOT, OUT = C.B, C.V4, C.V5, C.ROOT, C.OUT
