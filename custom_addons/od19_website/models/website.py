import logging

from odoo import api, models
from odoo.http import request
from odoo.tools.json import scriptsafe as json_scriptsafe
from odoo.tools.translate import LazyTranslate

_logger = logging.getLogger(__name__)

# Lazy translation for module-level content constants.  The strings below are
# authored in English (the source of truth) and translated at render time
# through the active language, with the Thai copy living in ``i18n/th.po``.
_lt = LazyTranslate(__name__, default_lang="en_US")


def _translate_terms(value):
    """Recursively resolve ``_lt()`` terms in a nested list/dict structure.

    Module-level constants mix ``_lt()`` (translatable) and plain strings
    (identifiers such as keys, icons, image names or URLs).  JSON-LD payloads
    must contain real strings, so walk the structure and coerce every lazy
    term to its translated ``str`` before serialisation.
    """
    if isinstance(value, dict):
        return {key: _translate_terms(val) for key, val in value.items()}
    if isinstance(value, (list, tuple)):
        return [_translate_terms(item) for item in value]
    return str(value) if value is not None else value

# Spelled out once and reused as (a) the schema.org Organization description,
# (b) the fallback meta description for pages without their own copy.
OD19_ORG_DESCRIPTION = _lt(
    "The Auto-Info Co., Ltd. delivers total integrated automation solutions in "
    "industrial, building and terminal automation — PLC/SCADA, BMS/HVAC, tank "
    "gauging and loading control — with ISO 9001:2015 certified engineering, "
    "installation and service from Bangkok, Thailand."
)

# Canonical public identity used to build the schema.org Organization markup on
# every page.  It mirrors the contact details the site already shows in its
# header, footer and contact page, and is deliberately *not* read from the
# res.company record: that record may still hold Odoo's demo/placeholder values
# (e.g. "YourCompany" / "+1 555-555-5556"), which must never leak into the
# published structured data.
OD19_ORG_NAME = "The Auto-Info Co., Ltd."
OD19_ORG_PHONE = "+66 2 934 5410-6"
OD19_ORG_EMAIL = "sales@auto-info.co.th"
OD19_ORG_ADDRESS = {
    "@type": "PostalAddress",
    "streetAddress": "1359 Soi Ladprao 94 (Panjamitr), Ladprao Rd., "
                     "Plubpla, Wangthonglang",
    "addressLocality": "Bangkok",
    "postalCode": "10310",
    "addressCountry": "TH",
}

# Appended to the Odoo-generated robots.txt (the User-agent / Allow / Sitemap
# block is produced by the website.robots template itself).  Keep internal
# tooling and the employee portal out of the index, while explicitly inviting
# the major search and answer-engine (AI) crawlers so the company is easy to
# discover and easy for assistants to cite.
OD19_DEFAULT_ROBOTS = """# Auto-Info — keep private areas out of the index
Disallow: /web/
Disallow: /my/
Disallow: /employee-portal
"""

# Extra robots.txt block that welcomes the major AI / answer-engine crawlers.
# Appended after the Odoo-generated block by od19_setup_seo() so the public
# content is reachable by GPTBot, ClaudeBot, PerplexityBot, Google-Extended,
# CCBot, Baidu and Yandex while the private areas above stay disallowed.
OD19_AI_CRAWLER_ROBOTS = """# --- AI / answer-engine crawlers are welcome on the public site ---
User-agent: GPTBot
Allow: /
Disallow: /my/
Disallow: /web/
Disallow: /employee-portal

User-agent: OAI-SearchBot
Allow: /
Disallow: /my/
Disallow: /web/
Disallow: /employee-portal

User-agent: ChatGPT-User
Allow: /

User-agent: ClaudeBot
Allow: /
Disallow: /my/
Disallow: /web/
Disallow: /employee-portal

User-agent: anthropic-ai
Allow: /

User-agent: PerplexityBot
Allow: /
Disallow: /my/
Disallow: /web/
Disallow: /employee-portal

User-agent: Google-Extended
Allow: /

User-agent: Applebot-Extended
Allow: /

User-agent: CCBot
Allow: /

User-agent: Bytespider
Allow: /

User-agent: Baiduspider
Allow: /

User-agent: YandexBot
Allow: /
"""

# Marker used to detect whether the AI-crawler block is already present in a
# website's robots.txt, so od19_setup_seo() can append it exactly once.
OD19_AI_CRAWLER_MARKER = "AI / answer-engine crawlers"

# Odoo ships the website record as "My Website", which then leaks into every
# browser tab as "<page name> | My Website".  Brand it on install/upgrade.
DEFAULT_NAME = "My Website"
WEBSITE_NAME = "Auto-Info"

