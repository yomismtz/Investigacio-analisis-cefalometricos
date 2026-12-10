from __future__ import annotations
import base64
import zlib
import yornis_measurement_corrections_v0166 as _yornis_measurement_corrections
_yornis_measurement_corrections.install()
import yornis_branding_v0161 as _yornis_branding
from _classic_ui_part00 import PART as P0
from _classic_ui_part01 import PART as P1
from _classic_ui_part02 import PART as P2
from _classic_ui_part03 import PART as P3
from _classic_ui_part04 import PART as P4

_payload = P0 + P1 + P2 + P3 + P4
_source = zlib.decompress(base64.b64decode(_payload))
_text = _source.decode('utf-8')
_text = _yornis_branding.rebrand_classic_source(_text)
_yornis_branding.install_calibration_prompt()
_marker = "if __name__=='__main__':"
_patch = "\nimport research_workflow as _research_workflow\n_research_workflow.install(globals())\nimport yornis_calibration_gate_v0164 as _calibration_gate\n_required_calibration_hooks = ('load_image_file', 'start_calibration', 'finish_calibration', 'calculate')\n_missing_calibration_hooks = [name for name in _required_calibration_hooks if not callable(getattr(YomCephClassic, name, None))]\nif _missing_calibration_hooks:\n    raise RuntimeError('YOM DENTAL: faltan funciones del flujo obligatorio de calibración: ' + ', '.join(_missing_calibration_hooks))\n_calibration_gate.install_individual(YomCephClassic)\n_calibration_gate.install_database()\nimport yornis_workspace_ui_v0169 as _workspace_ui\n_workspace_ui.install_individual(YomCephClassic)\n\n"
if _marker not in _text:
    raise RuntimeError('Yornis Individual entry point not found')
_patched_source = _text.replace(_marker, _patch + _marker, 1).encode('utf-8')
exec(compile(_patched_source, '<yomceph_desktop_v131_classic>', 'exec'))
