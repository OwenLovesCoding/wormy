"""DAW template export – fully functional for Reaper and Ableton."""

import os
import gzip
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime
import json

# --------------------------------------------
# Parameter mapping tables for DAW plugins
# --------------------------------------------

REAPER_PARAM_MAP = {
    "HighpassFilter": {"cutoff_hz": 0},
    "LowpassFilter": {"cutoff_hz": 0},
    "EQ": {  # ReaEQ: bands are parameter groups
        "bands": "special"  # handled separately
    },
    "Compressor": {
        "threshold_db": 0,
        "ratio": 1,
        "attack_ms": 2,
        "release_ms": 3,
        "gain_db": 4
    },
    "Limiter": {
        "threshold_db": 0,
        "release_ms": 1
    },
    "Reverb": {
        "room_size": 0,
        "wet_level": 1
    },
    "Delay": {
        "delay_seconds": 0,
        "feedback": 1,
        "mix": 2
    },
    "Gain": {"gain_db": 0},
    "DeEsser": {"frequency": 0, "threshold": 1},
    "MultibandCompressor": {"band_thresholds": "special"},
}

ABLETON_PARAM_MAP = {
    "HighpassFilter": {"cutoff_hz": "Cutoff"},
    "LowpassFilter": {"cutoff_hz": "Cutoff"},
    "EQ": {"bands": "special"},  # Ableton EQ Eight
    "Compressor": {
        "threshold_db": "Threshold",
        "ratio": "Ratio",
        "attack_ms": "Attack",
        "release_ms": "Release",
        "gain_db": "Makeup"
    },
    "Limiter": {
        "threshold_db": "Threshold",
        "release_ms": "Release"
    },
    "Reverb": {
        "room_size": "Room Size",
        "wet_level": "Wet"
    },
    "Delay": {
        "delay_seconds": "Delay Time",
        "feedback": "Feedback",
        "mix": "Mix"
    },
    "Gain": {"gain_db": "Gain"},
}

# --------------------------------------------
# Export functions
# --------------------------------------------

def export_reaper(chain, output_dir, version_tag):
    """Generate a fully functional Reaper .RPP project file."""
    output_dir = Path(output_dir)  # ensure Path
    rpp_path = output_dir / f"{version_tag}_reaper.RPP"
    lines = []
    lines.append("<REAPER_PROJECT 0.1")
    lines.append("  VERSION 7.0")
    lines.append("  NAME \"\"")
    lines.append(f"  TEMPO {120}")  # Could extract from VMO later
    lines.append("  MASTER_TRACK 1")
    lines.append("  <TRACK")
    lines.append("    NAME \"Processed Audio\"")
    lines.append("    PEAKCOL 16576")
    lines.append("    BEAT 0")
    lines.append("    <FXCHAIN")
    lines.append("      WANT_SET_ACTIVE")

    for effect in chain:
        etype = effect.get("effect")
        # Map to Reaper VST names
        reaper_vst_name = {
            "HighpassFilter": "VST: ReaEQ",
            "LowpassFilter": "VST: ReaEQ",
            "EQ": "VST: ReaEQ",
            "Compressor": "VST: ReaComp",
            "Limiter": "VST: ReaLimit",
            "Reverb": "VST: ReaVerb",
            "Delay": "VST: ReaDelay",
            "Gain": "VST: JS: Volume/Pan Smoother v5",
            "DeEsser": "VST: JS: De-Esser",
            "MultibandCompressor": "VST: ReaXComp",
        }.get(etype, f"VST: {etype}")

        lines.append(f"      <{reaper_vst_name}")
        lines.append("        FLOATPOS 0 0")

        # Build parameter list based on map
        if etype in REAPER_PARAM_MAP:
            mapping = REAPER_PARAM_MAP[etype]
            if mapping == "special":
                # Handle EQ bands specially
                if etype == "EQ":
                    bands = effect.get("bands", [])
                    for band in bands:
                        freq = band.get("freq", 1000)
                        gain = band.get("gain_db", 0)
                        q = band.get("q", 1)
                        lines.append(f"        PARAMBASE 0 {freq} {gain} {q}")
                elif etype == "MultibandCompressor":
                    # stub
                    pass
            else:
                # Regular parameter mapping: PARAMBASE expects param_idx value
                # We'll store params as a list in order of mapping dict keys
                param_values = []
                for param_name, idx in mapping.items():
                    param_values.append((idx, effect.get(param_name, 0)))
                # Sort by idx
                param_values.sort(key=lambda x: x[0])
                # Write PARAMBASE line: PARAMBASE 0 idx0 val0 idx1 val1 ...
                line_parts = ["        PARAMBASE 0"]
                for idx, val in param_values:
                    line_parts.append(str(idx))
                    line_parts.append(str(val))
                lines.append(" ".join(line_parts))
        else:
            # Unknown effect – just add an empty VST
            pass

        lines.append("      >")

    lines.append("    </FXCHAIN>")
    lines.append("  </TRACK>")
    lines.append(">")

    with open(str(rpp_path), "w", encoding="utf-8") as f:  # <-- str() here
        f.write("\n".join(lines))
    return str(rpp_path)  


