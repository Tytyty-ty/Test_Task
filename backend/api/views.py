from django.http import HttpResponse

def index(request):
    return HttpResponse("Перепишу тут логику , которая будет обрабатывать запросы к API. Пока что это просто заглушка.")
