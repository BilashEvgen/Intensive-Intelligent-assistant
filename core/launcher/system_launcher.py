import os
import platform

from core.catalog.system_apps import app_match_score
from core.platform_info import IS_MAC

SYSTEM_MATCH_STRICT = 0.85
SYSTEM_MATCH_LOOSE = 0.7

SYSTEM_TARGETS_WINDOWS = (
    {"title": "Параметри", "target": "ms-settings:",
    "names": ["параметри", "параметри windows", "параметри віндовс", "налаштування", "налаштування windows",
            "налаштування віндовс", "settings", "настройки", "параметры"]},
    {"title": "Програми Windows", "target": "ms-settings:appsfeatures",
    "names": ["програми windows", "програми віндовс", "додатки windows", "додатки віндовс",
            "застосунки windows", "застосунки віндовс", "встановлені програми", "встановлені додатки",
            "програми та функції", "всі програми", "приложения windows", "приложения виндовс",
            "установленные приложения", "apps windows"]},
    {"title": "Програми за замовчуванням", "target": "ms-settings:defaultapps",
    "names": ["програми за замовчуванням", "типові програми", "приложения по умолчанию"]},
    {"title": "Оновлення Windows", "target": "ms-settings:windowsupdate",
    "names": ["оновлення windows", "оновлення віндовс", "центр оновлення", "windows update", "обновление windows"]},
    {"title": "Параметри екрана", "target": "ms-settings:display",
    "names": ["параметри екрана", "налаштування екрана", "настройки экрана"]},
    {"title": "Параметри мережі", "target": "ms-settings:network",
    "names": ["параметри мережі", "налаштування мережі", "мережа", "wifi", "wi-fi", "вайфай"]},
    {"title": "Bluetooth", "target": "ms-settings:bluetooth", "names": ["bluetooth", "блютуз"]},
    {"title": "Параметри звуку", "target": "ms-settings:sound",
    "names": ["параметри звуку", "налаштування звуку", "звук"]},
    {"title": "Персоналізація", "target": "ms-settings:personalization",
    "names": ["персоналізація", "оформлення", "персонализация"]},
    {"title": "Калькулятор", "target": "calc.exe",
    "names": ["калькулятор", "калькулятор windows", "калькулятор віндовс", "calculator"]},
    {"title": "Фотографії", "target": "ms-photos:",
    "names": ["фотографії", "фото", "фотки", "галерея", "photos", "фотографии"]},
    {"title": "Годинник", "target": "ms-clock:",
    "names": ["годинник", "будильник", "таймер", "clock", "часы"]},
    {"title": "Камера", "target": "microsoft.windows.camera:", "names": ["камера", "camera"]},
    {"title": "Погода", "target": "msnweather:", "names": ["погода", "weather"]},
    {"title": "Карти", "target": "bingmaps:", "names": ["карти", "maps"]},
    {"title": "Microsoft Store", "target": "ms-windows-store:",
    "names": ["магазин", "microsoft store", "мікрософт стор", "магазин застосунків"]},
    {"title": "Безпека Windows", "target": "windowsdefender:",
    "names": ["безпека windows", "безпека віндовс", "захисник windows", "windows defender", "антивірус",
            "безопасность windows"]},
    {"title": "Блокнот", "target": "notepad.exe", "names": ["блокнот", "notepad", "нотпад"]},
    {"title": "Paint", "target": "mspaint.exe", "names": ["paint", "пейнт", "малювання"]},
    {"title": "Ножиці", "target": "ms-screenclip:",
    "names": ["ножиці", "знімок екрана", "скриншот", "snipping tool", "ножницы"]},
    {"title": "Командний рядок", "target": "cmd.exe",
    "names": ["командний рядок", "cmd", "консоль", "командная строка"]},
    {"title": "PowerShell", "target": "powershell.exe", "names": ["powershell", "павершел"]},
    {"title": "Диспетчер завдань", "target": "taskmgr.exe",
    "names": ["диспетчер завдань", "task manager", "диспетчер задач"]},
    {"title": "Провідник", "target": "explorer.exe",
    "names": ["провідник", "explorer", "проводник", "файловий менеджер"]},
    {"title": "Панель керування", "target": "control.exe",
    "names": ["панель керування", "control panel", "панель управления"]},
    {"title": "Диспетчер пристроїв", "target": "devmgmt.msc",
    "names": ["диспетчер пристроїв", "device manager", "диспетчер устройств"]},
)


