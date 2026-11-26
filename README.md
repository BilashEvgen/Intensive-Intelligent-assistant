# Голосовий асистент (Voice Assistant)

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-ORM-092E20?style=for-the-badge&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![PyQt6](https://img.shields.io/badge/GUI-PyQt6-41CD52?style=for-the-badge&logo=qt&logoColor=white)](https://www.riverbankcomputing.com/software/pyqt/)
[![Windows](https://img.shields.io/badge/Windows-supported-0078D6?style=for-the-badge&logo=windows&logoColor=white)](#встановлення-та-запуск)
[![macOS](https://img.shields.io/badge/macOS-supported-000000?style=for-the-badge&logo=apple&logoColor=white)](#встановлення-та-запуск)

## Зміст (Table of contents)

- [Опис проєкту / Project description](#опис-проєкту)
- [Склад команди / Team](#склад-команди)
- [Можливості / Features](#можливості)
- [Технології / Technologies](#технології)
- [Встановлення та запуск / Installation and launch](#встановлення-та-запуск)
  * [Windows](#windows)
  * [macOS](#macos)
  * [Режим без інтерфейсу / Console mode](#режим-без-інтерфейсу)
- [Голосові команди / Voice commands](#голосові-команди)
- [Схема папок / Folder structure](#схема-папок)
- [Основна технічна частина / Technical part](#основна-технічна-частина)
  * [Пакети core / The core packages](#пакети-core)
  * [Як обробляється команда / How a command is processed](#як-обробляється-команда)
  * [Пошук файлів і папок / File and folder search](#пошук-файлів-і-папок)
  * [Розпізнавання та озвучення / Recognition and speech](#розпізнавання-та-озвучення)
  * [Інтерфейс / Interface](#інтерфейс)
  * [Зупинка команд / Stopping commands](#зупинка-команд)
  * [Бази даних / Databases](#бази-даних)
- [Технічні проблеми та їх вирішення / Technical problems and solutions](#технічні-проблеми-та-їх-вирішення)
- [Висновок / Conclusion](#висновок)

---

## Опис проєкту

**Голосовий асистент** — це програма для керування комп'ютером голосом українською мовою. Асистент слухає мікрофон, розпізнає команду, відповідає голосом і виконує дію: відкриває та закриває програми, шукає й відкриває папки та файли, а також вчиться новим командам і словам просто під час роботи. Проєкт працює на **Windows** і **macOS**, має графічний інтерфейс у вигляді чату (**PyQt6**), а команди й дані зберігає в базах **SQLite** через **Django ORM** та **SQLAlchemy**.

**English version**

**Voice Assistant** is a program for controlling a computer by voice in Ukrainian. The assistant listens to the microphone, recognizes a command, answers with its voice and performs the action: it opens and closes programs, searches for and opens folders and files, and learns new commands and words while it works. The project runs on **Windows** and **macOS**, has a chat-style graphical interface (**PyQt6**) and stores commands and data in **SQLite** databases through **Django ORM** and **SQLAlchemy**.

[⬆️ До змісту / Table of contents](#зміст-table-of-contents)

---

## Склад команди

| Учасник | GitHub | Внесок |
| ------- | ------ | ------ |
| Євгеній | [BilashEvgen](https://github.com/BilashEvgen) | Team Lead, розробник. Розподіляв задачі та планував зустрічі команди, писав програмну логіку, підготував розділи README про встановлення, запуск і структуру проєкту  |
| Кирило | [KirillTypusiak](https://github.com/KirillTypusiak) | Учасник, розробник. Писав програмну логіку, описав основні модулі |
| Нікіта | [NikitaHuslystyi](https://github.com/NikitaHuslystyi) | Учасник, розробник. Писав програмну логіку, розробляв інтерфейс застосунку |
| Михайло | [rainofpain](https://github.com/rainofpain) | Учасник, розробник. Писав програмну логіку, відповідав за файли, що взаємодіють з файлами приладу |
| Ростислав | [rostikprogrammer228](https://github.com/rostikprogrammer228) | Учасник, розробник. Писав програмну логіку, розробляв основний функціонал ассистенту |

**English version**

| Member | GitHub | Contribution |
| ------ | ------ | ------------ |
| Yevhenii | [BilashEvgen](https://github.com/BilashEvgen) | Team Lead, Developer. Distributed tasks and planned team meetings, wrote the program logic, and prepared the README sections on installation, launching, and project structure.|
| Kirill | [KirillTypusiak](https://github.com/KirillTypusiak) | Team Member, Developer. Wrote the program logic and documented the main modules. |
| Nikita | [NikitaHuslystyi](https://github.com/NikitaHuslystyi) | Team Member, Developer. Wrote the program logic and developed the application interface. |
| Michael | [rainofpain](https://github.com/rainofpain) | Team Member, Developer. Wrote the program logic and was responsible for the files that interact with the device's files. |
| Rostislav | [rostikprogrammer228](https://github.com/rostikprogrammer228) | Team Member, Developer. Wrote the program logic and developed the core functionality of the assistant. |

[⬆️ До змісту / Table of contents](#зміст-table-of-contents)

---

## Можливості

- **Запуск програм голосом.** «Відкрий …» знаходить програму серед ярликів, встановлених застосунків і системних розділів та запускає її.
- **Закриття програм.** На Windows вікно закривається так само, як кнопкою «×» (із запитом на збереження змін), на macOS — як `Cmd+Q`.
- **Навчання на льоту.** Якщо назва невідома, асистент підбирає схожі програми з тих, що запущені й встановлені, просить підтвердити вибір і зберігає нову команду в базу.
- **Додавання й видалення команд** голосом, а також навчання новим словам підтвердження та відмови.
- **Пошук файлів і папок по всьому ПК.** Окремий індекс у власній базі, швидкий пошук за назвою, відкриття папки, запуск файлу або показ файлу у вікні провідника.
- **Вибір із кількох варіантів.** Якщо знайдено кілька збігів, асистент зачитує нумерований список і чекає номер.
- **Чат-інтерфейс PyQt6** з темами (темна, світла, нічна та власні), мікрофоном і кнопкою Stop.
- **Голосова пунктуація** та розпізнавання англійських назв файлів у змішаних командах.
- **Кросплатформність:** Windows і macOS (на macOS використовуються `open` та AppleScript).

**English version**

- **Launching programs by voice.** "Open …" finds a program among shortcuts, installed applications and system sections and starts it.
- **Closing programs.** On Windows a window is closed the same way as with the "×" button (with a prompt to save changes), on macOS the same way as `Cmd+Q`.
- **Learning on the fly.** If a name is unknown, the assistant picks similar programs among the running and installed ones, asks you to confirm the choice and saves the new command to the database.
- **Adding and deleting commands** by voice, as well as teaching it new words for confirmation and denial.
- **Searching files and folders across the whole PC.** A separate index in its own database, quick search by name, opening a folder, launching a file or revealing a file in the file explorer.
- **Choosing from several options.** If there are several matches, the assistant reads a numbered list and waits for a number.
- **PyQt6 chat interface** with themes (dark, light, night and custom ones), a microphone toggle and a Stop button.
- **Voice punctuation** and recognition of English file names in mixed-language commands.
- **Cross-platform:** Windows and macOS (macOS uses `open` and AppleScript).

[⬆️ До змісту / Table of contents](#зміст-table-of-contents)

---

## Технології

| Технологія | Для чого використовується |
| ---------- | ------------------------- |
| Python, Django | Структура проєкту, моделі, міграції, команда `manage.py run_assiestent` |
| SQLAlchemy | База фраз команд (відкрити, закрити, підтвердити, відмовити тощо) |
| SpeechRecognition + PyAudio | Запис із мікрофона й розпізнавання мови (Google, `uk-UA`, з альтернативними варіантами) |
| edge-tts + pygame | Озвучення відповідей голосом `uk-UA-PolinaNeural` і відтворення з кешу `mp3` |
| PyQt6 | Графічний інтерфейс: чат, налаштування, теми |
| psutil | Список запущених процесів і стеження за запусками |
| SQLite | Основна база `db.sqlite3` та окремий індекс файлів `files_index.sqlite3` |
| requests | Мережеві запити |
| audioop-lts | Потрібна заміна модуля `audioop` для Python 3.13 і новіших |

**English version**

| Technology | What it is used for |
| ---------- | ------------------- |
| Python, Django | Project structure, models, migrations, the `manage.py run_assiestent` command |
| SQLAlchemy | The database of command phrases (open, close, confirm, deny, etc.) |
| SpeechRecognition + PyAudio | Recording from the microphone and speech recognition (Google, `uk-UA`, with alternative variants) |
| edge-tts + pygame | Voicing the answers with the `uk-UA-PolinaNeural` voice and playing them from the `mp3` cache |
| PyQt6 | Graphical interface: chat, settings, themes |
| psutil | Running processes list and launch tracking |
| SQLite | The main `db.sqlite3` database and the separate file index `files_index.sqlite3` |
| requests | Network requests |
| audioop-lts | Required replacement for the `audioop` module on Python 3.13 and newer |

[⬆️ До змісту / Table of contents](#зміст-table-of-contents)

---

## Встановлення та запуск

**Що потрібно:** Python 3.12 або новіший, мікрофон, доступ до інтернету (розпізнавання мови й озвучення працюють онлайн).

```
# Клонуємо репозиторій і переходимо в папку проєкту
git clone https://github.com/BilashEvgen/Intensive-Intelligent-assistant.git
cd Intensive-Intelligent-assistant
```

### Windows

1. Запустіть `setup_windows.bat` (одноразово). Скрипт створить віртуальне оточення `venv`, встановить залежності з `requirements.txt` і виконає `python manage.py migrate`.
2. Для щоденного запуску використовуйте `run_windows.bat`. Інтерфейс відкриється автоматично.

### macOS

1. Потрібен [Homebrew](https://brew.sh). Запустіть `chmod +x setup_mac.sh run_mac.sh`, потім `./setup_mac.sh` (одноразово). Скрипт встановить `portaudio` (потрібен для PyAudio), створить `venv`, встановить залежності та виконає міграції.
2. Для щоденного запуску використовуйте `./run_mac.sh`.
3. Під час першого запуску macOS попросить дозволи на мікрофон та керування застосунками (AppleScript) — їх потрібно надати.

### Режим без інтерфейсу

Старий консольний режим (лише мікрофон і консоль) вмикається прапорцем `--console`:

```
# Windows
run_windows.bat --console

# macOS
./run_mac.sh --console
```

Якщо PyQt6 не вдалося завантажити, асистент сам запускається в консольному режимі.

**English version**

**Requirements:** Python 3.12 or newer, a microphone and internet access (speech recognition and speech synthesis work online).

```
# Clone the repository and go to the project folder
git clone https://github.com/BilashEvgen/Intensive-Intelligent-assistant.git
cd Intensive-Intelligent-assistant
```

**Windows**

1. Run `setup_windows.bat` (once). The script creates the `venv` virtual environment, installs the dependencies from `requirements.txt` and runs `python manage.py migrate`.
2. Use `run_windows.bat` for daily launching. The interface opens automatically.

**macOS**

1. [Homebrew](https://brew.sh) is required. Run `chmod +x setup_mac.sh run_mac.sh`, then `./setup_mac.sh` (once). The script installs `portaudio` (needed for PyAudio), creates `venv`, installs the dependencies and runs the migrations.
2. Use `./run_mac.sh` for daily launching.
3. On the first launch macOS will ask for microphone and application-control (AppleScript) permissions — they must be granted.

**Console mode**

The old console mode (microphone and console only) is enabled with the `--console` flag: `run_windows.bat --console` on Windows or `./run_mac.sh --console` on macOS. If PyQt6 cannot be loaded, the assistant starts in console mode on its own.

[⬆️ До змісту / Table of contents](#зміст-table-of-contents)

---

## Голосові команди

| Що сказати | Що станеться |
| ---------- | ------------ |
| «Відкрий _назва програми_» | Асистент знаходить програму й запускає її. Якщо такої команди ще немає, пропонує схожі програми та запам'ятовує вибір |
| «Закрий _назва програми_» | Закриває вікна програми (із запитом на збереження змін) |
| «Відкрий папку _назва_» / «Знайди папку _назва_» | Знаходить папку по всьому ПК та відкриває її |
| «Відкрий файл _назва_» / «Запусти файл _назва_» | Знаходить файл і запускає його програмою за замовчуванням |
| «Знайди файл _назва_» | Знаходить файл і відкриває папку, у якій він лежить |
| Додати / видалити команду | Голосом додає нове ключове слово для програми або видаляє збережене (з підтвердженням) |
| «Стоп» | Негайно зупиняє поточну команду |

Якщо знайдено кілька варіантів, асистент виводить у консоль і чат нумерований список (до 10 пунктів, наприклад «1 — знайшла файл app в папці rule») і чекає, поки ви назвете номер. У відповідь можна також сказати «далі» (наступні варіанти), «усі» (скинути фільтр) або звузити пошук за першою літерою назви («на букву …»).

Голосова пунктуація перетворює сказане на знаки: «привіт кома як справи знак питання» → «привіт, як справи?».

**English version**

| What to say | What happens |
| ----------- | ------------ |
| "Open _program name_" (in Ukrainian) | The assistant finds the program and launches it. If there is no such command yet, it suggests similar programs and remembers your choice |
| "Close _program name_" | Closes the program's windows (with a prompt to save changes) |
| "Open folder _name_" / "Find folder _name_" | Finds the folder across the whole PC and opens it |
| "Open file _name_" / "Launch file _name_" | Finds the file and launches it with the default program |
| "Find file _name_" | Finds the file and opens the folder it is in |
| Add / delete a command | Adds a new keyword for a program by voice or deletes a saved one (with confirmation) |
| "Stop" | Immediately stops the current command |

If several matches are found, the assistant prints a numbered list (up to 10 items, e.g. "1 — found file app in folder rule") to the console and the chat and waits for you to say a number. You can also answer "next" (more options), "all" (reset the filter) or narrow the search by the first letter of the name ("on the letter …").

Voice punctuation turns spoken words into signs: "привіт кома як справи знак питання" → "привіт, як справи?".

[⬆️ До змісту / Table of contents](#зміст-table-of-contents)

---

## Схема папок

Проєкт — це Django-проєкт `voiceassistent` із застосунком `core`, весь код асистента розкладений у пакети всередині `core`. Нижче — схема основних папок і файлів.

```
voice-assistent/
├── manage.py                    # точка входу Django
├── requirements.txt             # залежності проєкту
├── setup_windows.bat            # одноразове налаштування (Windows)
├── run_windows.bat              # запуск асистента (Windows)
├── setup_mac.sh                 # одноразове налаштування (macOS)
├── run_mac.sh                   # запуск асистента (macOS)
├── conspect.txt                 # конспект команд і нотатки команди
├── files_index.sqlite3          # окрема база індексу файлів (створюється автоматично)
├── voiceassistent/              # налаштування Django-проєкту
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
└── core/                        # застосунок із усією логікою асистента
    ├── models.py                # Voice_response, App_command, App_usage, Discovered_app
    ├── control.py               # скасування поточної команди (Stop / «стоп»)
    ├── platform_info.py         # визначення ОС (Windows / macOS)
    ├── admin.py, apps.py, views.py
    ├── migrations/              # міграції бази даних
    ├── management/commands/
    │   ├── run_assiestent.py    # головна команда: запуск асистента
    │   ├── add_command.py       # додавання команди голосом
    │   └── delete_command.py    # видалення команди голосом
    ├── voice/                   # розпізнавання, озвучення, пунктуація, вимова по літерах
    ├── dialog/                  # розуміння відповідей, уточнення, підтвердження вибору
    ├── language/                # нечіткий пошук і англійські назви
    ├── phrases/                 # фрази команд: база, стандартні команди, нові слова
    ├── catalog/                 # пошук встановлених програм і збереження їх у базі
    ├── launcher/                # пошук шляху та запуск програм і системних розділів
    ├── usage/                   # статистика запусків, основні та службові програми
    ├── processes/               # запущені програми й вікна, закриття програм
    ├── files/                   # індекс файлів, пошук, відкриття файлів і папок
    ├── ui/                      # графічний інтерфейс PyQt6
    └── data/
        ├── ui_settings.json     # тема та кольори інтерфейсу
        └── tts_cache/           # кеш озвучених фраз (mp3)
```

| Папка / файл | Що там лежить |
| ------------ | ------------- |
| `manage.py`, `voiceassistent/` | Django-проєкт: точка входу та налаштування (`settings.py`, `urls.py`, `asgi.py`, `wsgi.py`) |
| `setup_*`, `run_*` | Скрипти налаштування й запуску для Windows (`.bat`) та macOS (`.sh`) |
| `core/models.py`, `core/migrations/` | Моделі та міграції основної бази `db.sqlite3` |
| `core/management/commands/` | Команда запуску асистента та голосове додавання й видалення команд |
| `core/voice/` | Прослуховування мікрофона, розпізнавання, озвучення, голосова пунктуація, вимова слів по літерах |
| `core/dialog/` | Класифікація відповідей («так», «ні», «скасуй»), уточнення назви, підтвердження програми зі списку |
| `core/language/` | Нечітке порівняння слів, англійські варіанти кириличних назв, розширення файлів |
| `core/phrases/` | Фрази команд у базі, стандартні команди, навчання новим словам |
| `core/catalog/` | Сканування встановлених програм (ярлики, Program Files, меню «Пуск», `.app`), збереження в базу |
| `core/launcher/` | Пошук шляху до програми, запуск програм і системних розділів, допоміжні функції для macOS |
| `core/usage/` | Лічильник запусків програм, поділ на основні та службові (інсталятори, апдейтери) |
| `core/processes/` | Запущені програми й вікна, закриття, стеження за новими запусками |
| `core/files/` | Індекс файлів (`file_db`, `file_scanner`, `file_index`), голосова команда пошуку, відкриття |
| `core/ui/` | Вікно, теми, панель керування (мікрофон і Stop), потік виконання асистента |
| `core/data/` | Налаштування інтерфейсу й кеш озвучення |

**English version**

The project is a Django project `voiceassistent` with an app `core`; all the assistant's code is split into packages inside `core`. Below is a diagram of the main folders and files (see the tree above, the comments are in Ukrainian) and a short description of each.

| Folder / file | Contents |
| ------------- | -------- |
| `manage.py`, `voiceassistent/` | Django project: entry point and settings (`settings.py`, `urls.py`, `asgi.py`, `wsgi.py`) |
| `setup_*`, `run_*` | Setup and launch scripts for Windows (`.bat`) and macOS (`.sh`) |
| `core/models.py`, `core/migrations/` | Models and migrations of the main `db.sqlite3` database |
| `core/management/commands/` | The assistant launch command and voice adding and deleting of commands |
| `core/voice/` | Microphone listening, recognition, speech synthesis, voice punctuation, spelling words letter by letter |
| `core/dialog/` | Classifying answers ("yes", "no", "cancel"), clarifying the name, confirming a program from a list |
| `core/language/` | Fuzzy word comparison, Latin variants of Cyrillic names, file extensions |
| `core/phrases/` | Command phrases in the database, default commands, learning new words |
| `core/catalog/` | Scanning installed programs (shortcuts, Program Files, Start menu, `.app`), saving them to the database |
| `core/launcher/` | Finding a program's path, launching programs and system sections, macOS helpers |
| `core/usage/` | Program launch counter, splitting into primary and service programs (installers, updaters) |
| `core/processes/` | Running programs and windows, closing them, tracking new launches |
| `core/files/` | File index (`file_db`, `file_scanner`, `file_index`), the voice search command, opening |
| `core/ui/` | Window, themes, control panel (microphone and Stop), the assistant's worker thread |
| `core/data/` | Interface settings and the speech cache |

[⬆️ До змісту / Table of contents](#зміст-table-of-contents)

---

## Основна технічна частина

> Асистент написаний на Python. Точка входу — команда `python manage.py run_assiestent`, яку запускають скрипти `run_windows.bat` і `run_mac.sh`.

**English version**

> The assistant is written in Python. The entry point is the `python manage.py run_assiestent` command, which the `run_windows.bat` and `run_mac.sh` scripts launch.

### Пакети core

| Пакет | Ключові файли | За що відповідає |
| ----- | ------------- | ---------------- |
| `voice` | `listener.py`, `voice_input.py`, `voice_engine.py`, `spelling.py`, `punctuation.py`, `text_post.py` | Запис фрази, розпізнавання (кілька варіантів тексту), озвучення з кешем, вимова слів по літерах, голосова пунктуація, фраза «стоп» |
| `dialog` | `answer_classify.py`, `clarify.py`, `app_confirm.py` | Розуміння відповідей (підтвердження, відмова, скасування), уточнення назви програми, вибір програми зі списку |
| `language` | `fuzzy_match.py`, `english_names.py` | Нечітке порівняння слів, виділення назви програми з команди, латинські варіанти кириличних назв |
| `phrases` | `phrase_db.py`, `default_commands.py`, `word_learning.py` | Таблиця фраз команд (SQLAlchemy), завантаження команд, навчання новим словам підтвердження й відмови |
| `catalog` | `system_apps.py`, `discovery_app.py`, `finder.py`, `app_usage.py` | Пошук встановлених програм, збереження в базу, видалення зниклих програм |
| `launcher` | `finder.py`, `system_launcher.py`, `mac_tools.py` | Пошук шляху до програми, запуск програм і системних розділів, `open` та AppleScript на macOS |
| `usage` | `app_usage.py`, `app_classify.py` | Лічильник запусків, бонус до оцінки частих програм, відсів службових застосунків |
| `processes` | `running_apps.py`, `mac_apps.py`, `app_closer.py`, `process_watcher.py` | Список запущених програм і вікон, закриття, фонове стеження за запусками |
| `files` | `file_db.py`, `file_scanner.py`, `file_index.py`, `file_command.py`, `file_actions.py` | Окремий індекс файлів і папок, голосова команда пошуку та відкриття |
| `ui` | `window.py`, `theme.py`, `controls.py`, `runner.py` | Вікно-чат, теми, мікрофон і Stop, виконання асистента у фоновому потоці |

**English version**

| Package | Key files | Responsibility |
| ------- | --------- | -------------- |
| `voice` | `listener.py`, `voice_input.py`, `voice_engine.py`, `spelling.py`, `punctuation.py`, `text_post.py` | Recording a phrase, recognition (several text variants), speech synthesis with a cache, spelling words letter by letter, voice punctuation, the "stop" phrase |
| `dialog` | `answer_classify.py`, `clarify.py`, `app_confirm.py` | Understanding answers (confirm, deny, cancel), clarifying the program name, choosing a program from a list |
| `language` | `fuzzy_match.py`, `english_names.py` | Fuzzy word comparison, extracting the program name from a command, Latin variants of Cyrillic names |
| `phrases` | `phrase_db.py`, `default_commands.py`, `word_learning.py` | Table of command phrases (SQLAlchemy), loading commands, learning new confirm and deny words |
| `catalog` | `system_apps.py`, `discovery_app.py`, `finder.py`, `app_usage.py` | Finding installed programs, saving them to the database, removing programs that no longer exist |
| `launcher` | `finder.py`, `system_launcher.py`, `mac_tools.py` | Finding a program's path, launching programs and system sections, `open` and AppleScript on macOS |
| `usage` | `app_usage.py`, `app_classify.py` | Launch counter, score bonus for frequent programs, filtering out service applications |
| `processes` | `running_apps.py`, `mac_apps.py`, `app_closer.py`, `process_watcher.py` | List of running programs and windows, closing them, background launch tracking |
| `files` | `file_db.py`, `file_scanner.py`, `file_index.py`, `file_command.py`, `file_actions.py` | Separate index of files and folders, the voice search and open command |
| `ui` | `window.py`, `theme.py`, `controls.py`, `runner.py` | Chat window, themes, microphone and Stop, running the assistant in a background thread |

[⬆️ До змісту / Table of contents](#зміст-table-of-contents)

---

### Як обробляється команда

```
Мікрофон → розпізнавання (uk-UA, кілька варіантів тексту)
                │
                ▼
   process_command (run_assiestent.py)
     ├── додати / видалити команду  → add_command / delete_command
     ├── закрити програму           → processes.app_closer
     ├── файл або папка             → files.file_command
     ├── відповідь за ключовим словом → модель Voice_response
     └── відкрити програму
           ├── системний розділ чи вбудована програма → launcher.system_launcher
           ├── збережена команда App_command          → запуск за шляхом
           └── невідома назва → пошук схожих у каталозі → підтвердження голосом
                                → нова команда в базі → запуск
                │
                ▼
   Відповідь голосом (edge-tts) + дублювання в чаті
```

1. `run_assiestent.py` запускає фонові служби: завантаження фраз команд, сканування програм, побудову індексу файлів і стеження за запусками.
2. Для кожної фрази розпізнавач повертає кілька варіантів тексту. Асистент перебирає їх усі, щоб не помилитися через неточне розпізнавання.
3. Ключові слова («відкрий», «закрий», «знайди» тощо) порівнюються нечітко, тому невеликі помилки розпізнавання не ламають команду.
4. Якщо назва програми невідома, асистент пропонує схожі запущені й встановлені програми (частіші запуски мають вищий пріоритет), питає підтвердження й зберігає нову команду в `App_command`.

**English version**

1. `run_assiestent.py` starts the background services: loading command phrases, scanning programs, building the file index and tracking launches.
2. For each phrase the recognizer returns several text variants. The assistant goes through all of them so that an imprecise recognition does not cause a mistake.
3. Keywords ("open", "close", "find", etc.) are compared fuzzily, so small recognition errors do not break a command.
4. If a program name is unknown, the assistant suggests similar running and installed programs (frequently launched ones get a higher priority), asks for confirmation and saves the new command to `App_command`. The flow diagram above shows the whole path of a command.

[⬆️ До змісту / Table of contents](#зміст-table-of-contents)

---

### Пошук файлів і папок

**Файли:** `core/files/file_scanner.py`, `file_db.py`, `file_index.py`, `file_command.py`, `file_actions.py`

- **Окрема база.** Індекс лежить у `files_index.sqlite3` (таблиці `entries`, `dirs`, `meta`), а не в основній базі Django.
- **Інкрементальне сканування.** Під час запуску додаються нові файли, а ті, яких уже немає на ПК, видаляються з індексу. Далі індекс оновлюється у фоні кожні 10 хвилин.
- **Пріоритетні папки.** Найчастіші місця (робочий стіл, документи, завантаження, зображення тощо) скануються першими, тому основні команди працюють уже за кілька секунд.
- **Нечіткий пошук.** Назви нормалізуються (регістр, `_`, `-`, `.`), порівнюються з порогом схожості та перевіряються за латинськими варіантами кириличних слів.
- **Дії.** Папку відкривають у провіднику, файл запускають програмою за замовчуванням, а для «знайди файл» відкривається папка з виділеним файлом (Windows/macOS).
- **Кілька збігів.** Асистент показує до 10 варіантів, чекає номер і дає три спроби відповісти.

**English version**

**Files:** `core/files/file_scanner.py`, `file_db.py`, `file_index.py`, `file_command.py`, `file_actions.py`

- **Separate database.** The index lives in `files_index.sqlite3` (tables `entries`, `dirs`, `meta`), not in the main Django database.
- **Incremental scanning.** On startup new files are added and the ones that no longer exist on the PC are removed from the index. After that the index is refreshed in the background every 10 minutes.
- **Priority folders.** The most common places (desktop, documents, downloads, pictures, etc.) are scanned first, so the main commands work within seconds.
- **Fuzzy search.** Names are normalized (case, `_`, `-`, `.`), compared with a similarity threshold and checked against Latin variants of Cyrillic words.
- **Actions.** A folder is opened in the file explorer, a file is launched with the default program, and for "find file" the containing folder opens with the file selected (Windows/macOS).
- **Several matches.** The assistant shows up to 10 options, waits for a number and gives three attempts to answer.

[⬆️ До змісту / Table of contents](#зміст-table-of-contents)

---

### Розпізнавання та озвучення

**Файли:** `core/voice/voice_input.py`, `listener.py`, `voice_engine.py`, `text_post.py`

- **Розпізнавання.** `SpeechRecognition` відправляє запис у Google з мовою `uk-UA` і повертає всі альтернативні варіанти. Для англійських назв той самий запис додатково розпізнається як `en-US`.
- **Налаштування мікрофона.** Фіксований поріг гучності й короткі паузи, підібрані для коротких команд.
- **Озвучення.** `edge-tts` генерує мовлення голосом `uk-UA-PolinaNeural`, `pygame` відтворює його. Готові фрази зберігаються в `core/data/tts_cache`, тому повторні відповіді звучать без затримки.
- **Перебивання.** Поточну фразу асистента можна перервати голосом.
- **Постобробка.** Розширення файлів (`.py`, `.txt`) і голосова пунктуація обробляються окремо від розпізнаного тексту.

**English version**

**Files:** `core/voice/voice_input.py`, `listener.py`, `voice_engine.py`, `text_post.py`

- **Recognition.** `SpeechRecognition` sends the recording to Google with the `uk-UA` language and returns all alternative variants. For English names the same recording is additionally recognized as `en-US`.
- **Microphone settings.** A fixed loudness threshold and short pauses tuned for short commands.
- **Speech synthesis.** `edge-tts` generates speech with the `uk-UA-PolinaNeural` voice and `pygame` plays it. Ready phrases are stored in `core/data/tts_cache`, so repeated answers sound without a delay.
- **Barge-in.** The assistant's current phrase can be interrupted by voice.
- **Post-processing.** File extensions (`.py`, `.txt`) and voice punctuation are handled separately from the recognized text.

[⬆️ До змісту / Table of contents](#зміст-table-of-contents)

---

### Інтерфейс

**Файли:** `core/ui/window.py`, `theme.py`, `controls.py`, `runner.py`

- Вікно запускається автоматично разом з асистентом (`run_gui`), асистент працює у фоновому потоці (`AssistantRunner`).
- **Чат у стилі месенджера:** повідомлення користувача праворуч, відповіді асистента (те, що він виводить у консоль і говорить) — ліворуч. Вміст консолі дублюється в чаті, окрім службових повідомлень («Індекс файлів», «Варіанти для …» тощо).
- **Теми:** темна (за замовчуванням), світла, нічна (фіолетовий градієнт) і власні. Кольори повідомлень користувача й асистента налаштовуються окремо. Вибір зберігається в `core/data/ui_settings.json`.
- **Панель керування:** кнопка мікрофона (вмикає й вимикає прослуховування) та Stop, яка видима лише поки команда виконується. Поки асистент працює, показується індикатор з трьох крапок.
- Чат не очищається під час перемикання між вкладками, а голосове керування працює разом із текстовим полем.

**English version**

**Files:** `core/ui/window.py`, `theme.py`, `controls.py`, `runner.py`

- The window starts automatically together with the assistant (`run_gui`), and the assistant runs in a background thread (`AssistantRunner`).
- **Messenger-style chat:** user messages on the right, the assistant's replies (what it prints to the console and says) on the left. The console output is duplicated in the chat, except for service messages ("File index", "Options for …", etc.).
- **Themes:** dark (default), light, night (purple gradient) and custom ones. User and assistant message colours are set separately. The choice is saved in `core/data/ui_settings.json`.
- **Control panel:** a microphone button (turns listening on and off) and Stop, which is visible only while a command is running. While the assistant is working, a three-dot indicator is shown.
- The chat is not cleared when switching between tabs, and voice control works together with the text input field.

[⬆️ До змісту / Table of contents](#зміст-table-of-contents)

---

### Зупинка команд

**Файл:** `core/control.py`

Прослуховування мікрофона й виконання команд працюють у різних фонових потоках. Кнопка **Stop** або голосова команда «стоп» збільшує лічильник скасувань, а код асистента в ключових місцях викликає `raise_if_cancelled()`. Тоді виникає виняток `CommandCancelled`, і команда завершується, не чекаючи кінця пошуку чи діалогу. Так зупинка спрацьовує одразу, навіть посеред довгого сканування або очікування відповіді.

**English version**

**File:** `core/control.py`

Microphone listening and command execution run in separate background threads. The **Stop** button or the voice command "stop" increases the cancellation counter, and the assistant's code calls `raise_if_cancelled()` at key points. A `CommandCancelled` exception is then raised and the command ends without waiting for the end of a search or a dialog. This way stopping works immediately, even in the middle of a long scan or while waiting for an answer.

[⬆️ До змісту / Table of contents](#зміст-table-of-contents)

---

### Бази даних

| База | Де лежить | Що зберігає |
| ---- | --------- | ----------- |
| `db.sqlite3` (Django) | корінь проєкту | `Voice_response` (ключове слово → відповідь), `App_command` (ключове слово → програма й шлях), `App_usage` (кількість і час запусків), `Discovered_app` (знайдені на ПК програми) |
| `db.sqlite3` (SQLAlchemy) | та сама база | Таблиця `command_phrase` — фрази команд за категоріями: `open`, `close`, `add_command`, `delete_command`, `confirm`, `deny`, `cancel`, `keep`, `add_letter`, `remove_letter` |
| `files_index.sqlite3` | корінь проєкту | Індекс файлів і папок ПК: `entries`, `dirs`, `meta` |

Схема `db.sqlite3` створюється командою `python manage.py migrate` під час налаштування.

**English version**

| Database | Location | What it stores |
| -------- | -------- | -------------- |
| `db.sqlite3` (Django) | project root | `Voice_response` (keyword → answer), `App_command` (keyword → program and path), `App_usage` (number and time of launches), `Discovered_app` (programs found on the PC) |
| `db.sqlite3` (SQLAlchemy) | the same database | The `command_phrase` table — command phrases by category: `open`, `close`, `add_command`, `delete_command`, `confirm`, `deny`, `cancel`, `keep`, `add_letter`, `remove_letter` |
| `files_index.sqlite3` | project root | Index of the PC's files and folders: `entries`, `dirs`, `meta` |

The `db.sqlite3` schema is created by `python manage.py migrate` during setup.

[⬆️ До змісту / Table of contents](#зміст-table-of-contents)

---

## Технічні проблеми та їх вирішення

| Проблема | Як вирішили |
| -------- | ----------- |
| Google неточно розпізнає короткі команди й назви програм | Беремо всі альтернативні варіанти розпізнавання, порівнюємо слова нечітко (`fuzzy_match`) і перебираємо кандидатів назви |
| Назви програм і файлів часто англійські, а команда українською | `english_names` будує латинські варіанти кириличних слів; той самий запис додатково розпізнається як `en-US`; розширення файлів збираються окремо |
| Відповіді голосом дають затримку | Фрази кешуються як `mp3` у `core/data/tts_cache`, а часті фрази прогріваються під час запуску (`prewarm_cache`) |
| Пошук файлів по всьому диску повільний | Окрема база індексу, інкрементальне сканування, пріоритетні папки першими, оновлення у фоні |
| Файли й програми зникають або переносяться | Під час запуску зниклі файли видаляються з індексу, а зниклі програми — з бази програм |
| Базу перенесли між Windows і macOS | `purge_foreign_apps` прибирає шляхи іншої операційної системи |
| На macOS немає WinAPI, `.lnk` та `os.startfile` | Окремі модулі `mac_tools` і `mac_apps`: запуск через `open`, закриття через AppleScript (`Cmd+Q`), сканування `.app` |
| Команду потрібно зупинити посеред виконання | Механізм скасування в `control.py` і виняток `CommandCancelled` |
| `PyAudio` не збирається на macOS | `setup_mac.sh` ставить `portaudio` через Homebrew і передає шляхи збірки через `CFLAGS` та `LDFLAGS` |
| На Python 3.13 зник модуль `audioop` | Залежність `audioop-lts` для версій Python 3.13 і новіших |

**English version**

| Problem | How we solved it |
| ------- | ---------------- |
| Google recognizes short commands and program names inaccurately | We take all alternative recognition variants, compare words fuzzily (`fuzzy_match`) and go through the name candidates |
| Program and file names are often English while the command is Ukrainian | `english_names` builds Latin variants of Cyrillic words; the same recording is also recognized as `en-US`; file extensions are collected separately |
| Voice answers cause a delay | Phrases are cached as `mp3` in `core/data/tts_cache`, and frequent phrases are warmed up at startup (`prewarm_cache`) |
| Searching files across the whole disk is slow | A separate index database, incremental scanning, priority folders first, background refresh |
| Files and programs disappear or move | On startup the missing files are removed from the index and the missing programs from the programs database |
| The database was moved between Windows and macOS | `purge_foreign_apps` removes paths of the other operating system |
| macOS has no WinAPI, `.lnk` or `os.startfile` | Separate `mac_tools` and `mac_apps` modules: launching via `open`, closing via AppleScript (`Cmd+Q`), scanning `.app` bundles |
| A command has to be stopped halfway | The cancellation mechanism in `control.py` and the `CommandCancelled` exception |
| `PyAudio` does not build on macOS | `setup_mac.sh` installs `portaudio` through Homebrew and passes the build paths via `CFLAGS` and `LDFLAGS` |
| The `audioop` module was removed in Python 3.13 | The `audioop-lts` dependency for Python 3.13 and newer |

[⬆️ До змісту / Table of contents](#зміст-table-of-contents)

---

## Висновок

У ході роботи ми створили повноцінного голосового асистента, який керує комп'ютером українською мовою: слухає мікрофон, розуміє команди навіть при неточному розпізнаванні, відповідає голосом, відкриває й закриває програми, шукає файли та папки по всьому ПК. Асистент не обмежений заздалегідь заданим списком команд: він сам підбирає незнайомі програми, питає підтвердження й запам'ятовує нові слова та команди в базі.

Проєкт зібрав разом кілька великих тем: розпізнавання та синтез мови, нечіткий пошук, роботу з базами даних (Django ORM, SQLAlchemy, окремий SQLite-індекс), багатопотокове виконання з можливістю миттєвої зупинки, графічний інтерфейс на PyQt6 і підтримку двох операційних систем — Windows та macOS. Найбільше уваги знадобилося для того, щоб асистент не помилявся через неточне розпізнавання, швидко знаходив файли серед сотень тисяч записів і однаково працював на різних платформах.

У майбутньому асистент можна розвивати далі: покращувати розпізнавання коротких слів і змішаних українсько-англійських назв, додавати нові типи команд і сторінки налаштувань в інтерфейсі.

**English version**

During this project we built a full-featured voice assistant that controls a computer in Ukrainian: it listens to the microphone, understands commands even when recognition is imprecise, answers with its voice, opens and closes programs and searches for files and folders across the whole PC. The assistant is not limited to a predefined list of commands: it picks unfamiliar programs on its own, asks for confirmation and remembers new words and commands in the database.

The project brought together several big topics: speech recognition and synthesis, fuzzy search, working with databases (Django ORM, SQLAlchemy, a separate SQLite index), multi-threaded execution with the ability to stop instantly, a PyQt6 graphical interface and support for two operating systems — Windows and macOS. Most of the effort went into making sure the assistant does not make mistakes because of imprecise recognition, finds files quickly among hundreds of thousands of records and works the same way on different platforms.

In the future the assistant can be developed further: improving the recognition of short words and mixed Ukrainian–English names, adding new types of commands and settings pages to the interface.

[⬆️ До змісту / Table of contents](#зміст-table-of-contents)
