import tkinter as tk
from tkinter import filedialog, messagebox
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Entry:
    index: int
    sub_index: Optional[int]
    bit_length: int
    name: str
    data_type: str
    attributes: Dict[str, str]


@dataclass
class Mapping:
    index: int
    name: str
    attributes: Dict[str, str]
    excludes: List[int] = field(default_factory=list)
    entries: List[Entry] = field(default_factory=list)


@dataclass
class Device:
    vendor_id: int
    product_code: Optional[int]
    revision: Optional[int]
    type: str
    name: str
    pdo_assign: str
    pdo_config: str
    rx: List[Mapping] = field(default_factory=list)
    tx: List[Mapping] = field(default_factory=list)
    has_dc_mode: bool = False
    assign_activate_options: List[int] = field(default_factory=list)
    unmapped: List[Entry] = field(default_factory=list)


class EsiParser:
    """Read an EtherCATInfo catalog using the SZ Device Manager ESI rules."""

    @staticmethod
    def number(text, limit=0xFFFFFFFF, *, vendor=False):
        text = text.strip()
        prefix = text[:2].lower()
        base = 10
        if prefix in ("#x", "0x"):
            base = 16
        elif vendor and prefix in ("#b", "0b"):
            base = 2
        digits = text if base == 10 else text[2:]
        try:
            if "_" in digits or not digits.isascii() or digits.startswith("-"):
                raise ValueError
            value = int(digits, base)
            if not 0 <= value <= limit:
                raise ValueError
            return value
        except ValueError:
            raise ValueError(f"Invalid ESI number: {text}") from None

    @classmethod
    def value(cls, element, channel, limit=0xFFFF):
        if element is None:
            raise ValueError("Missing PDO index")
        value = cls.number(element.text or "") + channel * cls.number(element.get("ChnFac", "0"))
        if value > limit:
            raise ValueError(f"Out of range: {element.tag}")
        return value

    @classmethod
    def name(cls, parent, channel=0):
        label = parent.find("Name[@LcId='1033']")
        if label is None:
            label = parent.find("Name")
        if label is None:
            return ""
        text = "".join(label.itertext()).strip()
        if "ChnFac" in label.attrib:
            text = text.replace("#1", f"#{1 + channel * cls.number(label.get('ChnFac'))}")
        return text

    @classmethod
    def dictionary(cls, dictionary, entries):
        types = {cls.name(t): t for t in dictionary.findall("DataTypes/DataType")}
        for obj in dictionary.findall("Objects/Object"):
            index = cls.number(obj.findtext("Index", ""), 0xFFFF)
            if not index:
                continue
            record = types.get(obj.findtext("Type", "").strip())
            parts = record.findall("SubItem") if record is not None else []
            next_sub = 0
            for item in parts or [obj]:
                type_name = item.findtext("Type", "").strip()
                definition = types.get(type_name)
                size = item.findtext("BitSize", "").strip()
                dimensions = []
                base = ""
                if definition is not None:
                    size = size or definition.findtext("BitSize", "").strip()
                    dimensions = definition.findall("ArrayInfo")
                    base = definition.findtext("BaseType", "").strip()
                bits = cls.number(size) if size else 0
                start = next_sub
                sub = item.findtext("SubIdx")
                if sub is not None:
                    start = cls.number(sub, 0xFF)
                elif dimensions:
                    try:
                        lower = int(dimensions[0].findtext("LBound", "0"))
                    except ValueError:
                        lower = 0
                    if 0 < lower <= 255:
                        start = max(start, lower)
                if start > 255:
                    raise ValueError("Dictionary subindex out of range")

                # Keep arrays opaque if they cannot fit into the subindex space.
                count = 1
                for dim in dimensions:
                    length = cls.number(dim.findtext("Elements", ""))
                    if not length or length > 256 // count:
                        count = 0
                        break
                    count *= length
                expand = bool(dimensions and count and start + count <= 256 and bits % count == 0)
                if not expand:
                    count = 1
                flags = {}
                for key in ("Access", "PdoMapping"):
                    flag = item.findtext("Flags/" + key, obj.findtext("Flags/" + key))
                    if flag is not None:
                        flags[key] = flag.strip().upper()
                label = cls.name(item)
                next_sub = start + count
                for sub_index in range(start, next_sub):
                    entries[index, sub_index] = Entry(
                        index, sub_index, bits // count,
                        f"{label} [{sub_index}]" if expand else label,
                        base if expand and base else type_name, flags.copy()
                    )

    @classmethod
    def mapping(cls, source, templates):
        pdo = source
        ref = source.get("Ref")
        if ref is not None:
            if ref not in templates:
                raise ValueError(f"Unknown PDO reference: {ref}")
            pdo = templates[ref]
        channel = cls.number(source.get("Chn", "0"))
        mapping = Mapping(cls.value(pdo.find("Index"), channel), cls.name(pdo, channel),
                          {**pdo.attrib, **source.attrib})
        for item in pdo:
            if item.tag == "Exclude":
                mapping.excludes.append(cls.value(item, channel))
            elif item.tag == "Entry":
                sub = None
                if item.find("SubIndex") is not None:
                    sub = cls.value(item.find("SubIndex"), channel, 0xFF)
                mapping.entries.append(Entry(
                    cls.value(item.find("Index"), channel), sub, cls.number(item.findtext("BitLen", "")),
                    cls.name(item, channel), item.findtext("DataType", "").strip(), dict(item.attrib)
                ))
        return mapping

    @classmethod
    def device(cls, node, vendor, templates):
        kind = node.find("Type")
        attrs = kind.attrib if kind is not None else {}
        coe = node.find("Mailbox/CoE")
        capabilities = coe.attrib if coe is not None else {}
        device = Device(
            vendor,
            cls.number(attrs["ProductCode"]) if "ProductCode" in attrs else None,
            cls.number(attrs["RevisionNo"]) if "RevisionNo" in attrs else None,
            node.findtext("Type", "").strip(), cls.name(node),
            capabilities.get("PdoAssign", ""), capabilities.get("PdoConfig", "")
        )
        for field in node.findall("Dc/OpMode/AssignActivate"):
            value = cls.number(field.text or "", 0xFFFF)
            if value & 0x0100:
                device.has_dc_mode = True
            if value in (0x0300, 0x0700) and value not in device.assign_activate_options:
                device.assign_activate_options.append(value)

        dictionary = {}
        for profile in node.findall("Profile/Dictionary"):
            cls.dictionary(profile, dictionary)
        device.rx = [cls.mapping(p, templates) for p in node.findall("RxPdo")]
        device.tx = [cls.mapping(p, templates) for p in node.findall("TxPdo")]

        # Enrich every occurrence without changing the PDO order or bit layout.
        mapped = set()
        for pdo in device.rx + device.tx:
            for entry in pdo.entries:
                key = (entry.index, entry.sub_index or 0)
                found = dictionary.get(key)
                if found is not None:
                    mapped.add(key)
                    entry.name = entry.name or found.name
                    entry.data_type = entry.data_type or found.data_type
                    entry.attributes.update(found.attributes)
        device.unmapped = [dictionary[k] for k in sorted(dictionary.keys() - mapped)]
        return device

    @classmethod
    def parse(cls, path):
        root = ET.parse(path).getroot()
        for element in root.iter():
            element.tag = element.tag.rsplit("}", 1)[-1]
        if root.tag != "EtherCATInfo":
            raise ValueError("Expected EtherCATInfo")
        try:
            vendor = cls.number(root.findtext("Vendor/Id", ""), vendor=True)
        except ValueError:
            raise ValueError("Invalid ESI Vendor ID") from None
        templates = {p.get("RefName", ""): p for p in root.findall("Descriptions/Pdos/Pdo")}
        devices = []
        for node in root.findall("Descriptions/Devices/Device"):
            try:
                devices.append(cls.device(node, vendor, templates))
            except ValueError as exc:
                raise ValueError(f"{node.findtext('Type', '').strip()}: {exc}") from exc
        return devices


