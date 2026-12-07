import argparse
import configparser
import json
import os
import platform
import shutil
from datetime import datetime

try:
    import psutil
except ImportError:
    psutil = None


CONFIG_FILE = "config.json"


def load_config(config_path=CONFIG_FILE):
    if not os.path.exists(config_path):
        print(f"[!] Arquivo '{config_path}' não encontrado. Usando configurações padrão.")
        return {}
    with open(config_path, "r", encoding="utf-8") as file:
        return json.load(file)


def get_firefox_base_dirs():
    system = platform.system()
    home = os.path.expanduser("~")
    if system == "Linux":
        return [
            os.path.join(home, ".mozilla", "firefox"),
            os.path.join(home, "snap", "firefox", "common", ".mozilla", "firefox"),
            os.path.join(home, ".var", "app", "org.mozilla.firefox", ".mozilla", "firefox"),
        ]
    if system == "Darwin":
        return [os.path.join(home, "Library", "Application Support", "Firefox")]
    if system == "Windows":
        appdata = os.environ.get("APPDATA", "")
        return [os.path.join(appdata, "Mozilla", "Firefox")]
    return []


def detect_default_profile():
    for base_dir in get_firefox_base_dirs():
        profiles_ini = os.path.join(base_dir, "profiles.ini")
        if not os.path.exists(profiles_ini):
            continue

        parser = configparser.ConfigParser()
        parser.read(profiles_ini, encoding="utf-8")

        candidates = []
        for section in parser.sections():
            if not section.startswith("Profile") or "Path" not in parser[section]:
                continue
            rel = parser[section].get("IsRelative", "1") == "1"
            raw_path = parser[section]["Path"]
            full_path = os.path.join(base_dir, raw_path) if rel else raw_path
            if not os.path.isdir(full_path):
                continue
            is_default = parser[section].get("Default", "0") == "1"
            candidates.append((is_default, full_path))

        # Prioriza o perfil marcado como Default=1
        candidates.sort(key=lambda item: item[0], reverse=True)
        if candidates:
            return candidates[0][1]

    return None


def is_firefox_running():
    if psutil is None:
        return False
    for proc in psutil.process_iter(["name"]):
        try:
            name = (proc.info.get("name") or "").lower()
            if name in ("firefox", "firefox-bin", "firefox.exe"):
                return True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return False


def format_pref_value(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    escaped = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def build_preferences(level="strict", doh_enabled=True, doh_uri="https://dns.quad9.net/dns-query",
                      tor_proxy=False, tor_socks_host="127.0.0.1", tor_socks_port=9050):
    prefs = [
        # --- Proteção contra rastreamento e isolamento ---
        ("browser.contentblocking.category", "strict"),
        ("network.cookie.cookieBehavior", 5),  # Total Cookie Protection (dFPI)
        ("privacy.trackingprotection.enabled", True),
        ("privacy.trackingprotection.socialtracking.enabled", True),
        ("privacy.query_stripping.enabled", True),
        ("privacy.query_stripping.enabled.pbmode", True),
        ("dom.security.https_only_mode", True),
        ("dom.security.https_only_mode_ever_enabled", True),

        # --- WebRTC (evitar vazamento de IP) ---
        ("media.peerconnection.enabled", False),
        ("media.peerconnection.turn.disable", True),
        ("media.peerconnection.use_document_iceservers", False),
        ("media.peerconnection.ice.default_address_only", True),
        ("media.navigator.enabled", False),

        # --- Telemetria, estudos e recursos da Mozilla ---
        ("toolkit.telemetry.enabled", False),
        ("toolkit.telemetry.unified", False),
        ("toolkit.telemetry.archive.enabled", False),
        ("datareporting.healthreport.uploadEnabled", False),
        ("datareporting.policy.dataSubmissionEnabled", False),
        ("app.shield.optoutstudies.enabled", False),
        ("browser.discovery.enabled", False),
        ("extensions.pocket.enabled", False),
        ("default.browser.agent.enabled", False),

        # --- Conexões em segundo plano / prefetching ---
        ("network.prefetch-next", False),
        ("network.dns.disablePrefetch", True),
        ("network.predictor.enabled", False),
        ("network.http.speculative-parallel-limit", 0),
        ("browser.urlbar.speculativeConnect.enabled", False),

        # --- Senhas e formulários ---
        ("signon.rememberSignons", False),
        ("browser.formfill.enable", False),
        ("geo.enabled", False),
    ]

    if doh_enabled:
        prefs.extend([
            # --- DNS sobre HTTPS (DoH) ---
            ("network.trr.mode", 3),  # Somente DoH (sem fallback para DNS do ISP)
            ("network.trr.uri", doh_uri),
        ])

    if level == "strict":
        prefs.extend([
            # --- Anti-fingerprinting (RFP) ---
            ("privacy.resistFingerprinting", True),
            ("privacy.fingerprintingProtection", True),
            ("webgl.disabled", True),
            ("dom.battery.enabled", False),
            ("dom.event.clipboardevents.enabled", False),

            # --- Histórico, cache e limpeza ao fechar ---
            ("places.history.enabled", False),
            ("privacy.history.custom", True),
            ("browser.cache.disk.enable", False),
            ("browser.cache.disk_cache_ssl", False),
            ("browser.cache.offline.enable", False),
            ("privacy.sanitize.sanitizeOnShutdown", True),
            ("privacy.clearOnShutdown.cache", True),
            ("privacy.clearOnShutdown.cookies", True),
            ("privacy.clearOnShutdown.history", True),
            ("privacy.clearOnShutdown.sessions", True),
            ("privacy.clearOnShutdown_v2.cache", True),
            ("privacy.clearOnShutdown_v2.cookiesAndStorage", True),
            ("privacy.clearOnShutdown_v2.historyFormDataAndDownloads", True),
        ])

    if tor_proxy:
        prefs.extend([
            # --- Proxy SOCKS5 (Tor local) ---
            ("network.proxy.type", 1),
            ("network.proxy.socks", tor_socks_host),
            ("network.proxy.socks_port", int(tor_socks_port)),
            ("network.proxy.socks_version", 5),
            ("network.proxy.socks_remote_dns", True),
        ])

    return prefs


def apply_firefox_privacy_settings(profile_path, prefs, level):
    user_js = os.path.join(profile_path, "user.js")
    backup_js = os.path.join(profile_path, "user.js.bak")

    if os.path.exists(user_js) and not os.path.exists(backup_js):
        shutil.copy2(user_js, backup_js)
        print(f"[i] Backup do user.js anterior salvo em: {backup_js}")

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        f"// Gerado por firefox_privacy_configurator em {timestamp}",
        f"// Nivel: {level}",
        "",
    ]
    for key, value in prefs:
        lines.append(f'user_pref("{key}", {format_pref_value(value)});')
    lines.append("")

    with open(user_js, "w", encoding="utf-8") as file:
        file.write("\n".join(lines))

    print(f"[✔] {len(prefs)} configurações gravadas em: {user_js}")
    return True