# Single source of truth for the product catalog shown on /products and
# cross-linked from the three service pages.  Keeping the data here means the
# catalog grid, the department filter counts and the "related products" strips
# can never drift apart.
OD19_PRODUCT_CATALOG = [
    # ----------------------------------------------------------------
    # Industrial Automation
    # ----------------------------------------------------------------
    {"dept": "industrial", "brand": "Schneider Electric", "name": "Modicon M580", "tag": "popular", "desc": _lt("High-performance ePAC controller engineered for demanding process and machine automation."), "specs": [_lt("Up to 4 racks"), _lt("Ethernet/IP + Modbus"), _lt("Hot-standby ready")], "img": "industrial-m580.jpg"},
    {"dept": "industrial", "brand": "Schneider Electric", "name": "Modicon M340", "tag": "popular", "desc": _lt("Modular PLC platform delivering reliable control for mid-range industrial applications."), "specs": [_lt("Modular I/O"), _lt("Fast CPU cycle"), _lt("Compact footprint")], "img": "industrial-m340.jpg"},
    {"dept": "industrial", "brand": "Schneider Electric", "name": "Modicon M221", "tag": "popular", "desc": _lt("Compact logic controller that makes simple machines smart and connected at an entry price."), "specs": [_lt("Book and brick form"), _lt("Embedded Ethernet"), _lt("Web server")], "img": "industrial-m221.jpg"},
    {"dept": "industrial", "brand": "Schneider Electric", "name": "Magelis HMI", "desc": _lt("Vivid touch-panel interfaces that put plant data and alarms right at the operator fingertips."), "specs": [_lt("7 to 15 inch"), _lt("Multi-touch"), _lt("IP66 front")], "img": "industrial-magelis-hmi.jpg"},
    {"dept": "industrial", "brand": "Schneider Electric", "name": "Harmony iPC", "desc": _lt("Industrial box and panel PCs built to run SCADA and visualisation reliably on the plant floor."), "specs": [_lt("Fanless option"), _lt("Wide temperature"), _lt("Long lifecycle")], "img": "industrial-harmony-ipc.jpg"},
    {"dept": "industrial", "brand": "Schneider Electric", "name": "Altivar Process Drive", "tag": "popular", "desc": _lt("Heavy-duty variable speed drives that cut energy use across pumps fans and conveyors."), "specs": [_lt("0.75 to 630 kW"), _lt("Built-in safety"), _lt("Energy dashboard")], "img": "industrial-altivar-drive.jpg"},
    {"dept": "industrial", "brand": "Schneider Electric", "name": "Lexium 28 Servo Drive", "tag": "popular", "desc": _lt("Compact servo system pairing drive and motor for precise high-throughput motion control."), "specs": [_lt("0.05 to 2 kW"), _lt("EtherCAT / CANopen"), _lt("Auto-tuning")], "img": "industrial-lexium28.jpg"},
    {"dept": "industrial", "brand": "Schneider Electric", "name": "TeSys D Contactor", "tag": "popular", "desc": _lt("The workhorse of motor control — rugged contactors trusted in panels across the plant."), "specs": [_lt("Up to 95 A"), _lt("AC-3 rated"), _lt("Wide coil range")], "img": "industrial-tesys-d.jpg"},
    {"dept": "industrial", "brand": "Schneider Electric", "name": "EcoStruxure Plant", "desc": _lt("IIoT-ready automation architecture connecting the shop floor to the top floor in real time."), "specs": [_lt("Edge control"), _lt("Cloud analytics"), _lt("Open protocol")], "img": "industrial-ecostruxure.jpg"},
    {"dept": "industrial", "brand": "Siemens", "name": "SIMATIC S7-1500", "tag": "popular", "desc": _lt("Flagship controller family for demanding machine and process automation with integrated diagnostics."), "specs": [_lt("High-speed CPU"), _lt("PROFINET IRT"), _lt("Integrated safety")], "img": "industrial-s7-1500.jpg"},
    {"dept": "industrial", "brand": "Siemens", "name": "SIMATIC ET 200SP", "tag": "popular", "desc": _lt("Distributed I/O platform that scales from a single station to a full plant with minimal wiring."), "specs": [_lt("IP20 distributed"), _lt("Hot-swap modules"), _lt("PROFINET")], "img": "industrial-et200sp.jpg"},
    {"dept": "industrial", "brand": "Siemens", "name": "SINAMICS G120", "tag": "popular", "desc": _lt("Modular drive system delivering efficient, reliable speed control for standard applications."), "specs": [_lt("0.37 to 250 kW"), _lt("Modular design"), _lt("Safe Torque Off")], "img": "industrial-sinamics-g120.jpg"},
    {"dept": "industrial", "brand": "Siemens", "name": "SCALANCE X", "desc": _lt("Industrial Ethernet switches that keep control networks running with deterministic uptime."), "specs": [_lt("Managed / unmanaged"), _lt("Ring redundancy"), _lt("Rugged housing")], "img": "industrial-scalance-x.jpg"},
    {"dept": "industrial", "brand": "Siemens", "name": "SIMATIC HMI Comfort", "desc": _lt("High-resolution operator panels with vivid graphics and robust touch for every machine."), "specs": [_lt("7 to 22 inch"), _lt("Multitouch"), _lt("High-brightness")], "img": "industrial-simatic-hmi.jpg"},
    {"dept": "industrial", "brand": "ABB", "name": "ACS880 Industrial Drive", "tag": "popular", "desc": _lt("All-compatible drive that controls any AC motor with outstanding energy efficiency and safety."), "specs": [_lt("0.55 to 6000 kW"), _lt("Direct torque control"), _lt("Built-in safety")], "img": "industrial-acs880.jpg"},
    {"dept": "industrial", "brand": "ABB", "name": "AC500 PLC", "desc": _lt("Scalable control platform with powerful communication and redundancy for demanding processes."), "specs": [_lt("Scalable CPUs"), _lt("SIL3 capable"), _lt("Ethernet + PROFINET")], "img": "industrial-ac500.jpg"},
    {"dept": "industrial", "brand": "Rockwell Automation", "name": "CompactLogix 5380", "desc": _lt("Modern Logix controller bringing high performance motion and safety into a compact frame."), "specs": [_lt("Dual-port EtherNet/IP"), _lt("Motion capable"), _lt("Integrated safety")], "img": "industrial-compactlogix.jpg"},
    {"dept": "industrial", "brand": "Endress+Hauser", "name": "Promass F Coriolis", "tag": "rare", "desc": _lt("Premium Coriolis flowmeter delivering custody-transfer accuracy in the harshest processes."), "specs": [_lt("Mass + density"), _lt("Custody transfer"), _lt("No moving parts")], "img": "industrial-promass-f.jpg"},
    {"dept": "industrial", "brand": "Endress+Hauser", "name": "Cerabar M Pressure", "desc": _lt("Robust pressure transmitter for gauge and absolute measurement in industrial processes."), "specs": [_lt("HART / 4-20 mA"), _lt("Wide range"), _lt("Harsh-duty sensor")], "img": "industrial-cerabar-m.jpg"},
    {"dept": "industrial", "brand": "Emerson", "name": "Rosemount Pressure Transmitter", "tag": "popular", "desc": _lt("Precision pressure measurement built to survive the toughest process environments."), "specs": [_lt("High accuracy"), _lt("HART / 4-20 mA"), _lt("Hazardous area")], "img": "industrial-rosemount-pressure.jpg"},
    {"dept": "industrial", "brand": "Emerson", "name": "Rosemount 644 Temperature", "desc": _lt("Universal head-mount temperature transmitter supporting every common sensor type."), "specs": [_lt("RTD / thermocouple"), _lt("HART"), _lt("Dual sensor")], "img": "industrial-rosemount-644.jpg"},
    {"dept": "industrial", "brand": "Emerson", "name": "Micro Motion Coriolis Meter", "tag": "rare", "desc": _lt("Direct mass flow measurement delivering accuracy for critical batching and custody transfer."), "specs": [_lt("Mass + density"), _lt("No moving parts"), _lt("Custody transfer")], "img": "industrial-coriolis-meter.jpg"},
    {"dept": "industrial", "brand": "Emerson", "name": "DeltaV DCS", "tag": "rare", "desc": _lt("Distributed control system that unifies process control, batch and safety in one platform."), "specs": [_lt("Digital automation"), _lt("Batch + safety"), _lt("Scalable")], "img": "industrial-deltav.jpg"},
    {"dept": "industrial", "brand": "Yokogawa", "name": "CENTUM VP DCS", "tag": "rare", "desc": _lt("Battle-tested distributed control system trusted in refineries and large process plants."), "specs": [_lt("High availability"), _lt("Field digital"), _lt("Long lifecycle")], "img": "industrial-centum-vp.jpg"},
    {"dept": "industrial", "brand": "Phoenix Contact", "name": "QUINT Power Supply", "tag": "popular", "desc": _lt("Reliable DIN-rail power supply with intelligent diagnostics and high overload capability."), "specs": [_lt("24 V DC"), _lt("Diagnostic signalling"), _lt("High efficiency")], "img": "industrial-quint-psu.jpg"},
    {"dept": "industrial", "brand": "Moxa", "name": "EDR-G903 Router", "tag": "rare", "desc": _lt("Industrial secure router with firewall and VPN to protect critical control networks."), "specs": [_lt("NAT / firewall"), _lt("WAN redundancy"), _lt("Wide temperature")], "img": "industrial-moxa-edr.jpg"},
    {"dept": "industrial", "brand": "SICK", "name": "Flexi Soft Safety Controller", "tag": "rare", "desc": _lt("Modular safety controller that brings machine safety logic and diagnosis into one rugged unit."), "specs": [_lt("SIL3 / PL e"), _lt("Modular I/O"), _lt("Safe networking")], "img": "industrial-flexi-soft.jpg"},
    {"dept": "industrial", "brand": "WEG", "name": "W22 Motor", "desc": _lt("High-efficiency induction motor engineered for reliability and low total cost of ownership."), "specs": [_lt("IE3 efficiency"), _lt("IP55"), _lt("Wide power range")], "img": "industrial-weg-w22.jpg"},
    {"dept": "industrial", "brand": "Auto-Info Engineering", "name": "SCADA Centralized System", "tag": "popular", "desc": _lt("Centralized supervisory control and data acquisition for complete plant visibility."), "specs": [_lt("Real-time trends"), _lt("Alarm management"), _lt("Historian logging")], "img": "industrial-scada.jpg"},
    {"dept": "industrial", "brand": "Auto-Info Engineering", "name": "Custom Control Panel", "desc": _lt("Engineered control cabinets assembled wired and tested for your exact process."), "specs": [_lt("IP-rated enclosures"), _lt("Wired and tested"), _lt("UL / IEC build")], "img": "industrial-control-panel.jpg"},
    # ----------------------------------------------------------------
    # Building Automation
    # ----------------------------------------------------------------
    {"dept": "building", "brand": "Siemens", "name": "Desigo CC", "tag": "popular", "desc": _lt("Integrated building management platform unifying HVAC lighting and energy in one view."), "specs": [_lt("Multi-discipline"), _lt("Web access"), _lt("Open BACnet")], "img": "building-desigo-cc.jpg"},
    {"dept": "building", "brand": "Siemens", "name": "Desigo PXC Controller", "tag": "popular", "desc": _lt("Programmable automation controller at the heart of Siemens building control systems."), "specs": [_lt("BACnet native"), _lt("Modular I/O"), _lt("Graphical engineering")], "img": "building-desigo-pxc.jpg"},
    {"dept": "building", "brand": "Siemens", "name": "RDF Room Thermostat", "tag": "popular", "desc": _lt("Room thermostat with integrated sensors and BACnet communication for precise comfort control."), "specs": [_lt("Knx / BACnet"), _lt("Fan-coil control"), _lt("Touch display")], "img": "building-rdf-thermostat.jpg"},
    {"dept": "building", "brand": "Siemens", "name": "QFA Humidity Sensor", "desc": _lt("Accurate humidity and temperature sensing for HVAC, clean rooms and labs."), "specs": [_lt("High accuracy"), _lt("Duct / room"), _lt("Low drift")], "img": "building-qfa-humidity.jpg"},
    {"dept": "building", "brand": "Siemens", "name": "Synco 700", "desc": _lt("Autonomous HVAC controller for plants, boilers and district heating where reliability matters."), "specs": [_lt("Stand-alone control"), _lt("Native BACnet"), _lt("Preconfigured plants")], "img": "building-synco700.jpg"},
    {"dept": "building", "brand": "Siemens", "name": "Symaro Sensors", "desc": _lt("Temperature humidity and CO2 sensors that keep HVAC performance precise and efficient."), "specs": [_lt("High accuracy"), _lt("Room and duct"), _lt("Low drift")], "img": "building-symaro-sensors.jpg"},
    {"dept": "building", "brand": "Schneider Electric", "name": "EcoStruxure Building Operation", "tag": "popular", "desc": _lt("Open multi-protocol BMS software that unifies every building subsystem and site."), "specs": [_lt("Multi-site"), _lt("Open protocols"), _lt("BI reporting")], "img": "building-ebo.jpg"},
    {"dept": "building", "brand": "Schneider Electric", "name": "SmartX MP-C Controller", "desc": _lt("IP-native field controller combining automation server and I/O for building systems."), "specs": [_lt("BACnet / Modbus"), _lt("IP native"), _lt("Local trends")], "img": "building-smartx-mp-c.jpg"},
    {"dept": "building", "brand": "Johnson Controls", "name": "Metasys BMS", "tag": "popular", "desc": _lt("Proven building management platform delivering intelligent control across the estate."), "specs": [_lt("BACnet / N2"), _lt("Fault detection"), _lt("Energy dashboards")], "img": "building-metasys.jpg"},
    {"dept": "building", "brand": "Honeywell", "name": "WEBs N4", "tag": "rare", "desc": _lt("Open Niagara-based building automation platform unifying diverse systems and protocols."), "specs": [_lt("Niagara N4"), _lt("Multi-protocol"), _lt("IP consolidation")], "img": "building-webs-n4.jpg"},
    {"dept": "building", "brand": "Belimo", "name": "Damper Actuator", "tag": "popular", "desc": _lt("Reliable motorised damper actuators for air handling and ventilation control."), "specs": [_lt("Spring return"), _lt("2 to 20 Nm"), _lt("BACnet / MP-Bus")], "img": "building-belimo-actuator.jpg"},
    {"dept": "building", "brand": "Belimo", "name": "Zone Valve Actuator", "desc": _lt("Compact valve actuators for precise water-side control in fan-coil and heating circuits."), "specs": [_lt("2 and 3 port"), _lt("Fail-safe option"), _lt("Low power")], "img": "building-belimo-valve.jpg"},
    {"dept": "building", "brand": "Danfoss", "name": "VLT HVAC Drive", "desc": _lt("Purpose-built HVAC drive that maximises energy savings in fans and pumps."), "specs": [_lt("0.25 to 1400 kW"), _lt("BACnet / Modbus"), _lt("Energy optimisation")], "img": "building-danfoss-vlt-hvac.jpg"},
    {"dept": "building", "brand": "Vaisala", "name": "HMT Humidity Transmitter", "tag": "rare", "desc": _lt("High-accuracy humidity and temperature transmitter for demanding HVAC and industrial air."), "specs": [_lt("High accuracy"), _lt("HUMICAP sensor"), _lt("Wide range")], "img": "building-vaisala-hmt.jpg"},
    {"dept": "building", "brand": "Auto-Info Engineering", "name": "HVAC Control System", "desc": _lt("Smart HVAC automation that balances comfort air quality and energy cost."), "specs": [_lt("VAV and AHU"), _lt("Demand control"), _lt("Energy saving")], "img": "building-hvac-control.jpg"},
    {"dept": "building", "brand": "Auto-Info Engineering", "name": "Environmental Monitoring", "tag": "popular", "desc": _lt("Continuous GMP-grade monitoring of critical clean room parameters with full audit trail."), "specs": [_lt("21 CFR Part 11"), _lt("Real-time alerts"), _lt("Audit trail")], "img": "building-env-monitoring.jpg"},
    {"dept": "building", "brand": "Auto-Info Engineering", "name": "Fume Hood Controller", "desc": _lt("Adaptive airflow control that protects lab users while reducing exhaust energy."), "specs": [_lt("VAV airflow"), _lt("Sash sensing"), _lt("Lab safety")], "img": "building-fume-hood.jpg"},
    {"dept": "building", "brand": "Auto-Info Engineering", "name": "Energy Management System", "desc": _lt("Track and optimize building energy consumption with live dashboards and reporting."), "specs": [_lt("Sub-metering"), _lt("KPI dashboard"), _lt("ISO 50001")], "img": "building-energy-management.jpg"},
    {"dept": "building", "brand": "Auto-Info Engineering", "name": "Building Management System", "desc": _lt("Centralize control of every building subsystem from a single intuitive interface."), "specs": [_lt("Single pane"), _lt("Scheduling"), _lt("Fault detection")], "img": "building-bms.jpg"},
    {"dept": "building", "brand": "Auto-Info Engineering", "name": "Clean Room Control", "desc": _lt("GMP-compliant clean room automation maintaining pressure temperature and particle limits."), "specs": [_lt("Pressure cascade"), _lt("GMP ready"), _lt("Validated")], "img": "building-cleanroom-control.jpg"},
    {"dept": "building", "brand": "Auto-Info Engineering", "name": "Pharma Cleanroom AHU", "tag": "rare", "desc": _lt("Purpose-built air handling unit delivering qualified GMP air-change and pressure regimes."), "specs": [_lt("GMP qualified"), _lt("HEPA filtration"), _lt("Validation ready")], "img": "building-pharma-ahu.jpg"},
    # ----------------------------------------------------------------
    # Terminal Automation
    # ----------------------------------------------------------------
    {"dept": "terminal", "brand": "Emerson Rosemount", "name": "Servo Gauge 854 ATG", "tag": "popular", "desc": _lt("Automatic tank gauging delivering precise level and inventory for terminal storage."), "specs": [_lt("Custody accuracy"), _lt("Servo level"), _lt("Live inventory")], "img": "terminal-servo-gauge.jpg"},
    {"dept": "terminal", "brand": "Emerson Rosemount", "name": "Rosemount 5900S Radar", "tag": "popular", "desc": _lt("High-precision radar level gauge for custody-transfer inventory on large storage tanks."), "specs": [_lt("Custody accuracy"), _lt("Non-contact radar"), _lt("Multi-tank")], "img": "terminal-5900s.jpg"},
    {"dept": "terminal", "brand": "Emerson Rosemount", "name": "Rosemount 2240S Temperature", "desc": _lt("Multi-point temperature transmitter for accurate average temperature and net volume."), "specs": [_lt("Multi-spot RTD"), _lt("HART"), _lt("Average temperature")], "img": "terminal-2240s.jpg"},
    {"dept": "terminal", "brand": "Emerson Rosemount", "name": "Tank Side Monitor", "desc": _lt("Field interface hub gathering tank sensor data onto a single reliable network."), "specs": [_lt("Field hub"), _lt("Multi-sensor"), _lt("Tankbus")], "img": "terminal-tank-side-monitor.jpg"},
    {"dept": "terminal", "brand": "Emerson Rosemount", "name": "Radar Level Gauge", "desc": _lt("Non-contact radar level measurement for accurate inventory with zero maintenance."), "specs": [_lt("Non-contact"), _lt("High accuracy"), _lt("Retrofit ready")], "img": "terminal-radar-gauge.jpg"},
    {"dept": "terminal", "brand": "Honeywell Enraf", "name": "Enraf Entis Pro", "tag": "rare", "desc": _lt("Integrated tank inventory and terminal management software for custody-accurate operations."), "specs": [_lt("Tank inventory"), _lt("Custody transfer"), _lt("Movement control")], "img": "terminal-enraf-entis.jpg"},
    {"dept": "terminal", "brand": "Honeywell Enraf", "name": "Enraf SmartRadar", "desc": _lt("Precision radar gauge engineered for accurate custody-transfer level in storage tanks."), "specs": [_lt("Non-contact radar"), _lt("Custody accuracy"), _lt("Multi-tank hub")], "img": "terminal-enraf-smartradar.jpg"},
    {"dept": "terminal", "brand": "OPW", "name": "Fusion 4 MSC-L", "tag": "popular", "desc": _lt("Advanced load controller for metering batching and safe truck and rail load-out."), "specs": [_lt("Multi-stream"), _lt("Blend control"), _lt("Safe loading")], "img": "terminal-fusion4-msc.jpg"},
    {"dept": "terminal", "brand": "OPW", "name": "Scully Overfill System", "tag": "rare", "desc": _lt("Independent overfill protection for safe top and bottom loading of tankers and railcars."), "specs": [_lt("SIL rated"), _lt("Independent"), _lt("Self-testing")], "img": "terminal-scully.jpg"},
    {"dept": "terminal", "brand": "OPW", "name": "2000 Series Loading Arm", "desc": _lt("Rugged loading arms with swivel joints that keep tanker load-out fast and leak-free."), "specs": [_lt("Top and bottom"), _lt("Swivel joints"), _lt("Vapour style")], "img": "terminal-opw-loading-arm.jpg"},
    {"dept": "terminal", "brand": "OPW", "name": "Vapour Recovery Unit", "desc": _lt("Closed-loop vapour recovery that captures emissions during loading and returns them safely."), "specs": [_lt("Emission control"), _lt("Closed loop"), _lt("Compliance ready")], "img": "terminal-vapour-recovery.jpg"},
    {"dept": "terminal", "brand": "Fluidwell", "name": "F-Series Flow Computer", "tag": "rare", "desc": _lt("Ex-proof flow computers for precise batch control and custody metering in the field."), "specs": [_lt("Intrinsically safe"), _lt("Batch control"), _lt("ATEX / IECEx")], "img": "terminal-fluidwell-flowcomputer.jpg"},
    {"dept": "terminal", "brand": "Rotork", "name": "Electric Valve Actuator", "tag": "rare", "desc": _lt("Reliable electric valve actuation for safe, remote operation of terminal pipelines."), "specs": [_lt("On-off / modulating"), _lt("SIL capable"), _lt("Fieldbus ready")], "img": "terminal-rotork-actuator.jpg"},
    {"dept": "terminal", "brand": "Endress+Hauser", "name": "Proservo NMS81", "desc": _lt("High-accuracy servo tank gauge for custody transfer with multi-sensor capability."), "specs": [_lt("Servo accuracy"), _lt("Multi-sensor"), _lt("Custody transfer")], "img": "terminal-proservo-nms81.jpg"},
    {"dept": "terminal", "brand": "Endress+Hauser", "name": "Micropilot FMR5xx Radar", "desc": _lt("Non-contact radar level measurement for inventory in demanding terminal environments."), "specs": [_lt("Non-contact"), _lt("High accuracy"), _lt("HART")], "img": "terminal-micropilot.jpg"},
    {"dept": "terminal", "brand": "Auto-Info Engineering", "name": "Tank Inventory System", "desc": _lt("Real-time tank inventory with reconciliation and loss detection across the terminal."), "specs": [_lt("Live inventory"), _lt("Reconciliation"), _lt("Loss detection")], "img": "terminal-tank-inventory.jpg"},
    {"dept": "terminal", "brand": "Auto-Info Engineering", "name": "Terminal Management System", "tag": "popular", "desc": _lt("Integrated TMS orchestrating loading access control and documentation end to end."), "specs": [_lt("Order to load"), _lt("Access control"), _lt("Reporting")], "img": "terminal-tms.jpg"},
    {"dept": "terminal", "brand": "Auto-Info Engineering", "name": "Overfill Prevention System", "desc": _lt("Independent safety layer that prevents overfill and protects people and assets."), "specs": [_lt("SIL rated"), _lt("Independent"), _lt("Self-test")], "img": "terminal-overfill-prevention.jpg"},
    {"dept": "terminal", "brand": "Auto-Info Engineering", "name": "Loading Arm and Metering Skid", "desc": _lt("Automated loading arms and metering skids for fast accurate tanker load-out."), "specs": [_lt("Top and bottom"), _lt("Metering skid"), _lt("Vapor recovery")], "img": "terminal-loading-arm-skid.jpg"},
    {"dept": "terminal", "brand": "Auto-Info Engineering", "name": "Marine Loading Arm", "tag": "rare", "desc": _lt("Heavy-duty marine loading arms engineered for safe high-flow jetty transfer at port."), "specs": [_lt("Jetty grade"), _lt("High flow"), _lt("Safety interlocks")], "img": "terminal-marine-loading-arm.jpg"},
]