SETTINGS = "x-apple.systempreferences:"

# target: "app:Назва" відкриває застосунок, "url:..." - розділ Системних налаштувань.
# legacy - той самий розділ для macOS 12 і старіших.
SYSTEM_TARGETS_MAC = (
    {"title": "Системні налаштування", "target": "url:" + SETTINGS,
    "names": ["налаштування", "системні налаштування", "налаштування системи", "налаштування mac",
            "налаштування мак", "налаштування macos", "settings", "system settings", "system preferences",
            "настройки", "системные настройки", "параметри", "параметри системи", "параметры"]},
    {"title": "Оновлення macOS", "target": "url:" + SETTINGS + "com.apple.Software-Update-Settings.extension",
    "legacy": "url:" + SETTINGS + "com.apple.preferences.softwareupdate",
    "names": ["оновлення macos", "оновлення мак", "оновлення системи", "оновлення програмного забезпечення",
            "software update", "обновление macos", "обновление системы"]},
    {"title": "Параметри екрана", "target": "url:" + SETTINGS + "com.apple.Displays-Settings.extension",
    "legacy": "url:" + SETTINGS + "com.apple.preference.displays",
    "names": ["параметри екрана", "налаштування екрана", "налаштування дисплея", "настройки экрана", "display settings"]},
    {"title": "Параметри мережі", "target": "url:" + SETTINGS + "com.apple.Network-Settings.extension",
    "legacy": "url:" + SETTINGS + "com.apple.preference.network",
    "names": ["параметри мережі", "налаштування мережі", "мережа", "wifi", "wi-fi", "вайфай", "network"]},
    {"title": "Bluetooth", "target": "url:" + SETTINGS + "com.apple.BluetoothSettings",
    "legacy": "url:" + SETTINGS + "com.apple.preference.bluetooth",
    "names": ["bluetooth", "блютуз"]},
    {"title": "Параметри звуку", "target": "url:" + SETTINGS + "com.apple.Sound-Settings.extension",
    "legacy": "url:" + SETTINGS + "com.apple.preference.sound",
    "names": ["параметри звуку", "налаштування звуку", "звук"]},
    {"title": "Оформлення", "target": "url:" + SETTINGS + "com.apple.Appearance-Settings.extension",
    "legacy": "url:" + SETTINGS + "com.apple.preference.general",
    "names": ["персоналізація", "оформлення", "персонализация", "зовнішній вигляд", "appearance"]},
    {"title": "Конфіденційність і безпека", "target": "url:" + SETTINGS + "com.apple.settings.PrivacySecurity.extension",
    "legacy": "url:" + SETTINGS + "com.apple.preference.security",
    "names": ["конфіденційність і безпека", "конфіденційність", "безпека macos", "безпека мак", "безпека",
            "privacy", "security", "безопасность"]},
    {"title": "Калькулятор", "target": "app:Calculator",
    "names": ["калькулятор", "calculator"]},
    {"title": "Фотографії", "target": "app:Photos",
    "names": ["фотографії", "фото", "фотки", "галерея", "photos", "фотографии"]},
    {"title": "Годинник", "target": "app:Clock",
    "names": ["годинник", "будильник", "таймер", "clock", "часы"]},
    {"title": "Камера", "target": "app:Photo Booth",
    "names": ["камера", "camera", "photo booth", "фотобудка"]},
    {"title": "Погода", "target": "app:Weather", "names": ["погода", "weather"]},
    {"title": "Карти", "target": "app:Maps", "names": ["карти", "maps", "карты"]},
    {"title": "App Store", "target": "app:App Store",
    "names": ["магазин", "app store", "апп стор", "магазин застосунків"]},
    {"title": "Текстовий редактор", "target": "app:TextEdit",
    "names": ["блокнот", "notepad", "нотпад", "textedit", "текстовий редактор"]},
    {"title": "Нотатки", "target": "app:Notes", "names": ["нотатки", "notes", "заметки"]},
    {"title": "Знімок екрана", "target": "app:Screenshot",
    "names": ["знімок екрана", "скриншот", "screenshot", "ножиці", "snipping tool", "ножницы"]},
    {"title": "Термінал", "target": "app:Terminal",
    "names": ["термінал", "terminal", "командний рядок", "cmd", "консоль", "командная строка"]},
    {"title": "Монітор системи", "target": "app:Activity Monitor",
    "names": ["диспетчер завдань", "task manager", "диспетчер задач", "монітор системи",
            "монітор активності", "activity monitor"]},
    {"title": "Finder", "target": "app:Finder",
    "names": ["провідник", "explorer", "проводник", "файловий менеджер", "finder", "файндер"]},
    {"title": "Інформація про систему", "target": "app:System Information",
    "names": ["диспетчер пристроїв", "device manager", "диспетчер устройств", "інформація про систему",
            "system information"]},
    {"title": "Панель керування", "target": "url:" + SETTINGS,
    "names": ["панель керування", "control panel", "панель управления"]},
)