def hex8(v):
    return f"{v:08X}"

# =========================
# HAL MAPPINGS (CiA-402)
# =========================
CIA402_HAL = {
    "6040": "control-word",
    "6041": "status-word",
    "6060": "modes-of-operation",
    "6061": "modes-of-operation-display",
    "607A": "target-position",
    "6064": "actual-position",
    "60FF": "target-velocity",
    "606C": "actual-velocity",
    "6071": "target-torque",
    "6077": "actual-torque",
    "60B0": "position-offset",
    "60B1": "velocity-offset",
    "60B2": "torque-offset",
    "60F4": "following-error",
    "6065": "following-error-window",
    "6066": "following-error-timeout",
    "6072": "max-torque",
    "607F": "max-profile-velocity",
    "6080": "max-motor-speed",
    "60E0": "positive-torque-limit",
    "60E1": "negative-torque-limit",
    "607D": "software-position-limit",
    "60C2": "interpolation-time-period",
}

CUSTOM_HAL_PINS = {
    "60B8": "probe-cmd",
    "6060": "opmode",
    "603F": "error-code",
    "60B9": "probe-status",
    "60BA": "probe1-rising",
    "60FD": "mydigitalin",
    "6061": "opmode-display",
}

# =========================
# Main Class
# =========================
class ESI2LinuxCNC:
    def __init__(self, root):
        self.root = root
        self.root.title("ESI → LinuxCNC")
        self.esi = None
        self.original_xml = None
        self.rename_clicked = False

        # ===== GRID KONFIG =====
        root.columnconfigure(0, weight=1)
        root.columnconfigure(1, weight=9)
        root.rowconfigure(0, weight=1)

        # =========================
        # Left Panel – Buttons
        # =========================
        self.left = tk.Frame(root)
        self.left.grid(row=0, column=0, sticky="nswe")
        self.left.columnconfigure(0, weight=1)

        btn_opts = {"fill": "x", "padx": 6, "pady": 6, "ipady": 18}

        # Load ESI + Automatic Conversion
        tk.Button(self.left, text="Load ESI", command=self.load_esi)\
            .pack(**btn_opts)

        # Replace names (halPin only)
        tk.Button(self.left, text="Rename HAL pins (PDO)", command=self.replace_names)\
            .pack(**btn_opts)

        # Reduce PDO to CSV essentials
        tk.Button(self.left, text="Reduce pdo to csv essential", command=self.reduce_pdo_csv)\
            .pack(**btn_opts)

        # Reduce PDO to CSP essentials
        tk.Button(self.left, text="Reduce pdo to csp essential", command=self.reduce_pdo_csp)\
            .pack(**btn_opts)

        tk.Button(self.left, text="Duplicate slave", command=self.duplicate_slave)\
            .pack(**btn_opts)
        tk.Button(self.left, text="Save XML", command=self.save_xml)\
            .pack(**btn_opts)

        # =========================
        # RIGHT COLUMN – XML
        # =========================
        self.right = tk.Frame(root)
        self.right.grid(row=0, column=1, sticky="nswe")
        self.right.rowconfigure(0, weight=1)
        self.right.columnconfigure(0, weight=1)

        self.text = tk.Text(self.right, wrap="none")
        self.text.grid(row=0, column=0, sticky="nswe")

        yscroll = tk.Scrollbar(self.right, orient="vertical", command=self.text.yview)
        yscroll.grid(row=0, column=1, sticky="ns")

        xscroll = tk.Scrollbar(self.right, orient="horizontal", command=self.text.xview)
        xscroll.grid(row=1, column=0, sticky="ew")

        self.text.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)

    # =========================
    # LOAD ESI (with automatic conversion)
    # =========================
    def load_esi(self):
        path = filedialog.askopenfilename(filetypes=[("ESI XML", "*.xml"), ("All files", "*.*")])
        if not path:
            return

        try:
            devices = EsiParser.parse(path)
            if not devices:
                raise ValueError("No devices in ESI")
        except (OSError, ET.ParseError, ValueError, LookupError) as exc:
            messagebox.showerror("ESI", str(exc))
            return

        self.esi = devices
        # Automatic conversion after loading
        self.convert()
        messagebox.showinfo("OK", "ESI loaded and converted")

    # =========================
    # HAL for pdoEntry – only 6040, 6041 = u32, others = s32
    # =========================
    def _hal_for(self, idx, dtype):
        idx = idx.upper()
        halPin = CIA402_HAL.get(idx, f"obj-{idx.lower()}")
        halType = "u32" if idx in ["6040", "6041"] else "s32"
        return halPin, halType

    # =========================
    # Fixing tags
    # =========================
    def _device_comment(self):
        pairs = {}
        for device in self.esi or []:
            if device.product_code is None:
                continue
            key = (device.vendor_id, device.product_code)
            names = pairs.setdefault(key, [])
            name = device.type or device.name
            if name and name not in names:
                names.append(name)
        if len(pairs) <= 1:
            return ""
        lines = ["<!-- Available ESI devices (VID / PID):"]
        for (vid, pid), names in pairs.items():
            label = " / ".join(names)
            while "--" in label:
                label = label.replace("--", "- -")
            lines.append(f'  vid="{hex8(vid)}" pid="{hex8(pid)}"  {label}')
        lines.append("-->")
        return "\n".join(lines) + "\n"

    def _fix_close_tags(self, xml_text):
        xml_text = xml_text.replace(" />", "/>")
        xml_text = xml_text.replace("</slave></master>", "</slave>\n </master>")
        return self._device_comment() + xml_text

    # =========================
    # Conversion
    # =========================
    def convert(self):
        if not self.esi:
            messagebox.showerror("error", "first load ESI")
            return

        o = []
        o.append("<masters>")
        o.append(' <master idx="0" appTimePeriod="1000000" refClockSyncCycles="1">')
        for slave_idx, device in enumerate(self.esi):
            o.append(
                f'  <slave idx="{slave_idx}" type="generic" '
                f'vid="{hex8(device.vendor_id)}" '
                f'pid="{hex8(device.product_code or 0)}" '
                f'configPdos="true">'
            )
            o.append('   <dcConf assignActivate="300" sync0Cycle="*1" sync0Shift="0"/>')
            o.append('   <syncManager idx="0" dir="out"/>')
            o.append('   <syncManager idx="1" dir="in"/>')

            for sm, direction, mappings in ((2, "out", device.rx), (3, "in", device.tx)):
                o.append(f'   <syncManager idx="{sm}" dir="{direction}">')
                for pdo in mappings:
                    o.append(f'     <pdo idx="{pdo.index:04X}">')
                    for entry in pdo.entries:
                        idx = f"{entry.index:04X}"
                        halPin, halType = self._hal_for(idx, entry.data_type)
                        o.append(
                            f'       <pdoEntry idx="{idx}" subIdx="{entry.sub_index or 0:02}" '
                            f'bitLen="{entry.bit_length}" halPin="{halPin}" halType="{halType}"/>'
                        )
                    o.append("     </pdo>")
                o.append("   </syncManager>")
            o.append("  </slave>")
        o.append(" </master>")
        o.append("</masters>")

        xml_text = self._fix_close_tags("\n".join(o))
        self.text.delete("1.0", "end")
        self.text.insert("1.0", xml_text)
        self.original_xml = xml_text

    # =========================
    # Replace names (halPin only)
    # =========================
    def replace_names(self):
        txt = self.text.get("1.0", "end").strip()
        if not txt:
            messagebox.showerror("error", "Generate XML first")
            return

        try:
            root = ET.fromstring(txt)
        except ET.ParseError as e:
            messagebox.showerror("Błąd", f"Invalid XML: {e}")
            return

        for p in root.findall(".//pdoEntry"):
            idx = p.attrib.get("idx", "").replace("0x", "").upper()
            if idx in CUSTOM_HAL_PINS:
                p.set("halPin", CUSTOM_HAL_PINS[idx])

        xml = self._fix_close_tags(ET.tostring(root, encoding="unicode"))
        self.text.delete("1.0", "end")
        self.text.insert("1.0", xml)
        self.rename_clicked = True

    # =========================
    # Reduce only the first device from the original XML
    # =========================
    def _profile_group(self, groups, direction, target):
        # PdosParser::firstGroup selects the destination, not the source of all entries.
        if direction == "R":
            low, high = 0x1600, 0x17FF
            profile = (0x6040, 0x6060, target)
        else:
            low, high = 0x1A00, 0x1BFF
            profile = (0x6041, 0x6061, 0x6064, 0x606C, 0x6077, 0x603F)

        def index(element):
            return int(element.get("idx", "0"), 16)

        eligible = sorted((p for p in groups if low <= index(p) <= high), key=index)
        first = next((p for p in eligible if any(index(e) for e in p.findall("pdoEntry"))), None)
        if first is None:
            return None

        # Standard CiA 402 roles use subindex zero. Keep one occurrence per address.
        entries = {}
        for group in eligible:
            for entry in group.findall("pdoEntry"):
                idx = index(entry)
                if idx in profile and int(entry.get("subIdx", "0"), 16) == 0:
                    entries.setdefault(idx, entry)

        # Some drives expose feedback only in the object dictionary.
        if self.esi:
            for obj in self.esi[0].unmapped:
                if obj.index not in profile or obj.index in entries or obj.sub_index or not obj.bit_length:
                    continue
                mapping = obj.attributes.get("PdoMapping", "")
                if mapping and direction not in mapping:
                    continue
                idx = f"{obj.index:04X}"
                pin, hal_type = self._hal_for(idx, obj.data_type)
                entries[obj.index] = ET.Element("pdoEntry", idx=idx, subIdx="00",
                                                bitLen=str(obj.bit_length), halPin=pin, halType=hal_type)

        if not entries:
            return None
        first[:] = [entries[idx] for idx in profile if idx in entries]
        first.text = "\n       "
        for entry in first:
            entry.tail = "\n       "
        first[-1].tail = "\n     "
        first.tail = "\n   "
        return first

    def _reduce_pdo(self, target):
        # Always start with the full import so switching profiles restores entries.
        txt = self.original_xml or self.text.get("1.0", "end").strip()
        if not txt:
            messagebox.showerror("error", "Generate XML first")
            return
        try:
            root = ET.fromstring(txt)
        except ET.ParseError as e:
            messagebox.showerror("error", f"Invalid XML: {e}")
            return

        if self.original_xml is None:
            self.original_xml = txt
        master = root.find("master")
        if master is not None:
            for slave in master.findall("slave")[1:]:
                master.remove(slave)

        try:
            for sm in root.findall(".//syncManager"):
                groups = sm.findall("pdo")
                direction = {"out": "R", "in": "T"}.get(sm.get("dir"))
                if not groups or not direction:
                    continue
                selected = self._profile_group(groups, direction, target)
                for group in groups:
                    if group is not selected:
                        sm.remove(group)
        except ValueError as exc:
            messagebox.showerror("PDO", f"Invalid PDO address: {exc}")
            return

        # Jeśli wcześniej kliknięto „Rename HAL pins”, zastosuj te nazwy
        # do kopii bazowej przed redukcją PDO.
        if self.rename_clicked:
            for entry in root.findall(".//pdoEntry"):
                idx = entry.attrib.get("idx", "").replace("0x", "").upper()
                if idx in CUSTOM_HAL_PINS:
                    entry.set("halPin", CUSTOM_HAL_PINS[idx])

        xml = self._fix_close_tags(ET.tostring(root, encoding="unicode"))
        self.text.delete("1.0", "end")
        self.text.insert("1.0", xml)

    def reduce_pdo_csp(self):
        self._reduce_pdo(0x607A)

    def reduce_pdo_csv(self):
        self._reduce_pdo(0x60FF)

    # =========================
    # Slave duplication
    # =========================
    def duplicate_slave(self):
        txt = self.text.get("1.0", "end").strip()
        if not txt:
            messagebox.showerror("error", "Generate XML first")
            return

        root = ET.fromstring(txt)
        slaves = root.findall(".//slave")
        max_idx = max(int(s.attrib.get("idx", "0")) for s in slaves)

        # Duplicate the first generic slave (no longer assumes idx=1,
        # since EK1100 is not generated anymore)
        base_slave = root.find(".//slave[@type='generic']")
        if base_slave is None:
            messagebox.showerror("Błąd", "Brak slave typu generic")
            return

        new_slave = ET.fromstring(ET.tostring(base_slave, encoding="unicode"))
        new_slave.set("idx", str(max_idx + 1))
        root.find(".//master").append(new_slave)

        xml = self._fix_close_tags(ET.tostring(root, encoding="unicode"))
        self.text.delete("1.0", "end")
        self.text.insert("1.0", xml)

    # =========================
    # Save
    # =========================
    def save_xml(self):
        txt = self.text.get("1.0", "end").strip()
        if not txt:
            return

        path = filedialog.asksaveasfilename(
            initialfile="ethercat-conf.xml",
            defaultextension=".xml",
            filetypes=[("XML", "*.xml"), ("All files", "*.*")]
        )
        if not path:
            return

        with open(path, "w", encoding="utf-8") as f:
            f.write(txt)
        messagebox.showinfo("OK", "File saved")

# =========================
if __name__ == "__main__":
    root = tk.Tk()
    ESI2LinuxCNC(root)
    root.mainloop()
