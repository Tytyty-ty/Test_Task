import os
from .base import *


SECRET_KEY = os.environ['SECRET_KEY']
DEBUG = False
ALLOWED_HOSTS = [
	host.strip()
	for host in os.environ.get('ALLOWED_HOSTS', '').split(',')
	if host.strip()
]
