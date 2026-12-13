from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .forms import BusinessRegistrationForm


@login_required(login_url='login')
def business_register_view(request):

    if request.method == 'POST':
        form = BusinessRegistrationForm(request.POST)

        if form.is_valid():
            business = form.save(commit=False)

            business.owner = request.user
            business.save()

            return redirect('business_dashboard')

    else:
        form = BusinessRegistrationForm()

    return render(
        request,
        'businesses/business_register.html',
        {'form': form}
    )