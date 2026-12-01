import os
from .base import *

SECRET_KEY = os.environ['SECRET_KEY']
DEBUG = os.environ.get('DEBUG', 'true').lower() in {'true', '1', 'yes'}
ALLOWED_HOSTS = [
	host.strip()
	for host in os.environ.get('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')
	if host.strip()
]
