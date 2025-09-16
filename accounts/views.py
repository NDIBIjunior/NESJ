from django.shortcuts import render

# Create your views here.

def connexion(request):
    """
    Render the login page.
    """
    return render(request, 'connexion4.html')