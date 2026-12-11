from django.shortcuts import redirect, render

from .forms import JoinForm


def signup(request):
    if request.method == "POST":
        form = JoinForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("accounts:login")
    else:
        form = JoinForm()
    return render(request, "accounts/signup.html", {"form": form})
