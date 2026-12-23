"""The issue dictionary of the all-PC system (allpc_compare_v1, 2 Nov 2026): the rules of docs/eda/issues/scripts/issue_rules.py (NOT edited) with the fixes C1-C10 of configs/issue_rules_proposal.yaml
applied. Each issue is defined only from the ticket's category, subcategory, CI class (u_ci_class_name) and title (short_description); a ticket that fits several issues counts under each.

Changes against the old file (all marked 'C<n>' below): C1 Network connectivity without VPN titles; C2 Freezing without phone 'hang up'; C3 Disk without cloud / shared storage; C4 Boot / power without Power products;
C5 Monitor without screen-share / login-screen / display-protocol titles; C6 Wi-Fi without wireless peripherals; C7 Battery + charging / adaptor; C8 Keyboard / mouse / dock + trackpad; C9 Slow without service words
(unless subcategory Performance); C10 Component failure without the hardware-refresh request template (unless a fault word). Rules are (name, family, text, predicate). Title words match at a word start; a trailing '!'
means the whole word only.
"""
import re

ISSUES_11 = ["Slow / unresponsive", "Driver reinstall", "Component failure", "Windows OS issue", "Crash / blue screen / restart", "Disk space / storage", "Freezing / hanging", "Wi-Fi", "Boot / power", "Battery / charger",
             "Network connectivity"]
LEFT_OUT_DEVICE = ["PC whole-unit / hardware replacement", "Monitor / display / screen", "PC offline", "Memory (RAM)"]
EXCLUDED_ONLY = LEFT_OUT_DEVICE                      # a PC whose only tickets in a label window are of these is dropped from the rows (neither case nor healthy)


def _rx(*words):
    """Words match at a word start; a trailing '!' means the whole word only."""
    return re.compile(r"(?<![a-z0-9])(?:" + "|".join(w[:-1] + r"(?![a-z0-9])" if w.endswith("!") else w for w in words) + ")")


