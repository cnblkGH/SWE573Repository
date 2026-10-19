from django.shortcuts import render
def home(request):
    return render(request, 'craft1/home.html')