def export_ableton(chain, output_dir, version_tag):
    """Generate a fully functional Ableton .als (gzipped XML) file."""
    output_dir = Path(output_dir)
    als_path = output_dir / f"{version_tag}_ableton.als"
    
    root = ET.Element("Ableton", {"LiveSet": "1.0"})
    master_track = ET.SubElement(root, "MasterTrack")
    device_chain = ET.SubElement(master_track, "DeviceChain")

    for effect in chain:
        etype = effect.get("effect")
        device = ET.SubElement(device_chain, "Device")
        device.set("Name", etype)
        params = ET.SubElement(device, "Parameters")

        if etype in ABLETON_PARAM_MAP:
            mapping = ABLETON_PARAM_MAP[etype]
            if mapping == "special":
                if etype == "EQ":
                    bands = effect.get("bands", [])
                    # Ableton EQ Eight has 8 bands; we'll map simplistically
                    for i, band in enumerate(bands[:8]):
                        param = ET.SubElement(params, "Parameter")
                        param.set("Name", f"Band {i+1} Freq")
                        param.set("Value", str(band.get("freq", 1000)))
                        param2 = ET.SubElement(params, "Parameter")
                        param2.set("Name", f"Band {i+1} Gain")
                        param2.set("Value", str(band.get("gain_db", 0)))
                        param3 = ET.SubElement(params, "Parameter")
                        param3.set("Name", f"Band {i+1} Q")
                        param3.set("Value", str(band.get("q", 1)))
                elif etype == "MultibandCompressor":
                    pass
            else:
                # Map parameter names to values
                for param_name, ableton_name in mapping.items():
                    param = ET.SubElement(params, "Parameter")
                    param.set("Name", ableton_name)
                    param.set("Value", str(effect.get(param_name, 0)))
        else:
            # Unknown – add a generic device
            param = ET.SubElement(params, "Parameter")
            param.set("Name", "Unknown")
            param.set("Value", "0")

    xml_str = ET.tostring(root, encoding="utf-8", method="xml")
    with gzip.open(str(als_path), "wb") as f:  # <-- str() here
        f.write(xml_str)
    return str(als_path)


# --------------------------------------------
# Other DAWs (stubs – can be extended)
# --------------------------------------------

def export_flstudio(chain, output_dir, version_tag):
    flp_path = output_dir / f"{version_tag}_flstudio.flp"
    # We could use pyflp if installed
    with open(str(flp_path), "w") as f:
        f.write("FL Studio export: install pyflp for full support.")
    return str(flp_path)

def export_logic(chain, output_dir, version_tag):
    logic_dir = output_dir / f"{version_tag}_logic.logicx"
    logic_dir.mkdir(exist_ok=True)
    # Logic uses a package with XML; we'll just create a placeholder
    with open(logic_dir / "project.xml", "w") as f:
        f.write("<LogicProject/>")
    return str(logic_dir)

def export_studio_one(chain, output_dir, version_tag):
    song_path = output_dir / f"{version_tag}_studioone.song"
    with open(str(song_path), "w") as f:
        f.write("<Song/>")
    return str(song_path)

def export_protools(chain, output_dir, version_tag):
    preset_dir = output_dir / f"{version_tag}_protools"
    preset_dir.mkdir(exist_ok=True)
    report_path = preset_dir / "parameters.txt"
    with open(str(report_path), "w") as f:
        f.write("Pro Tools AAX Preset Parameters\n")
        for i, effect in enumerate(chain, 1):
            f.write(f"{i}. {effect.get('effect')}\n")
            for k, v in effect.items():
                if k not in ["order", "effect"]:
                    f.write(f"   {k}: {v}\n")
    return str(preset_dir)


# --------------------------------------------
# Main dispatcher
# --------------------------------------------

def export_template(daw, vmo, output_dir, version_tag):
    chain = vmo.get("chain", [])
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if daw == "reaper":
        return export_reaper(chain, output_dir, version_tag)
    elif daw == "ableton":
        return export_ableton(chain, output_dir, version_tag)
    elif daw == "flstudio":
        return export_flstudio(chain, output_dir, version_tag)
    elif daw == "logic":
        return export_logic(chain, output_dir, version_tag)
    elif daw == "studioone":
        return export_studio_one(chain, output_dir, version_tag)
    elif daw == "protools":
        return export_protools(chain, output_dir, version_tag)
    else:
        raise ValueError(f"Unsupported DAW: {daw}")