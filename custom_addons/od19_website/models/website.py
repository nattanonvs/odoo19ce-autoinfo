import logging

from odoo import api, models
from odoo.http import request
from odoo.tools.json import scriptsafe as json_scriptsafe

_logger = logging.getLogger(__name__)

# Spelled out once and reused as (a) the schema.org Organization description,
# (b) the fallback meta description for pages without their own copy.
OD19_ORG_DESCRIPTION = (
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
# tooling and the employee portal out of the index.
OD19_DEFAULT_ROBOTS = """# Auto-Info — keep private areas out of the index
Disallow: /web/
Disallow: /my/
Disallow: /employee-portal
"""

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
    {"dept": "industrial", "brand": "Schneider Electric", "name": "Modicon M580", "tag": "popular", "desc": "High-performance ePAC controller engineered for demanding process and machine automation.", "specs": ["Up to 4 racks", "Ethernet/IP + Modbus", "Hot-standby ready"], "img": "industrial-m580.jpg"},
    {"dept": "industrial", "brand": "Schneider Electric", "name": "Modicon M340", "tag": "popular", "desc": "Modular PLC platform delivering reliable control for mid-range industrial applications.", "specs": ["Modular I/O", "Fast CPU cycle", "Compact footprint"], "img": "industrial-m340.jpg"},
    {"dept": "industrial", "brand": "Schneider Electric", "name": "Modicon M221", "tag": "popular", "desc": "Compact logic controller that makes simple machines smart and connected at an entry price.", "specs": ["Book and brick form", "Embedded Ethernet", "Web server"], "img": "industrial-m221.jpg"},
    {"dept": "industrial", "brand": "Schneider Electric", "name": "Magelis HMI", "desc": "Vivid touch-panel interfaces that put plant data and alarms right at the operator fingertips.", "specs": ["7 to 15 inch", "Multi-touch", "IP66 front"], "img": "industrial-magelis-hmi.jpg"},
    {"dept": "industrial", "brand": "Schneider Electric", "name": "Harmony iPC", "desc": "Industrial box and panel PCs built to run SCADA and visualisation reliably on the plant floor.", "specs": ["Fanless option", "Wide temperature", "Long lifecycle"], "img": "industrial-harmony-ipc.jpg"},
    {"dept": "industrial", "brand": "Schneider Electric", "name": "Altivar Process Drive", "tag": "popular", "desc": "Heavy-duty variable speed drives that cut energy use across pumps fans and conveyors.", "specs": ["0.75 to 630 kW", "Built-in safety", "Energy dashboard"], "img": "industrial-altivar-drive.jpg"},
    {"dept": "industrial", "brand": "Schneider Electric", "name": "Lexium 28 Servo Drive", "tag": "popular", "desc": "Compact servo system pairing drive and motor for precise high-throughput motion control.", "specs": ["0.05 to 2 kW", "EtherCAT / CANopen", "Auto-tuning"], "img": "industrial-lexium28.jpg"},
    {"dept": "industrial", "brand": "Schneider Electric", "name": "TeSys D Contactor", "tag": "popular", "desc": "The workhorse of motor control — rugged contactors trusted in panels across the plant.", "specs": ["Up to 95 A", "AC-3 rated", "Wide coil range"], "img": "industrial-tesys-d.jpg"},
    {"dept": "industrial", "brand": "Schneider Electric", "name": "EcoStruxure Plant", "desc": "IIoT-ready automation architecture connecting the shop floor to the top floor in real time.", "specs": ["Edge control", "Cloud analytics", "Open protocol"], "img": "industrial-ecostruxure.jpg"},
    {"dept": "industrial", "brand": "Siemens", "name": "SIMATIC S7-1500", "tag": "popular", "desc": "Flagship controller family for demanding machine and process automation with integrated diagnostics.", "specs": ["High-speed CPU", "PROFINET IRT", "Integrated safety"], "img": "industrial-s7-1500.jpg"},
    {"dept": "industrial", "brand": "Siemens", "name": "SIMATIC ET 200SP", "tag": "popular", "desc": "Distributed I/O platform that scales from a single station to a full plant with minimal wiring.", "specs": ["IP20 distributed", "Hot-swap modules", "PROFINET"], "img": "industrial-et200sp.jpg"},
    {"dept": "industrial", "brand": "Siemens", "name": "SINAMICS G120", "tag": "popular", "desc": "Modular drive system delivering efficient, reliable speed control for standard applications.", "specs": ["0.37 to 250 kW", "Modular design", "Safe Torque Off"], "img": "industrial-sinamics-g120.jpg"},
    {"dept": "industrial", "brand": "Siemens", "name": "SCALANCE X", "desc": "Industrial Ethernet switches that keep control networks running with deterministic uptime.", "specs": ["Managed / unmanaged", "Ring redundancy", "Rugged housing"], "img": "industrial-scalance-x.jpg"},
    {"dept": "industrial", "brand": "Siemens", "name": "SIMATIC HMI Comfort", "desc": "High-resolution operator panels with vivid graphics and robust touch for every machine.", "specs": ["7 to 22 inch", "Multitouch", "High-brightness"], "img": "industrial-simatic-hmi.jpg"},
    {"dept": "industrial", "brand": "ABB", "name": "ACS880 Industrial Drive", "tag": "popular", "desc": "All-compatible drive that controls any AC motor with outstanding energy efficiency and safety.", "specs": ["0.55 to 6000 kW", "Direct torque control", "Built-in safety"], "img": "industrial-acs880.jpg"},
    {"dept": "industrial", "brand": "ABB", "name": "AC500 PLC", "desc": "Scalable control platform with powerful communication and redundancy for demanding processes.", "specs": ["Scalable CPUs", "SIL3 capable", "Ethernet + PROFINET"], "img": "industrial-ac500.jpg"},
    {"dept": "industrial", "brand": "Rockwell Automation", "name": "CompactLogix 5380", "desc": "Modern Logix controller bringing high performance motion and safety into a compact frame.", "specs": ["Dual-port EtherNet/IP", "Motion capable", "Integrated safety"], "img": "industrial-compactlogix.jpg"},
    {"dept": "industrial", "brand": "Endress+Hauser", "name": "Promass F Coriolis", "tag": "rare", "desc": "Premium Coriolis flowmeter delivering custody-transfer accuracy in the harshest processes.", "specs": ["Mass + density", "Custody transfer", "No moving parts"], "img": "industrial-promass-f.jpg"},
    {"dept": "industrial", "brand": "Endress+Hauser", "name": "Cerabar M Pressure", "desc": "Robust pressure transmitter for gauge and absolute measurement in industrial processes.", "specs": ["HART / 4-20 mA", "Wide range", "Harsh-duty sensor"], "img": "industrial-cerabar-m.jpg"},
    {"dept": "industrial", "brand": "Emerson", "name": "Rosemount Pressure Transmitter", "tag": "popular", "desc": "Precision pressure measurement built to survive the toughest process environments.", "specs": ["High accuracy", "HART / 4-20 mA", "Hazardous area"], "img": "industrial-rosemount-pressure.jpg"},
    {"dept": "industrial", "brand": "Emerson", "name": "Rosemount 644 Temperature", "desc": "Universal head-mount temperature transmitter supporting every common sensor type.", "specs": ["RTD / thermocouple", "HART", "Dual sensor"], "img": "industrial-rosemount-644.jpg"},
    {"dept": "industrial", "brand": "Emerson", "name": "Micro Motion Coriolis Meter", "tag": "rare", "desc": "Direct mass flow measurement delivering accuracy for critical batching and custody transfer.", "specs": ["Mass + density", "No moving parts", "Custody transfer"], "img": "industrial-coriolis-meter.jpg"},
    {"dept": "industrial", "brand": "Emerson", "name": "DeltaV DCS", "tag": "rare", "desc": "Distributed control system that unifies process control, batch and safety in one platform.", "specs": ["Digital automation", "Batch + safety", "Scalable"], "img": "industrial-deltav.jpg"},
    {"dept": "industrial", "brand": "Yokogawa", "name": "CENTUM VP DCS", "tag": "rare", "desc": "Battle-tested distributed control system trusted in refineries and large process plants.", "specs": ["High availability", "Field digital", "Long lifecycle"], "img": "industrial-centum-vp.jpg"},
    {"dept": "industrial", "brand": "Phoenix Contact", "name": "QUINT Power Supply", "tag": "popular", "desc": "Reliable DIN-rail power supply with intelligent diagnostics and high overload capability.", "specs": ["24 V DC", "Diagnostic signalling", "High efficiency"], "img": "industrial-quint-psu.jpg"},
    {"dept": "industrial", "brand": "Moxa", "name": "EDR-G903 Router", "tag": "rare", "desc": "Industrial secure router with firewall and VPN to protect critical control networks.", "specs": ["NAT / firewall", "WAN redundancy", "Wide temperature"], "img": "industrial-moxa-edr.jpg"},
    {"dept": "industrial", "brand": "SICK", "name": "Flexi Soft Safety Controller", "tag": "rare", "desc": "Modular safety controller that brings machine safety logic and diagnosis into one rugged unit.", "specs": ["SIL3 / PL e", "Modular I/O", "Safe networking"], "img": "industrial-flexi-soft.jpg"},
    {"dept": "industrial", "brand": "WEG", "name": "W22 Motor", "desc": "High-efficiency induction motor engineered for reliability and low total cost of ownership.", "specs": ["IE3 efficiency", "IP55", "Wide power range"], "img": "industrial-weg-w22.jpg"},
    {"dept": "industrial", "brand": "Auto-Info Engineering", "name": "SCADA Centralized System", "tag": "popular", "desc": "Centralized supervisory control and data acquisition for complete plant visibility.", "specs": ["Real-time trends", "Alarm management", "Historian logging"], "img": "industrial-scada.jpg"},
    {"dept": "industrial", "brand": "Auto-Info Engineering", "name": "Custom Control Panel", "desc": "Engineered control cabinets assembled wired and tested for your exact process.", "specs": ["IP-rated enclosures", "Wired and tested", "UL / IEC build"], "img": "industrial-control-panel.jpg"},
    # ----------------------------------------------------------------
    # Building Automation
    # ----------------------------------------------------------------
    {"dept": "building", "brand": "Siemens", "name": "Desigo CC", "tag": "popular", "desc": "Integrated building management platform unifying HVAC lighting and energy in one view.", "specs": ["Multi-discipline", "Web access", "Open BACnet"], "img": "building-desigo-cc.jpg"},
    {"dept": "building", "brand": "Siemens", "name": "Desigo PXC Controller", "tag": "popular", "desc": "Programmable automation controller at the heart of Siemens building control systems.", "specs": ["BACnet native", "Modular I/O", "Graphical engineering"], "img": "building-desigo-pxc.jpg"},
    {"dept": "building", "brand": "Siemens", "name": "RDF Room Thermostat", "tag": "popular", "desc": "Room thermostat with integrated sensors and BACnet communication for precise comfort control.", "specs": ["Knx / BACnet", "Fan-coil control", "Touch display"], "img": "building-rdf-thermostat.jpg"},
    {"dept": "building", "brand": "Siemens", "name": "QFA Humidity Sensor", "desc": "Accurate humidity and temperature sensing for HVAC, clean rooms and labs.", "specs": ["High accuracy", "Duct / room", "Low drift"], "img": "building-qfa-humidity.jpg"},
    {"dept": "building", "brand": "Siemens", "name": "Synco 700", "desc": "Autonomous HVAC controller for plants, boilers and district heating where reliability matters.", "specs": ["Stand-alone control", "Native BACnet", "Preconfigured plants"], "img": "building-synco700.jpg"},
    {"dept": "building", "brand": "Siemens", "name": "Symaro Sensors", "desc": "Temperature humidity and CO2 sensors that keep HVAC performance precise and efficient.", "specs": ["High accuracy", "Room and duct", "Low drift"], "img": "building-symaro-sensors.jpg"},
    {"dept": "building", "brand": "Schneider Electric", "name": "EcoStruxure Building Operation", "tag": "popular", "desc": "Open multi-protocol BMS software that unifies every building subsystem and site.", "specs": ["Multi-site", "Open protocols", "BI reporting"], "img": "building-ebo.jpg"},
    {"dept": "building", "brand": "Schneider Electric", "name": "SmartX MP-C Controller", "desc": "IP-native field controller combining automation server and I/O for building systems.", "specs": ["BACnet / Modbus", "IP native", "Local trends"], "img": "building-smartx-mp-c.jpg"},
    {"dept": "building", "brand": "Johnson Controls", "name": "Metasys BMS", "tag": "popular", "desc": "Proven building management platform delivering intelligent control across the estate.", "specs": ["BACnet / N2", "Fault detection", "Energy dashboards"], "img": "building-metasys.jpg"},
    {"dept": "building", "brand": "Honeywell", "name": "WEBs N4", "tag": "rare", "desc": "Open Niagara-based building automation platform unifying diverse systems and protocols.", "specs": ["Niagara N4", "Multi-protocol", "IP consolidation"], "img": "building-webs-n4.jpg"},
    {"dept": "building", "brand": "Belimo", "name": "Damper Actuator", "tag": "popular", "desc": "Reliable motorised damper actuators for air handling and ventilation control.", "specs": ["Spring return", "2 to 20 Nm", "BACnet / MP-Bus"], "img": "building-belimo-actuator.jpg"},
    {"dept": "building", "brand": "Belimo", "name": "Zone Valve Actuator", "desc": "Compact valve actuators for precise water-side control in fan-coil and heating circuits.", "specs": ["2 and 3 port", "Fail-safe option", "Low power"], "img": "building-belimo-valve.jpg"},
    {"dept": "building", "brand": "Danfoss", "name": "VLT HVAC Drive", "desc": "Purpose-built HVAC drive that maximises energy savings in fans and pumps.", "specs": ["0.25 to 1400 kW", "BACnet / Modbus", "Energy optimisation"], "img": "building-danfoss-vlt-hvac.jpg"},
    {"dept": "building", "brand": "Vaisala", "name": "HMT Humidity Transmitter", "tag": "rare", "desc": "High-accuracy humidity and temperature transmitter for demanding HVAC and industrial air.", "specs": ["High accuracy", "HUMICAP sensor", "Wide range"], "img": "building-vaisala-hmt.jpg"},
    {"dept": "building", "brand": "Auto-Info Engineering", "name": "HVAC Control System", "desc": "Smart HVAC automation that balances comfort air quality and energy cost.", "specs": ["VAV and AHU", "Demand control", "Energy saving"], "img": "building-hvac-control.jpg"},
    {"dept": "building", "brand": "Auto-Info Engineering", "name": "Environmental Monitoring", "tag": "popular", "desc": "Continuous GMP-grade monitoring of critical clean room parameters with full audit trail.", "specs": ["21 CFR Part 11", "Real-time alerts", "Audit trail"], "img": "building-env-monitoring.jpg"},
    {"dept": "building", "brand": "Auto-Info Engineering", "name": "Fume Hood Controller", "desc": "Adaptive airflow control that protects lab users while reducing exhaust energy.", "specs": ["VAV airflow", "Sash sensing", "Lab safety"], "img": "building-fume-hood.jpg"},
    {"dept": "building", "brand": "Auto-Info Engineering", "name": "Energy Management System", "desc": "Track and optimize building energy consumption with live dashboards and reporting.", "specs": ["Sub-metering", "KPI dashboard", "ISO 50001"], "img": "building-energy-management.jpg"},
    {"dept": "building", "brand": "Auto-Info Engineering", "name": "Building Management System", "desc": "Centralize control of every building subsystem from a single intuitive interface.", "specs": ["Single pane", "Scheduling", "Fault detection"], "img": "building-bms.jpg"},
    {"dept": "building", "brand": "Auto-Info Engineering", "name": "Clean Room Control", "desc": "GMP-compliant clean room automation maintaining pressure temperature and particle limits.", "specs": ["Pressure cascade", "GMP ready", "Validated"], "img": "building-cleanroom-control.jpg"},
    {"dept": "building", "brand": "Auto-Info Engineering", "name": "Pharma Cleanroom AHU", "tag": "rare", "desc": "Purpose-built air handling unit delivering qualified GMP air-change and pressure regimes.", "specs": ["GMP qualified", "HEPA filtration", "Validation ready"], "img": "building-pharma-ahu.jpg"},
    # ----------------------------------------------------------------
    # Terminal Automation
    # ----------------------------------------------------------------
    {"dept": "terminal", "brand": "Emerson Rosemount", "name": "Servo Gauge 854 ATG", "tag": "popular", "desc": "Automatic tank gauging delivering precise level and inventory for terminal storage.", "specs": ["Custody accuracy", "Servo level", "Live inventory"], "img": "terminal-servo-gauge.jpg"},
    {"dept": "terminal", "brand": "Emerson Rosemount", "name": "Rosemount 5900S Radar", "tag": "popular", "desc": "High-precision radar level gauge for custody-transfer inventory on large storage tanks.", "specs": ["Custody accuracy", "Non-contact radar", "Multi-tank"], "img": "terminal-5900s.jpg"},
    {"dept": "terminal", "brand": "Emerson Rosemount", "name": "Rosemount 2240S Temperature", "desc": "Multi-point temperature transmitter for accurate average temperature and net volume.", "specs": ["Multi-spot RTD", "HART", "Average temperature"], "img": "terminal-2240s.jpg"},
    {"dept": "terminal", "brand": "Emerson Rosemount", "name": "Tank Side Monitor", "desc": "Field interface hub gathering tank sensor data onto a single reliable network.", "specs": ["Field hub", "Multi-sensor", "Tankbus"], "img": "terminal-tank-side-monitor.jpg"},
    {"dept": "terminal", "brand": "Emerson Rosemount", "name": "Radar Level Gauge", "desc": "Non-contact radar level measurement for accurate inventory with zero maintenance.", "specs": ["Non-contact", "High accuracy", "Retrofit ready"], "img": "terminal-radar-gauge.jpg"},
    {"dept": "terminal", "brand": "Honeywell Enraf", "name": "Enraf Entis Pro", "tag": "rare", "desc": "Integrated tank inventory and terminal management software for custody-accurate operations.", "specs": ["Tank inventory", "Custody transfer", "Movement control"], "img": "terminal-enraf-entis.jpg"},
    {"dept": "terminal", "brand": "Honeywell Enraf", "name": "Enraf SmartRadar", "desc": "Precision radar gauge engineered for accurate custody-transfer level in storage tanks.", "specs": ["Non-contact radar", "Custody accuracy", "Multi-tank hub"], "img": "terminal-enraf-smartradar.jpg"},
    {"dept": "terminal", "brand": "OPW", "name": "Fusion 4 MSC-L", "tag": "popular", "desc": "Advanced load controller for metering batching and safe truck and rail load-out.", "specs": ["Multi-stream", "Blend control", "Safe loading"], "img": "terminal-fusion4-msc.jpg"},
    {"dept": "terminal", "brand": "OPW", "name": "Scully Overfill System", "tag": "rare", "desc": "Independent overfill protection for safe top and bottom loading of tankers and railcars.", "specs": ["SIL rated", "Independent", "Self-testing"], "img": "terminal-scully.jpg"},
    {"dept": "terminal", "brand": "OPW", "name": "2000 Series Loading Arm", "desc": "Rugged loading arms with swivel joints that keep tanker load-out fast and leak-free.", "specs": ["Top and bottom", "Swivel joints", "Vapour style"], "img": "terminal-opw-loading-arm.jpg"},
    {"dept": "terminal", "brand": "OPW", "name": "Vapour Recovery Unit", "desc": "Closed-loop vapour recovery that captures emissions during loading and returns them safely.", "specs": ["Emission control", "Closed loop", "Compliance ready"], "img": "terminal-vapour-recovery.jpg"},
    {"dept": "terminal", "brand": "Fluidwell", "name": "F-Series Flow Computer", "tag": "rare", "desc": "Ex-proof flow computers for precise batch control and custody metering in the field.", "specs": ["Intrinsically safe", "Batch control", "ATEX / IECEx"], "img": "terminal-fluidwell-flowcomputer.jpg"},
    {"dept": "terminal", "brand": "Rotork", "name": "Electric Valve Actuator", "tag": "rare", "desc": "Reliable electric valve actuation for safe, remote operation of terminal pipelines.", "specs": ["On-off / modulating", "SIL capable", "Fieldbus ready"], "img": "terminal-rotork-actuator.jpg"},
    {"dept": "terminal", "brand": "Endress+Hauser", "name": "Proservo NMS81", "desc": "High-accuracy servo tank gauge for custody transfer with multi-sensor capability.", "specs": ["Servo accuracy", "Multi-sensor", "Custody transfer"], "img": "terminal-proservo-nms81.jpg"},
    {"dept": "terminal", "brand": "Endress+Hauser", "name": "Micropilot FMR5xx Radar", "desc": "Non-contact radar level measurement for inventory in demanding terminal environments.", "specs": ["Non-contact", "High accuracy", "HART"], "img": "terminal-micropilot.jpg"},
    {"dept": "terminal", "brand": "Auto-Info Engineering", "name": "Tank Inventory System", "desc": "Real-time tank inventory with reconciliation and loss detection across the terminal.", "specs": ["Live inventory", "Reconciliation", "Loss detection"], "img": "terminal-tank-inventory.jpg"},
    {"dept": "terminal", "brand": "Auto-Info Engineering", "name": "Terminal Management System", "tag": "popular", "desc": "Integrated TMS orchestrating loading access control and documentation end to end.", "specs": ["Order to load", "Access control", "Reporting"], "img": "terminal-tms.jpg"},
    {"dept": "terminal", "brand": "Auto-Info Engineering", "name": "Overfill Prevention System", "desc": "Independent safety layer that prevents overfill and protects people and assets.", "specs": ["SIL rated", "Independent", "Self-test"], "img": "terminal-overfill-prevention.jpg"},
    {"dept": "terminal", "brand": "Auto-Info Engineering", "name": "Loading Arm and Metering Skid", "desc": "Automated loading arms and metering skids for fast accurate tanker load-out.", "specs": ["Top and bottom", "Metering skid", "Vapor recovery"], "img": "terminal-loading-arm-skid.jpg"},
    {"dept": "terminal", "brand": "Auto-Info Engineering", "name": "Marine Loading Arm", "tag": "rare", "desc": "Heavy-duty marine loading arms engineered for safe high-flow jetty transfer at port.", "specs": ["Jetty grade", "High flow", "Safety interlocks"], "img": "terminal-marine-loading-arm.jpg"},
]