SYSTEM_TARGETS = SYSTEM_TARGETS_MAC if IS_MAC else SYSTEM_TARGETS_WINDOWS


def find_system_target(candidates: list, min_score: float = SYSTEM_MATCH_STRICT):
    """Шукає вбудований застосунок або розділ системних налаштувань за почутою назвою."""
    best = None
    best_key = (0.0, 0)

    for candidate in candidates:
        candidate = (candidate or "").lower().strip()
        if not candidate:
            continue

        for entry in SYSTEM_TARGETS:
            for name in entry["names"]:
                score = app_match_score(candidate, name)
                key = (score, len(name.split()))
                if score >= min_score and key > best_key:
                    best_key = key
                    best = entry

    return best


def launch_system_target(entry: dict):
    """Запускає вбудований застосунок або розділ системних налаштувань."""
    if IS_MAC:
        from core.launcher import mac_tools

        target = entry["target"]
        if mac_tools.mac_major() and mac_tools.mac_major() < 13 and entry.get("legacy"):
            target = entry["legacy"]

        kind, _, value = target.partition(":")
        if kind == "app":
            mac_tools.open_app_by_name(value)
        else:
            mac_tools.open_url(value)
        return

    if platform.system() != "Windows":
        raise OSError("Системні застосунки доступні лише на Windows і macOS")

    os.startfile(entry["target"])


def system_app_name(entry: dict) -> str:
    """Назва застосунку macOS, який відповідає системній команді (для закриття)."""
    kind, _, value = entry["target"].partition(":")
    if kind == "app":
        return value

    from core.launcher import mac_tools
    return "System Preferences" if 0 < mac_tools.mac_major() < 13 else "System Settings"


SYSTEM_PROCESSES = {
    "Параметри": ("SystemSettings.exe",),
    "Калькулятор": ("CalculatorApp.exe", "Calculator.exe"),
    "Фотографії": ("Microsoft.Photos.exe",),
    "Камера": ("WindowsCamera.exe",),
    "Безпека Windows": ("SecHealthUI.exe",),
    "Microsoft Store": ("WinStore.App.exe",),
    "Блокнот": ("notepad.exe",),
    "Paint": ("mspaint.exe",),
}

if IS_MAC:
    SYSTEM_PROCESSES = {entry["title"]: (system_app_name(entry),) for entry in SYSTEM_TARGETS_MAC}