# ----------------------------------------------------------------------
# Product groups (15 families).  The catalog page renders one section per
# group so the storefront reads as a set of clearly-labelled product families
# rather than one undifferentiated wall of cards.  ``dept`` keeps the coarse
# Industrial / Building / Terminal split used by the three service pages;
# ``group`` is the finer family shown on the shop floor.
# ----------------------------------------------------------------------
OD19_PRODUCT_GROUPS = [
    # Industrial Automation
    {"key": "plc", "dept": "industrial", "label": _lt("Controllers & PLCs"), "icon": "fa-microchip",
     "desc": _lt("Programmable controllers, distributed I/O and edge controllers that form the brain of every automated plant.")},
    {"key": "drives", "dept": "industrial", "label": _lt("Drives & Motion Control"), "icon": "fa-tachometer",
     "desc": _lt("Variable-speed drives, servo systems and motors that cut energy use and deliver precise motion.")},
    {"key": "hmi", "dept": "industrial", "label": _lt("HMI & Industrial Computing"), "icon": "fa-desktop",
     "desc": _lt("Touch panels, operator terminals and industrial PCs for clear, reliable human-machine interaction.")},
    {"key": "networking", "dept": "industrial", "label": _lt("Industrial Networking & Cybersecurity"), "icon": "fa-sitemap",
     "desc": _lt("Rugged switches, gateways and secure routers that keep control networks deterministic and protected.")},
    {"key": "instrumentation", "dept": "industrial", "label": _lt("Process Instrumentation"), "icon": "fa-thermometer-half",
     "desc": _lt("Pressure, temperature, level and flow measurement with custody-transfer-grade accuracy.")},
    {"key": "process", "dept": "industrial", "label": _lt("SCADA, DCS & Historian"), "icon": "fa-line-chart",
     "desc": _lt("Supervisory control, distributed control and historian platforms that unify plant-wide data.")},
    {"key": "power", "dept": "industrial", "label": _lt("Power, Panels & Electrical"), "icon": "fa-plug",
     "desc": _lt("DIN-rail power supplies, surge protection, UPS and engineered control panels for dependable power.")},
    {"key": "safety", "dept": "industrial", "label": _lt("Machine Safety & Motor Control"), "icon": "fa-shield",
     "desc": _lt("Safety controllers, relays, contactors and light curtains that protect people and machinery.")},
    # Building Automation
    {"key": "bms", "dept": "building", "label": _lt("Building Management Systems"), "icon": "fa-building-o",
     "desc": _lt("Open, multi-protocol BMS platforms that unify every building subsystem on one pane of glass.")},
    {"key": "hvac", "dept": "building", "label": _lt("HVAC & Comfort Control"), "icon": "fa-snowflake-o",
     "desc": _lt("Controllers, actuators and sensors for precise, energy-efficient indoor climate control.")},
    {"key": "energy", "dept": "building", "label": _lt("Energy & Environmental Monitoring"), "icon": "fa-bolt",
     "desc": _lt("Metering, sub-metering and dashboards that turn building data into measurable savings.")},
    {"key": "lifescience", "dept": "building", "label": _lt("Clean Room & Life-Science Systems"), "icon": "fa-flask",
     "desc": _lt("GMP-ready clean-room, HVAC and monitoring systems for pharmaceutical and life-science facilities.")},
    # Terminal Automation
    {"key": "tank", "dept": "terminal", "label": _lt("Tank Gauging & Inventory"), "icon": "fa-tint",
     "desc": _lt("Custody-accurate level, temperature and inventory measurement for storage tanks and tank farms.")},
    {"key": "loading", "dept": "terminal", "label": _lt("Loading & Terminal Control"), "icon": "fa-truck",
     "desc": _lt("Loading arms, batch controllers and terminal management for safe, fast and accurate load-out.")},
    {"key": "valves", "dept": "terminal", "label": _lt("Valves & Actuation"), "icon": "fa-cogs",
     "desc": _lt("Electric and pneumatic actuation for safe remote control of terminal pipelines and manifolds.")},
]

# Maps every entry of OD19_PRODUCT_CATALOG (by image filename, which is unique)
# to its product group.  New products carry their group inline in
# OD19_PRODUCT_EXTRA below.
OD19_PRODUCT_GROUP_BY_IMG = {
    "industrial-m580.jpg": "plc",
    "industrial-m340.jpg": "plc",
    "industrial-m221.jpg": "plc",
    "industrial-s7-1500.jpg": "plc",
    "industrial-et200sp.jpg": "plc",
    "industrial-ac500.jpg": "plc",
    "industrial-compactlogix.jpg": "plc",
    "industrial-magelis-hmi.jpg": "hmi",
    "industrial-harmony-ipc.jpg": "hmi",
    "industrial-simatic-hmi.jpg": "hmi",
    "industrial-altivar-drive.jpg": "drives",
    "industrial-lexium28.jpg": "drives",
    "industrial-sinamics-g120.jpg": "drives",
    "industrial-acs880.jpg": "drives",
    "industrial-weg-w22.jpg": "drives",
    "industrial-tesys-d.jpg": "safety",
    "industrial-flexi-soft.jpg": "safety",
    "industrial-scalance-x.jpg": "networking",
    "industrial-moxa-edr.jpg": "networking",
    "industrial-quint-psu.jpg": "power",
    "industrial-control-panel.jpg": "power",
    "industrial-promass-f.jpg": "instrumentation",
    "industrial-cerabar-m.jpg": "instrumentation",
    "industrial-rosemount-pressure.jpg": "instrumentation",
    "industrial-rosemount-644.jpg": "instrumentation",
    "industrial-coriolis-meter.jpg": "instrumentation",
    "industrial-ecostruxure.jpg": "process",
    "industrial-deltav.jpg": "process",
    "industrial-centum-vp.jpg": "process",
    "industrial-scada.jpg": "process",
    "building-desigo-cc.jpg": "bms",
    "building-desigo-pxc.jpg": "bms",
    "building-ebo.jpg": "bms",
    "building-smartx-mp-c.jpg": "bms",
    "building-metasys.jpg": "bms",
    "building-webs-n4.jpg": "bms",
    "building-bms.jpg": "bms",
    "building-rdf-thermostat.jpg": "hvac",
    "building-qfa-humidity.jpg": "hvac",
    "building-synco700.jpg": "hvac",
    "building-symaro-sensors.jpg": "hvac",
    "building-belimo-actuator.jpg": "hvac",
    "building-belimo-valve.jpg": "hvac",
    "building-danfoss-vlt-hvac.jpg": "hvac",
    "building-vaisala-hmt.jpg": "hvac",
    "building-hvac-control.jpg": "hvac",
    "building-energy-management.jpg": "energy",
    "building-env-monitoring.jpg": "lifescience",
    "building-fume-hood.jpg": "lifescience",
    "building-cleanroom-control.jpg": "lifescience",
    "building-pharma-ahu.jpg": "lifescience",
    "terminal-servo-gauge.jpg": "tank",
    "terminal-5900s.jpg": "tank",
    "terminal-2240s.jpg": "tank",
    "terminal-tank-side-monitor.jpg": "tank",
    "terminal-radar-gauge.jpg": "tank",
    "terminal-enraf-entis.jpg": "tank",
    "terminal-enraf-smartradar.jpg": "tank",
    "terminal-proservo-nms81.jpg": "tank",
    "terminal-micropilot.jpg": "tank",
    "terminal-tank-inventory.jpg": "tank",
    "terminal-fusion4-msc.jpg": "loading",
    "terminal-scully.jpg": "loading",
    "terminal-opw-loading-arm.jpg": "loading",
    "terminal-vapour-recovery.jpg": "loading",
    "terminal-fluidwell-flowcomputer.jpg": "loading",
    "terminal-tms.jpg": "loading",
    "terminal-overfill-prevention.jpg": "loading",
    "terminal-loading-arm-skid.jpg": "loading",
    "terminal-marine-loading-arm.jpg": "loading",
    "terminal-rotork-actuator.jpg": "valves",
}

