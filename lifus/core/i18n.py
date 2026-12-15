"""
Internationalization module for Lifus.
Supports multiple languages.
"""

import os
import logging

logger = logging.getLogger(__name__)


class LanguageManager:
    """Manages application language."""

    LANGUAGES = {
        'en': 'English',
        'ru': 'Русский',
    }

    TRANSLATIONS = {
        'en': {
            'app_title': 'Lifus - Bootable USB Creator',
            'device': 'Device',
            'boot_selection': 'Boot Selection',
            'partition_scheme': 'Partition Scheme',
            'format_options': 'Format Options',
            'select': 'SELECT',
            'preview': 'PREVIEW',
            'start': 'START',
            'close': 'CLOSE',
            'refresh': 'Refresh device list',
            'health': 'Check device health',
            'no_devices': 'No removable devices found',
            'select_iso': 'Select an ISO image...',
            'writing': 'Writing...',
            'completed': 'Write completed successfully',
            'failed': 'Write failed',
            'ready': 'Ready',
        },
        'ru': {
            'app_title': 'Lifus - Создание загрузочных USB',
            'device': 'Устройство',
            'boot_selection': 'Выбор загрузочного образа',
            'partition_scheme': 'Схема разделов',
            'format_options': 'Параметры форматирования',
            'select': 'ВЫБРАТЬ',
            'preview': 'ПРОСМОТР',
            'start': 'СТАРТ',
            'close': 'ЗАКРЫТЬ',
            'refresh': 'Обновить список устройств',
            'health': 'Проверить здоровье устройства',
            'no_devices': 'Нет съёмных устройств',
            'select_iso': 'Выберите ISO образ...',
            'writing': 'Запись...',
            'completed': 'Запись успешно завершена',
            'failed': 'Запись не удалась',
            'ready': 'Готов',
        }
    }

    def __init__(self, language: str = 'en'):
        self.language = language
        self.current = self.TRANSLATIONS.get(language, self.TRANSLATIONS['en'])

    def set_language(self, language: str):
        """Set current language."""
        if language in self.TRANSLATIONS:
            self.language = language
            self.current = self.TRANSLATIONS[language]
            logger.info(f"Language changed to: {language}")
        else:
            logger.warning(f"Language not supported: {language}")

    def tr(self, key: str) -> str:
        """Translate a key."""
        return self.current.get(key, key)

    def get_available_languages(self):
        """Get list of available languages."""
        return self.LANGUAGES


# Global language manager instance
lang_manager = LanguageManager('en')