# Trust signals (SP5).  Rendered on /quality-certifications.  The certification
# body, certificate number and expiry date are *not* hard-coded here: they live
# on res.company so the real values can be maintained from the backend and the
# page only shows them when they are set.
OD19_CERTIFICATIONS = [
    {
        "key": "iso9001",
        "icon": "fa-certificate",
        "title": "ISO 9001:2015",
        "subtitle": "Quality Management System",
        "status": "certified",
        "status_label": "Certified",
        "desc": "Our quality management system is certified to ISO 9001:2015, covering "
                "project delivery, engineering, service and procurement.",
        "points": [
            "Annual surveillance and re-certification audits",
            "Documented quality procedures and project records",
            "Customer feedback and corrective-action process",
        ],
    },
    {
        "key": "iso14001",
        "icon": "fa-leaf",
        "title": "ISO 14001",
        "subtitle": "Environmental Management System",
        "status": "in_progress",
        "status_label": "Preparing",
        "desc": "We are preparing our environmental management system for ISO 14001 "
                "certification as part of our sustainability roadmap.",
        "points": [
            "Environmental aspects and impacts review",
            "Waste, energy and emissions controls",
            "Planned certification audit",
        ],
    },
    {
        "key": "gmp",
        "icon": "fa-flask",
        "title": "GMP",
        "subtitle": "Good Manufacturing Practice",
        "status": "compliant",
        "status_label": "Compliant",
        "desc": "Our building automation solutions for life-science facilities are "
                "designed, installed and documented to GMP requirements.",
        "points": [
            "Clean-room and HVAC qualification support",
            "Documented installation and commissioning records",
            "Change control under GMP procedures",
        ],
    },
    {
        "key": "csv",
        "icon": "fa-check-square-o",
        "title": "CSV",
        "subtitle": "Computer System Validation",
        "status": "compliant",
        "status_label": "Compliant",
        "desc": "We deliver computer system validation documentation aligned with "
                "GAMP 5 for regulated automation systems.",
        "points": [
            "Validation master plan and risk assessment",
            "IQ / OQ / PQ protocols and reports",
            "Audit trail and data-integrity controls",
        ],
    },
]

