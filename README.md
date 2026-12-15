# Lifus

**Linux Bootable USB Creator** — нативный порт Rufus для Linux.

![Python](https://img.shields.io/badge/Python-3.8+-blue)
![Qt](https://img.shields.io/badge/Qt-6.5+-green)
![License](https://img.shields.io/badge/License-GPLv3-orange)

## О проекте

Lifus — это порт популярной Windows-утилиты Rufus на Linux. Создан для записи ISO-образов на USB-накопители с созданием загрузочных носителей.

### Возможности

- ✅ Обнаружение USB-устройств
- ✅ **Автоопределение типа ISO** (BIOS/UEFI/Hybrid)
- ✅ **Автоматический выбор схемы разделов** (MBR/GPT)
- ✅ **Автоматическое форматирование** перед записью
- ✅ Запись ISO/IMG образов на USB
- ✅ Прогресс-бар с информацией о скорости и ETA
- ✅ Поддержка MBR и GPT
- ✅ Безопасное размонтирование устройств
- ✅ Отмена операции записи
- ✅ Нативный Qt GUI
- ✅ Логирование операций

### Планируется

- [ ] UEFI и Legacy BIOS загрузка
- [ ] Поддержка Windows ISO (WIM)
- [ ] Мультизагрузочные носители (Ventoy-style)
- [ ] Проверка целостности записи
- [ ] Поддержка ISO → ISO конвертации
- [ ] Persistent storage

## Установка

### Из исходников

```bash
# Клонировать репозиторий
git clone https://github.com/lifus/lifus.git
cd lifus

# Создать виртуальное окружение
python3 -m venv venv
source venv/bin/activate

# Установить зависимости
pip install -r requirements.txt

# Запуск
python -m lifus.main
```

### Установка как пакет

```bash
pip install .
# или
pip install -e .  # для разработки

# Запуск
lifus
```

## Системные требования

- **ОС:** Linux (любое distribution)
- **Python:** 3.8+
- **Зависимости системы:**
  - `lsblk` (из пакета `util-linux`)
  - `dd` (из пакета `coreutils`)
  - `parted` (для форматирования)
  - `udisks2` (для безопасного размонтирования)

### Установка системных зависимостей

**Ubuntu/Debian:**
```bash
sudo apt install util-linux coreutils parted udisks2
```

**Fedora:**
```bash
sudo dnf install util-linux coreutils parted udisks2
```

**Arch Linux:**
```bash
sudo pacman -S util-linux coreutils parted udisks2
```

## Использование

1. Вставьте USB-накопитель
2. Запустите Lifus (потребуется root для записи):
   ```bash
   sudo lifus
   ```
   или
   ```bash
   sudo python -m lifus.main
   ```
3. Выберите устройство из списка
4. Нажмите **SELECT** и выберите ISO-образ
5. Настройте параметры (схема разделов, файловая система)
6. Нажмите **START**
7. Подтвердите предупреждение о удалении данных
8. Дождитесь окончания записи

> **Важно:** Для записи на USB-устройство требуются права root.

## Архитектура

```
lifus/
├── main.py              # Точка входа
├── core/
│   ├── device_manager.py  # Управление USB-устройствами
│   └── writer.py          # Запись ISO на устройство
└── ui/
    ├── main_window.py     # Главное окно приложения
    └── __init__.py
```

### Ключевые модули

- **device_manager** — обнаружение и управление USB-устройствами через `lsblk`
- **writer** — запись ISO с помощью `dd` с прогрессом и отменой
- **ui/main_window** — Qt6 интерфейс приложения

## Разработка

```bash
# Установка для разработки
pip install -e ".[dev]"

# Запуск тестов (скоро)
pytest

# Линтинг
ruff check lifus/
```

## Сравнение с аналогами

| Функция | Lifus | BalenaEtcher | Ventoy | dd |
|---------|-------|-------------|--------|-----|
| Нативный Linux | ✅ | ✅ | ✅ | ✅ |
| GUI | ✅ | ✅ | ✅ | ❌ |
| Прогресс записи | ✅ | ✅ | ✅ | ✅ |
| MBR/GPT выбор | ✅ | ❌ | ❌ | ❌ |
| Отмена записи | ✅ | ✅ | ❌ | ❌ |
| Мультизагрузка | 🔜 | ❌ | ✅ | ❌ |
| Windows ISO | 🔜 | ❌ | ✅ | ❌ |

## Лицензия

GPL-3.0 — см. файл LICENSE

## Благодарности

- [Rufus](https://rufus.akeo.ie/) — оригинальная утилита, вдохновившая на создание Lifus
- [Qt](https://www.qt.io/) — кроссплатформенный фреймворк

## Contributing

Contributions are welcome! Feel free to open issues or submit pull requests.