def restore_firefox_settings(profile_path):
    user_js = os.path.join(profile_path, "user.js")
    backup_js = os.path.join(profile_path, "user.js.bak")

    if os.path.exists(backup_js):
        shutil.move(backup_js, user_js)
        print(f"[✔] Backup restaurado para: {user_js}")
    elif os.path.exists(user_js):
        os.remove(user_js)
        print(f"[✔] Arquivo removido: {user_js}")
    else:
        print("[i] Nenhum arquivo user.js encontrado para restaurar.")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Aplica configurações de privacidade e anti-fingerprinting no Firefox via user.js."
    )
    parser.add_argument("--profile", help="Caminho do perfil do Firefox (padrão: auto)")
    parser.add_argument("--level", choices=["balanced", "strict"], help="Nível de privacidade")
    parser.add_argument("--tor", action="store_true", help="Ativa proxy SOCKS5 local do Tor")
    parser.add_argument("--no-doh", action="store_true", help="Desativa DNS sobre HTTPS (DoH)")
    parser.add_argument("--restore", action="store_true", help="Remove/restaura o user.js")
    return parser.parse_args()


def main():
    args = parse_args()
    config = load_config()

    profile_path = args.profile or config.get("firefox_profile_path", "auto")
    if not profile_path or profile_path == "auto":
        print("🔍 Detectando perfil padrão do Firefox...")
        profile_path = detect_default_profile()

    if not profile_path or not os.path.isdir(profile_path):
        print(f"[✘] Perfil do Firefox não encontrado: {profile_path}")
        print("ℹ️  Informe o caminho com --profile ou ajuste o 'config.json'.")
        return

    print(f"[✔] Perfil localizado: {profile_path}")

    if is_firefox_running():
        print("[!] Aviso: o Firefox está aberto. Reinicie o navegador após aplicar para carregar o user.js.")

    if args.restore:
        restore_firefox_settings(profile_path)
        return

    level = args.level or config.get("level", "strict")
    doh_enabled = (not args.no_doh) and config.get("doh_enabled", True)
    doh_uri = config.get("doh_uri", "https://dns.quad9.net/dns-query")
    tor_proxy = args.tor or config.get("tor_proxy", False)
    tor_socks_host = config.get("tor_socks_host", "127.0.0.1")
    tor_socks_port = config.get("tor_socks_port", 9050)

    print(f"🔧 Aplicando configurações (nível={level}, DoH={doh_enabled}, Tor={tor_proxy})...")
    prefs = build_preferences(
        level=level,
        doh_enabled=doh_enabled,
        doh_uri=doh_uri,
        tor_proxy=tor_proxy,
        tor_socks_host=tor_socks_host,
        tor_socks_port=tor_socks_port,
    )
    apply_firefox_privacy_settings(profile_path, prefs, level)


if __name__ == "__main__":
    main()