OD19_ACCREDITATIONS = [
    "ISO 9001:2015",
    "ISO 14001 (preparing)",
    "GMP",
    "GAMP 5 / CSV",
    "IEC 61131-3",
    "IEC 62443",
    "ISO 50001",
]

# Illustrative project references (SP5).  Customer names are intentionally not
# published; each entry describes the sector and the delivered scope.  Replace
# with the real reference list before go-live.
OD19_PROJECT_REFERENCES = [
    {
        "sector": "industrial", "year": "2024",
        "title": "Petrochemical plant — SCADA centralisation",
        "scope": "Legacy controller migration with centralised SCADA, historian and alarm management.",
        "detail": "Multi-rack migration executed during planned shutdowns with no production loss.",
        "img": "content/industrial.jpg",
    },
    {
        "sector": "industrial", "year": "2024",
        "title": "Manufacturing line — control panel retrofit",
        "scope": "Custom control panels, variable-speed drives and safety interlock integration.",
        "detail": "Panel design, wiring and factory acceptance testing delivered as a single package.",
        "img": "products/industrial-control-panel.jpg",
    },
    {
        "sector": "industrial", "year": "2023",
        "title": "Process plant — pressure and flow instrumentation",
        "scope": "Rosemount transmitters and Micro Motion Coriolis meters with HART integration.",
        "detail": "Calibrated, loop-tested and documented instrumentation for custody-transfer metering.",
        "img": "products/industrial-rosemount-pressure.jpg",
    },
    {
        "sector": "building", "year": "2024",
        "title": "Life-science facility — HVAC and clean-room control",
        "scope": "GMP HVAC control, room pressure cascade and continuous environmental monitoring.",
        "detail": "Qualified installation with documented differential-pressure and air-change verification.",
        "img": "content/building.jpg",
    },
    {
        "sector": "building", "year": "2023",
        "title": "Pharmaceutical plant — CSV validation package",
        "scope": "Validation master plan, IQ / OQ / PQ protocols and audit-trail configuration.",
        "detail": "Inspection-ready documentation handed over with traceability matrix and training records.",
        "img": "products/building-cleanroom-control.jpg",
    },
    {
        "sector": "building", "year": "2022",
        "title": "Office tower — energy management system",
        "scope": "Sub-metering, KPI dashboards and reporting aligned to ISO 50001 practice.",
        "detail": "Measurable reduction in common-area energy consumption after commissioning.",
        "img": "products/building-energy-management.jpg",
    },
    {
        "sector": "terminal", "year": "2024",
        "title": "Fuel depot — tank gauging and overfill prevention",
        "scope": "Radar and servo level gauges with an independent SIL-rated overfill protection layer.",
        "detail": "Independent safety layer commissioned and self-tested alongside the inventory system.",
        "img": "products/terminal-radar-gauge.jpg",
    },
    {
        "sector": "terminal", "year": "2023",
        "title": "Product terminal — loading arm and batch control",
        "scope": "Loading arm and metering skid with batch controller and access-control integration.",
        "detail": "Automated tanker load-out with metering, vapour recovery and driver access control.",
        "img": "products/terminal-loading-arm-skid.jpg",
    },
    {
        "sector": "terminal", "year": "2022",
        "title": "Tank farm — integrated terminal management",
        "scope": "Terminal management system with inventory, reconciliation and business integration.",
        "detail": "Order-to-load workflow integrated with the customer's commercial systems.",
        "img": "products/terminal-tms.jpg",
    },
]