# Additional products that bring the catalogue to ~100 items across the 15
# groups above.  Each one carries its ``group`` inline.  The matching product
# images ship with the module under static/src/img/products/.
OD19_PRODUCT_EXTRA = [
    # Controllers & PLCs
    {"dept": "industrial", "group": "plc", "brand": "Schneider Electric", "name": "Modicon M241", "tag": "popular", "desc": _lt("All-in-one logic controller with embedded Ethernet, CANopen and serial ports for compact machines and OEM equipment."), "specs": [_lt("Embedded Ethernet"), _lt("CANopen + serial"), _lt("Web server + FTP")], "img": "industrial-m241.jpg"},
    {"dept": "industrial", "group": "plc", "brand": "Siemens", "name": "SIMATIC S7-1200", "tag": "popular", "desc": _lt("Compact, scalable controller for small machines and standalone automation with integrated PROFINET."), "specs": [_lt("Integrated PROFINET"), _lt("Compact form factor"), _lt("Integrated web server")], "img": "industrial-s7-1200.jpg"},
    {"dept": "industrial", "group": "plc", "brand": "Mitsubishi Electric", "name": "MELSEC iQ-F FX5U", "desc": _lt("High-speed compact controller combining motion, networking and analogue I/O in a space-saving package."), "specs": [_lt("Built-in Ethernet"), _lt("Built-in analogue"), _lt("Positioning control")], "img": "industrial-fx5u.jpg"},
    # HMI & Industrial Computing
    {"dept": "industrial", "group": "hmi", "brand": "Siemens", "name": "SIMATIC HMI Unified Comfort", "tag": "popular", "desc": _lt("Next-generation operator panels with high-resolution capacitive touch and unified engineering."), "specs": [_lt("7 to 22 inch"), _lt("Capacitive multitouch"), _lt("Unified engineering")], "img": "industrial-hmi-unified.jpg"},
    # Drives & Motion Control
    {"dept": "industrial", "group": "drives", "brand": "Schneider Electric", "name": "Altivar Machine ATV320", "tag": "popular", "desc": _lt("Rugged drive purpose-built for machine builders, combining compact size with advanced motor control."), "specs": [_lt("0.18 to 15 kW"), _lt("Book and compact"), _lt("Safety embedded")], "img": "industrial-atv320.jpg"},
    {"dept": "industrial", "group": "drives", "brand": "Yaskawa", "name": "GA700 Industrial Drive", "desc": _lt("Versatile drive with outstanding motor-control performance for fans, pumps and conveyors."), "specs": [_lt("0.4 to 630 kW"), _lt("Induction + PM motors"), _lt("Embedded EMC filter")], "img": "industrial-ga700.jpg"},
    # Industrial Networking & Cybersecurity
    {"dept": "industrial", "group": "networking", "brand": "Moxa", "name": "EDS-4000 Managed Switch", "tag": "popular", "desc": _lt("DIN-rail managed Ethernet switches with redundancy and security for harsh industrial networks."), "specs": [_lt("Gigabit managed"), _lt("Turbo Ring redundancy"), _lt("IEC 62443-4-2")], "img": "industrial-moxa-eds.jpg"},
    {"dept": "industrial", "group": "networking", "brand": "Hirschmann", "name": "RS Managed Switch", "desc": _lt("Industrial switches engineered for deterministic, high-availability plant networks."), "specs": [_lt("HIPER-Ring"), _lt("Redundancy"), _lt("Rugged metal housing")], "img": "industrial-hirschmann.jpg"},
    # Process Instrumentation
    {"dept": "industrial", "group": "instrumentation", "brand": "Endress+Hauser", "name": "Proline Promass 300", "tag": "popular", "desc": _lt("Compact Coriolis flowmeter delivering mass, density and concentration measurement in one device."), "specs": [_lt("Mass + density"), _lt("Two-wire option"), _lt("Heartbeat technology")], "img": "industrial-promass-300.jpg"},
    {"dept": "industrial", "group": "instrumentation", "brand": "Siemens", "name": "SITRANS P Pressure", "desc": _lt("Reliable pressure transmitter for gauge, absolute and differential measurement in process plants."), "specs": [_lt("HART / 4-20 mA"), _lt("High accuracy"), _lt("Hazardous area")], "img": "industrial-sitrans-p.jpg"},
    {"dept": "industrial", "group": "instrumentation", "brand": "VEGA", "name": "VEGAPULS 6X Radar", "tag": "rare", "desc": _lt("Non-contact radar level sensor for liquids and solids with outstanding measurement certainty."), "specs": [_lt("80 GHz radar"), _lt("Non-contact"), _lt("Wide application range")], "img": "industrial-vegapuls.jpg"},
    # SCADA, DCS & Historian
    {"dept": "industrial", "group": "process", "brand": "AVEVA", "name": "AVEVA PI System", "tag": "rare", "desc": _lt("Enterprise historian that captures, stores and contextualises operational data across the plant."), "specs": [_lt("Time-series historian"), _lt("Asset framework"), _lt("Real-time + history")], "img": "industrial-pi-system.jpg"},
    {"dept": "industrial", "group": "process", "brand": "AVEVA", "name": "AVEVA InTouch HMI", "desc": _lt("Industry-standard visualisation and SCADA software for supervisory control of process plants."), "specs": [_lt("SCADA visualisation"), _lt("Alarm management"), _lt("Scripting + trends")], "img": "industrial-intouch.jpg"},
    # Power, Panels & Electrical
    {"dept": "industrial", "group": "power", "brand": "Siemens", "name": "SITOP Power Supply", "tag": "popular", "desc": _lt("Robust DIN-rail power supply with high overload capacity for reliable 24 V control power."), "specs": [_lt("24 V DC"), _lt("High overload"), _lt("Diagnostics")], "img": "industrial-sitop.jpg"},
    {"dept": "industrial", "group": "power", "brand": "APC", "name": "Smart-UPS", "desc": _lt("Line-interactive UPS that keeps control cabinets and servers running through power disturbances."), "specs": [_lt("Line-interactive"), _lt("Network card option"), _lt("Hot-swap batteries")], "img": "industrial-apc-ups.jpg"},
    # Machine Safety & Motor Control
    {"dept": "industrial", "group": "safety", "brand": "Pilz", "name": "PNOZ Safety Relay", "tag": "popular", "desc": _lt("Configurable safety relay for emergency stop, guard monitoring and light-curtain applications."), "specs": [_lt("PL e / SIL 3"), _lt("Configurable"), _lt("Compact housing")], "img": "industrial-pnoz.jpg"},
    {"dept": "industrial", "group": "safety", "brand": "SICK", "name": "Safety Light Curtain", "tag": "rare", "desc": _lt("Type 4 safety light curtains that guard hazardous machine openings without slowing production."), "specs": [_lt("Type 4 / PL e"), _lt("Finger + hand"), _lt("Muting options")], "img": "industrial-light-curtain.jpg"},
    # Building Management Systems
    {"dept": "building", "group": "bms", "brand": "Tridium", "name": "Niagara N4", "tag": "rare", "desc": _lt("Open IoT framework unifying diverse building systems and protocols under one management platform."), "specs": [_lt("Open framework"), _lt("Multi-protocol"), _lt("Edge to cloud")], "img": "building-niagara.jpg"},
    {"dept": "building", "group": "bms", "brand": "Honeywell", "name": "Enterprise Buildings Integrator", "desc": _lt("Enterprise-grade BMS integrating HVAC, security, fire and energy across multiple sites."), "specs": [_lt("Multi-site"), _lt("Integrated systems"), _lt("Energy reporting")], "img": "building-ebi.jpg"},
    # HVAC & Comfort Control
    {"dept": "building", "group": "hvac", "brand": "Siemens", "name": "RDG Room Controller", "tag": "popular", "desc": _lt("Compact room controller for fan-coil and VAV units with integrated sensors and BACnet/Modbus."), "specs": [_lt("FCU + VAV"), _lt("BACnet / Modbus"), _lt("Touch interface")], "img": "building-rdg.jpg"},
    # Energy & Environmental Monitoring
    {"dept": "building", "group": "energy", "brand": "Schneider Electric", "name": "PowerLogic Meter", "tag": "popular", "desc": _lt("High-accuracy power meter for energy monitoring, sub-billing and power-quality analysis."), "specs": [_lt("Class 0.2S"), _lt("Power quality"), _lt("Modbus + Ethernet")], "img": "building-powerlogic.jpg"},
    {"dept": "building", "group": "energy", "brand": "Auto-Info Engineering", "name": "Energy KPI Dashboard", "tag": "rare", "desc": _lt("Live energy dashboards that turn sub-metering data into actionable savings and ISO 50001 reporting."), "specs": [_lt("Live KPIs"), _lt("ISO 50001"), _lt("Alarms + reporting")], "img": "building-kpi-dashboard.jpg"},
    # Clean Room & Life-Science Systems
    {"dept": "building", "group": "lifescience", "brand": "Vaisala", "name": "GMP Monitoring Probe", "tag": "rare", "desc": _lt("High-accuracy temperature and humidity probe for continuous GMP monitoring with full audit trail."), "specs": [_lt("GMP qualified"), _lt("21 CFR Part 11"), _lt("Calibrated")], "img": "building-vaisala-probe.jpg"},
    # Tank Gauging & Inventory
    {"dept": "terminal", "group": "tank", "brand": "Emerson Rosemount", "name": "Rosemount 5300 Radar", "tag": "popular", "desc": _lt("Guided-wave radar level gauge for reliable, maintenance-free measurement in storage tanks."), "specs": [_lt("Guided-wave radar"), _lt("Custody accuracy"), _lt("Tankbus ready")], "img": "terminal-5300.jpg"},
    # Loading & Terminal Control
    {"dept": "terminal", "group": "loading", "brand": "Emerson", "name": "Accuload Batch Controller", "tag": "popular", "desc": _lt("Highly repeatable electronic batch controller for accurate truck, rail and ship loading."), "specs": [_lt("Batch control"), _lt("Multi-stream"), _lt("Custody metering")], "img": "terminal-accuload.jpg"},
    # Valves & Actuation
    {"dept": "terminal", "group": "valves", "brand": "Rotork", "name": "IQ3 Electric Actuator", "tag": "popular", "desc": _lt("Intelligent electric actuator with integrated diagnostics for reliable remote pipeline control."), "specs": [_lt("Intelligent actuator"), _lt("Non-intrusive"), _lt("SIL capable")], "img": "terminal-rotork-iq3.jpg"},
]

