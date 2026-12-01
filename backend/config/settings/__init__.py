import os
from importlib import import_module
from dotenv import load_dotenv
from .base import BASE_DIR


load_dotenv(BASE_DIR / '.env')



environment = os.environ.get('DJANGO_ENV', 'development').lower()
settings_modules = {
	'development': 'development',
	'test': 'testing',
	'production': 'production',
}

if environment not in settings_modules:
	raise ValueError(
		f"Не поддерживается окружение '{environment}'. "
		'Выберите development, test, или production.'
	)

load_dotenv(BASE_DIR / f'.env.{environment}')
settings_module = import_module(f'.{settings_modules[environment]}', __name__)

for setting_name in dir(settings_module):
	if setting_name.isupper():
		globals()[setting_name] = getattr(settings_module, setting_name)