# Enquiry types offered by the RFQ form on /contactus (SP6).  Each type is
# routed to a sales team (matched by name, ignored when no such team exists)
# and labelled with a CRM tag so the sales desk can filter requests at a
# glance.  This is the single source used by both the form and the routing
# performed in models/crm_lead.py.
OD19_ENQUIRY_TYPES = [
    {"key": "quotation", "label": "Request a Quotation", "team": "Sales", "tag": "Website: Quotation"},
    {"key": "product", "label": "Product Information", "team": "Sales", "tag": "Website: Product Info"},
    {"key": "service", "label": "Service & Maintenance", "team": "Service", "tag": "Website: Service"},
    {"key": "spare_part", "label": "Spare Parts", "team": "Sales", "tag": "Website: Spare Parts"},
    {"key": "certificate", "label": "Certificate Copy Request", "team": "Sales", "tag": "Website: Certificate"},
    {"key": "career", "label": "Careers", "team": "Sales", "tag": "Website: Careers"},
    {"key": "other", "label": "Other Enquiry", "team": "Sales", "tag": "Website: Other"},
]


class Website(models.Model):
    _inherit = "website"

    @api.model
    def od19_products(self):
        """Return the shared product catalog (see OD19_PRODUCT_CATALOG)."""
        return OD19_PRODUCT_CATALOG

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
            "address": dict(OD19_ORG_ADDRESS),
            "contactPoint": [{
                "@type": "ContactPoint",
                "contactType": "sales",
                "telephone": OD19_ORG_PHONE,
                "email": OD19_ORG_EMAIL,
            }],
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
        return json_scriptsafe.dumps(payload, indent=2)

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
            if not (website.robots_txt or "").strip():
                vals["robots_txt"] = OD19_DEFAULT_ROBOTS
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