# Trust signals (SP5).  Rendered on /quality-certifications.  The certification
# body, certificate number and expiry date are *not* hard-coded here: they live
# on res.company so the real values can be maintained from the backend and the
# page only shows them when they are set.
OD19_CERTIFICATIONS = [
    {
        "key": "iso9001",
        "icon": "fa-certificate",
        "title": _lt("ISO 9001:2015"),
        "subtitle": _lt("Quality Management System"),
        "status": "certified",
        "status_label": _lt("Certified"),
        "desc": _lt("Our quality management system is certified to ISO 9001:2015, covering "
                "project delivery, engineering, service and procurement."),
        "points": [
            _lt("Annual surveillance and re-certification audits"),
            _lt("Documented quality procedures and project records"),
            _lt("Customer feedback and corrective-action process"),
        ],
    },
    {
        "key": "iso14001",
        "icon": "fa-leaf",
        "title": _lt("ISO 14001"),
        "subtitle": _lt("Environmental Management System"),
        "status": "in_progress",
        "status_label": _lt("Preparing"),
        "desc": _lt("We are preparing our environmental management system for ISO 14001 "
                "certification as part of our sustainability roadmap."),
        "points": [
            _lt("Environmental aspects and impacts review"),
            _lt("Waste, energy and emissions controls"),
            _lt("Planned certification audit"),
        ],
    },
    {
        "key": "gmp",
        "icon": "fa-flask",
        "title": _lt("GMP"),
        "subtitle": _lt("Good Manufacturing Practice"),
        "status": "compliant",
        "status_label": _lt("Compliant"),
        "desc": _lt("Our building automation solutions for life-science facilities are "
                "designed, installed and documented to GMP requirements."),
        "points": [
            _lt("Clean-room and HVAC qualification support"),
            _lt("Documented installation and commissioning records"),
            _lt("Change control under GMP procedures"),
        ],
    },
    {
        "key": "csv",
        "icon": "fa-check-square-o",
        "title": _lt("CSV"),
        "subtitle": _lt("Computer System Validation"),
        "status": "compliant",
        "status_label": _lt("Compliant"),
        "desc": _lt("We deliver computer system validation documentation aligned with "
                "GAMP 5 for regulated automation systems."),
        "points": [
            _lt("Validation master plan and risk assessment"),
            _lt("IQ / OQ / PQ protocols and reports"),
            _lt("Audit trail and data-integrity controls"),
        ],
    },
]

OD19_ACCREDITATIONS = [
    _lt("ISO 9001:2015"),
    _lt("ISO 14001 (preparing)"),
    _lt("GMP"),
    _lt("GAMP 5 / CSV"),
    _lt("IEC 61131-3"),
    _lt("IEC 62443"),
    _lt("ISO 50001"),
]

# Illustrative project references (SP5).  Customer names are intentionally not
# published; each entry describes the sector and the delivered scope.  Replace
# with the real reference list before go-live.
OD19_PROJECT_REFERENCES = [
    {
        "sector": "industrial", "year": "2024",
        "title": _lt("Petrochemical plant — SCADA centralisation"),
        "scope": _lt("Legacy controller migration with centralised SCADA, historian and alarm management."),
        "detail": _lt("Multi-rack migration executed during planned shutdowns with no production loss."),
        "img": "content/industrial.jpg",
    },
    {
        "sector": "industrial", "year": "2024",
        "title": _lt("Manufacturing line — control panel retrofit"),
        "scope": _lt("Custom control panels, variable-speed drives and safety interlock integration."),
        "detail": _lt("Panel design, wiring and factory acceptance testing delivered as a single package."),
        "img": "products/industrial-control-panel.jpg",
    },
    {
        "sector": "industrial", "year": "2023",
        "title": _lt("Process plant — pressure and flow instrumentation"),
        "scope": _lt("Rosemount transmitters and Micro Motion Coriolis meters with HART integration."),
        "detail": _lt("Calibrated, loop-tested and documented instrumentation for custody-transfer metering."),
        "img": "products/industrial-rosemount-pressure.jpg",
    },
    {
        "sector": "building", "year": "2024",
        "title": _lt("Life-science facility — HVAC and clean-room control"),
        "scope": _lt("GMP HVAC control, room pressure cascade and continuous environmental monitoring."),
        "detail": _lt("Qualified installation with documented differential-pressure and air-change verification."),
        "img": "content/building.jpg",
    },
    {
        "sector": "building", "year": "2023",
        "title": _lt("Pharmaceutical plant — CSV validation package"),
        "scope": _lt("Validation master plan, IQ / OQ / PQ protocols and audit-trail configuration."),
        "detail": _lt("Inspection-ready documentation handed over with traceability matrix and training records."),
        "img": "products/building-cleanroom-control.jpg",
    },
    {
        "sector": "building", "year": "2022",
        "title": _lt("Office tower — energy management system"),
        "scope": _lt("Sub-metering, KPI dashboards and reporting aligned to ISO 50001 practice."),
        "detail": _lt("Measurable reduction in common-area energy consumption after commissioning."),
        "img": "products/building-energy-management.jpg",
    },
    {
        "sector": "terminal", "year": "2024",
        "title": _lt("Fuel depot — tank gauging and overfill prevention"),
        "scope": _lt("Radar and servo level gauges with an independent SIL-rated overfill protection layer."),
        "detail": _lt("Independent safety layer commissioned and self-tested alongside the inventory system."),
        "img": "products/terminal-radar-gauge.jpg",
    },
    {
        "sector": "terminal", "year": "2023",
        "title": _lt("Product terminal — loading arm and batch control"),
        "scope": _lt("Loading arm and metering skid with batch controller and access-control integration."),
        "detail": _lt("Automated tanker load-out with metering, vapour recovery and driver access control."),
        "img": "products/terminal-loading-arm-skid.jpg",
    },
    {
        "sector": "terminal", "year": "2022",
        "title": _lt("Tank farm — integrated terminal management"),
        "scope": _lt("Terminal management system with inventory, reconciliation and business integration."),
        "detail": _lt("Order-to-load workflow integrated with the customer's commercial systems."),
        "img": "products/terminal-tms.jpg",
    },
]


# Enquiry types offered by the RFQ form on /contactus (SP6).  Each type is
# routed to a sales team (matched by name, ignored when no such team exists)
# and labelled with a CRM tag so the sales desk can filter requests at a
# glance.  This is the single source used by both the form and the routing
# performed in models/crm_lead.py.
OD19_ENQUIRY_TYPES = [
    {"key": "quotation", "label": _lt("Request a Quotation"), "team": "Sales", "tag": "Website: Quotation"},
    {"key": "product", "label": _lt("Product Information"), "team": "Sales", "tag": "Website: Product Info"},
    {"key": "service", "label": _lt("Service & Maintenance"), "team": "Service", "tag": "Website: Service"},
    {"key": "spare_part", "label": _lt("Spare Parts"), "team": "Sales", "tag": "Website: Spare Parts"},
    {"key": "certificate", "label": _lt("Certificate Copy Request"), "team": "Sales", "tag": "Website: Certificate"},
    {"key": "career", "label": _lt("Careers"), "team": "Sales", "tag": "Website: Careers"},
    {"key": "other", "label": _lt("Other Enquiry"), "team": "Sales", "tag": "Website: Other"},
]


# ---------------------------------------------------------------------------
# Company story — vision, mission, values, growth path and service lines.
#
# Every line below is transcribed (and lightly condensed) from the company's
# own published material on www.auto-info.co.th and its Facebook page.  No
# figures, customers or claims are invented here; where a year is not known
# the milestone is described as a growth phase instead of a fabricated date.
# ---------------------------------------------------------------------------
OD19_ORG_FOUNDED = "1997"
OD19_ORG_SLOGAN = _lt("Total Integrated Automation Solutions")

OD19_VISION = _lt(
    "To be Southeast Asia's foremost provider of integrated automation solutions."
)

OD19_MISSION = _lt(
    "To be the automation specialist and one-stop integrated solutions provider "
    "that continually exceeds our customers' increasing expectations. Our business "
    "is to help customers achieve business excellence through the best automation "
    "technology, reliability and service — building complete automation systems "
    "while developing the potential of the people within our organisation."
)

# The six "Excellence" pillars the company is organised around.
OD19_EXCELLENCE = [
    {
        "key": "customer",
        "icon": "fa-handshake-o",
        "title": _lt("Customer Excellence"),
        "desc": _lt("Anticipate and exceed what customers need, turning every project "
                    "into a long-term partnership."),
    },
    {
        "key": "people",
        "icon": "fa-users",
        "title": _lt("People Excellence"),
        "desc": _lt("Develop our people's potential so skilled, motivated engineers "
                    "deliver their best work."),
    },
    {
        "key": "strategic",
        "icon": "fa-bullseye",
        "title": _lt("Strategic Excellence"),
        "desc": _lt("Choose the right technology and the right partnerships to keep "
                    "customers a step ahead."),
    },
    {
        "key": "process",
        "icon": "fa-cogs",
        "title": _lt("Process & Systems Excellence"),
        "desc": _lt("Standardised, documented and auditable processes from first survey "
                    "to final handover."),
    },
    {
        "key": "innovation",
        "icon": "fa-lightbulb-o",
        "title": _lt("Innovation Excellence"),
        "desc": _lt("Continually adopt new automation, IIoT, analytics and energy-saving "
                    "technology."),
    },
    {
        "key": "leadership",
        "icon": "fa-trophy",
        "title": _lt("Leadership Excellence"),
        "desc": _lt("Lead by example in quality, safety and integrity across the "
                    "automation industry."),
    },
]

# Growth path.  The founding year (1997) and the practice areas are taken from
# the company's own history; later milestones are described as phases rather
# than invented dates.
OD19_GROWTH_PATH = [
    {
        "year": "1997",
        "title": _lt("Founded in Bangkok"),
        "desc": _lt("Established as an engineering and trading company delivering "
                "automation technology and service to Thai industry."),
    },
    {
        "year": _lt("Growth"),
        "title": _lt("Industrial, Building & Terminal practices"),
        "desc": _lt("Expanded from industrial control into building management systems "
                "and fuel-terminal automation as one integrated provider."),
    },
    {
        "year": _lt("Leadership"),
        "title": _lt("Life-science & GMP / CSV focus"),
        "desc": _lt("Became a leading Building Automation partner for Thailand's "
                "life-science sector with GMP and CSV compliance."),
    },
    {
        "year": _lt("Today"),
        "title": _lt("Total integrated automation"),
        "desc": _lt("System design, project management, implementation, training and "
                "long-term service contracts delivered under one roof."),
    },
    {
        "year": _lt("Ahead"),
        "title": _lt("Southeast Asia's foremost provider"),
        "desc": _lt("Growing towards our vision — being Southeast Asia's foremost "
                "provider of integrated automation solutions."),
    },
]

# The service lines offered across all three automation practices.
OD19_SERVICES = [
    {"key": "design", "icon": "fa-drafting-compass",
     "title": _lt("System Design & Engineering"),
     "desc": _lt("Concept studies, detail design, drawings, bill of materials and "
             "documentation prepared by in-house engineers.")},
    {"key": "pm", "icon": "fa-tasks",
     "title": _lt("Project Management"),
     "desc": _lt("Single accountable partner coordinating scope, schedule, vendors "
             "and handover from start to finish.")},
    {"key": "implementation", "icon": "fa-wrench",
     "title": _lt("Project Implementation"),
     "desc": _lt("Turnkey installation, configuration, testing and commissioning with "
             "documented, auditable records.")},
    {"key": "training", "icon": "fa-graduation-cap",
     "title": _lt("Training Programmes"),
     "desc": _lt("Operator and maintenance training so your team can run and sustain "
             "the system with confidence.")},
    {"key": "service", "icon": "fa-life-ring",
     "title": _lt("Service & Maintenance Contracts"),
     "desc": _lt("Preventive maintenance, calibration, on-call support and spare "
             "parts under clear service-level agreements.")},
    {"key": "supply", "icon": "fa-cubes",
     "title": _lt("Product Supply"),
     "desc": _lt("Genuine automation hardware and instrumentation from world-class "
             "brands we engineer with every day.")},
]