def build(cat, sub, ci, t):
    """cat, sub, ci: pandas Series (strings, '' when empty); t: lower-case title Series. Returns list of (name, family, text, bool Series). Fixes C1-C10 applied."""
    has = lambda *w: t.str.contains(_rx(*w), regex=True)
    c = lambda x: cat == x
    s = lambda x: sub == x
    sc = lambda x: s(x)
    R = []
    # ---- masks of the fixes C1-C10
    vpn = has("vpn!", "anyconnect")
    hangup = has("hang up", "hangs up", "hung up", "hanging up", "hangup")
    freeze_other = has("freez", "froze", "not responding")
    cloud = has("onedrive", "one drive", "sharepoint", "shared drive", "network drive", "file share", "mailbox", "sitio") | has("nas!")
    disk_hw = (sub == "Capacity") & cat.isin(["Hardware", "End user equipment"])
    power_prod = has("power bi", "power apps", "power automate", "power platform", "power query", "power user", "power point", "power pivot", "power shell", "power virtual")
    boot_other = has("boot", "power on", "powering on", "not turning on", "won.t start", "power supply")
    nonhw_screen = has("screen share", "screen sharing", "share screen", "screenshot", "screen shot", "display name", "display protocol", "login screen", "sign-in screen", "sign in screen", "log in screen",
                       "lock screen", "splash screen", "welcome screen")
    mon_word = has("monitor!", "monitors!")
    wl_periph = has("wireless (mouse|keyboard|headset|printer|scanner|dock|display|adapter|charger|handheld|phone|device)")
    wifi_word = has("wifi", "wi-fi")
    appnet = has("vpn!", "internet", "network", "wifi", "wi-fi", "website", "browser", "chrome", "outlook", "email", "teams!", "zoom!", "webex", "onedrive", "sharepoint", "download", "upload", "citrix", "login",
                 "log in", "printer", "print")
    slow_hw = (sub == "Performance") & cat.isin(["Hardware", "Application", "End user equipment"])
    refresh_tmpl = has("hardware standards", "hardware replacement", "whole unit", "hardware issue validation", "peripherals validation")
    fault_word = has("not powering", "not power", "powering on", "won.t turn on", "not working", "broken", "cracked", "damage", "liquid", "spill", "failed", "failure", "dead", "no power", "not turning on")
    add = lambda name, fam, text, m: R.append((name, fam, text, m.fillna(False).astype(bool)))

    # ---------------- identity and access
    add("Password reset", "Access", "title: password / sspr / passcode, not sync, not locked", has("password", "sspr", "passcode") & ~has("sync", "locked", "disabled", "unlock"))
    add("Account locked / disabled", "Access", "title: locked, disabled, unlock, misconfigured account", has("locked", "disabled", "unlock", "lock out", "lockout", "misconfigured"))
    add("Password sync", "Access", "title: password sync", has("password sync"))
    add("2-step verification / MFA", "Access", "title: step verification, vip, mfa, authenticator", has("step verification", "vip!", "mfa!", "authenticator", "2-step", "2 step"))
    add("Yubikey", "Access", "subcategory Yubikey, or title yubikey", s("Yubikey") | has("yubikey"))
    add("RSA token", "Access", "subcategory RSA Token, or title rsa", s("RSA Token") | has("rsa!"))
    add("Permissions / AD groups", "Access", "subcategory Permissions, or title: permission, security group, ad group, service account", s("Permissions") | has("permission", "security group", "active directory group", "service account", "ad group"))
    add("VPN", "Access", "subcategory VPN, or title: vpn, anyconnect", s("VPN") | has("vpn!", "anyconnect"))
    add("Certificate", "Access", "subcategory Certificate, or title: certificate", s("Certificate") | has("certificate", "certificado"))
    add("New hire inquiry / onboarding", "Access", "title: new hire, onboarding", has("new hire", "onboarding"))
    add("Website or access issue (non-ADE web apps)", "Access", "title: website or access issues", has("website or access", "non-ade web"))
    # ---------------- virtual desktop
    add("VDI access", "VDI", "category VDI and subcategory Access", c("VDI") & s("Access"))
    add("VDI error / failure", "VDI", "category VDI and subcategory Error", c("VDI") & s("Error"))
    add("VDI performance", "VDI", "category VDI and subcategory Performance", c("VDI") & s("Performance"))
    add("VDI configuration / change", "VDI", "category VDI and subcategory Change or Configuration", c("VDI") & sub.isin(["Change", "Configuration"]))
    add("VDI (no subcategory)", "VDI", "category VDI and no subcategory", c("VDI") & s(""))
    add("VDI capacity", "VDI", "category VDI and subcategory Capacity", c("VDI") & s("Capacity"))
    # ---------------- PC hardware
    add("PC whole-unit / hardware replacement", "Hardware", "title: whole unit replacement or hardware replacement, not printer", has("whole unit replacement", "hardware replacement", "replacement of") & ~has("printer", "lexmark", "epson", "scanner", "monitor"))
    add("Printer whole-unit replacement", "Printing", "title: whole unit replacement with printer / lexmark", has("whole unit replacement") & has("printer", "lexmark"))
    add("Hardware issue validation", "Hardware", "title: hardware issue validation", has("hardware issue validation"))
    add("Peripherals validation / request", "Hardware", "title: computer peripherals", has("computer peripherals"))
    add("Driver reinstall", "Hardware", "title: driver reinstall / drivers", has("driver"))
    add("End of life hardware", "Hardware", "subcategory End of life", s("End of life"))
    add("PC offline", "Hardware", "title: pc offline / offline pc", has("pc - offline", "pc offline", "offline", "fuera de linea"))
    add("PC troubleshooting (generic)", "Hardware", "title: pc troubleshooting", has("pc troubleshooting"))
    add("Slow / unresponsive", "Hardware", "title: slow, unresponsive, performance, lenta; or subcategory Performance (Hardware / Application)", (has("slow", "unresponsive", "performance", "lenta!", "lento!") | (sub == "Performance") & cat.isin(["Hardware", "Application", "End user equipment"])) & ~(appnet & ~slow_hw))      # C9
    add("Freezing / hanging", "Hardware", "title: freez, froze, hang, not responding", (has("freez", "froze", "hang", "not responding")) & ~(hangup & ~freeze_other))      # C2
    add("Crash / blue screen / restart", "Hardware", "title: crash, blue screen, bsod, restart, reboot", has("crash", "blue screen", "bsod", "restart", "reboot"))
    add("Boot / power", "Hardware", "title: boot, power on, not turning on, won't start, power", (has("boot", "power on", "powering on", "not turning on", "won.t start", "power supply", "power!")) & ~(power_prod & ~boot_other))      # C4
    add("Disk space / storage", "Hardware", "title: disk, storage, espacio, low space; or subcategory Capacity (Hardware / End user equipment)", (has("disk", "storage", "espacio", "low space") | (sub == "Capacity") & cat.isin(["Hardware", "End user equipment"])) & ~(cloud & ~disk_hw))      # C3
    add("Battery / charger", "Hardware", "title: battery, charger, bateria", (has("battery", "charger", "bateria", "batería") | has("charging", "adaptor", "power adapter", "ac adapter")))      # C7
    add("Memory (RAM)", "Hardware", "title: memory, ram (whole word)", has("memory", "ram!"))
    add("Monitor / display / screen", "Hardware", "title: monitor, display, screen, pantalla", (has("monitor!", "monitors!", "display", "screen", "pantalla")) & ~(nonhw_screen & ~mon_word))      # C5
    add("Keyboard / mouse / dock", "Hardware", "title: keyboard, mouse, dock, teclado", (has("keyboard", "mouse", "dock!", "teclado") | has("trackpad", "touchpad", "touch pad", "touch id", "touchid")))      # C8
    add("Headset / camera / audio", "Hardware", "title: headset, camera, webcam, audio, speaker, microphone", has("headset", "camera", "webcam", "audio", "speaker", "microphone"))
    add("Component failure", "Hardware", "subcategory Component Failure or Failure (category Hardware)", (c("Hardware") & sub.isin(["Component Failure", "Failure"])) & ~(refresh_tmpl & ~fault_word))      # C10
    add("Peripherals / cables", "Hardware", "subcategory Peripherals / Cables", s("Peripherals / Cables"))
    add("KVM switch", "Hardware", "title: kvm", has("kvm!"))
    add("Physical damage", "Hardware", "title: cracked, broken, damaged, spill, dropped", has("cracked", "broken", "damage", "spill", "dropped"))
    add("Mac hardware", "Hardware", "title: mac hardware, mac laptop (hardware)", has("mac hardware"))
    add("Notebook / desktop incident (CL)", "Hardware", "title: incidencia notebook / desktop", has("incidencia notebook", "incidencia desktop"))
    add("Laptop repair (CAM)", "Hardware", "title: reparacion, hw/", has("cam laptop", "reparacion"))
    # ---------------- store / POS equipment
    add("Signature pad", "Store equipment", "title: signature pad, sigpad", has("signature pad", "sigpad"))
    add("Scanner", "Store equipment", "title: scanner, scan; or CI class Scanner / handheld scanner", has("scanner", "unable to scan") | ci.isin(["Scanner", "POS Handheld Scanner", "POS Scanner"]))
    add("POS register", "Store equipment", "CI class POS Register, or title register", ci.eq("POS Register") | has("register!", "registers!"))
    add("Debit / card reader", "Store equipment", "CI class Debit Reader, or title: debit, card reader", ci.eq("Debit Reader") | has("debit", "card reader"))
    add("Self-checkout", "Store equipment", "CI class Self-Checkout, or title self-checkout", ci.eq("Self-Checkout") | has("self-checkout", "self checkout"))
    add("POS printer / receipt printer", "Store equipment", "CI class POS Printer", ci.eq("POS Printer"))
    # ---------------- printing
    add("Printer troubleshooting", "Printing", "title: printer with troubleshooting / non hardware", has("printer", "impresora") & has("troubleshooting", "non hardware", "non-hardware"))
    add("Print queue", "Printing", "subcategory Print queue, or title print queue", s("Print queue") | has("print queue"))
    add("Cloud print", "Printing", "title: cloud print", has("cloud print"))
    add("Unable to print", "Printing", "title: unable to print, cannot print, not printing", has("unable to print", "cannot print", "not printing", "can.t print"))
    add("Printer configuration (end user)", "Printing", "subcategory End user configuration issue, or title: printer setup / install", s("End user configuration issue") | (has("printer", "impresora") & has("setup", "install", "add a printer", "configuration")))
    add("Print server issue", "Printing", "subcategory Print server issue", s("Print server issue"))
    # ---------------- network
    add("Network connectivity", "Network", "title: connectivity, internet, ethernet, network connection / issue; or subcategory Connectivity", (has("connectivity", "internet", "ethernet", "conectividad", "network connection", "network issue", "no network") | s("Connectivity")) & ~vpn)      # C1
    add("Wi-Fi", "Network", "title: wifi, wi-fi, wireless", (has("wifi", "wi-fi", "wireless")) & ~(wl_periph & ~wifi_word))      # C6
    add("Proxy", "Network", "subcategory Proxy, or title proxy", s("Proxy") | has("proxy"))
    add("Cabling", "Network", "category Cabling", c("Cabling"))
    # ---------------- mobile and telephony
    add("Mobile enrollment / activation", "Mobile", "subcategory Activation / Enrollment, or title: byod, enrollment", s("Activation / Enrollment") | has("byod", "enrollment issue"))
    add("Desk phone / telephony", "Mobile", "CI class Phone, category Telephony, or title: avaya, voicemail, desk phone", ci.eq("Phone") | c("Telephony") | has("avaya", "voicemail", "desk phone"))
    # ---------------- software and applications
    add("Application installation", "Software", "title: install, installation, installing, instalacion", has("install!", "installation", "installing", "instalaci"))
    add("Application update", "Software", "category Application and subcategory Update, or title: update, upgrade", (c("Application") & s("Update")) | has("update!", "updates!", "upgrade"))
    add("Microsoft Teams", "Software", "title: teams", has("teams!"))
    add("OneDrive", "Software", "title: onedrive, one drive", has("onedrive", "one drive"))
    add("Outlook / email", "Software", "title: outlook, email, e-mail, correo", has("outlook", "email", "e-mail", "correo"))
    add("Microsoft Office", "Software", "title: microsoft office, office 365, m365, excel, powerpoint, word", has("microsoft office", "office 365", "m365", "excel", "powerpoint", "word!"))
    add("Training module (ulearn)", "Software", "title: ulearn", has("ulearn"))
    add("Connexus application", "Software", "title: connexus", has("connexus"))
    add("Pharmacy application", "Software", "title: pharmacy application", has("pharmacy application"))
    add("FileVault / recovery key", "Software", "title: filevault, recovery key", has("filevault", "recovery key"))
    add("Windows OS issue", "Software", "title: windows os, operating system", has("windows os", "operating system"))
    add("Browser / web", "Software", "title: browser, chrome, edge, website", has("browser", "chrome", "edge!", "website"))
    add("Software license", "Software", "title: license, licence", has("licen"))
    add("Software error (CL)", "Software", "title: otro error, software - windows", has("otro error", "software - windows"))
    add("Non-listed application issue", "Software", "title: non listed application", has("non listed application"))
    add("Knowledge gap / issue not specified", "How-to", "title: knowledge gap, issue not specified", has("knowledge gap", "issue not specified"))
    add("Incident reassignment", "How-to", "title: incident reassignment", has("incident reassignment"))
    add("Login / sign-in failure", "Access", "title: login, log in, sign in, logon", has("login", "log in", "sign in", "signin", "logon", "unable to log"))
    add("Unable to access application / site", "Access", "title: unable to access, cannot access, access issue", has("unable to access", "cannot access", "can.t access", "access issue", "no access"))
    add("Recovery lock (Mac)", "Hardware", "title: recovery lock", has("recovery lock"))
    add("Shared mailbox", "Software", "title: shared mailbox", has("shared mailbox"))
    add("Microsoft Intune", "Software", "title: intune", has("intune"))
    add("Zoom", "Software", "title: zoom", has("zoom!"))
    add("Slack", "Software", "title: slack", has("slack!"))
    add("PC failure report (MX, falla)", "Hardware", "title: falla", has("falla!"))
    # ---------------- other
    add("Monitoring alert", "Other", "category Monitoring", c("Monitoring"))
    add("Active Directory service / domain", "Other", "CI class Active Directory Service or Domain Controller", ci.isin(["Active Directory Service", "Active Directory Domain Controller"]))
    add("Storage / NAS", "Other", "category Storage", c("Storage"))
    return R