# Industries served, drawn from the sectors in the project references and the
# company's published scope.
OD19_INDUSTRIES = [
    {"key": "petrochemical", "icon": "fa-fire",
     "title": _lt("Petrochemical & Refining"),
     "desc": _lt("Process control, SCADA centralisation and instrumentation for "
             "refineries and petrochemical plants.")},
    {"key": "manufacturing", "icon": "fa-industry",
     "title": _lt("Manufacturing & Process Plants"),
     "desc": _lt("Line automation, control-panel retrofit, drives and process "
             "instrumentation for production facilities.")},
    {"key": "lifescience", "icon": "fa-flask",
     "title": _lt("Pharmaceutical & Life Sciences"),
     "desc": _lt("GMP-ready HVAC, clean-room control and CSV validation for "
             "regulated manufacturing.")},
    {"key": "healthcare", "icon": "fa-hospital-o",
     "title": _lt("Hospitals & Healthcare"),
     "desc": _lt("Building management, environmental monitoring and energy control "
             "for hospitals and clinics.")},
    {"key": "commercial", "icon": "fa-building",
     "title": _lt("Commercial & Office Buildings"),
     "desc": _lt("BMS, HVAC control and energy management for offices, hotels and "
             "mixed-use developments.")},
    {"key": "terminals", "icon": "fa-tint",
     "title": _lt("Fuel Terminals & Depots"),
     "desc": _lt("Tank gauging, inventory, loading control and overfill prevention "
             "for fuel terminals and depots.")},
]

# Technology partners whose platforms our engineers deploy and support.
OD19_PARTNERS = [
    "Schneider Electric",
    "Siemens",
    "Emerson Rosemount",
    "OPW",
    "Honeywell",
    "ABB",
]

# Frequently asked questions.  Answers are drawn only from facts the website
# already publishes; used on /faq and emitted as FAQPage structured data so
# search engines and AI assistants can quote them directly.
OD19_FAQ = [
    {
        "q": _lt("What does The Auto-Info Co., Ltd. do?"),
        "a": _lt("The Auto-Info Co., Ltd. is a Bangkok-based automation system "
             "integrator delivering total integrated automation solutions across "
             "Industrial, Building and Terminal automation. We provide system "
             "design, project management, implementation, training, service and "
             "maintenance contracts, and product supply."),
    },
    {
        "q": _lt("Which industries does Auto-Info serve?"),
        "a": _lt("We serve petrochemical and refining, manufacturing and process "
             "plants, pharmaceutical and life-science facilities, hospitals and "
             "healthcare, commercial and office buildings, and fuel terminals "
             "and depots."),
    },
    {
        "q": _lt("Is Auto-Info ISO 9001 certified?"),
        "a": _lt("Yes. Our quality management system is certified to ISO 9001:2015, "
             "covering project delivery, engineering, service and procurement, "
             "with annual surveillance audits."),
    },
    {
        "q": _lt("Does Auto-Info support GMP and CSV validation?"),
        "a": _lt("Yes. Our building automation for life-science facilities is "
             "designed, installed and documented to GMP requirements, and we "
             "deliver computer system validation documentation aligned with "
             "GAMP 5, including IQ/OQ/PQ protocols."),
    },
    {
        "q": _lt("Which automation platforms and brands does Auto-Info work with?"),
        "a": _lt("We work with Schneider Electric (Modicon PLCs, Magelis HMI, Altivar "
             "drives), Siemens (Desigo CC, Symaro sensors), Emerson Rosemount "
             "(instrumentation, Micro Motion, tank gauging) and OPW (loading "
             "controllers), among others."),
    },
    {
        "q": _lt("Can Auto-Info migrate a legacy PLC or SCADA system?"),
        "a": _lt("Yes. System migration is one of our core Industrial Automation "
             "services, typically executed during planned shutdowns with no "
             "production loss, including centralised SCADA, historian and alarm "
             "management."),
    },
    {
        "q": _lt("Does Auto-Info offer service and maintenance contracts?"),
        "a": _lt("Yes. We provide preventive maintenance, calibration, on-call "
             "support and genuine spare parts under service and maintenance "
             "contracts with clear service-level agreements."),
    },
    {
        "q": _lt("Where is Auto-Info located?"),
        "a": _lt("Our head office is at 1359 Soi Ladprao 94 (Panjamitr), Ladprao Rd., "
             "Plubpla, Wangthonglang, Bangkok 10310, Thailand, with an "
             "engineering centre at ZENTRO Port Lumlukka K8, Lam Luk Ka, "
             "Pathumthani."),
    },
    {
        "q": _lt("How do I request a quotation from Auto-Info?"),
        "a": _lt("Send your requirement through the contact form at /contactus, or "
             "email sales@auto-info.co.th, and our team will route your enquiry "
             "to the right specialist."),
    },
]

# Departmental contact addresses shown across the site.  odoo@auto-info.com is
# the address for website / Odoo system matters.
OD19_CONTACT_EMAILS = {
    "sales": "sales@auto-info.co.th",
    "hr": "hr@auto-info.co.th",
    "admin": "admin@auto-info.co.th",
    "system": "odoo@auto-info.com",
}

# Default meta keywords.  English and Thai first, then a set of Chinese search
# terms so visitors searching in Chinese can still find the company (the site
# itself stays in English/Thai — we only make it discoverable in Chinese).
OD19_SEO_KEYWORDS = (
    "automation Thailand, industrial automation, building automation, terminal "
    "automation, PLC, SCADA, BMS, HVAC, system integrator Bangkok, ISO 9001, "
    "ระบบอัตโนมัติ, โซลูชันอัตโนมัติ, อุตสาหกรรม, อาคาร, ท่าเรือน้ำมัน, "
    "自动化, 工业自动化, 楼宇自动化, 码头自动化, 泰国自动化, 系统集成"
)

# Knowledge Centre content (see /knowledge).  Each topic is a short, self-
# contained learning path: what it covers, the concepts a reader should
# understand, and a link into the matching product family.  The text is
# written to be crawlable and quotable so search engines and AI assistants
# can surface a direct answer.
OD19_KNOWLEDGE_TOPICS = [
    {
        "key": "plc", "icon": "fa-microchip", "dept": "industrial",
        "title": _lt("PLC & Control Fundamentals"),
        "summary": _lt("How programmable logic controllers read inputs, run a scan cycle "
                   "and drive outputs — the foundation of every automated machine and plant."),
        "points": [
            _lt("Scan cycle: read inputs, execute logic, update outputs — repeatedly, in milliseconds."),
            _lt("Ladder, function block, structured text and other IEC 61131-3 programming languages."),
            _lt("Local and distributed I/O, racks, and how signal types (DI/DO/AI/AO) map to the process."),
            _lt("Redundancy and hot-standby for continuous processes that cannot stop."),
        ],
    },
    {
        "key": "process", "icon": "fa-line-chart", "dept": "industrial",
        "title": _lt("SCADA, HMI & Historian"),
        "summary": _lt("Turning raw control data into operator awareness and long-term plant "
                   "intelligence through visualisation, alarms and time-series history."),
        "points": [
            _lt("SCADA architectures: tag servers, clients, redundancy and remote access."),
            _lt("Alarm management and operator graphics that follow ISA-101 good-practice design."),
            _lt("Historians and time-series data capture for trends, reporting and analytics."),
            _lt("The difference between SCADA (supervisory) and DCS (distributed control)."),
        ],
    },
    {
        "key": "networking", "icon": "fa-sitemap", "dept": "industrial",
        "title": _lt("Industrial Networking & OT Cybersecurity"),
        "summary": _lt("Keeping control networks deterministic and segmented while protecting "
                   "them from an increasingly hostile cyber landscape (IEC 62443)."),
        "points": [
            _lt("Ethernet/IP, PROFINET, Modbus TCP and other industrial protocols."),
            _lt("Managed switches, ring redundancy and deterministic, low-latency networks."),
            _lt("Network segmentation, DMZ design and the IT/OT boundary."),
            _lt("Hardening, secure remote access and the role of firewalls and VPNs."),
        ],
    },
    {
        "key": "drives", "icon": "fa-tachometer", "dept": "industrial",
        "title": _lt("Drives & Motion Control"),
        "summary": _lt("Controlling motor speed and position precisely — and the energy savings "
                   "that follow from matching motor output to real demand."),
        "points": [
            _lt("Variable-speed drives (VFDs) versus servo systems, and when to use each."),
            _lt("Motor control methods: V/Hz, vector and direct torque control."),
            _lt("Energy savings from fan and pump affinity laws when speed is reduced."),
            _lt("Safety functions such as Safe Torque Off (STO) integrated into drives."),
        ],
    },
    {
        "key": "instrumentation", "icon": "fa-thermometer-half", "dept": "industrial",
        "title": _lt("Process Instrumentation"),
        "summary": _lt("Measuring pressure, temperature, level and flow with the accuracy a "
                   "process — and often custody transfer — demands."),
        "points": [
            _lt("Pressure: gauge, absolute and differential measurement, and transmitter selection."),
            _lt("Temperature: RTDs, thermocouples and transmitters, and the 4-20 mA signal."),
            _lt("Flow: Coriolis, magnetic, vortex and ultrasonic technologies compared."),
            _lt("Calibration, accuracy classes and traceability for critical measurements."),
        ],
    },
    {
        "key": "safety", "icon": "fa-shield", "dept": "industrial",
        "title": _lt("Functional Machine Safety"),
        "summary": _lt("Designing safety functions that protect people without needlessly "
                   "stopping production, under IEC 61508 and ISO 13849."),
        "points": [
            _lt("Safety integrity: SIL and Performance Level (PL) explained."),
            _lt("Safety relays, safety PLCs and configurable safety controllers."),
            _lt("Devices: e-stops, interlocks, light curtains, safety mats and muting."),
            _lt("Risk assessment and the difference between process safety and machine safety."),
        ],
    },
    {
        "key": "bms", "icon": "fa-building-o", "dept": "building",
        "title": _lt("Building Management Systems (BMS)"),
        "summary": _lt("Unifying HVAC, lighting, energy and security on one open, multi-protocol "
                   "platform for comfort, cost and compliance."),
        "points": [
            _lt("Open protocols: BACnet, Modbus, KNX and Lynx/LON and their integration."),
            _lt("Field controllers, automation servers and how they stay online when the BMS is down."),
            _lt("Multi-site management, fault detection and diagnostics (FDD)."),
            _lt("Turning buildings into data sources for energy and ESG reporting."),
        ],
    },
    {
        "key": "hvac", "icon": "fa-snowflake-o", "dept": "building",
        "title": _lt("HVAC, Comfort & Energy"),
        "summary": _lt("Delivering the right indoor climate at the lowest energy cost — the "
                   "core promise of an efficient building."),
        "points": [
            _lt("AHU, VAV and fan-coil control strategies and their energy trade-offs."),
            _lt("Demand-controlled ventilation using CO2, temperature and occupancy data."),
            _lt("Damper and valve actuation, and the importance of correct sizing."),
            _lt("Energy metering, sub-metering and ISO 50001 management practice."),
        ],
    },
    {
        "key": "lifescience", "icon": "fa-flask", "dept": "building",
        "title": _lt("Clean Room, GMP & Validation"),
        "summary": _lt("Automation in regulated life-science environments, where comfort takes "
                   "second place to compliance, data integrity and validation."),
        "points": [
            _lt("GMP clean-room pressure cascades, air-change rates and HEPA filtration."),
            _lt("Continuous environmental monitoring with a full audit trail (21 CFR Part 11)."),
            _lt("Computer System Validation (CSV) and GAMP 5: IQ, OQ and PQ."),
            _lt("Change control and data integrity in validated systems."),
        ],
    },
    {
        "key": "tank", "icon": "fa-tint", "dept": "terminal",
        "title": _lt("Tank Gauging & Inventory"),
        "summary": _lt("Custody-accurate measurement of level, temperature and density to know "
                   "exactly what is in the tank and reconcile every movement."),
        "points": [
            _lt("Servo, radar and hybrid level gauging technologies compared."),
            _lt("Multi-point temperature and average temperature for net standard volume."),
            _lt("Inventory, reconciliation, loss detection and overfill prevention."),
            _lt("Custody-transfer accuracy and API/ASTM net-volume standards."),
        ],
    },
    {
        "key": "loading", "icon": "fa-truck", "dept": "terminal",
        "title": _lt("Loading & Terminal Safety"),
        "summary": _lt("Safe, fast and accurate load-out of trucks, rail cars and ships with "
                   "independent protection against overfill."),
        "points": [
            _lt("Electronic batch and preset controllers for repeatable custody metering."),
            _lt("Loading arms, swivel joints and the vapour-recovery loop."),
            _lt("Independent overfill protection layers (SIL-rated, self-testing)."),
            _lt("Terminal management: order to load, access control and documentation."),
        ],
    },
    {
        "key": "valves", "icon": "fa-cogs", "dept": "terminal",
        "title": _lt("Valve Actuation & Flow Control"),
        "summary": _lt("Remote, safe and reliable operation of the valves that move product "
                   "through pipelines and manifolds."),
        "points": [
            _lt("Electric vs pneumatic actuation: selection, torque and fail-safe behaviour."),
            _lt("On/off, modulating and intelligent actuators with fieldbus diagnostics."),
            _lt("SIL-capable actuation for safety-related isolation."),
            _lt("Diagnostics and predictive maintenance for critical valves."),
        ],
    },
]

# Frequently asked questions shown on /knowledge and published as FAQPage
# structured data so assistants and rich results can quote the answers.
OD19_KNOWLEDGE_FAQ = [
    {
        "q": _lt("What does The Auto-Info Co., Ltd. do?"),
        "a": _lt("Auto-Info is a Thailand-based total integrated automation solutions "
             "provider. We supply, engineer, install and service industrial, building "
             "and terminal automation systems — from PLC/SCADA and drives to BMS/HVAC, "
             "tank gauging and loading control — under an ISO 9001:2015 quality system."),
    },
    {
        "q": _lt("Do you sell products, deliver projects, or both?"),
        "a": _lt("Both. We are a solution provider rather than a catalogue reseller: we "
             "supply world-class products and back them with in-house engineering, "
             "system design, project management, installation, commissioning, training "
             "and long-term service contracts."),
    },
    {
        "q": _lt("Which domains and industries do you serve?"),
        "a": _lt("We cover three domains — Industrial Automation, Building Automation and "
             "Terminal Automation. Typical customers include manufacturing and process "
             "plants, life-science and pharmaceutical facilities, commercial buildings "
             "and fuel, chemical and product terminals."),
    },
    {
        "q": _lt("Can you migrate or upgrade legacy control systems?"),
        "a": _lt("Yes. System migration is one of our core services. We upgrade older "
             "controllers and SCADA to modern PLC, DCS and historian platforms, and we "
             "plan the cut-over carefully so production continues through the change."),
    },
    {
        "q": _lt("Do you supply spare parts for systems you installed?"),
        "a": _lt("Yes. We hold and source spare parts for the systems we deliver and offer "
             "spare-part and obsolescence-management programs to keep long-life assets "
             "running."),
    },
    {
        "q": _lt("Do you provide calibration, validation and documentation?"),
        "a": _lt("Yes. We provide instrumentation calibration, Computer System Validation "
             "(CSV) aligned with GAMP 5, and complete documentation including IQ/OQ/PQ "
             "protocols, audit-trail configuration and as-built records."),
    },
    {
        "q": _lt("What quality and industry standards do you work to?"),
        "a": _lt("We work to ISO 9001:2015 for quality management, and to IEC 61131-3 for "
             "control programming, IEC 62443 for industrial cybersecurity, and ISO 50001 "
             "practice for energy management. We also support GMP and GAMP 5 in "
             "regulated environments."),
    },
    {
        "q": _lt("Do you offer service contracts and preventive maintenance?"),
        "a": _lt("Yes. We offer preventive-maintenance and service contracts that include "
             "scheduled inspection, calibration, firmware and backup management, plus "
             "responsive corrective support to reduce unplanned downtime."),
    },
    {
        "q": _lt("How do I request a quotation or product information?"),
        "a": _lt("Use the request form on our Contact page. Tell us the enquiry type — "
             "quotation, product information, service, spare parts or certificates — "
             "and our sales engineers will respond, routing your request to the right "
             "team automatically."),
    },
    {
        "q": _lt("Where are you located and which areas do you cover?"),
        "a": _lt("Our head office is in Bangkok, Thailand (Wangthonglang district). We "
             "deliver and support projects across Thailand and the wider region, "
             "working with both local teams and global technology partners."),
    },
]


class Website(models.Model):
    _inherit = "website"

    @api.model
    def od19_products(self):
        """Return the full product catalog with each entry tagged by group.

        The catalog is assembled from ``OD19_PRODUCT_CATALOG`` (the original
        entries, whose group is resolved through ``OD19_PRODUCT_GROUP_BY_IMG``)
        plus ``OD19_PRODUCT_EXTRA`` (newer entries that already carry their
        ``group``).  The result is the single source of truth for the catalog
        page, the group filter counts and the "related products" strips.
        """
        products = []
        for item in OD19_PRODUCT_CATALOG:
            entry = dict(item)
            entry["group"] = OD19_PRODUCT_GROUP_BY_IMG.get(item.get("img"), "")
            products.append(entry)
        for item in OD19_PRODUCT_EXTRA:
            products.append(dict(item))
        return products

    @api.model
    def od19_product_groups(self):
        """Return the product-group definitions (see OD19_PRODUCT_GROUPS)."""
        return OD19_PRODUCT_GROUPS

    @api.model
    def od19_group_labels(self):
        """Return a ``{group_key: label}`` map for chips and filter pills."""
        return {g["key"]: g["label"] for g in OD19_PRODUCT_GROUPS}

    @api.model
    def od19_departments(self):
        """Return the three top-level domains with their public labels."""
        return [
            {"key": "industrial", "label": self.env._("Industrial"),
             "title": self.env._("Industrial Automation"), "icon": "fa-industry",
             "url": "/industrial-automation"},
            {"key": "building", "label": self.env._("Building"),
             "title": self.env._("Building Automation"), "icon": "fa-building",
             "url": "/building-automation"},
            {"key": "terminal", "label": self.env._("Terminal"),
             "title": self.env._("Terminal Automation"), "icon": "fa-tint",
             "url": "/terminal-automation"},
        ]

    @api.model
    def od19_knowledge_topics(self):
        """Return the Knowledge Centre learning topics (see OD19_KNOWLEDGE_TOPICS)."""
        return OD19_KNOWLEDGE_TOPICS

    @api.model
    def od19_knowledge_faq(self):
        """Return the Knowledge Centre FAQ (see OD19_KNOWLEDGE_FAQ)."""
        return OD19_KNOWLEDGE_FAQ

    @api.model
    def od19_enquiry_types(self):
        """Return the RFQ enquiry types (see OD19_ENQUIRY_TYPES)."""
        return OD19_ENQUIRY_TYPES

    @api.model
    def od19_certifications(self):
        """Return the trust / certification list (see OD19_CERTIFICATIONS)."""
        return OD19_CERTIFICATIONS

    @api.model
    def od19_accreditations(self):
        """Return the standards and frameworks the team works to."""
        return OD19_ACCREDITATIONS

    @api.model
    def od19_projects(self):
        """Return the project references (see OD19_PROJECT_REFERENCES)."""
        return OD19_PROJECT_REFERENCES

    # ------------------------------------------------------------------
    # Company story — accessors used by the About / Industries / FAQ pages
    # ------------------------------------------------------------------
    @api.model
    def od19_vision(self):
        """Return the company vision statement."""
        return OD19_VISION

    @api.model
    def od19_mission(self):
        """Return the company mission statement."""
        return OD19_MISSION

    @api.model
    def od19_excellence(self):
        """Return the six "Excellence" pillars (see OD19_EXCELLENCE)."""
        return OD19_EXCELLENCE

    @api.model
    def od19_growth_path(self):
        """Return the company growth path / milestones (see OD19_GROWTH_PATH)."""
        return OD19_GROWTH_PATH

    @api.model
    def od19_services(self):
        """Return the service lines (see OD19_SERVICES)."""
        return OD19_SERVICES

    @api.model
    def od19_industries(self):
        """Return the industries served (see OD19_INDUSTRIES)."""
        return OD19_INDUSTRIES

    @api.model
    def od19_partners(self):
        """Return the technology partners (see OD19_PARTNERS)."""
        return OD19_PARTNERS

    @api.model
    def od19_faq(self):
        """Return the FAQ entries (see OD19_FAQ)."""
        return OD19_FAQ

    @api.model
    def od19_contact_emails(self):
        """Return the departmental contact addresses (see OD19_CONTACT_EMAILS)."""
        return OD19_CONTACT_EMAILS

    @api.model
    def od19_org_founded(self):
        """Return the year the company was founded."""
        return OD19_ORG_FOUNDED

    @api.model
    def od19_seo_keywords(self):
        """Return the default meta keywords, including the Chinese terms."""
        return OD19_SEO_KEYWORDS

    @api.model
    def od19_setup_website(self):
        """Brand the default website (idempotent)."""
        website = self.env.ref("website.default_website", raise_if_not_found=False)
        if not website or website.name != DEFAULT_NAME:
            return
        website.sudo().write({"name": WEBSITE_NAME})
        _logger.info("od19_website: renamed default website to %r", WEBSITE_NAME)

    # ------------------------------------------------------------------
    # SEO — schema.org structured data (SP7)
    # ------------------------------------------------------------------
    @api.model
    def od19_seo_default_description(self):
        """Fallback meta description for pages without their own copy."""
        return OD19_ORG_DESCRIPTION

    @api.model
    def od19_organization_jsonld(self):
        """Return schema.org Organization + WebSite markup as a JSON string.

        Injected inside `<head>` on every page (see views/seo.xml).  The value
        is ``scriptsafe`` serialised so it can be dropped verbatim into a
        `<script type="application/ld+json">` element without HTML escaping
        breaking the JSON.
        """
        website = self.env["website"].get_current_website()
        company = website.company_id.sudo()
        base_url = website.get_base_url()

        organization = {
            "@type": "Organization",
            "@id": "%s#organization" % base_url,
            "name": OD19_ORG_NAME,
            "url": base_url,
            "logo": "%s/logo.png?company=%s" % (base_url, company.id),
            "description": OD19_ORG_DESCRIPTION,
            "slogan": OD19_ORG_SLOGAN,
            "foundingDate": OD19_ORG_FOUNDED,
            "address": dict(OD19_ORG_ADDRESS),
            "telephone": OD19_ORG_PHONE,
            "email": OD19_ORG_EMAIL,
            "areaServed": [
                {"@type": "Country", "name": self.env._("Thailand")},
                {"@type": "Place", "name": self.env._("Southeast Asia")},
            ],
            "knowsAbout": [
                self.env._("Industrial automation"),
                self.env._("Building automation"),
                self.env._("Terminal automation"),
                self.env._("PLC and SCADA systems"),
                self.env._("Building management systems (BMS)"),
                self.env._("HVAC control"),
                self.env._("Tank gauging"),
                self.env._("Loading control"),
                self.env._("GMP and CSV validation"),
                self.env._("Energy management"),
            ],
            "contactPoint": [
                {
                    "@type": "ContactPoint",
                    "contactType": "sales",
                    "telephone": OD19_ORG_PHONE,
                    "email": OD19_CONTACT_EMAILS["sales"],
                    "areaServed": "TH",
                    "availableLanguage": ["en", "th"],
                },
                {
                    "@type": "ContactPoint",
                    "contactType": "customer support",
                    "email": OD19_CONTACT_EMAILS["admin"],
                    "areaServed": "TH",
                },
                {
                    "@type": "ContactPoint",
                    "contactType": "human resources",
                    "email": OD19_CONTACT_EMAILS["hr"],
                    "areaServed": "TH",
                },
            ],
        }

        same_as = [
            url for url in (
                company.od19_website_facebook_url,
                company.od19_website_linkedin_url,
                company.od19_website_youtube_url,
            ) if url
        ]
        if same_as:
            organization["sameAs"] = same_as

        website_data = {
            "@type": "WebSite",
            "@id": "%s#website" % base_url,
            "name": website.name,
            "url": base_url,
            "potentialAction": {
                "@type": "SearchAction",
                "target": "%s/website/search?search={search_term_string}" % base_url,
                "query-input": "required name=search_term_string",
            },
        }
        lang = getattr(request, "lang", None) if request else None
        if lang is not None and getattr(lang, "code", None):
            website_data["inLanguage"] = lang.code.replace("_", "-")

        payload = [
            dict(organization, **{"@context": "https://schema.org"}),
            dict(website_data, **{"@context": "https://schema.org"}),
        ]
        return json_scriptsafe.dumps(_translate_terms(payload), indent=2)

    def _od19_product_list_item(self, position, product, group_labels, base_url):
        """Build one schema.org ``ListItem`` wrapping a ``Product``."""
        item = {
            "@type": "Product",
            "name": product["name"],
            "brand": {"@type": "Brand", "name": product["brand"]},
            "description": product["desc"],
            "image": "%s/od19_website/static/src/img/products/%s"
                     % (base_url, product["img"]),
            "url": "%s/products" % base_url,
            "category": group_labels.get(product.get("group"))
                        or product["dept"].title(),
        }
        return {"@type": "ListItem", "position": position, "item": item}

    @api.model
    def od19_products_jsonld(self):
        """ItemList + BreadcrumbList markup for the /products catalog.

        Exposes every catalog entry as a schema.org ``Product`` nested in an
        ``ItemList`` so search engines and AI assistants can enumerate the
        catalogue directly from the page source.
        """
        website = self.env["website"].get_current_website()
        base_url = website.get_base_url()
        products = self.od19_products()
        group_labels = {g["key"]: g["label"] for g in OD19_PRODUCT_GROUPS}

        item_list = {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "name": "%s — Product Catalog" % OD19_ORG_NAME,
            "numberOfItems": len(products),
            "itemListElement": [
                self._od19_product_list_item(i + 1, p, group_labels, base_url)
                for i, p in enumerate(products)
            ],
        }
        breadcrumb = {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": self.env._("Home"),
                 "item": "%s/" % base_url},
                {"@type": "ListItem", "position": 2, "name": self.env._("Products"),
                 "item": "%s/products" % base_url},
            ],
        }
        return json_scriptsafe.dumps(_translate_terms([item_list, breadcrumb]), indent=2)

    @api.model
    def od19_knowledge_jsonld(self):
        """FAQPage + BreadcrumbList markup for the /knowledge page.

        Publishing the FAQ as ``FAQPage`` lets assistants and search features
        answer common questions directly from the page.
        """
        website = self.env["website"].get_current_website()
        base_url = website.get_base_url()
        faq = {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": item["q"],
                    "acceptedAnswer": {"@type": "Answer", "text": item["a"]},
                }
                for item in OD19_KNOWLEDGE_FAQ
            ],
        }
        breadcrumb = {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": self.env._("Home"),
                 "item": "%s/" % base_url},
                {"@type": "ListItem", "position": 2, "name": self.env._("Knowledge Centre"),
                 "item": "%s/knowledge" % base_url},
            ],
        }
        return json_scriptsafe.dumps(_translate_terms([faq, breadcrumb]), indent=2)

    @api.model
    def od19_faq_jsonld(self):
        """Return the FAQ entries as FAQPage structured data (JSON string).

        Emitted only on the FAQ page (see views/faq_page.xml).  This is the
        highest-value markup for answer engines: it lets Google and AI
        assistants read the question/answer pairs verbatim.
        """
        entries = [{
            "@type": "Question",
            "name": item["q"],
            "acceptedAnswer": {"@type": "Answer", "text": item["a"]},
        } for item in OD19_FAQ]
        payload = {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": entries,
        }
        return json_scriptsafe.dumps(_translate_terms(payload), indent=2)

    @api.model
    def od19_services_jsonld(self):
        """Return the service lines + industries as ItemList markup (JSON string).

        Helps search engines understand the breadth of what the company offers
        and the sectors it serves.
        """
        base_url = self.env["website"].get_current_website().get_base_url()
        items = []
        position = 0
        for svc in OD19_SERVICES:
            position += 1
            items.append({
                "@type": "ListItem",
                "position": position,
                "item": {
                    "@type": "Service",
                    "name": svc["title"],
                    "description": svc["desc"],
                    "provider": {"@id": "%s#organization" % base_url},
                    "areaServed": "TH",
                },
            })
        payload = {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "name": self.env._("Auto-Info automation services"),
            "itemListElement": items,
        }
        return json_scriptsafe.dumps(_translate_terms(payload), indent=2)

    @api.model
    def od19_llms_txt(self):
        """Return an ``llms.txt`` summary of the site for AI / answer engines.

        A compact, plain-text map of the company and its public pages
        (https://llmstxt.org) so assistants such as ChatGPT, Claude and
        Perplexity can understand and cite the site from a single file.
        Every fact comes from the same constants that drive the website.
        """
        website = self.env["website"].get_current_website()
        base_url = website.get_base_url().rstrip("/")
        addr = OD19_ORG_ADDRESS
        address_line = "%s, %s %s, Thailand" % (
            addr["streetAddress"], addr["addressLocality"], addr["postalCode"],
        )

        lines = [
            "# %s" % OD19_ORG_NAME,
            "",
            "> %s" % OD19_ORG_DESCRIPTION,
            "",
            self.env._("## Key facts"),
            self.env._("- Founded: %s, Bangkok, Thailand") % OD19_ORG_FOUNDED,
            self.env._("- Slogan: %s") % OD19_ORG_SLOGAN,
            self.env._("- Head office: %s") % address_line,
            self.env._("- Phone: %s") % OD19_ORG_PHONE,
            self.env._("- Email: %s") % OD19_ORG_EMAIL,
            self.env._("- Vision: %s") % OD19_VISION,
            self.env._("- Industries: %s") % ", ".join(i["title"] for i in OD19_INDUSTRIES),
            self.env._("- Technology partners: %s") % ", ".join(OD19_PARTNERS),
            self.env._("- Search terms (EN/TH/ZH): %s") % OD19_SEO_KEYWORDS,
            "",
            self.env._("## Services"),
        ]
        lines += [self.env._("- %s: %s") % (s["title"], s["desc"]) for s in OD19_SERVICES]
        lines += ["", self.env._("## Contact")]
        lines += [
            self.env._("- Sales: %s") % OD19_CONTACT_EMAILS["sales"],
            self.env._("- Service & maintenance: %s") % OD19_CONTACT_EMAILS["admin"],
            self.env._("- Careers / HR: %s") % OD19_CONTACT_EMAILS["hr"],
            self.env._("- Website & Odoo system: %s") % OD19_CONTACT_EMAILS["system"],
            "",
            self.env._("## Key pages"),
        ]
        pages = [
            (self.env._("Home"), "/"),
            (self.env._("Industrial Automation"), "/industrial-automation"),
            (self.env._("Building Automation"), "/building-automation"),
            (self.env._("Terminal Automation"), "/terminal-automation"),
            (self.env._("Products"), "/products"),
            (self.env._("Industries"), "/industries"),
            (self.env._("About Us"), "/about-us"),
            (self.env._("Quality & Certifications"), "/quality-certifications"),
            (self.env._("Project References"), "/portfolio"),
            (self.env._("News & Events"), "/blog"),
            (self.env._("Careers"), "/careers"),
            (self.env._("FAQ"), "/faq"),
            (self.env._("Contact"), "/contactus"),
            (self.env._("Customer Portal"), "/my"),
        ]
        lines += ["- [%s](%s%s)" % (title, base_url, path) for title, path in pages]
        lines += ["", self.env._("## Frequently asked questions")]
        for item in OD19_FAQ:
            lines.append(self.env._("- Q: %s") % item["q"])
            lines.append(self.env._("  A: %s") % item["a"])
        lines += [
            "",
            self.env._("## Optional"),
            self.env._("- [Sitemap](%s/sitemap.xml)") % base_url,
            self.env._("- [robots.txt](%s/robots.txt)") % base_url,
            "",
        ]
        return "\n".join(lines)

    @api.model
    def od19_setup_seo(self):
        """Propagate the company Google Analytics ID and seed robots.txt.

        Idempotent: replayed on every ``-u od19_website`` (see
        data/setup_functions.xml).  Never overwrites a value that has already
        been customised from the backend / website editor.
        """
        for website in self.search([]):
            company = website.company_id.sudo()
            key = (company.od19_website_ga_key or "").strip()
            vals = {}
            if key and website.google_analytics_key != key:
                vals["google_analytics_key"] = key
            robots = website.robots_txt or ""
            if not robots.strip():
                vals["robots_txt"] = OD19_DEFAULT_ROBOTS + "\n" + OD19_AI_CRAWLER_ROBOTS
            elif (OD19_AI_CRAWLER_MARKER not in robots
                    and robots.strip() == OD19_DEFAULT_ROBOTS.strip()):
                # Top up a robots.txt we seeded ourselves on an earlier upgrade
                # (i.e. it is still exactly OD19_DEFAULT_ROBOTS) without touching
                # a value the administrator has customised.
                vals["robots_txt"] = robots.rstrip() + "\n\n" + OD19_AI_CRAWLER_ROBOTS
            if vals:
                website.sudo().write(vals)
                _logger.info(
                    "od19_website: SEO setup applied to %r -> %s",
                    website.name, sorted(vals),
                )

    # ------------------------------------------------------------------
    # PDPA — cookie consent & legal pages (SP8)
    # ------------------------------------------------------------------
    @api.model
    def od19_setup_pdpa(self):
        """Enable cookie consent and make the legal pages live.

        Idempotent: replayed on every ``-u od19_website`` (see
        data/setup_functions.xml).  Enabling ``cookies_bar`` makes consent
        opt-in and lets core create the ``/cookie-policy`` page that the bar
        links to; the Privacy Policy and Terms pages are (re)published and left
        indexed.  Nothing is overwritten once it is already in place, so the
        administrator's edits survive an upgrade.
        """
        for website in self.search([]):
            if not website.cookies_bar:
                website.sudo().write({"cookies_bar": True})
                _logger.info(
                    "od19_website: enabled the cookies bar on %r", website.name,
                )

        # The Terms page used to live at /terms, but Odoo's ``account`` module
        # owns that route (its invoice-terms controller shadows any website
        # page on the same path).  The legal page is kept at ``/terms-of-use``;
        # because the page records are noupdate="1", the XML change alone does
        # not migrate a database that already carries the old URL, so we
        # normalise it here.  Idempotent.
        terms_view = self.env.ref(
            "od19_website.od19_terms_page", raise_if_not_found=False,
        )
        if terms_view:
            self.env["website.page"].sudo().search([
                ("view_id", "=", terms_view.id), ("url", "!=", "/terms-of-use"),
            ]).write({"url": "/terms-of-use"})

        legal_pages = self.env["website.page"].sudo().search([
            ("url", "in", ("/privacy", "/terms-of-use")),
        ])
        for page in legal_pages:
            vals = {}
            if not page.is_published:
                vals["is_published"] = True
            if not page.website_indexed:
                vals["website_indexed"] = True
            if vals:
                page.write(vals)
                _logger.info(
                    "od19_website: legal page %s -> %s", page.url, sorted(vals),
                )

        # Core creates this page together with the cookies bar; enrich its
        # metadata once, and never clobber a value the administrator set.
        cookie_policy = self.env["website.page"].sudo().search([
            ("url", "=", "/cookie-policy"),
        ], limit=1)
        if cookie_policy and not cookie_policy.website_meta_description:
            cookie_policy.write({
                "website_meta_title": "Cookie Policy | Auto-Info",
                "website_meta_description": (
                    "How The Auto-Info Co., Ltd. uses cookies on this website — "
                    "essential cookies, optional analytics cookies and how to manage "
                    "or withdraw your consent."
                ),
            })
